//! Full-country policy comparisons. All spending changes settle inside economy.
//! Project appraisals and reported outcomes never post extra national receipts.
use crate::{
    engine::{Country, Grid, Ledger},
    inputs::Inputs,
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use serde_json::{Value, json};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

#[derive(Default, Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Rules {
    pub protect_inputs: bool,
    pub rebid_sites: bool,
    pub rebid_tools: bool,
    pub standards: Vec<Standard>,
    pub care_orders: BTreeMap<u32, BTreeMap<String, Order>>,
    /// None preserves the comparison case. Some(empty) means no draw dates.
    pub releases: Option<Vec<Release>>,
}
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Standard {
    pub from: u32,
    pub category: String,
    pub unit: String,
    pub monthly_units: f64,
    pub unit_usd: f64,
    pub source: String,
}
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Order {
    pub units: f64,
    pub unit: String,
    pub source: String,
}
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Release {
    pub year: u32,
    pub month: u32,
    pub equipment_m: f64,
    pub essentials_m: f64,
    pub reference: String,
}
fn amount(x: f64) -> bool {
    x.is_finite() && x >= 0.
}
fn year_ok(year: u32) -> bool {
    (2027..=2050).contains(&year)
}
fn known(s: &str) -> bool {
    !s.trim().is_empty() && s.trim() == s
}
impl Rules {
    pub fn validate(&self, d: &Inputs) -> Result<()> {
        let mut seen = BTreeSet::new();
        for v in &self.standards {
            ensure!(
                year_ok(v.from)
                    && known(&v.source)
                    && seen.insert((v.from, &v.category))
                    && v.monthly_units > 0.
                    && v.unit_usd > 0.
                    && (v.monthly_units * v.unit_usd).is_finite(),
                "invalid or duplicate household standard"
            )
        }
        for (&year, entries) in &self.care_orders {
            ensure!(
                year_ok(year) && !entries.is_empty(),
                "empty or undated service register"
            );
            for (activity, r) in entries {
                ensure!(
                    known(&r.source)
                        && amount(r.units)
                        && d.services.care_unit(activity) == Some(&r.unit),
                    "check activity, units and source for {activity}"
                )
            }
        }
        let mut references = BTreeSet::new();
        for r in self.releases.iter().flatten() {
            ensure!(
                known(&r.reference)
                    && references.insert(&r.reference)
                    && year_ok(r.year)
                    && (1..=12).contains(&r.month)
                    && amount(r.equipment_m)
                    && amount(r.essentials_m)
                    && (r.equipment_m + r.essentials_m).is_finite(),
                "invalid release or repeated financing reference"
            )
        }
        Ok(())
    }
    pub fn credit_for(&self, year: u32, month: u32) -> Option<(f64, f64)> {
        self.releases.as_ref().map(|rows| {
            rows.iter()
                .filter(|r| r.year == year && r.month == month)
                .fold((0., 0.), |(a, b), r| {
                    (a + r.equipment_m / 1000., b + r.essentials_m / 1000.)
                })
        })
    }
}

// Asset and household observations are dated and separate from simulated supply.
#[derive(Debug, Clone, Default, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Register {
    pub rules: Rules,
    pub assets: Vec<Asset>,
    pub outcomes: Vec<Outcome>,
    pub projects: Vec<Project>,
    pub funding: Vec<Funding>,
    pub invoices: Vec<Invoice>,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Asset {
    pub month: u32,
    pub id: String,
    pub area: String,
    pub category: String,
    pub unit: String,
    pub year: u32,
    pub stage: Stage,
    pub quantity: f64,
    pub source: String,
}
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq, Eq, PartialOrd, Ord)]
#[serde(rename_all = "snake_case")]
pub enum Stage {
    Observed,
    Proposed,
    Contracted,
    Funded,
    Building,
    Commissioned,
    Operating,
    Retired,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Outcome {
    pub area: String,
    pub year: u32,
    pub measure: String,
    pub definition: String,
    pub eligible: u64,
    pub reached: u64,
    pub unknown: u64,
    pub source: String,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Project {
    pub id: String,
    pub asset_id: String,
    pub purpose: String,
    pub owner: String,
    pub output: String,
    pub unit: String,
    pub due: u32,
    pub depends_on: Vec<String>,
    pub required: f64,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Funding {
    pub source_id: String,
    pub reference: String,
    pub purpose: String,
    pub date: u32,
    pub iqd_m: f64,
    pub usd_m: f64,
}
#[derive(Debug, Clone, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Invoice {
    pub id: String,
    pub project: String,
    pub date: u32,
    pub source_id: String,
    pub local_capital_m: f64,
    pub local_running_m: f64,
    pub fx_capital_m: f64,
    pub fx_running_m: f64,
    pub principal_m: f64,
    pub interest_fees_m: f64,
    pub accepted: f64,
    pub receipt: Option<String>,
}
fn dated(t: u32) -> bool {
    year_ok(t / 100) && (1..=12).contains(&(t % 100))
}
impl Register {
    pub fn inspect(&self, c: &Country) -> Result<Value> {
        self.rules.validate(&c.inputs)?;
        let valid = |area: &str| c.areas.iter().any(|a| a.id == area);
        let mut assets = BTreeMap::new();
        let mut events = BTreeMap::new();
        for a in &self.assets {
            ensure!(
                valid(&a.area)
                    && known(&a.id)
                    && known(&a.source)
                    && known(&a.unit)
                    && known(&a.category)
                    && a.year <= 2050
                    && a.year > 0
                    && amount(a.quantity)
                    && (1..=12).contains(&a.month)
                    && events.insert((a.year, a.month, &a.id), a).is_none(),
                "invalid or duplicated asset observation"
            );
            if let Some(prior) = assets.insert(&a.id, a) {
                ensure!(
                    prior.area == a.area && prior.category == a.category && prior.unit == a.unit,
                    "asset identity changed"
                );
            }
        }
        let mut stocks = Vec::new();
        let mut history = events.into_values().peekable();
        let mut latest = BTreeMap::new();
        for year in 2027..=2050 {
            let mut totals = BTreeMap::new();
            while let Some(a) = history.next_if(|a| a.year <= year) {
                latest.insert(&a.id, a);
            }
            for a in latest.values() {
                let total = totals
                    .entry((&a.area, &a.category, &a.unit, &a.stage))
                    .or_insert(0.);
                *total += a.quantity;
                ensure!(total.is_finite(), "stock total overflow");
            }
            for ((area, category, unit, stage), quantity) in totals {
                stocks.push(json!({"year":year,"area":area,"category":category,"unit":unit,"stage":stage,"quantity":quantity}));
            }
        }
        let mut unique = BTreeSet::new();
        let mut groups = BTreeMap::new();
        for r in &self.outcomes {
            ensure!(
                valid(&r.area)
                    && year_ok(r.year)
                    && known(&r.source)
                    && known(&r.measure)
                    && known(&r.definition)
                    && r.eligible >= r.reached
                    && r.unknown <= r.eligible - r.reached
                    && unique.insert((r.year, &r.measure, &r.area)),
                "invalid or duplicate local outcome"
            );
            let group = groups
                .entry((r.year, &r.measure, &r.definition))
                .or_insert((0usize, 0u128, 0u128, 0u128));
            group.0 += 1;
            group.1 += r.eligible as u128;
            group.2 += r.reached as u128;
            group.3 += r.unknown as u128;
        }
        let outcomes=groups.into_iter().map(|((year,measure,definition),(n,total,reached,unknown))|{
            let pct=(n==c.areas.len()&&unknown==0&&total>0).then(||100.*reached as f64/total as f64);
            json!({"year":year,"measure":measure,"definition":definition,"areas":n,"eligible":total,"reached":reached,
                "missed":total-reached-unknown,"unknown":unknown,"national_pct":pct})
        }).collect::<Vec<_>>();
        let cash = self.check_funding(&assets)?;
        Ok(json!({"stock":stocks,"outcomes":outcomes,"appraisal":cash,
            "area_ids":c.areas.iter().map(|a|&a.id).collect::<Vec<_>>(),"categories":c.inputs.basket.names}))
    }

    // Aggregate simultaneous invoices before comparing each restricted source.
    // A late receipt can cure arrears but cannot erase an earlier missed date.
    fn check_funding(&self, assets: &BTreeMap<&String, &Asset>) -> Result<Value> {
        let mut schedules = BTreeMap::new();
        let mut sources = BTreeMap::new();
        let mut refs = BTreeSet::new();
        for row in self.rules.releases.iter().flatten() {
            refs.insert(&row.reference);
        }
        for f in &self.funding {
            ensure!(
                dated(f.date)
                    && known(&f.source_id)
                    && known(&f.reference)
                    && known(&f.purpose)
                    && refs.insert(&f.reference)
                    && amount(f.iqd_m)
                    && amount(f.usd_m),
                "invalid or repeated funding"
            );
            ensure!(
                sources
                    .insert(&f.source_id, &f.purpose)
                    .is_none_or(|s| s == &f.purpose),
                "funding purpose changed"
            );
            let entry = schedules.entry((&f.source_id, f.date)).or_insert([0.; 4]);
            entry[0] += f.iqd_m;
            entry[1] += f.usd_m;
        }
        let mut projects = BTreeMap::new();
        let mut assigned = BTreeSet::new();
        for p in &self.projects {
            let asset = assets.get(&p.asset_id).context("unknown project asset")?;
            ensure!(
                known(&p.id)
                    && known(&p.owner)
                    && known(&p.purpose)
                    && assigned.insert(&p.asset_id)
                    && known(&p.output)
                    && asset.unit == p.unit
                    && p.required > 0.
                    && p.required.is_finite()
                    && dated(p.due)
                    && projects.insert(&p.id, p).is_none(),
                "invalid project"
            );
        }
        let mut pending = projects.clone();
        let mut order = vec![];
        while !pending.is_empty() {
            let n = pending.len();
            pending.retain(|_, p| {
                if p.depends_on.iter().all(|id| order.contains(&id)) {
                    order.push(&p.id);
                    false
                } else {
                    true
                }
            });
            ensure!(pending.len() < n, "missing or cyclic project dependency");
        }
        let mut receipts = BTreeSet::new();
        for x in &self.invoices {
            ensure!(
                known(&x.id)
                    && refs.insert(&x.id)
                    && dated(x.date)
                    && projects.contains_key(&x.project)
                    && sources.get(&x.source_id) == Some(&&projects[&x.project].purpose)
                    && [
                        x.local_capital_m,
                        x.local_running_m,
                        x.fx_capital_m,
                        x.fx_running_m,
                        x.principal_m,
                        x.interest_fees_m,
                        x.accepted
                    ]
                    .into_iter()
                    .all(amount),
                "invalid or unassigned invoice"
            );
            if x.accepted > 0. {
                ensure!(
                    x.receipt
                        .as_ref()
                        .is_some_and(|v| known(v) && receipts.insert(v)),
                    "missing or reused acceptance record"
                );
            }
            let r = schedules.entry((&x.source_id, x.date)).or_insert([0.; 4]);
            r[2] += x.local_capital_m + x.local_running_m;
            r[3] += x.fx_capital_m + x.fx_running_m + x.principal_m + x.interest_fees_m;
        }
        let mut balances = BTreeMap::new();
        let mut gaps = BTreeSet::new();
        let mut bills = vec![];
        for ((id, date), [local, foreign, iqd, usd]) in schedules {
            let entry = balances.entry(id).or_insert([0.; 2]);
            entry[0] += local - iqd;
            entry[1] += foreign - usd;
            ensure!(entry.iter().all(|x| x.is_finite()), "source total overflow");
            if entry.iter().any(|x| *x < -1e-8) {
                gaps.insert(id);
            }
            bills.push(
                json!({"source_id":id,"date":date,"iqd_due_m":iqd,"usd_due_m":usd,
                "iqd_close_m":entry[0],"usd_close_m":entry[1]}),
            );
        }
        let mut clear = BTreeSet::new();
        let mut packages = vec![];
        for id in order {
            let p = projects[id];
            let payments = self.invoices.iter().filter(|x| &x.project == id);
            let funded = payments.clone().next().is_some()
                && payments.clone().all(|x| !gaps.contains(&x.source_id));
            let accepted = payments
                .filter(|x| x.date <= p.due)
                .map(|x| x.accepted)
                .sum::<f64>();
            let ready = p
                .depends_on
                .iter()
                .all(|d| clear.contains(d) && projects[d].due <= p.due);
            let operating = self
                .assets
                .iter()
                .filter(|a| a.id == p.asset_id && a.year * 100 + a.month <= p.due)
                .max_by_key(|a| (a.year, a.month))
                .is_some_and(|a| a.stage == Stage::Operating && a.quantity >= p.required);
            let status = if !funded {
                "Reconcile funding"
            } else if !ready {
                "Resolve dependencies"
            } else if accepted < p.required {
                "Inspect delivery"
            } else if !operating {
                "Check operation"
            } else {
                clear.insert(id);
                "Reported operating"
            };
            packages.push(json!({"id":id,"due":p.due,"owner":p.owner,"output":p.output,"unit":p.unit,"required":p.required,"accepted":accepted,"status":status}));
        }
        Ok(json!({"payments":bills,"projects":packages}))
    }
}

#[derive(Default, Debug, Clone, Copy, PartialEq, Serialize, Deserialize)]
#[serde(rename_all = "snake_case")]
pub enum Stress {
    #[default]
    Selected,
    Oil,
    Unfinanced,
    Combined,
    Projects,
    Buyers,
    NoEarmark,
}
#[derive(Default, Debug, Serialize, Deserialize)]
#[serde(default, deny_unknown_fields)]
pub struct Study {
    pub register: Register,
    pub stress: Stress,
    pub continuity: Option<Continuity>,
}

/// Alternative experiment. The same shock and household entitlements apply
/// to all sixteen runs. The alternative values are hypotheses supplied by
/// the caller, never new defaults for national planning.
#[derive(Debug, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Continuity {
    pub import_fallback: f64,
    pub works_from: u32,
    pub works_share: f64,
    pub domestic_inputs_share: Option<f64>,
    #[serde(default)]
    pub no_new_buyers: bool,
    #[serde(default)]
    pub documented_power: bool,
}
/// Mutually comparable changes against the active national assumptions.
/// The shock is common to the whole comparison, including the unchanged case.
pub fn prepare(base: &Grid, study: &Study, code: u32) -> Result<Grid> {
    ensure!(code < 16, "unknown response");
    let mut g = base.clone();
    let e = &mut g.economy;
    if matches!(study.stress, Stress::Oil | Stress::Combined) {
        // Same documented stress as the opening programme. A nominal
        // receipts ratio applied to volume is a sensitivity, not a price path.
        e.oil_fraction *= (18639.5 + 4723.9) / (22365.4 + 20956.4);
    }
    if matches!(study.stress, Stress::Unfinanced | Stress::Combined) {
        e.equipment_financed = 0.;
        e.essential_shortfall_financed = 0.;
    }
    if study.stress == Stress::Projects {
        e.evidence.require_grid_projects = true;
    }
    if study.stress == Stress::Buyers {
        e.new_orders_factor = 0.;
    }
    if study.stress == Stress::NoEarmark {
        // A test of orders triggered only by unmet work. The decision to
        // offer a new tender still cannot create a paid equipment award.
        e.portfolio.automation_investment_share = Some(0.);
    }
    let mut r = study.register.rules.clone();
    if let Some(p) = &study.continuity {
        ensure!(
            (2027..=2050).contains(&p.works_from)
                && (0.0..=1.0).contains(&p.import_fallback)
                && (0.0..=1.0).contains(&p.works_share),
            "invalid continuity year or share"
        );
        if let Some(x) = p.domestic_inputs_share {
            e.domestic_inputs_share = x;
        }
        if p.no_new_buyers {
            e.new_orders_factor = 0.;
        }
        if p.documented_power {
            e.evidence.require_grid_projects = true;
        }
        if code & 1 != 0 {
            e.import_fallback = p.import_fallback;
        }
        if code & 2 != 0 {
            e.works_from = p.works_from;
        }
        if code & 4 != 0 {
            e.shortage_works_share = p.works_share;
            e.fulfilled_works_share = p.works_share;
        }
    } else {
        r.protect_inputs = code & 1 != 0;
        r.rebid_sites = code & 2 != 0;
        r.rebid_tools = code & 4 != 0;
    }
    if code & 8 != 0 {
        e.make_local.resident_first = !e.make_local.resident_first;
    }
    e.response = Some(r);
    g.validate()?;
    Ok(g)
}

#[derive(Debug, Clone, Default, Serialize)]
pub struct Metrics {
    pub missed: u32,
    pub wider: u32,
    pub goods: u32,
    pub arrears_months: u32,
    pub emergency_m: f64,
    pub unfunded_inputs_m: f64,
    pub unpaid_peak_m: f64,
    pub debt_left_m: f64,
    pub homes_short_years: f64,
    pub power_short_gwh: f64,
    pub ecology_short_mm3: f64,
    pub purchases_usd_person: f64,
    pub common_iqd_months: f64,
    pub health_years_m: f64,
    pub learning_m: f64,
    pub net_trade_m: f64,
}
impl Metrics {
    // Only comparable outcomes, no weights, and no reward for losing paid work.
    fn dominates(&self, other: &Self) -> bool {
        let values = |s: &Self| {
            [
                -(s.missed as f64),
                -(s.wider as f64),
                -(s.goods as f64),
                -(s.arrears_months as f64),
                -s.emergency_m,
                -s.unfunded_inputs_m,
                -s.unpaid_peak_m,
                -s.debt_left_m,
                -s.homes_short_years,
                -s.power_short_gwh,
                -s.ecology_short_mm3,
                s.purchases_usd_person,
                s.common_iqd_months,
                s.health_years_m,
                s.learning_m,
                s.net_trade_m,
            ]
        };
        let mut better = false;
        for (a, b) in values(self).into_iter().zip(values(other)) {
            if (a - b).abs() <= 1e-6 {
                continue;
            }
            if a < b {
                return false;
            }
            better = true;
        }
        better
    }
}
#[derive(Serialize)]
pub struct Trial {
    pub code: u32,
    pub grid: Grid,
    pub measures: Metrics,
    pub years: Vec<Value>,
    pub displaced_by: Vec<u32>,
    pub first_miss: Option<String>,
    pub first_overdue: Option<String>,
    pub closing_schedule: Value,
}
fn end_schedule(c: &Country, b: &Ledger, id: u32) -> Result<Value> {
    let (years, rate) = crate::economy::terms(c, c.choice(id));
    // Equal monthly principal. Keep one interval per draw, even for long terms.
    // This is the remaining contract schedule if current arrears clear at once.
    let term = years as u64 * 12;
    let length = b.months.len() as u64;
    let mut tranches = Vec::new();
    let mut outstanding = 0.;
    for (i, m) in b.months.iter().enumerate() {
        for (purpose, first, draw) in [
            (
                "equipment",
                (i as u64 / 12 + c.grid.economy.equipment_build_years as u64) * 12,
                m.equipment_draw_m,
            ),
            ("essentials", i as u64 + 1, m.essential_draw_m),
        ] {
            let from = first.max(length);
            let until = first + term;
            if draw <= 0. || until <= from {
                continue;
            }
            let n = (until - from) as f64;
            let repayment = draw / term as f64;
            let opening = n * repayment;
            outstanding += opening;
            let interest =
                (opening * (from - length) as f64 + repayment * n * (n + 1.) / 2.) * rate / 12.;
            let date = |i: u64| format!("{}-{:02}", 2027 + i / 12, 1 + i % 12);
            tranches.push(json!({"purpose":purpose,"draw_month":date(i as u64),"first_remaining":date(from),
                "maturity":date(until-1),"principal_m":opening,"monthly_principal_m":repayment,"interest_m":interest}));
        }
    }
    let last = b.months.last().context("empty national account")?;
    ensure!(
        (last.bridge_debt_m - last.bridge_principal_arrears_m - outstanding).abs() < 1e-5,
        "unreconciled principal after 2050"
    );
    Ok(
        json!({"overdue_principal_m":last.bridge_principal_arrears_m,"overdue_interest_m":last.bridge_interest_arrears_m,"if_arrears_paid":tranches}),
    )
}
fn review(c: &Country, id: u32, code: u32) -> Result<Trial> {
    let (score, b) = c.replay(id)?;
    let e = &c.grid.economy;
    let progress = crate::progress::report(&b, e)?;
    let sourcing = crate::imports::report(&b, e)?;
    let closing_schedule = end_schedule(c, &b, id)?;
    let mut measures = Metrics {
        missed: score.basic,
        wider: score.wider,
        health_years_m: score.health_years_m,
        learning_m: score.completed_m,
        ..Default::default()
    };
    let mut years = vec![];
    let mut first_miss = None;
    let mut first_overdue = None;
    for (t, y) in b.years.iter().enumerate() {
        let year = y.year;
        let p = &progress.years[t];
        let months = &b.months[t * 12..t * 12 + 12];
        let end = &months[11];
        let supply = &sourcing.balance[t];
        let sum = |f: fn(&crate::engine::Month) -> f64| months.iter().map(f).sum::<f64>();
        let last = &b.treasury[t * 12 + 11];
        let mut treasury_peak: f64 = 0.;
        let prior_arrears = measures.arrears_months;
        let mut missed = 0;
        for (j, m) in months.iter().enumerate() {
            let tm = &b.treasury[t * 12 + j];
            let benefit = &b.benefits[t * 12 + j];
            treasury_peak = treasury_peak.max(tm.arrears_m);
            let overdue = m.overdue_m.max(tm.arrears_m).max(benefit.outstanding_m);
            measures.unpaid_peak_m = measures.unpaid_peak_m.max(overdue);
            if overdue > 1e-6 {
                measures.arrears_months += 1;
                first_overdue.get_or_insert_with(|| format!("{year}-{:02}", m.month));
            }
            if m.basic == 0 {
                first_miss.get_or_insert_with(|| format!("{year}-{:02}", m.month));
            }
            if b.provision[t * 12 + j].missing_goods > 0 {
                missed += 1;
            }
        }
        let gaps = sum(|m| m.unserved_gwh);
        let eco = sum(|m| m.eco_gap_mm3);
        let emergency = sum(|m| m.essential_draw_m);
        measures.goods += missed;
        measures.power_short_gwh += gaps;
        measures.ecology_short_mm3 += eco;
        measures.homes_short_years += y.housing_gap;
        measures.emergency_m += emergency;
        let unfunded = sum(|m| m.essential_gap_m);
        measures.unfunded_inputs_m += unfunded;
        measures.debt_left_m = end.bridge_debt_m;
        measures.purchases_usd_person += y.purchases_per_person;
        measures.common_iqd_months += 12. * p.real_package_iqd;
        measures.net_trade_m += 1000. * (y.exports_bn + y.oil_bn - y.imports_bn);
        let lines = b
            .deliveries
            .iter()
            .filter(|d| d.year == year && d.month == 12);
        let missing: Vec<_> = lines
            .filter(|d| d.required_units.is_none())
            .map(|d| &d.category)
            .collect();
        let local = b.regions.iter().filter(|r| r.year == year && r.month == 12);
        let areas_short = local.clone().filter(|r| !r.financial_coverage).count();
        let waiting = local
            .filter(|r| r.quality.is_none() || r.wait_days.is_none())
            .count();
        let mut orders=b.public_services.iter().filter(|s|s.year==year&&s.ordered>s.delivered+1e-6)
            .map(|s|json!({"name":s.title,"missing":s.ordered-s.delivered,"unit":s.unit,"activity":s.activity})).collect::<Vec<_>>();
        orders.sort_by(|a, b| a["name"].as_str().cmp(&b["name"].as_str()));
        let mut products = b
            .trade
            .iter()
            .filter(|r| r.year == year)
            .collect::<Vec<_>>();
        products.sort_by(|a, b| {
            b.net_bn
                .total_cmp(&a.net_bn)
                .then(a.product.cmp(&b.product))
        });
        let priced = b.export_evidence.iter().filter(|r| r.year == year);
        let supported = priced.clone().map(|r| r.supported_usd).sum::<f64>();
        let repeat = priced.filter(|r| r.repeat_usd > 0.).count();
        let needs = b.benefits[t * 12 + 11].outstanding_m;
        let mut actions = vec![];
        let mut add = |who, problem, unit: &str, qty: f64, action| {
            if qty > 1e-6 {
                actions.push(json!({"owner":who,"need":problem,"unit":unit,"quantity":qty,"response":action}));
            }
        };
        add(
            "Trade and Finance",
            "Unfunded basic inputs",
            "USD million",
            unfunded,
            "Use stocked alternatives, arrange replacement supply or obtain a dated credit offer.",
        );
        add(
            "Finance",
            "Emergency draw",
            "USD million",
            emergency,
            "Identify the recurring import and the repayment source before extending the line.",
        );
        add(
            "Finance",
            "Overdue bridge service",
            "USD million",
            end.overdue_m,
            "Reconcile principal and interest with lenders. Reprice uncommitted orders.",
        );
        add(
            "Finance",
            "Peak Treasury arrears",
            "million IQD",
            treasury_peak * e.iqd_per_usd,
            "Identify unpaid obligations by due date. Protect accrued rights before new awards.",
        );
        add(
            "Labour",
            "Outstanding worker claims",
            "million IQD",
            needs * e.iqd_per_usd,
            "Fund insurance claims, publish appeal outcomes and verify pay retained.",
        );
        add(
            "Housing",
            "Homes missing",
            "homes",
            y.housing_gap,
            "Check occupation, unfinished work and connections. Arrange shelter while sites finish.",
        );
        add(
            "Electricity",
            "Essential power unavailable",
            "GWh",
            sum(|m| m.essential_short_gwh),
            "Restore critical feeders and obtain firm supply before scheduling extra loads.",
        );
        add(
            "Electricity",
            "Total power shortfall",
            "GWh",
            gaps,
            "Test fuel, repairs, flexible shifts and funded connections against peak load.",
        );
        add(
            "Water Resources",
            "Environmental flows missing",
            "million m³",
            eco,
            "Recover losses and renegotiate releases before allocating additional withdrawals.",
        );
        add(
            "Water Resources",
            "Municipal shortfall",
            "million m³",
            sum(|m| m.municipal_short_mm3),
            "Repair leaks and arrange safe alternative deliveries.",
        );
        add(
            "Education and Industry",
            "Output lacking staff",
            "USD million",
            1000. * y.staffing_gap_bn,
            "Compare paid training and voluntary transfers with supported equipment bids.",
        );
        add(
            "Planning",
            "Unpaid site requests",
            "USD million",
            1000. * (y.network_bid_bn - y.network_paid_bn),
            "Rebid unfilled works within available funds and crew hours. Check what moves later.",
        );
        add(
            "Local authorities",
            "Areas missing access evidence",
            "areas",
            waiting as f64,
            "Collect wait, quality, price and refused-service records.",
        );
        add(
            "Planning",
            "Household lines lacking quantities",
            "categories",
            missing.len() as f64,
            "Specify the unit, need, price and effective year independently of preferences.",
        );
        if supported == 0. {
            add(
                "Commercial offices",
                "Forward order evidence missing",
                "trade lines",
                products.len() as f64,
                "Match trials, repeat receipts and reserved input capacity to named customers.",
            );
        }
        let products=products.iter().map(|r|json!({"product":r.product,"receipts_m":r.sold_bn*1000.,
            "net_m":r.net_bn*1000.,"uncollected_m":r.uncollected_bn*1000.,"rival_cost_ratio":r.relative_cost,
            "commissioned_m":r.commissioned_bn*1000.})).collect::<Vec<_>>();
        let a = &b.power_stations[t];
        years.push(json!({
            "year":year,"residents":y.residents_m*1e6,"basic_misses":y.short_months,"wider_misses":y.provision_gaps,
            "arrears_months":measures.arrears_months-prior_arrears,
            "programme_operations_m":sum(|m|m.programme_operations_m),
            "deferred_upkeep_m":b.firms.iter().filter(|s|s.year==year).map(|s|s.deferred_upkeep).sum::<f64>(),
            "local_quantity_misses":missed,"missing_standards":missing,"areas_short":areas_short,"unknown_access":waiting,
            "basic_iqd":p.real_basic_iqd,"services_iqd":p.real_service_iqd,"dividend_iqd":p.real_dividend_iqd,
            "requested_iqd":p.real_request_iqd,"extra_iqd":p.real_extra_iqd,"purchases_usd":y.purchases_per_person,
            "homes_missing":y.housing_gap,"power_short_gwh":gaps,"commissioned_mw":a.commissioned_mw,"ecology_short_mm3":eco,
            "sites_requested_m":y.network_bid_bn*1e3,"sites_paid_m":y.network_paid_bn*1e3,
            "unstaffed_output_m":y.staffing_gap_bn*1e3,"paid_hours_per_resident":y.paid_h_per_resident,"task_hours_saved":y.task_saved_h,
            "technology_local_bn":(y.ai_local_iqd_tn+y.robotics_local_iqd_tn)*1e3,
            "technology_fx_m":(y.ai_fx_bn+y.robotics_fx_bn)*1e3,"worker_unpaid_iqd_m":needs*e.iqd_per_usd,
            "capital_local_bn":y.capital_iqd_tn*1e3,"capital_fx_m":y.capital_fx_bn*1e3,
            "imports_m":y.imports_bn*1e3,"net_exports_m":y.net_non_crude_bn*1e3,"exports_m":y.exports_bn*1e3,
            "supported_usd":supported,"repeat_records":repeat,"products":products,"channels":sourcing.channels.iter().filter(|r|r.year==year).collect::<Vec<_>>(),
            "avoided_m":supply.avoided_fx_m,"input_fx_m":supply.input_fx_m,
            "improved":p.improved,"declined":p.declined,"unchanged":p.unchanged,
            "unfunded_inputs_m":unfunded,"emergency_m":emergency,"equipment_m":sum(|m|m.equipment_draw_m),"debt_m":end.bridge_debt_m,
            "overdue_m":end.overdue_m,"treasury_arrears_iqd_m":last.arrears_m*e.iqd_per_usd,"fx_m":end.reserves_m,
            "joint_partners":p.joint_partners,"indicators":progress.outcomes.iter().filter(|r|r.year==year).collect::<Vec<_>>(),
            "actions":actions,"services_short":orders
        }));
    }
    Ok(Trial {
        code,
        grid: c.grid.clone(),
        measures,
        years,
        first_miss,
        first_overdue,
        displaced_by: vec![],
        closing_schedule,
    })
}

pub fn run(root: &Path, grid: &Grid, id: u32, study: &Study) -> Result<Value> {
    let mut trials = vec![];
    let mut register = None;
    for code in 0..16 {
        let g = prepare(grid, study, code)?;
        let c = Country::open(root, g)?;
        if code == 0 {
            register = Some(study.register.inspect(&c)?);
        }
        trials.push(review(&c, id, code).with_context(|| format!("policy {code} stopped"))?);
    }
    for i in 0..trials.len() {
        trials[i].displaced_by = trials
            .iter()
            .filter(|p| p.measures.dominates(&trials[i].measures))
            .map(|p| p.code)
            .collect();
    }
    Ok(
        json!({"plan":id,"stress":study.stress,"continuity":study.continuity,"register":register,"trials":trials}),
    )
}
