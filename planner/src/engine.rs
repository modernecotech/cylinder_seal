//! Whole-country replay. Economic choices select complete national paths.
//! The independent service and credit recurrences have no feedback into modelled invoices.
use crate::{
    data,
    places::{self, Area, Plan},
};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::{Path, PathBuf};

pub const PATHS: usize = 32;
pub const YEARS: usize = 24;
pub const POLICIES: u32 = 8192;
pub const STRESSES: u32 = 128;
pub const COUNT: u32 = POLICIES * STRESSES;
pub const REF_STRESS: u32 = 1 + 2 * 4 + 3 * 16 + 64;
pub const REFERENCE: u32 = REF_STRESS * POLICIES + 31 + 3 * 32 + 128;

#[derive(Deserialize, Serialize)]
pub struct Line {
    pub pathway: u32,
    pub year: u32,
    pub product: String,
    pub industry: String,
    pub delivered_bn: f64,
    pub receipts_bn: f64,
    pub net_fx_bn: f64,
    pub repeat_bn: f64,
    pub investment_bn: f64,
    pub imported_inputs_bn: f64,
    pub skills_gap_bn: f64,
    pub network_gap_bn: f64,
}
#[derive(Deserialize, Serialize, Debug)]
pub struct Year {
    pub pathway: u32,
    pub year: u32,
    pub residents_m: f64,
    pub adults: f64,
    pub students: f64,
    pub retention: f64,
    pub places: f64,
    pub health: f64,
    pub reference_hdi: f64,
    pub reference_paid: f64,
    pub reference_assigned: f64,
    pub reference_life: f64,
    pub reference_completed: f64,
    pub reference_stock: f64,
    pub mean_school_years: f64,
    pub expected_school_years: f64,
    pub life_years: f64,
    pub gni_ppp_proxy: f64,
    pub household_bn: f64,
    pub real_gdp_bn: f64,
    pub purchases_per_person: f64,
    pub housing_gap: f64,
    pub short_months: u32,
    pub provision_gaps: u32,
    pub investment_bn: f64,
    pub capital_iqd_tn: f64,
    pub capital_fx_bn: f64,
    pub commissioned_mw: f64,
    pub ai_local_iqd_tn: f64,
    pub ai_fx_bn: f64,
    pub robotics_local_iqd_tn: f64,
    pub robotics_fx_bn: f64,
    pub oil_bn: f64,
    pub exports_bn: f64,
    pub imports_bn: f64,
    pub net_non_crude_bn: f64,
    pub opening_fx_bn: f64,
    pub closing_fx_bn: f64,
    pub debt_bn: f64,
    pub draw_bn: f64,
    pub interest_bn: f64,
    pub repaid_bn: f64,
    pub visitor_trips_m: f64,
    pub service_exports_bn: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
    pub care_pct: f64,
    pub paid_fte_m: f64,
    pub paid_h_per_resident: f64,
    pub supplier_deliveries_bn: f64,
    pub issued_iqd_tn: f64,
    pub retired_iqd_tn: f64,
    #[serde(skip)]
    pub budget_m: f64,
}

#[derive(Deserialize, Debug)]
pub struct Month {
    pub pathway: u32,
    pub year: u32,
    pub month: u32,
    pub basic: u32,
    pub provision: u32,
    pub rate: f64,
    pub opening_fx_m: f64,
    pub exports_m: f64,
    pub imports_m: f64,
    pub foreign_returns_m: f64,
    pub net_financing_m: f64,
    pub personal_conversion_m: f64,
    pub outward_income_m: f64,
    pub reserves_m: f64,
    pub bridge_draw_m: f64,
    pub bridge_principal_m: f64,
    pub bridge_interest_m: f64,
    pub bridge_debt_m: f64,
    pub issue_open_m: f64,
    pub issued_m: f64,
    pub retired_m: f64,
    pub current_issue_m: f64,
    pub family_issue_m: f64,
    pub claim_issue_m: f64,
    pub interim_issue_m: f64,
    pub issue_stock_m: f64,
    pub attainment_m: f64,
    pub science_m: f64,
    pub partnership_local_m: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
}
impl Month {
    fn change(&self) -> f64 {
        self.exports_m - self.imports_m - self.foreign_returns_m
            + self.net_financing_m
            + self.personal_conversion_m
            + self.outward_income_m
    }
}
fn check(a: f64, b: f64, period: u32, label: &str) -> Result<()> {
    ensure!((a - b).abs() < 1e-6, "{label} in {period}: {a} vs {b}");
    Ok(())
}
fn audit(path: u32, years: &mut [Year], months: &[Month]) -> Result<()> {
    let (mut fx, mut debt, mut issue) = (months[0].opening_fx_m, 0., 0.);
    for (i, y) in years.iter_mut().enumerate() {
        let year = 2027 + i as u32;
        ensure!(
            (path, year) == (y.pathway, y.year)
                && y.adults > 0.
                && y.students > 0.
                && y.residents_m >= y.adults + y.students
                && (0.0..=1.).contains(&y.retention)
                && y.places >= 0.
                && y.health >= 0.
                && y.health <= y.residents_m + 1e-7,
            "invalid annual population or service capacity"
        );
        let period = &months[i * 12..i * 12 + 12];
        check(fx, y.opening_fx_bn * 1e3, year, "annual opening FX")?;
        y.budget_m = f64::INFINITY;
        for (j, m) in period.iter().enumerate() {
            ensure!(
                (path, year, j as u32 + 1) == (m.pathway, m.year, m.month),
                "broken monthly calendar"
            );
            ensure!(
                m.rate > 0.
                    && m.basic <= 1
                    && m.provision <= m.basic
                    && m.attainment_m >= 0.
                    && m.attainment_m <= m.science_m.min(m.partnership_local_m) + 1e-7,
                "invalid coverage or unsupported invoice"
            );
            for v in [
                m.issued_m,
                m.claim_issue_m,
                m.current_issue_m,
                m.family_issue_m,
                m.retired_m,
                m.interim_issue_m,
                m.issue_stock_m,
                m.bridge_draw_m,
                m.bridge_principal_m,
                m.bridge_interest_m,
                m.bridge_debt_m,
                m.reserves_m,
            ] {
                ensure!(v >= -1e-6, "negative or invalid flow in {year}");
            }
            check(m.opening_fx_m, fx, year, "reserves brought forward")?;
            fx += m.change();
            check(fx, m.reserves_m, year, "monthly FX")?;
            debt += m.bridge_draw_m - m.bridge_principal_m;
            check(debt, m.bridge_debt_m, year, "bridge principal")?;
            check(
                m.issued_m,
                m.current_issue_m + m.family_issue_m + m.claim_issue_m,
                year,
                "issue components",
            )?;
            check(issue, m.issue_open_m, year, "IQD brought forward")?;
            issue += m.issued_m + m.interim_issue_m - m.retired_m;
            check(issue, m.issue_stock_m, year, "outstanding IQD")?;
            y.budget_m = y.budget_m.min(12. * m.attainment_m);
        }
        let total = |f: fn(&Month) -> f64| period.iter().map(f).sum::<f64>();
        check(
            total(|m| m.attainment_m),
            y.reference_paid,
            year,
            "contract payments",
        )?;
        check(
            total(|m| m.issued_m * m.rate) / 1e6,
            y.issued_iqd_tn,
            year,
            "annual IQD",
        )?;
        check(
            total(|m| m.retired_m * m.rate) / 1e6,
            y.retired_iqd_tn,
            year,
            "annual redemption",
        )?;
        check(
            total(|m| m.bridge_draw_m) / 1e3,
            y.draw_bn,
            year,
            "annual draw",
        )?;
        check(
            total(|m| m.bridge_principal_m) / 1e3,
            y.repaid_bn,
            year,
            "annual principal",
        )?;
        check(
            total(|m| m.bridge_interest_m) / 1e3,
            y.interest_bn,
            year,
            "interest",
        )?;
        check(
            total(|m| m.exports_m) / 1e3,
            y.exports_bn + y.oil_bn,
            year,
            "exports",
        )?;
        check(total(|m| m.imports_m) / 1e3, y.imports_bn, year, "imports")?;
        check(debt, y.debt_bn * 1e3, year, "closing bridge")?;
        check(fx, y.closing_fx_bn * 1e3, year, "annual closing FX")?;
        check(period[11].base_iqd, y.base_iqd, year, "December base")?;
        check(
            period[11].dividend_iqd,
            y.dividend_iqd,
            year,
            "December dividend",
        )?;
        ensure!(
            y.short_months == period.iter().filter(|m| m.basic == 0).count() as u32
                && y.provision_gaps == period.iter().filter(|m| m.provision == 0).count() as u32,
            "coverage mismatch"
        );
    }
    Ok(())
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Grid {
    pub contract_years: [u32; 3],
    pub annual_interest: f64,
    pub bid_multipliers: [f64; 4],
    pub adult_take_up: [f64; 4],
    pub available_providers: [f64; 4],
    pub completion: [f64; 2],
    pub added_life_years: [f64; 2],
    pub hub_overhead_usd_m: f64,
    pub mobile_usd_per_person_km: f64,
}
impl Default for Grid {
    fn default() -> Self {
        Self {
            contract_years: [5, 10, 15],
            annual_interest: 0.04,
            bid_multipliers: [0.8, 1., 1.25, 1.5],
            adult_take_up: [0.25, 0.4, 0.55, 0.7],
            available_providers: [0.4, 0.6, 0.8, 1.],
            completion: [0.8, 0.95],
            added_life_years: [0.25, 0.5],
            hub_overhead_usd_m: 1.,
            mobile_usd_per_person_km: 0.025,
        }
    }
}
impl Grid {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            self.contract_years
                .iter()
                .all(|&n| n > 0 && n.checked_mul(12).is_some())
                && self.bid_multipliers.iter().all(|&v| v > 0.)
                && self
                    .adult_take_up
                    .iter()
                    .chain(&self.available_providers)
                    .chain(&self.completion)
                    .all(|x| (0.0..=1.).contains(x))
                && self.added_life_years.iter().all(|&v| v >= 0.)
                && self.annual_interest >= 0.
                && self.hub_overhead_usd_m >= 0.
                && self.mobile_usd_per_person_km >= 0.,
            "invalid planning assumptions"
        );
        Ok(())
    }
}

#[derive(Clone, Copy, Debug, Serialize)]
pub struct Choice {
    pub id: u32,
    pub pathway: u32,
    pub hubs: usize,
    pub shifts: u32,
    pub priority: usize,
    pub credit: usize,
    pub price: f64,
    pub uptake: f64,
    pub providers: f64,
    pub completion: f64,
    pub life_gain: f64,
}
pub const PRIORITIES: [&str; 4] = [
    "Proportional",
    "Health first",
    "School first",
    "Adult places first",
];
impl Choice {
    pub fn decode(id: u32, g: &Grid) -> Self {
        let pair = |shift: u32| ((id >> shift) & 3) as usize;
        let stress = (id >> 19) as usize;
        Self {
            id,
            pathway: id % 32,
            hubs: pair(5),
            shifts: pair(7) as u32 + 1,
            priority: pair(9),
            credit: pair(11),
            price: g.bid_multipliers[pair(13)],
            uptake: g.adult_take_up[pair(15)],
            providers: g.available_providers[pair(17)],
            completion: g.completion[stress],
            life_gain: g.added_life_years[stress],
        }
    }
}

#[derive(Clone, Serialize, Debug)]
pub struct Cash {
    pub year: u32,
    pub month: u32,
    pub draw_m: f64,
    pub principal_m: f64,
    pub interest_m: f64,
    pub debt_m: f64,
    pub closing_fx_m: f64,
    pub issued_iqd_tn: f64,
    pub retired_iqd_tn: f64,
    pub outstanding_iqd_tn: f64,
    pub exports_m: f64,
    pub imports_m: f64,
    pub other_net_m: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
    pub basic: u32,
    pub provision: u32,
}
/// Alternative credit is a fixed-import liquidity test. Keep failures visible.
/// Each draw amortises from the following month. Unexpired principal survives 2050.
fn financing(months: &[Month], years: Option<u32>, annual_rate: f64) -> Vec<Cash> {
    let mut cash = months[0].opening_fx_m;
    let mut balance: f64 = 0.;
    let mut dues = vec![0.; months.len()];
    let mut rows = Vec::new();
    for (i, m) in months.iter().enumerate() {
        let (principal, interest) = match years {
            None => (m.bridge_principal_m, m.bridge_interest_m),
            Some(term) => {
                let n = term as usize * 12;
                for due in dues.iter_mut().skip(i + 1).take(n) {
                    *due += m.bridge_draw_m / n as f64;
                }
                (balance.min(dues[i]), balance * annual_rate / 12.)
            }
        };
        let draw = m.bridge_draw_m;
        let other =
            m.net_financing_m - m.foreign_returns_m + m.personal_conversion_m + m.outward_income_m
                - draw
                + m.bridge_principal_m
                + m.bridge_interest_m;
        balance = (balance - principal + draw).max(0.);
        cash += m.exports_m - m.imports_m + other + draw - principal - interest;
        let tn = m.rate / 1e6;
        rows.push(Cash {
            year: m.year,
            month: m.month,
            draw_m: draw,
            principal_m: principal,
            interest_m: interest,
            debt_m: balance,
            closing_fx_m: cash,
            issued_iqd_tn: (m.issued_m + m.interim_issue_m) * tn,
            retired_iqd_tn: m.retired_m * tn,
            outstanding_iqd_tn: m.issue_stock_m * tn,
            exports_m: m.exports_m,
            imports_m: m.imports_m,
            other_net_m: other,
            base_iqd: m.base_iqd,
            dividend_iqd: m.dividend_iqd,
            basic: m.basic,
            provision: m.provision,
        });
    }
    rows
}

#[derive(Clone, Copy, Default, Serialize, Debug)]
pub struct Outcome {
    pub year: u32,
    pub health_m: f64,
    pub youth_m: f64,
    pub adults_m: f64,
    pub completed_m: f64,
    pub stock_m: f64,
    pub life: f64,
    pub mean: f64,
    pub expected: f64,
    pub hdi: f64,
    pub paid_m: f64,
    pub assigned_m: f64,
    pub logistics_m: f64,
    pub unassigned_m: f64,
    pub months_short: u32,
    pub wider_gaps: u32,
    pub purchases_usd: f64,
    pub residents_m: f64,
    pub housing_gap: f64,
}
#[derive(Default)]
struct History {
    stock: f64,
    exposure: f64,
}
impl History {
    fn next(&mut self, y: &Year, c: Choice, overhead: f64, travel: f64) -> Outcome {
        // Quote complete service years. Mobile teams travel out and back.
        let mut budget = y.budget_m;
        let mut fixed = if budget >= overhead { overhead } else { 0. };
        budget = if budget >= overhead {
            budget - overhead
        } else {
            0.
        };
        let seats = y.places * c.shifts as f64;
        let demand = y.adults * c.uptake;
        let youth_need = y.students * (18. - y.expected_school_years).max(0.) / 20.;
        let (mut youth, mut adults) = if c.priority == 3 {
            let a = demand.min(seats);
            (youth_need.min(seats - a), a)
        } else {
            let k = youth_need.min(seats);
            (k, demand.min(seats - k))
        };
        let mut health = y.health;
        let clinic = 80. * c.price + travel;
        let school = 700. * c.price + travel;
        let ask = health * clinic + (youth + adults) * school;
        if ask == 0. {
            fixed = 0.;
        }
        if c.priority == 0 {
            let fill = if ask > 0. {
                c.providers.min(budget / ask)
            } else {
                0.
            };
            health *= fill;
            youth *= fill;
            adults *= fill;
        } else {
            let mut buy = |people: f64, cost: f64| {
                let delivered = (people * c.providers).min(budget / cost);
                budget = (budget - cost * delivered).max(0.);
                delivered
            };
            match c.priority {
                1 => {
                    health = buy(health, clinic);
                    youth = buy(youth, school);
                    adults = buy(adults, school);
                }
                2 => {
                    youth = buy(youth, school);
                    adults = buy(adults, school);
                    health = buy(health, clinic);
                }
                _ => {
                    adults = buy(adults, school);
                    youth = buy(youth, school);
                    health = buy(health, clinic);
                }
            }
        }
        let completed = adults * c.completion;
        self.stock = y.retention * self.stock + completed;
        let life = y.life_years + self.exposure * c.life_gain;
        self.exposure += health / y.residents_m;
        let mean = y.mean_school_years + self.stock / y.adults;
        let expected = y.expected_school_years + 20. * youth / y.students;
        let education = ((expected / 18.).clamp(0., 1.) + (mean / 15.).clamp(0., 1.)) / 2.;
        let income = (y.gni_ppp_proxy.clamp(100., 75000.) / 100.).ln() / 750_f64.ln();
        let hdi = (((life - 20.) / 65.).clamp(0., 1.) * education * income).cbrt();
        let logistics = fixed + (health + youth + adults) * travel;
        let assigned = fixed + health * clinic + (youth + adults) * school;
        Outcome {
            year: y.year,
            health_m: health,
            youth_m: youth,
            adults_m: adults,
            completed_m: completed,
            stock_m: self.stock,
            life,
            mean,
            expected,
            hdi,
            paid_m: y.reference_paid,
            assigned_m: assigned,
            logistics_m: logistics,
            unassigned_m: (y.reference_paid - assigned).max(0.),
            months_short: y.short_months,
            wider_gaps: y.provision_gaps,
            purchases_usd: y.purchases_per_person,
            residents_m: y.residents_m,
            housing_gap: y.housing_gap,
        }
    }
}

pub struct Finance {
    pub months: Vec<Cash>,
    pub min_fx_bn: f64,
    pub net_fx_bn: f64,
    pub interest_bn: f64,
}
pub struct Pathway {
    pub years: Vec<Year>,
    pub funding: Vec<Finance>,
    pub basic: u32,
    pub gaps: u32,
    pub purchases_bn: f64,
}
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
pub struct Score {
    pub id: u32,
    pub hdi: f64,
    pub basic: u32,
    pub wider: u32,
    pub household_bn: f64,
    pub net_fx_bn: f64,
    pub min_fx_bn: f64,
    pub health_years_m: f64,
    pub completed_m: f64,
    pub logistics_bn: f64,
    pub max_km: f64,
    pub unassigned_bn: f64,
}
impl Score {
    pub fn feasible(&self) -> bool {
        self.basic == 0 && self.min_fx_bn >= -1e-9
    }
}
pub struct Country {
    pub root: PathBuf,
    pub areas: Vec<Area>,
    pub plans: Vec<Plan>,
    pub paths: Vec<Pathway>,
    pub grid: Grid,
}
impl Country {
    pub fn open(root: &Path, grid: Grid) -> Result<Self> {
        data::verify(root)?;
        grid.validate()?;
        let areas = data::load(root, "areas")?;
        let plans = places::plans(&areas)?;
        places::boundaries(root, &areas)?;
        let years: Vec<Year> = data::load(root, "annual")?;
        let months: Vec<Month> = data::load(root, "monthly")?;
        ensure!(
            years.len() == PATHS * YEARS && months.len() == years.len() * 12,
            "incomplete national history"
        );
        let mut paths = Vec::new();
        let mut rows = years.into_iter();
        for (index, m) in months.as_chunks::<{ YEARS * 12 }>().0.iter().enumerate() {
            let mut years = rows.by_ref().take(YEARS).collect::<Vec<_>>();
            audit(index as u32, &mut years, m)?;
            // Independent replay at the original prices, with no new coordination expense.
            let mut state = History::default();
            let reference = Choice::decode(REFERENCE, &Grid::default());
            for y in &years {
                let r = state.next(y, reference, 0., 0.);
                check(r.assigned_m, y.reference_assigned, y.year, "assignment")?;
                check(r.life, y.reference_life, y.year, "health")?;
                check(r.completed_m, y.reference_completed, y.year, "completions")?;
                check(r.stock_m, y.reference_stock, y.year, "adult stock")?;
                check(r.hdi, y.reference_hdi, y.year, "HDI")?;
            }
            let mut funding = Vec::new();
            for term in std::iter::once(None).chain(grid.contract_years.map(Some)) {
                let rows = financing(m, term, grid.annual_interest);
                let end = rows.last().unwrap();
                let net = (end.closing_fx_m - end.debt_m) / 1000.;
                let low = rows
                    .iter()
                    .map(|c| c.closing_fx_m / 1000.)
                    .fold(f64::INFINITY, f64::min);
                let interest = rows.iter().map(|c| c.interest_m / 1e3).sum();
                funding.push(Finance {
                    months: rows,
                    min_fx_bn: low,
                    net_fx_bn: net,
                    interest_bn: interest,
                });
            }
            paths.push(Pathway {
                basic: years.iter().map(|a| a.short_months).sum(),
                gaps: years.iter().map(|a| a.provision_gaps).sum(),
                purchases_bn: years.iter().map(|a| a.household_bn).sum(),
                years,
                funding,
            });
        }
        Ok(Self {
            root: root.to_owned(),
            areas,
            plans,
            paths,
            grid,
        })
    }
    pub fn choice(&self, id: u32) -> Choice {
        Choice::decode(id, &self.grid)
    }
    pub fn evaluate(&self, id: u32, mut save: impl FnMut(Outcome)) -> Score {
        let c = self.choice(id);
        let plan = &self.plans[c.hubs];
        let path = &self.paths[c.pathway as usize];
        let credit = &path.funding[c.credit];
        let travel = 2. * plan.mean_km * self.grid.mobile_usd_per_person_km;
        let overhead = self.grid.hub_overhead_usd_m * places::HUB_COUNTS[c.hubs] as f64;
        let mut state = History::default();
        let mut s = Score {
            id,
            hdi: 0.,
            basic: path.basic,
            wider: path.gaps,
            household_bn: path.purchases_bn,
            min_fx_bn: credit.min_fx_bn,
            net_fx_bn: credit.net_fx_bn,
            health_years_m: 0.,
            completed_m: 0.,
            logistics_bn: 0.,
            max_km: plan.farthest_km,
            unassigned_bn: 0.,
        };
        for y in &path.years {
            let r = state.next(y, c, overhead, travel);
            s.hdi = r.hdi;
            s.health_years_m += r.health_m;
            s.completed_m += r.completed_m;
            s.logistics_bn += r.logistics_m / 1000.;
            s.unassigned_bn += r.unassigned_m / 1000.;
            save(r);
        }
        s
    }
}
