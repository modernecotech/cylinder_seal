//! Additional processing funded from the national tooling envelope.
//! Internal amounts in USD billions. Invoice exports in USD millions.
use crate::{
    data,
    engine::{Cash, Ledger, Year},
    inputs::{Design, Economy, Inputs, Product, Site},
    production::Capital,
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::{collections::BTreeMap, path::Path};

#[derive(Deserialize)]
struct Link {
    asset: String,
    #[serde(rename = "use")]
    category: String,
}
#[derive(Deserialize)]
struct Material {
    resource: String,
    existing_export_parent: String,
    proof_required: String,
}
struct Route {
    item: Material,
    site: usize,
    product: usize,
    category: usize,
}
pub struct Atlas {
    routes: Vec<Route>,
    facilities: [usize; 4],
}

// Same offer units as the study's gateway input schedule. The last offer
// measures nitrogen content. Pre-existing production stays committed.
struct Bid {
    name: &'static str,
    tonnes: f64,
    capital: f64,
    parts: f64,
    local: f64,
    repair: f64,
    rival: f64,
}
const BIDS: [Bid; 4] = [
    Bid {
        name: "Cement",
        tonnes: 34e6,
        capital: 120.,
        parts: 12.,
        local: 54.,
        repair: 6.,
        rival: 105.,
    },
    Bid {
        name: "Steel",
        tonnes: 3.02e6,
        capital: 520.,
        parts: 135.,
        local: 315.,
        repair: 39.,
        rival: 740.,
    },
    Bid {
        name: "Gypsum",
        tonnes: 1.1e6,
        capital: 95.,
        parts: 9.,
        local: 30.,
        repair: 4.,
        rival: 82.,
    },
    Bid {
        name: "Ammonia and urea industry",
        tonnes: 90000.,
        capital: 690.,
        parts: 83.,
        local: 225.,
        repair: 33.,
        rival: 620.,
    },
];
impl Atlas {
    pub fn household_channel(&self, name: &str) -> Result<usize> {
        ensure!(
            !BIDS.iter().any(|b| b.name == name),
            "processor already assigned to the investment and export schedule: {name}"
        );
        let route = self
            .routes
            .iter()
            .find(|r| r.item.resource == name)
            .context("unknown input resource")?;
        ensure!(
            route.category < crate::residents::N,
            "input has no household category"
        );
        Ok(route.category)
    }
    pub fn read(root: &Path, sites: &[Site], lines: &[Product], design: &Design) -> Result<Self> {
        let links: BTreeMap<String, Link> =
            serde_json::from_slice(&data::read(root.join("links.json"))?)?;
        let mut routes = Vec::new();
        for item in data::load::<Material>(root, "resources")? {
            let link = links
                .get(&item.existing_export_parent)
                .with_context(|| format!("no route for {}", item.resource))?;
            let site = sites
                .iter()
                .position(|r| r.id == link.asset)
                .context("unknown resource asset")?;
            let product = lines
                .iter()
                .position(|p| p.name == item.existing_export_parent)
                .with_context(|| format!("unknown buyer line {}", item.existing_export_parent))?;
            let category = design
                .household_types
                .iter()
                .chain(&design.public_types)
                .position(|s| s == &link.category)
                .context("unknown resource use")?;
            ensure!(
                !routes
                    .iter()
                    .any(|r: &Route| r.item.resource == item.resource),
                "duplicate resource"
            );
            routes.push(Route {
                item,
                site,
                product,
                category,
            });
        }
        let mut facilities = [0; 4];
        for (i, b) in BIDS.iter().enumerate() {
            facilities[i] = routes
                .iter()
                .position(|r| r.item.resource == b.name)
                .context("missing processor route")?;
        }
        Ok(Self { routes, facilities })
    }
}

#[derive(Serialize)]
pub struct Exposure {
    population_case: &'static str,
    package: &'static str,
    pub year: u32,
    currency: &'static str,
    resource: String,
    parent: String,
    asset: String,
    category: String,
    asset_exposure_bn: f64,
    use_exposure_bn: f64,
    export_exposure_bn: f64,
    raw_exports_bn: f64,
    evidence: &'static str,
    proof_required: String,
}
#[derive(Serialize)]
pub struct Processor {
    population_case: &'static str,
    package: &'static str,
    pub year: u32,
    currency: &'static str,
    pub resource: &'static str,
    pub status: &'static str,
    pub opening_year: Option<u32>,
    pub plant_paid_bn: f64,
    pub used_lots: f64,
    returned_lots: f64,
    unmet_market_bn: f64,
    filled_local_bn: f64,
    blocked_order_lots: f64,
    pub avoided_bn: f64,
    pub imported_bn: f64,
    local_and_repair_bn: f64,
    foreign_returns_bn: f64,
    raw_exports_bn: f64,
    asset_lots: f64,
    use_lots: f64,
    export_lots: f64,
}
#[derive(Serialize)]
pub struct Invoice {
    pub year: u32,
    pub month: u32,
    pub resource: &'static str,
    pub channel: &'static str,
    buyer: String,
    pub ordered_lots: f64,
    returned_lots: f64,
    accepted_units: f64,
    unit_usd: f64,
    pub opening_bill_m: f64,
    pub displaced_m: f64,
    pub remaining_bill_m: f64,
    imported_parts_m: f64,
    local_and_repair_m: f64,
    remitted_m: f64,
    pub saving_m: f64,
}

#[derive(Default)]
pub struct Fleet {
    starts: [Option<u32>; 4],
}
#[derive(Default)]
pub struct Bills {
    // Only direct imports still unpaid to Iraqi suppliers are eligible.
    pub capital: [f64; 12],
    pub inputs: [f64; 12],
}
#[derive(Clone, Copy, Default)]
struct Change {
    asset: f64,
    export: f64,
    asset_parts: f64,
    export_parts: f64,
}
#[derive(Default)]
pub struct ResultOfProcessing {
    pub monthly_saving_m: [f64; 12],
    pub paid: f64,
    pub asset: f64,
    pub export: f64,
    pub line_saving: [f64; 4],
}
impl ResultOfProcessing {
    pub fn saving_for(&self, d: &Inputs, product: usize) -> f64 {
        d.materials
            .facilities
            .iter()
            .zip(self.line_saving)
            .filter_map(|(&r, saving)| (d.materials.routes[r].product == product).then_some(saving))
            .sum()
    }
    pub fn saved(&self) -> f64 {
        self.asset + self.export
    }
    pub fn adjust(&self, y: &mut Year, rate: f64) {
        y.plant_paid_bn = self.paid;
        y.local_input_saving_bn = self.saved();
        y.capital_fx_bn -= self.asset;
        y.capital_iqd_tn += self.asset * rate / 1e3;
        y.imports_operating_bn -= self.export;
        y.net_non_crude_bn += self.export;
        y.imports_bn -= self.saved();
        y.real_gdp_bn += self.saved();
        y.closing_fx_bn += self.saved();
    }
}
pub struct Market<'a> {
    pub data: &'a Inputs,
    pub economy: &'a Economy,
    pub capital: &'a Capital,
    pub funded: f64,
    pub year: &'a Year,
    pub tooling: f64,
    pub made: [f64; 2],
    pub use_fraction: f64,
}
impl Market<'_> {
    fn limits(&self, r: &Route) -> [f64; 2] {
        let y = self.year;
        let asset = if y.investment_bn > 0. {
            self.capital.site_bid(r.site) * self.funded * y.capital_fx_bn / y.investment_bn
        } else {
            0.
        };
        let p = &self.data.lines[r.product];
        let bill = self.capital.delivered(r.product) * p.imported_cost(self.economy);
        let imported = bill
            * (1.
                - self.made[p.service as usize]
                    * (1. - self.economy.tool_raw_share - self.economy.tool_advanced_share));
        [asset, imported.max(0.)]
    }
    pub fn screen(&self, b: &mut Ledger) {
        let uses = &b.uses[b.uses.len() - if self.year.year == 2026 { 15 } else { 19 }..];
        for r in &self.data.materials.routes {
            let [asset_exposure_bn, export_exposure_bn] = self.limits(r);
            let use_row = &uses[r.category];
            b.opportunities.push(Exposure {
                population_case: "wpp2024",
                package: "build",
                year: self.year.year,
                currency: "2024 USD",
                resource: r.item.resource.clone(),
                parent: r.item.existing_export_parent.clone(),
                asset: self.data.sites[r.site].id.clone(),
                category: use_row.category.clone(),
                asset_exposure_bn,
                export_exposure_bn,
                use_exposure_bn: use_row.use_bn * self.use_fraction,
                raw_exports_bn: 0.,
                evidence: "needs local validation",
                proof_required: r.item.proof_required.clone(),
            });
        }
    }
}
impl Fleet {
    pub fn clear<const DETAIL: bool>(
        &mut self,
        market: &Market,
        mut bills: Bills,
        b: &mut Ledger,
    ) -> ResultOfProcessing {
        let y = market.year.year;
        let e = market.economy;
        let atlas = &market.data.materials;
        let mut result = ResultOfProcessing::default();
        let mut change = [Change::default(); 12];
        let mut ordered = [[0.; 2]; 4];
        let mut remaining = [
            bills.capital.iter().sum::<f64>(),
            bills.inputs.iter().sum::<f64>(),
        ];
        for (i, bid) in BIDS.iter().enumerate() {
            let r = &atlas.routes[atlas.facilities[i]];
            let mut limits = market.limits(r);
            // Cement and gypsum can face the same construction and export invoices.
            for (prior, q) in ordered[..i].iter().enumerate() {
                let other = &atlas.routes[atlas.facilities[prior]];
                if r.site == other.site {
                    limits[0] -= q[0];
                }
                if r.product == other.product {
                    limits[1] -= q[1];
                }
            }
            let tonnes = bid.tonnes * e.processor_expansion;
            let capital = tonnes * bid.capital / 1e9;
            let price = bid.rival * e.imported_price;
            let accepted = 0.9 * (1. - e.processor_returns);
            let value = price * accepted;
            let parts = bid.parts * e.imported_price;
            let local = bid.local + bid.repair;
            let benefit = value - parts - local;
            let start = &mut self.starts[i];
            if start.is_some_and(|first| y >= first + 20) {
                *start = None
            }
            let mut paid = 0.;
            let mut status = "available";
            if y < 2027 {
                status = "undiscovered"
            } else if tonnes == 0. {
                status = "unqualified supply"
            } else if start.is_none() {
                let eligible = (0..2)
                    .map(|j| limits[j].min(remaining[j]).max(0.))
                    .sum::<f64>();
                let feasible = if value > 0. {
                    tonnes.min(eligible * 1e9 / value)
                } else {
                    0.
                };
                if y + 3 > 2050 {
                    status = "outside horizon"
                } else if feasible * benefit * 20. / 1e9 <= capital {
                    status = "insufficient operating saving"
                } else if capital > market.tooling - result.paid {
                    status = "unfunded"
                } else {
                    paid = capital;
                    result.paid += capital;
                    *start = Some(y + 3)
                }
            }
            if start.is_some_and(|first| y < first) {
                status = "commissioning"
            }
            let mut used = 0.;
            let mut lots = [0.; 2];
            if status == "available" && benefit > 0. {
                for j in 0..2 {
                    let room = limits[j].min(remaining[j]).max(0.);
                    let count = (tonnes - used).min(room * 1e9 / value);
                    if count <= 0. {
                        continue;
                    }
                    let displaced = count * value / 1e9;
                    let saving = count * (value - parts) / 1e9;
                    ordered[i][j] = displaced;
                    lots[j] = count;
                    used += count;
                    if j == 0 {
                        result.asset += saving
                    } else {
                        result.export += saving;
                        result.line_saving[i] += saving
                    }
                    {
                        let invoices = if j == 0 {
                            &mut bills.capital
                        } else {
                            &mut bills.inputs
                        };
                        for (m, invoice) in invoices.iter_mut().enumerate() {
                            if *invoice <= 0. {
                                continue;
                            }
                            let share = *invoice / remaining[j];
                            let opening_bill_m = *invoice * 1e3;
                            let displaced_m = displaced * share * 1e3;
                            let ordered_lots = count * share;
                            let imported_parts_m = ordered_lots * parts / 1e6;
                            let saving_m = displaced_m - imported_parts_m;
                            *invoice = (*invoice - displaced * share).max(0.);
                            let row = &mut change[m];
                            if j == 0 {
                                row.asset += saving_m;
                                row.asset_parts += imported_parts_m
                            } else {
                                row.export += saving_m;
                                row.export_parts += imported_parts_m
                            }
                            result.monthly_saving_m[m] += saving_m;
                            if DETAIL {
                                b.processor_invoices.push(Invoice {
                                    year: y,
                                    month: m as u32 + 1,
                                    resource: bid.name,
                                    channel: if j == 0 { "asset" } else { "export" },
                                    buyer: if j == 0 {
                                        market.data.sites[r.site].id.clone()
                                    } else {
                                        r.item.existing_export_parent.clone()
                                    },
                                    ordered_lots,
                                    returned_lots: ordered_lots * e.processor_returns,
                                    accepted_units: ordered_lots * accepted,
                                    unit_usd: price,
                                    opening_bill_m,
                                    displaced_m,
                                    remaining_bill_m: *invoice * 1e3,
                                    imported_parts_m,
                                    local_and_repair_m: ordered_lots * local / 1e6,
                                    remitted_m: 0.,
                                    saving_m,
                                });
                            }
                        }
                    }
                    remaining[j] = (remaining[j] - displaced).max(0.);
                }
            }
            if DETAIL {
                b.processors.push(Processor {
                    population_case: "wpp2024",
                    package: "build",
                    year: y,
                    currency: "2024 USD",
                    resource: bid.name,
                    status,
                    opening_year: *start,
                    plant_paid_bn: paid,
                    used_lots: used,
                    returned_lots: used * e.processor_returns,
                    unmet_market_bn: 0.,
                    filled_local_bn: 0.,
                    blocked_order_lots: 0.,
                    avoided_bn: value * used / 1e9,
                    imported_bn: parts * used / 1e9,
                    local_and_repair_bn: local * used / 1e9,
                    foreign_returns_bn: 0.,
                    raw_exports_bn: 0.,
                    asset_lots: lots[0],
                    use_lots: 0.,
                    export_lots: lots[1],
                });
            }
        }
        if DETAIL && result.saved() > 0. {
            post(b, change);
        }
        result
    }
}
fn post(b: &mut Ledger, changes: [Change; 12]) {
    let mut pending = 0.;
    for (month, c) in changes.iter().enumerate() {
        let i = b.months.len() - 12 + month;
        let m = &mut b.months[i];
        let f = &mut b.foreign[i];
        // Original sales decisions and payroll exchange are already final.
        // Savings carry to the next year. No in-year second spend or dividend.
        m.processor_pending_m = pending;
        f.processor_pending_m = pending;
        m.opening_fx_m += pending;
        f.opening_fx_m += pending;
        m.producer_opening_m += pending;
        let released = c.asset + c.export;
        pending += released;
        m.local_capital_saving_m = c.asset;
        m.local_export_saving_m = c.export;
        m.processor_asset_parts_m = c.asset_parts;
        m.processor_export_parts_m = c.export_parts;
        f.local_capital_saving_m = c.asset;
        f.local_export_saving_m = c.export;
        f.imported_inputs_m -= c.export;
        m.protected_m -= c.export;
        f.net_export_fx_m += c.export;
        f.capital_imports_m -= c.asset;
        m.capital_imports_m -= c.asset;
        m.imports_m -= released;
        m.firm_cash_change_m += released;
        m.firm_cash_m += pending;
        m.producer_close_m += pending;
        m.reserves_m += pending;
        f.reserves_m += pending;
        b.domestic[i] = crate::settlement::Domestic::statement(m);
        b.funding.months[i] = Cash::from(&*m);
    }
}

/// An inactive processor has no invoice. In an active year the first
/// month's carry is an explicit zero, even if only one channel operates.
pub fn statements<T: Serialize>(rows: &[T], invoices: &[Invoice]) -> Vec<serde_json::Value> {
    rows.iter()
        .map(|row| {
            let mut record = serde_json::json!(row);
            let year = record["year"].as_u64().unwrap() as u32;
            let m = record.as_object_mut().unwrap();
            if !invoices.iter().any(|i| i.year == year) {
                m.remove("processor_pending_m");
                m.remove("processor_returns_m");
            }
            for key in ["local_export_saving_m", "local_capital_saving_m"] {
                if m[key].as_f64() == Some(0.) {
                    m.remove(key);
                }
            }
            record
        })
        .collect()
}

pub fn adjust_lines(b: &mut Ledger, d: &Inputs, result: &ResultOfProcessing) {
    let start = b.lines.len() - d.lines.len();
    for (i, amount) in result.line_saving.iter().enumerate() {
        let line = &mut b.lines[start + d.materials.routes[d.materials.facilities[i]].product];
        line.processor_saving_bn += amount;
        line.imported_inputs_bn -= amount;
        line.net_fx_bn += amount;
    }
}

pub fn audit(b: &Ledger, e: &Economy) -> Result<()> {
    let eq = |x: f64, y: f64| (x - y).abs() <= 1e-8 * (1. + x.abs().max(y.abs()));
    ensure!(
        b.processors.len() == 4 * 25 && b.opportunities.len() == 75 * 25,
        "missing processor or material route"
    );
    let mut payments = vec![[0.; 4]; b.months.len()];
    let mut last = vec![[None; 2]; b.months.len()];
    let mut lots = vec![[0.; 4]; 25];
    for v in &b.processor_invoices {
        ensure!(
            (2027..=2050).contains(&v.year) && (1..=12).contains(&v.month),
            "invalid processor date"
        );
        let i = ((v.year - 2027) * 12 + v.month - 1) as usize;
        let channel = match v.channel {
            "asset" => 0,
            "export" => 1,
            _ => anyhow::bail!("invalid channel"),
        };
        let j = BIDS
            .iter()
            .position(|p| p.name == v.resource)
            .context("unknown processor")?;
        let bid = &BIDS[j];
        ensure!(
            v.ordered_lots > 0.
                && eq(v.returned_lots, v.ordered_lots * e.processor_returns)
                && eq(v.accepted_units, (v.ordered_lots - v.returned_lots) * 0.9)
                && eq(v.unit_usd, bid.rival * e.imported_price)
                && eq(
                    v.imported_parts_m,
                    v.ordered_lots * bid.parts * e.imported_price / 1e6
                )
                && eq(v.displaced_m, v.accepted_units * v.unit_usd / 1e6)
                && eq(v.opening_bill_m, v.remaining_bill_m + v.displaced_m)
                && eq(
                    v.saving_m,
                    v.displaced_m - v.imported_parts_m - v.remitted_m
                )
                && v.remaining_bill_m >= 0.
                && last[i][channel].is_none_or(|x| eq(x, v.opening_bill_m)),
            "invalid or repeated processor invoice in {}-{}",
            v.year,
            v.month
        );
        last[i][channel] = Some(v.remaining_bill_m);
        payments[i][channel] += v.saving_m;
        payments[i][2 + channel] += v.imported_parts_m;
        lots[1 + i / 12][j] += v.ordered_lots;
    }
    let mut pending = 0.;
    for ((m, f), [asset, export, a, x]) in b.months.iter().zip(&b.foreign).zip(payments) {
        if m.month == 1 {
            pending = 0.;
        }
        ensure!(
            eq(m.processor_pending_m, pending)
                && eq(f.processor_pending_m, pending)
                && eq(asset, m.local_capital_saving_m)
                && eq(export, m.local_export_saving_m)
                && eq(a, m.processor_asset_parts_m)
                && eq(x, m.processor_export_parts_m)
                && eq(f.local_export_saving_m, export)
                && eq(f.local_capital_saving_m, asset),
            "processor cash mismatch in {}-{}",
            m.year,
            m.month
        );
        pending += asset + export;
    }
    for (t, rows) in b.processors.as_chunks::<4>().0.iter().enumerate() {
        let mut paid = 0.;
        let mut saved = 0.;
        for (i, r) in rows.iter().enumerate() {
            ensure!(
                eq(r.used_lots, lots[t][i])
                    && eq(r.used_lots, r.asset_lots + r.export_lots)
                    && r.used_lots <= BIDS[i].tonnes * e.processor_expansion + 1e-5
                    && (r.used_lots == 0.
                        || r.opening_year
                            .is_some_and(|o| o <= r.year && r.year < o + 20)),
                "processor quantity or start mismatch"
            );
            paid += r.plant_paid_bn;
            saved += r.avoided_bn - r.imported_bn - r.foreign_returns_bn;
        }
        if t > 0 {
            let y = &b.years[t - 1];
            ensure!(
                paid <= y.tooling_bn + 1e-8
                    && eq(paid, y.plant_paid_bn)
                    && eq(saved, y.local_input_saving_bn),
                "unfunded plant or unmatched saving"
            );
        }
    }
    Ok(())
}
