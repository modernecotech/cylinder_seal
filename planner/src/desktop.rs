//! Native desktop. Geometry is triangulated once. Full-grid writes stay off the UI thread.
use crate::{
    engine::*,
    graph::Network,
    places::HUB_COUNTS,
    search::{self, Robust},
};
use anyhow::{Context, Result, ensure};
use eframe::egui::{self, *};

use std::{
    fs,
    path::PathBuf,
    sync::{
        Arc,
        atomic::{AtomicU32, Ordering},
        mpsc,
    },
};

const INK: Color32 = Color32::from_rgb(19, 49, 61);
const TEAL: Color32 = Color32::from_rgb(0, 110, 103);
const PALE: Color32 = Color32::from_rgb(236, 243, 241);
const MUTED: Color32 = Color32::from_rgb(74, 100, 112);
const GOLD: Color32 = Color32::from_rgb(246, 191, 98);
const ORANGE: Color32 = Color32::from_rgb(161, 67, 22);
const WHITE: Color32 = Color32::WHITE;
const TABS: [&str; 9] = [
    "National atlas",
    "Everyday life",
    "Economy",
    "Capabilities",
    "Infrastructure",
    "International",
    "Digital dinar",
    "Optimisation",
    "Future Iraq",
];
const SWITCHES: [&str; 5] = [
    "Process transit loads",
    "Local supplier support",
    "Manage AI & robots locally",
    "Expand visitor routes",
    "50% mature share (else 30%)",
];

pub fn run(country: Country, results: Option<PathBuf>) -> Result<()> {
    let app = Planner::open(country, results)?;
    let options = eframe::NativeOptions {
        viewport: ViewportBuilder::default()
            .with_inner_size([1310., 842.])
            .with_min_inner_size([970., 680.]),
        ..Default::default()
    };
    eframe::run_native(
        "Cylinder Seal | National planner • Development build",
        options,
        Box::new(|cc| {
            cc.egui_ctx.set_visuals(Visuals::light());
            cc.egui_ctx.style_mut(|s| {
                s.visuals.override_text_color = Some(INK);
                s.visuals.selection.bg_fill = GOLD;
                s.visuals.hyperlink_color = TEAL;
                s.visuals.widgets.inactive.bg_fill = Color32::from_rgb(191, 213, 210);
                s.spacing.item_spacing = vec2(9., 8.);
                s.spacing.button_padding = vec2(10., 7.);
                s.text_styles
                    .insert(TextStyle::Body, FontId::proportional(15.));
                s.text_styles
                    .insert(TextStyle::Button, FontId::proportional(15.));
            });
            Ok(Box::new(app))
        }),
    )
    .map_err(|e| anyhow::anyhow!("{e}"))
}

struct Polygon {
    label: Pos2,
    points: Vec<Pos2>,
    indices: Vec<u32>,
}
fn polygons(country: &Country) -> Result<Vec<Polygon>> {
    let project = |lon: f64, lat: f64| [(lon - 43.7) * 43. + 222., (33.17 - lat) * 51. + 220.];
    let rings = crate::places::boundaries(&country.root, &country.areas)?;
    country
        .areas
        .iter()
        .zip(rings)
        .map(|(a, ring)| {
            let [x, y] = project(a.longitude, a.latitude);
            let coords = ring
                .into_iter()
                .flat_map(|p| project(p[0], p[1]))
                .collect::<Vec<_>>();
            let indices = earcutr::earcut(&coords, &[], 2)?
                .into_iter()
                .map(|i| i as u32)
                .collect();
            Ok(Polygon {
                label: pos2(x as f32, y as f32),
                points: coords
                    .as_chunks::<2>()
                    .0
                    .iter()
                    .map(|p| pos2(p[0] as f32, p[1] as f32))
                    .collect(),
                indices,
            })
        })
        .collect()
}

fn panel() -> Frame {
    Frame::new().fill(WHITE).inner_margin(18).corner_radius(12)
}
fn note(ui: &mut Ui, s: impl Into<String>) {
    ui.label(RichText::new(s).size(14.).color(MUTED));
}
fn title(ui: &mut Ui, s: impl Into<String>) {
    ui.label(RichText::new(s).size(19.).strong().color(INK));
}
fn money(x: f64) -> String {
    format!("${x:.2}bn")
}
fn iq(x: f64) -> String {
    format!("{x:.0} IQD")
}
fn headcount(millions: f64) -> String {
    let digits = format!("{:.0}", (millions * 1e6).round());
    digits
        .chars()
        .enumerate()
        .fold(String::new(), |mut s, (i, c)| {
            if i > 0 && (digits.len() - i).is_multiple_of(3) {
                s.push(',');
            }
            s.push(c);
            s
        })
}
fn stat(ui: &mut Ui, k: &str, v: impl Into<String>) {
    ui.horizontal(|ui| {
        ui.label(k);
        ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
            ui.strong(v.into());
        });
    });
}
fn cards(ui: &mut Ui, entries: [(&str, String, &str); 3]) {
    ui.columns(3, |cols| {
        for (col, (k, v, desc)) in cols.iter_mut().zip(entries) {
            panel().show(col, |ui| {
                ui.set_min_width(ui.available_width());
                note(ui, k);
                ui.label(RichText::new(v).size(27.).strong().color(TEAL));
                note(ui, desc);
            });
        }
    });
}
fn chart(ui: &mut Ui, label: &str, v: &[f64], year: &mut usize, color: Color32) {
    title(ui, label);
    let (r, response) =
        ui.allocate_exact_size(vec2(ui.available_width(), 142.), Sense::click_and_drag());
    let p = ui.painter();
    let rect = r.shrink2(vec2(14., 24.));
    let high = v.iter().copied().fold(f64::NEG_INFINITY, f64::max);
    let low = v.iter().copied().fold(f64::INFINITY, f64::min);
    let point = |i: usize| {
        pos2(
            rect.left() + rect.width() * i as f32 / 23.,
            rect.bottom() - rect.height() * ((v[i] - low) / (high - low).max(1e-9)) as f32,
        )
    };
    for k in 0..=3 {
        let y = rect.top() + k as f32 * rect.height() / 3.;
        p.line_segment(
            [pos2(rect.left(), y), pos2(rect.right(), y)],
            Stroke::new(1_f32, PALE),
        );
    }
    let line: Vec<_> = (0..24).map(point).collect();
    p.add(Shape::line(line, Stroke::new(2.7_f32, color)));
    if let Some(mouse) = response.interact_pointer_pos() {
        *year = (((mouse.x - rect.left()) / rect.width() * 23.).round() as usize).min(23);
    }
    let dot = point(*year);
    p.line_segment(
        [pos2(dot.x, rect.top()), pos2(dot.x, rect.bottom())],
        Stroke::new(1_f32, MUTED),
    );
    p.circle_filled(dot, 5., color);
    for idx in [0, 8, 16, 23] {
        p.text(
            pos2(point(idx).x, r.bottom()),
            Align2::CENTER_BOTTOM,
            (idx + 2027).to_string(),
            FontId::proportional(13.),
            MUTED,
        );
    }
    p.text(
        pos2(dot.x.clamp(r.left() + 48., r.right() - 48.), r.top()),
        Align2::CENTER_TOP,
        format!("{:.3}", v[*year]),
        FontId::proportional(15.),
        color,
    );
}

struct Job {
    progress: Arc<AtomicU32>,
    receiver: mpsc::Receiver<Result<Vec<Robust>>>,
}
// The UI changes one selection at a time. Keep only the last full replay.
// Every assumptions edit opens a fresh immutable Country, even for the
// same policy ID. Do not cache a failed or partially verified replay.
struct View {
    country: std::sync::Weak<Country>,
    id: u32,
    data: Arc<(Score, Ledger)>,
}
#[derive(Default)]
struct Current(Option<View>);
impl Current {
    fn get(&mut self, country: &Arc<Country>, id: u32) -> Result<Arc<(Score, Ledger)>> {
        let source = Arc::downgrade(country);
        if let Some(v) = &self.0
            && v.id == id
            && v.country.ptr_eq(&source)
        {
            return Ok(Arc::clone(&v.data));
        }
        let data = Arc::new(country.replay(id)?);
        self.0 = Some(View {
            country: source,
            id,
            data: Arc::clone(&data),
        });
        Ok(data)
    }
}
struct Planner {
    view: Current,
    country: Arc<Country>,
    configured: crate::engine::Grid,
    shock: usize,
    original: Vec<Robust>,
    map: Vec<Polygon>,
    network: Network,

    tab: usize,
    id: u32,
    year: usize,
    area: usize,
    theme: usize,
    filter: String,
    node: String,
    message: String,
    job: Option<Job>,
    results: Vec<Robust>,
    out: PathBuf,
}
impl Planner {
    fn open(country: Country, results: Option<PathBuf>) -> Result<Self> {
        let network = Network::open(&country.root)?;
        let map = polygons(&country)?;

        let results = if let Some(dir) = results {
            csv::Reader::from_path(dir.join("frontier.csv"))?
                .deserialize()
                .collect::<Result<Vec<Robust>, _>>()?
        } else {
            vec![]
        };
        ensure!(
            results.iter().all(|r| r.weakest_case < COUNT),
            "invalid scenario id"
        );
        let out = country.root.canonicalize()?.with_file_name("plans");
        Ok(Self {
            view: Current::default(),
            configured: country.grid.clone(),
            shock: 0,
            original: results.clone(),
            country: Arc::new(country),
            network,
            map,

            tab: 0,
            id: REFERENCE,
            year: 23,
            area: 7,
            theme: 0,
            filter: String::new(),
            node: "Silica sands".into(),
            message: String::new(),
            job: None,
            results,
            out,
        })
    }
    fn folder(&self, prefix: &str) -> PathBuf {
        let stamp = std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap_or_default()
            .as_millis();
        self.out.join(format!("{prefix}-{stamp}"))
    }
    fn export(&self, gis: bool) -> Result<PathBuf> {
        fs::create_dir_all(&self.out)?;
        let out = self.folder(&format!("plan-{}", self.id));
        search::detail(&self.country, self.id, &out)?;
        if gis {
            let archive = out.join("access.geoparquet");
            let project = out.join("iraq.rgis");
            let styled = std::process::Command::new("rustgis-cli")
                .arg("run")
                .arg("--data")
                .arg(&archive)
                .args([
                    "--cmd",
                    r#"layer.symbology={"type":"graduated","field":"model_2050_m","classes":5,"method":"quantile","ramp":"viridis"}"#,
                    "--cmd",
                    r#"labels.field={"field":"area"}"#,
                    "--cmd",
                    r#"labels.enable={"on":true}"#,
                    "--cmd",
                    "map.zoomOut={}",
                    "--save",
                ])
                .arg(&project)
                .output()
                .is_ok_and(|o| o.status.success() && project.is_file());
            let child = std::process::Command::new("rustgis")
                .arg(if styled { project } else { archive })
                .spawn()
                .with_context(|| {
                    format!(
                        "Exported to {}. Install RustGIS on PATH to open the map.",
                        out.display()
                    )
                })?;
            std::thread::spawn(move || {
                let mut app = child;
                let _ = app.wait();
            });
        }
        Ok(out)
    }
    fn menu(&mut self, ui: &mut Ui) {
        ui.add_space(12.);
        ui.label(
            RichText::new("CYLINDER SEAL")
                .color(GOLD)
                .size(20.)
                .strong(),
        );
        ui.label(
            RichText::new("IRAQ     /     2027 – 2050")
                .color(WHITE)
                .size(13.),
        );
        ui.label(
            RichText::new("Development build • Results differ from the national study")
                .color(GOLD)
                .size(12.),
        );
        ui.add_space(8.);
        for (i, name) in TABS.iter().enumerate() {
            let active = self.tab == i;
            let t = RichText::new(format!("{:02}    {name}", i + 1))
                .size(15.)
                .color(if active { INK } else { WHITE });
            let b = Button::new(t)
                .fill(if active { GOLD } else { INK })
                .corner_radius(6.);
            if ui.add_sized([ui.available_width(), 36.], b).clicked() {
                self.tab = i;
            }
        }
        ui.add_space(16.);
        ui.label(RichText::new("PLAN NUMBER").color(GOLD).size(12.));
        ui.horizontal(|ui| {
            ui.add(DragValue::new(&mut self.id).range(0..=COUNT - 1));
            if ui.button("Reset").clicked() {
                self.id = REFERENCE;
            }
        });
        ui.add_space(6.);
        ui.label(RichText::new("ECONOMIC TEST").color(GOLD).size(12.));
        let mut shock = self.shock;
        ui.add_enabled_ui(self.job.is_none(), |ui| {
            ComboBox::from_id_salt("economic_test")
                .height(420.)
                .width(ui.available_width())
                .selected_text(crate::stress::CASES[shock])
                .show_ui(ui, |ui| {
                    for (i, name) in crate::stress::CASES.iter().enumerate() {
                        ui.selectable_value(&mut shock, i, *name);
                    }
                });
        });
        if shock != self.shock {
            let grid = crate::stress::change(&self.configured, shock);
            match Country::open(&self.country.root, grid) {
                Ok(new) => {
                    self.country = Arc::new(new);
                    self.shock = shock;
                    self.results = if shock == 0 {
                        self.original.clone()
                    } else {
                        Vec::new()
                    };
                    self.message.clear();
                }
                Err(e) => self.message = e.to_string(),
            }
        }
        ui.add_space(8.);
        for (label, gis) in [("Export this plan", false), ("Open in RustGIS", true)] {
            if ui
                .add_sized(
                    [ui.available_width(), 32.],
                    Button::new(RichText::new(label).color(INK)).fill(PALE),
                )
                .clicked()
            {
                self.message = match self.export(gis) {
                    Ok(path) => format!("Saved {}", path.display()),
                    Err(e) => format!("{e:#}"),
                };
            }
        }
        ui.add_space(8.);
        ui.label(
            RichText::new("Offline  /  Conditional results")
                .size(13.)
                .color(GOLD),
        );
    }
    fn atlas(&mut self, ui: &mut Ui, c: Choice, y: &Year) {
        let areas = &self.country.areas;
        let plan = &self.country.plans[c.hubs];
        ui.columns(2, |cols| {
            panel().show(&mut cols[0], |ui| {
                ui.set_min_width(ui.available_width());
                ui.horizontal(|ui| {
                    for (i, name) in ["Population", "Solar", "Hub distance"].into_iter().enumerate() {
                        ui.selectable_value(&mut self.theme, i, name);
                    }
                });
                let w = ui.available_width();
                let sz = w.min(418.);
                let (r, response) = ui.allocate_exact_size(vec2(w, sz), Sense::click());
                let xy = |p: Pos2| r.center() + (p - pos2(222., 220.)) * (sz / 450.);
                let painter = ui.painter();
                let mut hover = None;
                for (i, g) in self.map.iter().enumerate() {
                    let a = &areas[i];
                    let k = match self.theme {
                        0 => (a.residents / 9780429.).sqrt(),
                        1 => (a.solar - 5.) / 0.7,
                        _ => plan.km[i] / plan.farthest_km.max(1.),
                    };
                    let color = if i == self.area {
                        GOLD
                    } else {
                        Color32::from_rgb((196. - 180. * k) as u8, (226. - 120. * k) as u8, (218. - 112. * k) as u8)
                    };
                    let points: Vec<_> = g.points.iter().copied().map(xy).collect();
                    let mut mesh = Mesh::default();
                    for &pt in &points {
                        mesh.colored_vertex(pt, color);
                    }
                    mesh.indices = g.indices.clone();
                    painter.add(mesh);
                    if let Some(pt) = response.hover_pos() {
                        let mut inside = false;
                        for (&a, &b) in points.iter().zip(points.iter().cycle().skip(1)) {
                            if (a.y > pt.y) != (b.y > pt.y) && pt.x < a.x + (b.x - a.x) * (pt.y - a.y) / (b.y - a.y) {
                                inside = !inside;
                            }
                        }
                        if inside {
                            hover = Some(i);
                        }
                    }
                    painter.add(Shape::closed_line(points, Stroke::new(1_f32, WHITE)));
                }
                for (i, g) in self.map.iter().enumerate() {
                    let pt = xy(g.label);
                    if self.theme == 2 && plan.hub[i] != i {
                        painter.line_segment([pt, xy(self.map[plan.hub[i]].label)], Stroke::new(1_f32, INK));
                    }
                    painter.circle_filled(pt, if i == self.area { 5. } else { 2.8 }, INK);
                    if i == self.area || hover == Some(i) {
                        let name = &areas[i].id;
                        let box_c = pos2(pt.x.clamp(r.left() + 50., r.right() - 50.), pt.y - 17.);
                        painter.rect_filled(Rect::from_center_size(box_c, vec2(102., 20.)), 4., INK);
                        painter.text(box_c, Align2::CENTER_CENTER, name, FontId::proportional(13.), WHITE);
                    }
                }
                if response.clicked()
                    && let Some(i) = hover
                {
                    self.area = i;
                }
                note(ui, "Darker areas have higher values. The selected area is gold.");
            });
            panel().show(&mut cols[1], |ui| {
                ui.set_min_width(ui.available_width());
                title(ui, "Where would services come from?");
                ComboBox::from_id_salt("area").selected_text(&areas[self.area].id).show_ui(ui, |ui| {
                    for (i, a) in areas.iter().enumerate() {
                        ui.selectable_value(&mut self.area, i, &a.id);
                    }
                });
                let a = &areas[self.area];
                stat(ui, "Centre", a.centre.clone());
                stat(ui, "Basin", a.basin.clone());
                stat(ui, "2024 census", format!("{:.0}", a.residents));
                stat(ui, "Model residents", headcount(y.residents_m * a.residents / 46118793.));
                stat(ui, "Daily solar resource", format!("{:.2} kWh/m²", a.solar));
                ui.separator();
                title(ui, "Regional coordination centres");
                ui.horizontal(|ui| {
                    for (j, n) in HUB_COUNTS.iter().enumerate() {
                        if ui.selectable_label(c.hubs == j, n.to_string()).clicked() {
                            self.id = (self.id & !96) | (j as u32 * 32);
                        }
                    }
                });
                stat(ui, "Serving centre", areas[plan.hub[self.area]].centre.clone());
                stat(ui, "Centre distance", format!("{:.1} km", plan.km[self.area]));
                stat(ui, "National weighted mean", format!("{:.1} km", plan.mean_km));
                note(
                    ui,
                    "Population follows census shares. Distances run between area centres. Trips within an area, waiting times and individual access are unknown.",
                );
                if ui.button("Change the national plan").clicked() {
                    self.tab = 7;
                }
            });
        });
    }
    fn capabilities(&mut self, ui: &mut Ui, c: Choice, y: &Year, path: &Ledger) {
        ui.columns(2, |cols| {
            panel().show(&mut cols[0], |ui| {
                title(ui, "Find a resource, product or skill");
                ui.add(
                    TextEdit::singleline(&mut self.filter)
                        .hint_text("Try dates, steel or solar")
                        .desired_width(ui.available_width()),
                );
                let term = self.filter.to_lowercase();
                ScrollArea::vertical()
                    .id_salt("names")
                    .max_height(315.)
                    .show(ui, |ui| {
                        for n in &self.network.names {
                            if n.to_lowercase().contains(&term) {
                                ui.selectable_value(&mut self.node, n.clone(), n);
                            }
                        }
                    });
            });
            panel().show(&mut cols[1], |ui| {
                title(ui, &self.node);
                let branch=path.gateway_lines.iter().find(|r|r.product==self.node&&r.year==y.year);
                if let Some(r)=branch{
                    for (label,amount) in [
                        ("Orders ready for staffing",r.requested_bn),
                        ("Installed capacity",r.available_bn),
                        ("Investment",r.investment_bn),("Collected exports",r.receipts_bn),("Repeat sales",r.repeat_bn),
                        ("Imported inputs",r.imported_inputs_bn),("Net FX",r.net_fx_bn),
                        ("Skills gap",r.skills_gap_bn),("Network gap",r.network_gap_bn)]{
                        stat(ui,label,format!("${:.2}m",amount*1e3));
                    }
                    if let Some(training)=path.gateway_skills.iter().find(|q|q.product==self.node&&q.year==y.year){
                        ui.collapsing("Training and staffing", |ui|{
                            stat(ui,"Available specialists",format!("{:.0}",r.qualified));
                            stat(ui,"Required for deliveries",format!("{:.0}",r.specialists_used));
                            stat(ui,"Pending an instructor",format!("{:.0}",training.awaiting_mentor));
                            stat(ui,"Pending a place",format!("{:.0}",training.awaiting_seat));
                            stat(ui,"Unfunded places",format!("{:.0}",training.awaiting_funds));
                            stat(ui,"Paid tuition",format!("${:.2}m",training.tuition_m));
                            stat(ui,"Next year’s graduates",format!("{:.0}",training.qualified_next_year));
                        });
                    }
                    let orders:Vec<_>=path.buyer_orders.iter().filter(|q|q.product==self.node&&q.year==y.year).collect();
                    if !orders.is_empty(){
                        ui.collapsing("Overseas programmes",|ui|{
                            note(ui,"Hypothetical customers. Collections are included in this product’s receipts.");
                            for q in orders{
                                title(ui,&q.project);
                                stat(ui,"Delivered",format!("${:.2}m",q.delivered_bn*1e3));
                                stat(ui,"Collected",format!("${:.2}m",q.collected_bn*1e3));
                                stat(ui,"Including repeats",format!("${:.2}m",q.repeat_collected_bn*1e3));
                            }
                        });
                    }
                } else if let Some(r) = path.lines
                    .iter()
                    .find(|r| r.pathway == c.pathway && r.year == y.year && r.product == self.node)
                {
                    for (k, v) in [
                        ("Eligible orders", r.eligible_orders_bn),
                        ("Installed capacity", r.capacity_bn),
                        ("Investment", r.investment_bn),
                        ("Collected exports", r.receipts_bn),
                        ("Repeat sales", r.repeat_bn),
                        ("Imported inputs", r.imported_inputs_bn),
                        ("Net FX", r.net_fx_bn),
                        ("Skills gap", r.skills_gap_bn),
                        ("Network gap", r.network_gap_bn),
                    ] {
                        stat(ui, k, format!("${:.2}m", v * 1e3));
                    }
                } else {
                    note(
                        ui,
                        "Explore linked proposals. Only active product lines show paid sales.",
                    );
                }
                ui.separator();
                let links = self.network.trace(&self.node, 1);
                if links.is_empty() {
                    note(ui, "No further recorded dependencies.");
                }
                for (_, link) in links {
                    note(ui, link.relation);
                    if ui.link(&link.target).clicked() {
                        self.node = link.target;
                    }
                }
            });
        });
    }
    fn launch(&mut self, ctx: &egui::Context) {
        let out = self.folder("search");
        self.message = format!("Writing {}", out.display());
        let country = self.country.clone();
        let notify = ctx.clone();
        let progress = Arc::new(AtomicU32::new(0));
        let count = progress.clone();
        let (tx, receiver) = mpsc::channel();
        self.job = Some(Job { progress, receiver });
        std::thread::spawn(move || {
            let r = fs::create_dir_all(out.parent().unwrap())
                .map_err(anyhow::Error::from)
                .and_then(|_| {
                    search::sweep(&country, &out, |n| {
                        count.store(n, Ordering::Relaxed);
                        notify.request_repaint();
                    })
                });
            let _ = tx.send(r);
            notify.request_repaint();
        });
    }
    fn decisions(&mut self, ui: &mut Ui, c: Choice) {
        let g = &self.country.grid;
        ui.columns(2, |cols| {
            panel().show(&mut cols[0], |ui| {
                ui.set_min_width(ui.available_width());
                title(ui, "National decisions");
                for (bit, text) in SWITCHES.iter().enumerate() {
                    let mut chosen = self.id & (1 << bit) != 0;
                    if ui.checkbox(&mut chosen, *text).changed() {
                        self.id ^= 1 << bit;
                    }
                }
                ui.separator();
                for (shift, label, items) in [
                    (5, "Regional hubs", HUB_COUNTS.map(|x| x.to_string())),
                    (7, "School rotations", ["1", "2", "3", "4"].map(String::from)),
                    (9, "Priority", PRIORITIES.map(String::from)),
                    (
                        11,
                        "FX repayment",
                        [
                            format!("{} years • base",g.economy.reference_term_years),
                            format!("{} years", g.contract_years[0]),
                            format!("{} years", g.contract_years[1]),
                            format!("{} years", g.contract_years[2]),
                        ],
                    ),
                ] {
                    choice(ui, &mut self.id, label, shift, &items);
                }
            });
            panel().show(&mut cols[1], |ui| {
                ui.set_min_width(ui.available_width());
                title(ui, "Uncertain conditions");
                choice(ui, &mut self.id, "Bid prices", 13, &g.bid_multipliers.map(|x| format!("{x}x")));
                choice(ui, &mut self.id, "Adult uptake", 15, &g.adult_take_up.map(|x| format!("{:.0}%", x * 100.)));
                choice(ui, &mut self.id, "Providers", 17, &g.available_providers.map(|x| format!("{:.0}%", x * 100.)));
                choice(
                    ui,
                    &mut self.id,
                    "Outcomes",
                    19,
                    &[0, 1].map(|i| format!("{:.0}% / +{} yr", 100. * g.completion[i], g.added_life_years[i])),
                );
                note(
                    ui,
                    "Outcomes pair course completion with the assumed life expectancy gain per year of full health provision.",
                );
                ui.separator();
                note(ui, format!("Policy {} • Stress {} • Path {}", self.id % POLICIES, self.id / POLICIES, c.pathway));
                note(
                    ui,
                    "Hold the same 128 stresses across each of 8,192 policies. Compare housing and service gaps, HDI, household use and FX security.",
                );
            });
        });
        if let Some(task) = &self.job {
            ui.add(
                ProgressBar::new(task.progress.load(Ordering::Relaxed) as f32 / COUNT as f32)
                    .show_percentage(),
            );
        } else if ui.button("Compare all 1,048,576 combinations").clicked() {
            self.launch(ui.ctx());
        }
        if !self.results.is_empty() {
            panel().show(ui, |ui| {
                title(ui, format!("{} alternatives on the frontier", self.results.len()));
                note(
                    ui,
                    "Select the weakest HDI case. Each other column shows its own worst outcome. Net FX deducts principal and unpaid interest.",
                );
                GridTable::new("frontier").striped(true).min_col_width(88.).show(ui, |ui| {
                    for h in ["Policy", "Worst HDI", "Mean HDI", "Wider gaps", "Net FX", "Household use"] {
                        ui.strong(h);
                    }
                    ui.end_row();
                    for r in &self.results {
                        if ui.link(r.policy.to_string()).clicked() {
                            self.id = r.weakest_case;
                            self.year = 23;
                            self.tab = 8;
                        }
                        ui.label(format!("{:.4}", r.worst_hdi));
                        ui.label(format!("{:.4}", r.mean_hdi));
                        ui.label(r.wider_gaps.to_string());
                        ui.label(money(r.net_fx_bn));
                        ui.label(money(r.household_bn));
                        ui.end_row();
                    }
                });
            });
        }
    }
}
use egui::Grid as GridTable;
fn choice(ui: &mut Ui, id: &mut u32, label: &str, bit: u32, items: &[String]) {
    let mask = items.len() as u32 - 1;
    ui.horizontal(|ui| {
        ui.add_sized([126., 26.], Label::new(label));
        ComboBox::from_id_salt(bit)
            .width(172.)
            .selected_text(&items[((*id >> bit) & mask) as usize])
            .show_ui(ui, |ui| {
                for (k, item) in items.iter().enumerate() {
                    if ui
                        .selectable_label(((*id >> bit) & mask) == k as u32, item)
                        .clicked()
                    {
                        *id = (*id & !(mask << bit)) | ((k as u32) << bit);
                    }
                }
            });
    });
}

fn accounts(
    ui: &mut Ui,
    tab: usize,
    year: &mut usize,
    years: &[Year],
    rows: &[Outcome],
    loan: &Finance,
) {
    let y = &years[*year];
    let r = &rows[*year];
    let m = &loan.months[*year * 12 + 11];
    type PanelData<'a> = (&'a str, Vec<(&'a str, String)>, &'a str, Vec<f64>, &'a str);
    let (heading, list, caption, points, explain): PanelData<'_> = match tab {
        1 => (
            "Households and public services",
            vec![
                ("Home shortage", format!("{:.0}", y.housing_gap)),
                ("Care supplied", format!("{:.1}%", y.care_pct)),
                ("Basic shortfall", format!("{} months", y.short_months)),
                ("Wider shortfall", format!("{} months", y.provision_gaps)),
                (
                    "Paid hours per resident",
                    format!("{:.0}", y.paid_h_per_resident),
                ),
                ("Paid work", format!("{} FTE", headcount(y.paid_fte_m))),
                ("Supplementary health", headcount(r.health_m)),
                ("Adult completions", headcount(r.completed_m)),
            ],
            "Annual purchases per resident • USD",
            years.iter().map(|y| y.purchases_per_person).collect(),
            "A paid order does not prove a home, medicines or transport were available locally. Satisfaction and time freely chosen require direct observations.",
        ),
        2 => (
            "National accounts",
            vec![
                ("Household purchases", money(y.household_bn)),
                ("Iraqi suppliers", money(y.supplier_deliveries_bn)),
                ("Real GDP", money(y.real_gdp_bn)),
                ("Total investment", money(y.investment_bn)),
                ("Local capital", format!("{:.2}tn IQD", y.capital_iqd_tn)),
                ("Imported capital", money(y.capital_fx_bn)),
                ("Closing reserves", money(m.closing_fx_m / 1e3)),
            ],
            "Household consumption • USD bn",
            years.iter().map(|y| y.household_bn).collect(),
            "Use the same path for the local and imported portions. Capital and supplier invoices overlap. Household use includes spending from wages and savings.",
        ),
        4 => (
            "Technology and infrastructure",
            vec![
                ("New grid nameplate", format!("{:.1} MW", y.commissioned_mw)),
                ("Local AI", format!("{:.2}tn IQD", y.ai_local_iqd_tn)),
                ("AI imports", money(y.ai_fx_bn)),
                (
                    "Local robotics",
                    format!("{:.2}tn IQD", y.robotics_local_iqd_tn),
                ),
                ("Robot imports", money(y.robotics_fx_bn)),
                ("Total capital imports", money(y.capital_fx_bn)),
            ],
            "Annual commissioning • MW",
            years.iter().map(|y| y.commissioned_mw).collect(),
            "Capacity and supplier learning depend on proposed commissioning schedules. Site approvals, installation teams, power and maintenance still require evidence.",
        ),
        5 => (
            "Foreign trade",
            vec![
                ("Oil receipts", money(y.oil_bn)),
                ("Non-crude receipts", money(y.exports_bn)),
                ("Net non-crude", money(y.net_non_crude_bn)),
                ("Service receipts", money(y.service_exports_bn)),
                ("Visitor trips", headcount(y.visitor_trips_m)),
                ("Imports", money(y.imports_bn)),
                ("Borrowed this year", money(y.draw_bn)),
                ("Principal repaid", money(y.repaid_bn)),
                ("Closing principal", money(m.debt_m / 1e3)),
                ("Unpaid debt service", money(m.overdue_m / 1e3)),
                ("Deferred capital", money(y.deferred_capital_bn)),
                ("Closing reserves", money(m.closing_fx_m / 1e3)),
                ("Interest, all years", money(loan.interest_bn)),
            ],
            "Year-end reserves • USD bn",
            loan.months
                .as_chunks::<12>()
                .0
                .iter()
                .map(|ms| ms[11].closing_fx_m / 1000.)
                .collect(),
            "Foreign buyers, collections and repeat orders are assumptions. Debt service changes available cash. Unfunded orders delay commissioning.",
        ),
        6 => (
            "Common provision and circulation",
            vec![
                ("December basic order", iq(y.base_iqd)),
                ("December dividend", iq(y.dividend_iqd)),
                ("December combined", iq(y.base_iqd + y.dividend_iqd)),
                (
                    "Annual production issue",
                    format!("{:.2}tn IQD", y.issued_iqd_tn),
                ),
                (
                    "Annual retirement",
                    format!("{:.2}tn IQD", y.retired_iqd_tn),
                ),
                (
                    "Outstanding in December",
                    format!("{:.2}tn IQD", m.outstanding_iqd_tn),
                ),
            ],
            "December basic order • IQD",
            years.iter().map(|y| y.base_iqd).collect(),
            "New issuance follows eligible deliveries. The common dividend comes from reserved surplus. Export receipts enter a separate foreign account. No payment service is connected.",
        ),
        _ => (
            "Health and learning",
            vec![
                ("Life expectancy", format!("{:.2} yr", r.life)),
                ("Expected school years", format!("{:.2}", r.expected)),
                ("Mean adult years", format!("{:.2}", r.mean)),
                ("Young people enrolled", headcount(r.youth_m)),
                ("Adults returning", headcount(r.adults_m)),
                ("Paid contracts", money(r.paid_m / 1e3)),
                ("Assigned", money(r.assigned_m / 1e3)),
                ("Coordination and travel", format!("${:.2}m", r.logistics_m)),
                ("Unassigned", money(r.unassigned_m / 1e3)),
            ],
            "Conditional HDI",
            rows.iter().map(|r| r.hdi).collect(),
            "The 0.992 planning test depends on schooling, health and proxy income. Norway's 2050 result remains unknown. The score cannot establish universal access.",
        ),
    };
    ui.columns(2, |cols| {
        panel().show(&mut cols[0], |ui| {
            ui.set_min_width(ui.available_width());
            title(ui, heading);
            ui.separator();
            for (k, v) in list {
                stat(ui, k, v);
            }
        });
        panel().show(&mut cols[1], |ui| {
            chart(ui, caption, &points, year, TEAL);
            ui.separator();
            note(ui, explain);
        });
    });
    ui.add_space(6.);
    panel().show(ui, |ui| {
        chart(
            ui,
            "Months with wider gaps in provision",
            &years
                .iter()
                .map(|y| y.provision_gaps as f64)
                .collect::<Vec<_>>(),
            year,
            ORANGE,
        );
    });
}
impl eframe::App for Planner {
    fn update(&mut self, ctx: &egui::Context, _frame: &mut eframe::Frame) {
        if let Some(job) = &self.job {
            match job.receiver.try_recv() {
                Ok(data) => {
                    match data {
                        Ok(v) => {
                            if self.shock == 0 {
                                self.original = v.clone();
                            }
                            self.results = v;
                            if self.results.is_empty() {
                                self.message.push_str(
                                    " • No policy passed every basic and financing test.",
                                );
                            }
                            self.message = self.message.replace("Writing ", "Saved ");
                        }
                        Err(e) => self.message = format!("{e:#}"),
                    }
                    self.job = None;
                }
                Err(mpsc::TryRecvError::Disconnected) => {
                    self.message = "Search interrupted".into();
                    self.job = None;
                }
                _ => ctx.request_repaint_after(std::time::Duration::from_millis(200)),
            }
        }
        SidePanel::left("menu")
            .exact_width(206.)
            .resizable(false)
            .frame(Frame::new().fill(INK).inner_margin(16))
            .show(ctx, |ui| {
                ScrollArea::vertical().show(ui, |ui| self.menu(ui));
            });
        CentralPanel::default().frame(Frame::new().fill(PALE).inner_margin(23)).show(ctx, |ui| {
            let country = self.country.clone();
            let c = country.choice(self.id);
            let view=match self.view.get(&country,self.id){
                Ok(ledger)=>ledger,
                Err(error)=>{ui.colored_label(ORANGE,format!("Ledger failed verification • {error}"));return;}
            };
            let (score,path)=view.as_ref();let rows=&path.services;
            ui.horizontal(|ui| {
                ui.label(RichText::new(TABS[self.tab]).strong().size(29.));
                ui.with_layout(Layout::right_to_left(Align::Center), |ui| {
                    ui.label(RichText::new((2027 + self.year).to_string()).size(21.).strong().color(TEAL));
                    ui.spacing_mut().slider_width = 201.;
                    ui.add(Slider::new(&mut self.year, 0..=23).show_value(false));
                    ui.label("2027");
                });
            });
            let y = &path.years[self.year];
            let r = rows[self.year];
            let caption = if score.feasible() {
                format!(
                    "Basic order covered in all 288 months   /   {} months with wider gaps   /   Physical access unverified",
                    score.wider
                )
            } else {
                format!(
                    "Funding or provision fails   /   Peak arrears ${:.3}bn   /   Service import gap ${:.3}bn   /   {} basic shortfalls",
                    score.peak_arrears_bn,score.service_fx_gap_bn, score.basic
                )
            };
            ui.colored_label(if score.feasible() { TEAL } else { ORANGE }, caption);
            if !self.message.is_empty() {
                ui.horizontal_wrapped(|ui| {
                    if ui.small_button("Dismiss").clicked() {
                        self.message.clear();
                    }
                    ui.label(&self.message);
                });
            }
            ui.add_space(5.);
            ScrollArea::vertical().id_salt(self.tab).show(ui, |ui| {
                cards(
                    ui,
                    [
                        ("Residents", headcount(y.residents_m), "Whole country"),
                        ("Purchases per resident", format!("${:.0}", y.purchases_per_person), "Annual, constant 2024 USD"),
                        ("Human development", format!("{:.4}", r.hdi), "Conditional HDI"),
                    ],
                );
                ui.add_space(6.);
                match self.tab {
                    0 => self.atlas(ui, c, y),
                    3 => self.capabilities(ui, c, y,path),
                    7 => self.decisions(ui, c),
                    tab => accounts(ui, tab, &mut self.year, &path.years, rows, &path.funding),
                }
            });
        });
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn verified_replay_is_shared_only_for_the_current_country_and_selection() {
        let mut current = Current::default();
        let path = std::path::Path::new("iraq");
        let country = Arc::new(Country::open(path, crate::engine::Grid::default()).unwrap());
        let first = current.get(&country, REFERENCE).unwrap();
        assert!(Arc::ptr_eq(
            &first,
            &current.get(&country, REFERENCE).unwrap()
        ));
        let second = current.get(&country, REFERENCE - 1).unwrap();
        assert!(!Arc::ptr_eq(&first, &second));
        let adjusted =
            Arc::new(Country::open(path, crate::shocks::change(&country.grid, 8)).unwrap());
        let stress = current.get(&adjusted, REFERENCE - 1).unwrap();
        assert!(!Arc::ptr_eq(&second, &stress));
        assert_ne!(second.0.exports_bn, stress.0.exports_bn);
        assert!(current.get(&country, COUNT).is_err());
        assert!(Arc::ptr_eq(
            &stress,
            &current.get(&adjusted, REFERENCE - 1).unwrap()
        ));
    }
}
