//! Annual incidence of funded deliveries and cultural bookings. These are
//! allocations of already settled invoices, never extra income or exports.
use crate::{
    data,
    engine::{Ledger, YEARS, Year},
    inputs::{Product, Site, Source},
    materials::{Fleet, Market},
    residents::{N, Retarget},
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;
#[derive(Deserialize)]
struct Format {
    name: String,
    site: String,
    slots: f64,
    local: f64,
    price: f64,
    trips: f64,
    visitor: f64,
    parent: String,
    share: f64,
    licences: f64,
    royalty: f64,
}
struct Event {
    f: Format,
    site: usize,
    line: usize,
}
pub struct Catalogue {
    events: Vec<Event>,
}
impl Catalogue {
    pub fn read(root: &Path, sites: &[Site], lines: &[Product]) -> Result<Self> {
        let mut events = Vec::new();
        let mut shares = vec![0.; lines.len()];
        for f in serde_json::from_slice::<Vec<Format>>(&data::read(root.join("activities.json"))?)?
        {
            let site = sites
                .iter()
                .position(|s| s.id == f.site)
                .context("unknown venue")?;
            let line = lines
                .iter()
                .position(|p| p.name == f.parent)
                .with_context(|| format!("unknown activity parent {}", f.parent))?;
            shares[line] += f.share;
            ensure!(
                shares[line] <= 1. + 1e-10
                    && f.royalty > 0.
                    && [
                        f.price, f.visitor, f.slots, f.share, f.local, f.trips, f.licences
                    ]
                    .iter()
                    .all(|a| *a >= 0.),
                "invalid activity bid"
            );
            events.push(Event { f, site, line })
        }
        ensure!(events.len() == 14, "incomplete activities");
        Ok(Self { events })
    }
}

#[derive(Serialize, Default)]
pub struct Use {
    population_case: &'static str,
    package: &'static str,
    pub year: u32,
    currency: &'static str,
    payer: &'static str,
    pub category: String,
    pub use_bn: f64,
    pub resident_order_bn: f64,
    order_share: f64,
    basic_share: f64,
    basic_delivery_bn: f64,
    supply_share: f64,
    next_supply_share: f64,
    targeted_tooling_bn: f64,
    issued_for_delivery_bn: f64,
    real_delivery_bn: f64,
    unavailable_bn: f64,
    real_shortage_bn: f64,
    per_person_usd: f64,
    #[serde(skip_serializing_if = "Option::is_none")]
    further_issue_bn: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    family_short_bn: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    family_tooling_bn: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    forward_tools_bn: Option<f64>,
    #[serde(skip_serializing_if = "Option::is_none")]
    released_capacity_bn: Option<f64>,
}
impl Use {
    fn new(y: &Year, payer: &'static str, name: &str, value: f64) -> Self {
        Self {
            year: y.year,
            population_case: "wpp2024",
            package: "build",
            currency: "2024 USD",
            category: name.into(),
            payer,
            use_bn: value,
            per_person_usd: value * 1000. / y.residents_m,
            ..Default::default()
        }
    }
}
#[derive(Serialize)]
pub struct Activity {
    population_case: &'static str,
    package: &'static str,
    pub year: u32,
    currency: &'static str,
    activity: String,
    parent: String,
    capacity_m: f64,
    requested_m: f64,
    pub(crate) capacity_queue_m: f64,
    pub(crate) unfunded_m: f64,
    resident_uses_m: f64,
    visitor_uses_m: f64,
    pub(crate) households_bn: f64,
    pub(crate) public_bn: f64,
    pub(crate) visitor_bn: f64,
    pub(crate) rights_bn: f64,
    overseas_units: f64,
    signal: f64,
    rights_ratio: f64,
}
#[derive(Serialize)]
pub struct Price {
    population_case: &'static str,
    package: &'static str,
    pub year: u32,
    pub(crate) first_shortfall: Option<u32>,
    usd_basis: &'static str,
    assumed_inflation: f64,
    factor_from_2024: f64,
    gdp_bn: f64,
    consumption_bn: f64,
    household_bn: f64,
    pub(crate) public_bn: f64,
    combined_per_resident_usd: f64,
    household_per_resident_usd: f64,
    investment_bn: f64,
    building_works_bn: Option<f64>,
    pub(crate) inventories_bn: f64,
    pub(crate) opening_adjustment_bn: f64,
    non_crude_exports_bn: f64,
    crude_exports_bn: f64,
    after_inputs_and_selling_bn: f64,
    imports_bn: f64,
    trade_bn: f64,
}
pub fn prices(b: &mut Ledger, y: &Year, inventory: f64, adjustment: f64) {
    let total = y.public_bn + y.household_bn;
    let first_shortfall = b
        .prices
        .last()
        .and_then(|r| r.first_shortfall)
        .or((y.short_months > 0).then_some(y.year));
    for (usd_basis, f) in [
        ("constant_2024", 1.),
        ("constant_2026", 1.04 * 1.04),
        ("nominal", libm::pow(1.04, (y.year - 2024) as f64)),
    ] {
        b.prices.push(Price {
            year: y.year,
            population_case: "wpp2024",
            package: "build",
            first_shortfall,
            usd_basis,
            assumed_inflation: 0.04,
            factor_from_2024: f,
            gdp_bn: y.real_gdp_bn * f,
            consumption_bn: total * f,
            household_bn: y.household_bn * f,
            public_bn: y.public_bn * f,
            combined_per_resident_usd: total * 1000. / y.residents_m * f,
            household_per_resident_usd: y.household_bn * 1000. / y.residents_m * f,
            investment_bn: y.investment_bn * f,
            building_works_bn: (y.year > 2026).then_some(y.annual_building_works_bn * f),
            inventories_bn: inventory * f,
            opening_adjustment_bn: adjustment * f,
            non_crude_exports_bn: y.exports_bn * f,
            crude_exports_bn: y.oil_bn * f,
            after_inputs_and_selling_bn: y.net_non_crude_bn * f,
            imports_bn: y.imports_bn * f,
            trade_bn: (y.oil_bn + y.exports_bn - y.imports_bn) * f,
        })
    }
}

/// 2024 expenditure share applied to the inherited opening output in billions.
pub fn opening_consumption(gdp: f64) -> f64 {
    gdp * 247052733225465. / 363533634900000.
}

pub fn opening(
    b: &mut Ledger,
    d: &crate::inputs::Inputs,
    e: &crate::inputs::Economy,
    capital: &crate::production::Capital,
    plants: &mut Fleet,
) {
    let o = &d.design.opening;
    // 2024 expenditure shares rebased to the inherited opening output.
    let total = opening_consumption(o.gdp);
    let household = total * 171813982599982. / 247052733225465.;
    let inventory = o.gdp * 47516072060267. / 363533634900000.;
    let adjustment = o.gdp - o.i - o.oil - o.x + o.imp - total - inventory;
    let y = Year {
        year: o.year,
        residents_m: o.pop,
        real_gdp_bn: o.gdp,
        investment_bn: o.i,
        capital_fx_bn: o.i * 0.5,
        household_bn: household,
        public_bn: total - household,
        oil_bn: o.oil,
        exports_bn: o.x,
        net_non_crude_bn: 0.72 * o.x,
        imports_bn: o.imp,
        ..Default::default()
    };
    prices(b, &y, inventory, adjustment);
    let market = Market {
        year: &y,
        data: d,
        economy: e,
        capital,
        funded: 0.,
        made: [0.; 2],
        tooling: 0.,
        use_fraction: o.use_imports(),
    };
    allocate(b, &market, &Retarget::default());
    plants.clear::<true>(&market, Default::default(), b);
}

const PROGRAMMES: [(&str, f64); 4] = [
    ("Ecosystem restoration and stewardship", 0.5),
    ("Open science and visiting researchers", 0.2),
    ("Shared technology and testing facilities", 0.15),
    ("Cultural access and international exchanges", 0.15),
];

pub fn allocate(b: &mut Ledger, market: &Market, paid: &Retarget) {
    let d = market.data;
    let y = market.year;
    let t = (y.year - 2026) as f64 / YEARS as f64;
    let first = b.uses.len();
    let months = &b.months[b.months.len().saturating_sub(12)..];
    let lines = &b.deliveries[b.deliveries.len().saturating_sub(12 * N)..];
    let mut ordinary = y.household_bn;
    for i in 0..N {
        let mut r = Use::new(y, "household", &d.basket.names[i], 0.);
        if !months.is_empty() {
            let mut extra = 0.;
            let mut unmet = 0.;
            for (m, q) in months.iter().zip(lines.iter().skip(i).step_by(N)) {
                r.order_share = q.optional_share;
                r.basic_share = d.basket.start[i] + t * (d.basket.end[i] - d.basket.start[i]);
                r.supply_share = q.supply_share;
                // The issuer accepts optional orders only at delivery. Count
                // the accepted quantity once, excluding unfilled requests.
                r.resident_order_bn += (q.protected_due_m + q.optional_m) * q.price_index / 1e3;
                r.basic_delivery_bn += q.domestic_m / 1e3;
                r.real_delivery_bn += (q.domestic_m + q.optional_m) / 1e3;
                r.issued_for_delivery_bn += q.issue_iqd_m / (market.economy.iqd_per_usd * 1e3);
                let short = (q.protected_due_m - q.domestic_m).max(0.) / 1e3;
                r.unavailable_bn += short * q.price_index;
                r.real_shortage_bn += short;
                extra += q.optional_m * q.price_index / 1e3;
                unmet += (m.family_orders_m * q.optional_share / q.price_index - q.optional_m)
                    .max(0.)
                    / 1e3;
            }
            r.further_issue_bn = Some(extra);
            r.family_short_bn = Some(unmet);
            r.family_tooling_bn = Some(paid.extra[i]);
            r.forward_tools_bn = Some(paid.forward[i]);
            r.released_capacity_bn = Some(paid.released[i]);
            r.targeted_tooling_bn = paid.basic[i] + paid.extra[i] + paid.forward[i];
            r.next_supply_share = paid.supply[i];
        }
        ordinary -= r.real_delivery_bn;
        b.uses.push(r);
    }
    for (i, row) in b.uses[first..].iter_mut().enumerate() {
        let share = if months.is_empty() {
            d.basket.start[i]
        } else {
            row.order_share
        };
        let outings = y.experiences_bn.min(ordinary.max(0.));
        row.use_bn =
            (ordinary - outings) * share + row.real_delivery_bn + if i == 8 { outings } else { 0. };
        row.per_person_usd = row.use_bn * 1e3 / y.residents_m;
    }
    let public = b.foreign[b.foreign.len().saturating_sub(12)..]
        .iter()
        .map(|m| m.partnership_m)
        .sum::<f64>()
        / 1e3;
    let schools = months.iter().map(|m| m.attainment_m).sum::<f64>() / 1e3;
    let mix = &d.design.shares;
    for (i, name) in d.design.public_types.iter().enumerate() {
        let share = (mix.public_start[i] + t * (mix.public_end[i] - mix.public_start[i])) / 100.;
        b.uses
            .push(Use::new(y, "public", name, (y.public_bn - public) * share));
    }
    if !months.is_empty() {
        for (i, (name, share)) in PROGRAMMES.iter().enumerate() {
            b.uses.push(Use::new(
                y,
                "public",
                name,
                (public - schools) * share + if i == 1 { schools } else { 0. },
            ));
        }
    }
    market.screen(b);
    bookings(b, market, first);
}

// A share of the following year's export opportunities depends on
// actual local attendance, after both ticket and public funding clear.
pub fn signal(
    d: &crate::inputs::Inputs,
    capital: &mut crate::production::Capital,
    residents: f64,
    household: f64,
    public: f64,
) {
    let demand = |event: &Event, sites: &crate::production::Capital| {
        let f = &event.f;
        (sites.operational(event.site) * f.slots / 1e6)
            .min(residents * f.local * d.design.build.attend / 100.)
    };
    let bill = d
        .programmes
        .events
        .iter()
        .map(|v| demand(v, capital) * v.f.price / 1e3)
        .sum::<f64>();
    let funded = crate::production::fill(household * 0.30, bill * 0.75)
        .min(crate::production::fill(public * 0.55, bill * 0.25));
    for v in &d.programmes.events {
        let uptake =
            (demand(v, capital) * funded / (residents * v.f.local * 0.75).max(0.001)).min(1.);
        capital.activity_signal(v.line, v.f.share * (1. - uptake));
    }
}

fn bookings(b: &mut Ledger, m: &Market, first: usize) {
    let y = m.year;
    let build = &m.data.design.build;
    let events = &m.data.programmes.events;
    let visits = m
        .data
        .lines
        .iter()
        .enumerate()
        .filter(|(_, p)| matches!(p.source, Source::Route { .. }))
        .map(|(i, _)| m.capital.delivered(i))
        .sum::<f64>();
    let mut home_bill = 0.;
    let mut guest_bill = 0.;
    let mut prior_signals = vec![1.; m.data.lines.len()];
    let start = b.activities.len();
    let mut trials = Vec::new();
    for (i, event) in events.iter().enumerate() {
        let f = &event.f;
        let capacity = m.capital.operational(event.site) * f.slots / 1e6;
        let request = y.residents_m * f.local * build.attend / 100.;
        let local = request.min(capacity);
        let guest = (capacity - local).min(y.visitor_trips_m * f.trips);
        home_bill += local * f.price / 1e3;
        guest_bill += guest * f.visitor / 1e3;
        trials.push((request, capacity, local, guest));
        if start > 0 {
            prior_signals[event.line] -=
                f.share * (1. - b.activities[start - events.len() + i].signal);
        }
    }
    let cover = |limit: f64, amount: f64| {
        if amount > 0. {
            (limit / amount).clamp(0., 1.)
        } else {
            1.
        }
    };
    let fund = cover(b.uses[first + 8].use_bn * 0.30, home_bill * 0.75)
        .min(cover(b.uses[first + N + 3].use_bn * 0.55, home_bill * 0.25));
    let visitors = cover(visits * 0.12, guest_bill);
    for (i, (event, (requested_m, capacity_m, home, guest))) in
        events.iter().zip(trials).enumerate()
    {
        let f = &event.f;
        let sales = m.capital.collected(event.line);
        let repeat = m.capital.repeat(event.line);
        let rights_bn = if start == 0 {
            0.
        } else {
            let p = &b.activities[start - events.len() + i];
            let available = repeat * p.rights_ratio
                + (sales - repeat).max(0.) * f.share * p.signal
                    / prior_signals[event.line].max(0.0001);
            available
                .min(p.resident_uses_m * f.licences * build.reach_rights / 100. * f.royalty / 1e9)
        };
        let local = home * fund;
        let foreign = guest * visitors;
        b.activities.push(Activity {
            year: y.year,
            population_case: "wpp2024",
            package: "build",
            currency: "2024 USD",
            activity: f.name.clone(),
            parent: f.parent.clone(),
            capacity_m,
            requested_m,
            capacity_queue_m: requested_m - home,
            unfunded_m: home - local,
            resident_uses_m: local,
            visitor_uses_m: foreign,
            households_bn: local * f.price * 0.75 / 1e3,
            public_bn: local * f.price * 0.25 / 1e3,
            visitor_bn: foreign * f.visitor / 1e3,
            rights_bn,
            overseas_units: rights_bn * 1e9 / f.royalty,
            signal: (local / (y.residents_m * f.local * 0.75).max(0.001)).min(1.),
            rights_ratio: if sales > 0. { rights_bn / sales } else { 0. },
        })
    }
}

pub fn audit(b: &Ledger) -> Result<()> {
    let eq = |a: f64, c: f64| (a - c).abs() <= 1e-7 * (1. + c.abs());
    ensure!(
        b.uses.len() == 15 + 19 * YEARS
            && b.activities.len() == 14 * (YEARS + 1)
            && b.prices.len() == 3 * (YEARS + 1),
        "missing expenditure or participation year"
    );
    for (t, prices) in b.prices.as_chunks::<3>().0.iter().enumerate() {
        let first = if t == 0 { 0 } else { 15 + (t - 1) * 19 };
        let family = b.uses[first..first + N]
            .iter()
            .map(|r| r.use_bn)
            .sum::<f64>();
        let public = b.uses[first + N..15 + t * 19]
            .iter()
            .map(|r| r.use_bn)
            .sum::<f64>();
        for p in prices {
            let f = p.factor_from_2024;
            ensure!(
                eq(p.household_bn, family * f)
                    && eq(p.public_bn, public * f)
                    && eq(p.consumption_bn, (family + public) * f)
                    && eq(
                        p.gdp_bn,
                        p.consumption_bn
                            + p.investment_bn
                            + p.trade_bn
                            + p.inventories_bn
                            + p.opening_adjustment_bn
                    ),
                "unbalanced expenditure in {}",
                p.year
            )
        }
        let activities = &b.activities[t * 14..(t + 1) * 14];
        ensure!(
            activities.iter().all(
                |a| a.resident_uses_m + a.visitor_uses_m <= a.capacity_m + 1e-9
                    && eq(
                        a.requested_m,
                        a.resident_uses_m + a.unfunded_m + a.capacity_queue_m
                    )
                    && a.rights_bn >= 0.
            ) && activities.iter().map(|r| r.households_bn).sum::<f64>()
                <= b.uses[first + 8].use_bn * 0.30 + 1e-7
                && activities.iter().map(|r| r.public_bn).sum::<f64>()
                    <= b.uses[first + N + 3].use_bn * 0.55 + 1e-7,
            "overbooked activities in {}",
            prices[0].year
        );
    }
    Ok(())
}

/// Health and formal schooling share one settled appropriation. Mobile
/// team travel is recorded separately from the direct price per place.
#[derive(Serialize)]
pub struct Attainment {
    pub year: u32,
    residents_m: f64,
    adults_25_plus_m: f64,
    ages_5_24_m: f64,
    opening_extra_years_m: f64,
    returning_m: f64,
    completions_m: f64,
    recognised_stock_m: f64,
    school_places_m: f64,
    youth_enrolled_m: f64,
    health_reach_m: f64,
    exposure_years: f64,
    domestic_science_m: f64,
    sustained_budget_m: f64,
    health_cost_m: f64,
    study_cost_m: f64,
    logistics_m: f64,
    assigned_iqd_tn: f64,
    paid_iqd_tn: f64,
    unassigned_m: f64,
    life_years: f64,
    expected_school_years: f64,
    mean_school_years: f64,
    gni_ppp_proxy: f64,
    pub(crate) health_index: f64,
    pub(crate) education_index: f64,
    pub(crate) income_index: f64,
    pub hdi: f64,
    hdi_reference: f64,
    pub required_adult_years: Option<f64>,
    pub required_life_years: Option<f64>,
    pub goal: f64,
    pub(crate) gap: f64,
    clears_goal: bool,
    above_last_observation: bool,
    above_stress: bool,
}

pub fn attainment(country: &crate::engine::Country, b: &mut Ledger, id: u32) -> Result<()> {
    let terms = country.choice(id);
    let rate = country.grid.economy.iqd_per_usd;
    let peer = &country.inputs.dev.norway;
    let published = |v: f64| (v * 1e3).round_ties_even() / 1e3;
    ensure!(
        (0.0..1.).contains(&peer.hdi_2000) && (0.0..1.).contains(&peer.hdi),
        "invalid peer history"
    );
    let stress = published(1. - (1. - peer.hdi).powi(2) / (1. - peer.hdi_2000));
    let goal = published(stress + 0.001);
    let (mut stock, mut exposure) = (0., 0.);
    for (y, v) in b.years.iter().zip(&b.services) {
        let opening = stock * y.retention;
        let seats = y.places * terms.shifts as f64;
        let health_cost = v.health_m * 80. * terms.price;
        let study_cost = (v.youth_m + v.adults_m) * 700. * terms.price;
        let assigned = health_cost + study_cost + v.logistics_m;
        let eq = |x: f64, z: f64| (x - z).abs() < 1e-7 * (1. + z.abs());
        ensure!(
            eq(assigned, v.assigned_m)
                && eq(opening + v.completed_m, v.stock_m)
                && v.health_m <= y.residents_m + 1e-7
                && v.youth_m + v.adults_m <= seats + 1e-7
                && assigned <= y.budget_m + 1e-6,
            "unfunded attainment in {}",
            y.year
        );
        let health = ((v.life - 20.) / 65.).clamp(0., 1.);
        let enrolment = (v.expected / 18.).clamp(0., 1.);
        let education = (enrolment + (v.mean / 15.).clamp(0., 1.)) / 2.;
        let income = libm::log(y.gni_ppp_proxy.clamp(100., 75000.) / 100.) / libm::log(750.);
        ensure!(
            eq(libm::cbrt(health * education * income), v.hdi),
            "invalid index calculation"
        );
        let reference_health = ((y.life_years - 20.) / 65.).clamp(0., 1.);
        let reference_education = ((y.expected_school_years / 18.).clamp(0., 1.)
            + (y.mean_school_years / 15.).clamp(0., 1.))
            / 2.;
        let required = goal.powi(3);
        let required_adult_years = (health * income * (1. + enrolment) * 0.5 >= required)
            .then(|| (30. * (required / (health * income) - enrolment * 0.5)).max(0.));
        let required_life_years =
            (education * income >= required).then(|| 20. + 65. * required / (education * income));
        b.attainment.push(Attainment {
            year: y.year,
            residents_m: y.residents_m,
            adults_25_plus_m: y.adults,
            ages_5_24_m: y.students,
            opening_extra_years_m: opening,
            returning_m: v.adults_m,
            completions_m: v.completed_m,
            recognised_stock_m: v.stock_m,
            school_places_m: seats,
            youth_enrolled_m: v.youth_m,
            health_reach_m: v.health_m,
            exposure_years: exposure,
            domestic_science_m: v.paid_m,
            sustained_budget_m: y.budget_m,
            health_cost_m: health_cost,
            study_cost_m: study_cost,
            logistics_m: v.logistics_m,
            assigned_iqd_tn: assigned * rate / 1e6,
            paid_iqd_tn: v.paid_m * rate / 1e6,
            unassigned_m: v.unassigned_m,
            life_years: v.life,
            expected_school_years: v.expected,
            mean_school_years: v.mean,
            gni_ppp_proxy: y.gni_ppp_proxy,
            health_index: health,
            education_index: education,
            income_index: income,
            hdi: v.hdi,
            hdi_reference: libm::cbrt(reference_health * reference_education * income),
            required_adult_years,
            required_life_years,
            goal,
            gap: (goal - v.hdi).max(0.),
            clears_goal: v.hdi >= goal,
            above_last_observation: published(v.hdi) > published(peer.hdi),
            above_stress: published(v.hdi) > stress,
        });
        stock = v.stock_m;
        exposure += v.health_m / y.residents_m;
    }
    Ok(())
}
