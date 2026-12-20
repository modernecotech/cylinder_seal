//! National progress is a reading of settled accounts. No income, production,
//! diplomatic credit or additional sales are posted by this module.
use crate::{engine::Ledger, inputs::Economy, services::Catalogue};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

/// Independent annual area register. Count each resident once within each
/// outcome. Boardings, bookings and passenger-km cannot populate this table.
#[derive(Debug, Clone, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Access {
    pub area: String,
    pub year: u32,
    pub source: String,
    pub residents: u32,
    pub frequent_stop: u32,
    pub essentials_30_min: u32,
    pub affordable_accessible: u32,
    pub scheduled: u32,
    pub on_time: u32,
}
pub fn validate_access(rows: &[Access], areas: &[crate::places::Area]) -> Result<()> {
    let mut seen = BTreeSet::new();
    for r in rows {
        ensure!(
            (2027..=2050).contains(&r.year)
                && !r.source.trim().is_empty()
                && areas.iter().any(|a| a.id == r.area)
                && seen.insert((r.year, &r.area))
                && r.residents > 0
                && r.on_time <= r.scheduled
                && [
                    r.frequent_stop,
                    r.essentials_30_min,
                    r.affordable_accessible
                ]
                .iter()
                .all(|&n| n <= r.residents)
                && (r.scheduled > 0
                    || (r.frequent_stop == 0
                        && r.essentials_30_min == 0
                        && r.affordable_accessible == 0)),
            "invalid or duplicate transit access record for {} in {}",
            r.area,
            r.year
        );
    }
    Ok(())
}

impl Progress {
    fn access(&mut self, rows: &[Access], areas: usize) {
        let reports = rows.iter().filter(|a| a.year == self.year);
        self.transit_areas = reports.clone().count();
        if self.transit_areas != areas || areas == 0 {
            return;
        }
        let total =
            |field: fn(&Access) -> u32| reports.clone().map(|a| field(a) as f64).sum::<f64>();
        let n = total(|a| a.residents);
        self.transit_people = Some(n);
        self.frequent_pct = Some(100. * total(|a| a.frequent_stop) / n);
        self.essentials_30_pct = Some(100. * total(|a| a.essentials_30_min) / n);
        self.accessible_pct = Some(100. * total(|a| a.affordable_accessible) / n);
        let scheduled = total(|a| a.scheduled);
        if scheduled > 0. {
            self.on_time_pct = Some(100. * total(|a| a.on_time) / scheduled);
        }
    }
}

/// Each side supplies one unit of the same joint service. The Iraqi part
/// comes out of actual deliveries. The other side is an explicit assumption.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Agreement {
    pub partner: String,
    pub activity: String,
    pub start: u32,
    pub end: u32,
    pub annual_request: f64,
    pub partner_offer: f64,
}
pub fn validate(agreements: &[Agreement], catalogue: &Catalogue) -> Result<()> {
    let mut unique = BTreeSet::new();
    for a in agreements {
        let name = a.partner.split_whitespace().collect::<Vec<_>>().join(" ");
        ensure!(
            !name.is_empty()
                && name == a.partner
                && !name.eq_ignore_ascii_case("Iraq")
                && catalogue.index(&a.activity).is_some()
                && (2027..=2050).contains(&a.start)
                && a.end >= a.start
                && a.end <= 2050
                && a.annual_request >= 0.
                && a.annual_request.is_finite()
                && a.partner_offer >= 0.
                && a.partner_offer.is_finite(),
            "invalid partner, activity, dates or units for {}",
            a.partner
        );
        for year in a.start..=a.end {
            ensure!(
                unique.insert((name.to_lowercase(), &a.activity, year)),
                "overlapping partner and activity in {year}"
            );
        }
    }
    Ok(())
}
#[derive(Serialize, Default)]
pub struct Partnership {
    pub year: u32,
    pub partner: String,
    pub kind: &'static str,
    pub activity: String,
    pub unit: String,
    pub requested: f64,
    pub offered: f64,
    pub matched: f64,
    pub local_iqd_m: f64,
    pub foreign_usd_m: f64,
    pub collected_m: f64,
    pub repeats_m: f64,
    pub margin_after_work_m: f64,
}
fn partnerships(b: &Ledger, e: &Economy, year: u32) -> Result<Vec<Partnership>> {
    let mut result = Vec::new();
    for branch in b.market_plans.iter().filter(|p| p.year == year) {
        let work = b
            .market_work
            .iter()
            .filter(|w| w.year == year && w.project == branch.project);
        let foreign_usd_m: f64 = work.clone().map(|w| w.foreign_usd_m).sum();
        let local_iqd_m: f64 = work.map(|w| w.domestic_iqd_m).sum();
        let repeats_m = b
            .buyer_orders
            .iter()
            .filter(|r| r.year == year && r.project == branch.project)
            .map(|r| r.repeat_collected_bn * 1000.)
            .sum::<f64>();
        ensure!(
            repeats_m <= branch.collected_m + 1e-6,
            "repeats exceed receipts"
        );
        result.push(Partnership {
            year,
            partner: branch.project.clone(),
            kind: "commercial",
            activity: "Commercial programme".into(),
            unit: "USD million".into(),
            local_iqd_m,
            foreign_usd_m,
            collected_m: branch.collected_m,
            repeats_m,
            margin_after_work_m: branch.retained_margin_m - branch.work_paid_m,
            ..Default::default()
        });
    }
    let active = e
        .cooperation
        .iter()
        .filter(|a| (a.start..=a.end).contains(&year));
    let mut requests = BTreeMap::new();
    for a in active.clone() {
        *requests.entry(&a.activity).or_insert(0.) += a.annual_request.min(a.partner_offer);
    }
    for a in active {
        let r = b
            .public_services
            .iter()
            .find(|s| s.year == year && s.activity == a.activity)
            .context("missing joint service")?;
        let total = requests[&a.activity];
        ensure!(total.is_finite(), "joint requests overflow");
        let share = if total > 0. {
            a.annual_request.min(a.partner_offer) / total
        } else {
            0.
        };
        let matched = share * total.min(r.delivered);
        let portion = if r.delivered > 0. {
            matched / r.delivered
        } else {
            0.
        };
        result.push(Partnership {
            year,
            partner: a.partner.clone(),
            kind: "joint service",
            activity: r.activity.clone(),
            unit: r.unit.clone(),
            requested: a.annual_request,
            offered: a.partner_offer,
            matched,
            local_iqd_m: (r.cost_m - r.imports_m) * e.iqd_per_usd * portion,
            foreign_usd_m: r.imports_m * portion,
            ..Default::default()
        });
    }
    Ok(result)
}

#[derive(Serialize, Default)]
pub struct Progress {
    pub year: u32,
    pub improved: u32,
    pub unchanged: u32,
    pub declined: u32,
    pub real_basic_iqd: f64,
    pub real_choice_iqd: f64,
    pub real_basket_iqd: f64,
    pub real_floor_topup_iqd: f64,
    pub real_domestic_gap_iqd: f64,
    pub real_package_iqd: f64,
    pub homes_required: f64,
    pub ecological_need_mm3: f64,
    pub active_services: usize,
    pub fulfilled_services: usize,
    pub new_services: usize,
    pub paused_services: usize,
    pub real_dividend_iqd: f64,
    pub real_common_iqd: f64,
    pub real_service_iqd: f64,
    pub real_extra_iqd: f64,
    pub real_request_iqd: f64,
    pub real_unfilled_iqd: f64,
    pub transit_km: f64,
    pub transit_local_iqd_m: f64,
    pub transit_fx_m: f64,
    pub transit_power_gwh: f64,
    pub transit_areas: usize,
    pub transit_people: Option<f64>,
    pub frequent_pct: Option<f64>,
    pub essentials_30_pct: Option<f64>,
    pub accessible_pct: Option<f64>,
    pub on_time_pct: Option<f64>,
    pub output_per_person: f64,
    pub dividend_rate: f64,
    pub surplus_m: f64,
    pub reserved_m: f64,
    pub distributed_m: f64,
    pub repeat_partners: usize,
    pub joint_partners: usize,
}
#[derive(Serialize)]
pub struct Indicator {
    pub year: u32,
    pub measure: &'static str,
    pub unit: &'static str,
    pub decimals: i32,
    pub higher_is_better: Option<bool>,
    pub value: f64,
    pub opening: f64,
    pub direction: i32,
}
#[derive(Default)]
pub struct Report {
    pub years: Vec<Progress>,
    pub outcomes: Vec<Indicator>,
    pub partners: Vec<Partnership>,
}

pub fn report(book: &Ledger, e: &Economy) -> Result<Report> {
    let mut report = Report::default();
    let mut initial = BTreeMap::new();
    let mut prior_services = BTreeSet::new();
    for (i, y) in book.years.iter().enumerate() {
        let year = y.year;
        let months = &book.months[i * 12..(i + 1) * 12];
        let residents = &book.provision[i * 12..(i + 1) * 12];
        let services = &book.services[i];
        let partners = partnerships(book, e, year)?;
        let repeat_partners = partners.iter().filter(|p| p.repeats_m > 0.).count();
        let joint_partners = partners
            .iter()
            .filter(|p| p.matched > 0.)
            .map(|p| p.partner.to_lowercase())
            .collect::<BTreeSet<_>>()
            .len();
        report.partners.extend(partners);
        let real_basic_iqd = residents
            .iter()
            .map(|p| p.base_iqd / p.national_price)
            .sum::<f64>()
            / 12.;
        let real_dividend_iqd = residents
            .iter()
            .map(|p| p.dividend_iqd / p.national_price)
            .sum::<f64>()
            / 12.;
        let transit = book
            .public_services
            .iter()
            .filter(|s| s.year == year && s.family == "public_transport");
        let per_resident = |m: &crate::engine::Month, nominal_m: f64| {
            nominal_m * e.iqd_per_usd / y.residents_m / m.retail_price / 12.
        };
        // Public provision offsets the basket only up to the basket cost. The
        // physical quantity floor can then raise the remaining domestic order.
        // Explain the order by reconstructing it from settled monthly invoices,
        // excluding targeted supplements, imports, wage purchases and dividends.
        let mut real_choice_iqd = 0.;
        let mut real_basket_iqd = 0.;
        let mut real_floor_topup_iqd = 0.;
        let mut real_domestic_gap_iqd = 0.;
        for (m, p) in months.iter().zip(residents) {
            let choice = e.nominal_choice(m.retail_price) / m.retail_price;
            let basket = (book.basket_real_iqd - p.service_real_iqd).max(0.);
            let due = m.guarantee_due_m * m.rate / y.residents_m / m.retail_price
                - e.care_supplement_share * e.care_cost_iqd;
            let received = p.base_iqd / p.national_price;
            ensure!(
                due + 1e-5 >= basket + choice && due + 1e-5 >= received,
                "invalid basic order breakdown in {year} month {}",
                m.month
            );
            real_choice_iqd += choice / 12.;
            real_basket_iqd += basket / 12.;
            real_floor_topup_iqd += (due - basket - choice).max(0.) / 12.;
            real_domestic_gap_iqd += (due - received).max(0.) / 12.;
        }
        let real_service_iqd = residents.iter().map(|p| p.service_real_iqd).sum::<f64>() / 12.;
        let mut active = BTreeSet::new();
        let mut fulfilled_services = 0;
        for line in book
            .public_services
            .iter()
            .filter(|s| s.year == year && s.ordered > 0.)
        {
            ensure!(
                active.insert(line.activity.as_str()),
                "duplicate service order in {year}"
            );
            fulfilled_services +=
                usize::from(line.delivered + line.ordered.max(1.) * 1e-12 >= line.ordered);
        }
        let mut row = Progress {
            real_service_iqd,
            real_choice_iqd,
            real_basket_iqd,
            real_floor_topup_iqd,
            real_domestic_gap_iqd,
            real_package_iqd: real_basic_iqd + real_service_iqd,
            homes_required: residents[0].households_m * 1e6,
            ecological_need_mm3: months.iter().map(|m| m.eco_mm3 + m.eco_gap_mm3).sum(),
            active_services: active.len(),
            fulfilled_services,
            new_services: if i == 0 {
                0
            } else {
                active.difference(&prior_services).count()
            },
            paused_services: prior_services.difference(&active).count(),
            real_request_iqd: months
                .iter()
                .map(|m| per_resident(m, m.family_orders_m))
                .sum(),
            real_unfilled_iqd: months
                .iter()
                .map(|m| per_resident(m, (m.family_orders_m - m.family_issue_m).max(0.)))
                .sum(),
            transit_km: transit.clone().map(|s| s.delivered).sum::<f64>() / (y.residents_m * 1e6),
            transit_local_iqd_m: transit
                .clone()
                .map(|s| (s.cost_m - s.imports_m) * e.iqd_per_usd)
                .sum(),
            transit_fx_m: transit.clone().map(|s| s.imports_m).sum(),
            transit_power_gwh: transit.map(|s| s.power_gwh).sum(),
            year,
            real_basic_iqd,
            real_dividend_iqd,
            real_common_iqd: real_basic_iqd + real_dividend_iqd,

            real_extra_iqd: residents
                .iter()
                .map(|p| p.elective_m * e.iqd_per_usd / y.residents_m / p.national_price)
                .sum::<f64>()
                / 12.,
            output_per_person: y.real_gdp_bn * 1000. / y.residents_m,
            dividend_rate: months[0].dividend_rate,
            surplus_m: months.iter().map(|m| m.net_productive_m).sum(),
            reserved_m: months.iter().map(|m| m.dividend_reserved_m).sum(),
            distributed_m: months.iter().map(|m| m.dividend_paid_m).sum(),
            repeat_partners,
            joint_partners,
            ..Default::default()
        };
        ensure!(
            (row.real_request_iqd - row.real_extra_iqd - row.real_unfilled_iqd).abs()
                <= 1e-6 + 1e-12 * row.real_request_iqd,
            "unbalanced family demand {year}"
        );
        prior_services = active;
        row.access(&e.transit_access, book.regions.len() / book.months.len());
        // Compare at the displayed precision. Zero to a positive value is a
        // gain even when a percentage change would have no denominator.
        let mut record =
            |measure, unit, decimals, higher_is_better: Option<bool>, value: f64| -> Result<()> {
                ensure!(value.is_finite(), "invalid progress measure {measure}");
                let opening = *initial.entry(measure).or_insert(value);
                let scale = 10_f64.powi(decimals);
                let delta = (value * scale).round() - (opening * scale).round();
                let signed = if higher_is_better == Some(false) {
                    -delta
                } else {
                    delta
                };
                let direction = if signed > 0. {
                    row.improved += u32::from(higher_is_better.is_some());
                    1
                } else if signed < 0. {
                    row.declined += u32::from(higher_is_better.is_some());
                    -1
                } else {
                    row.unchanged += u32::from(higher_is_better.is_some());
                    0
                };
                report.outcomes.push(Indicator {
                    year,
                    measure,
                    unit,
                    decimals,
                    higher_is_better,
                    value,
                    opening,
                    direction,
                });
                Ok(())
            };
        let delivered = |id: &str| -> Result<f64> {
            let s = book
                .public_services
                .iter()
                .find(|s| s.year == year && s.activity == id)
                .context("missing progress service")?;
            Ok(s.delivered / y.residents_m / 1000.)
        };
        record(
            "Basic order and direct services",
            "2024 IQD / resident / month",
            0,
            Some(true),
            row.real_package_iqd,
        )?;
        record(
            "Common dividend",
            "2024 IQD / resident / month",
            0,
            Some(true),
            real_dividend_iqd,
        )?;
        record(
            "Wider provision met",
            "months",
            0,
            Some(true),
            12. - y.provision_gaps as f64,
        )?;
        record(
            "Homes missing",
            "% of homes required this year",
            2,
            Some(false),
            100. * y.housing_gap / row.homes_required,
        )?;
        record(
            "Health service funding",
            "% of resident years",
            2,
            None,
            services.health_m * 100. / y.residents_m,
        )?;
        record(
            "Completed learning",
            "per 1,000 residents",
            2,
            None,
            services.completed_m * 1000. / y.residents_m,
        )?;
        record(
            "Public transport capacity",
            "place-km / resident",
            1,
            None,
            row.transit_km,
        )?;
        // Service units differ. Average the fraction filled for each
        // contracted line, never add a concert seat to an archive hour.
        let arts = book.public_services.iter().filter(|s| {
            s.year == year && matches!(s.family.as_str(), "culture" | "heritage") && s.ordered > 0.
        });
        let count = arts.clone().count();
        record(
            "Arts and heritage contracts",
            "% filled across activities",
            2,
            None,
            if count > 0 {
                arts.map(|s| s.delivered / s.ordered).sum::<f64>() * 100. / count as f64
            } else {
                0.
            },
        )?;
        record(
            "Marsh restoration",
            "m² per 1,000 residents",
            2,
            None,
            delivered("ecology_reeds")?,
        )?;
        record(
            "Ecological water deficit",
            "million m³",
            2,
            Some(false),
            months.iter().map(|m| m.eco_gap_mm3).sum(),
        )?;
        record(
            "Essential power and water met",
            "months",
            0,
            Some(true),
            months
                .iter()
                .filter(|m| m.essential_short_gwh <= 1e-6 && m.water_short_mm3 <= 1e-6)
                .count() as f64,
        )?;
        record(
            "Partners with repeat sales",
            "commercial programmes",
            0,
            None,
            repeat_partners as f64,
        )?;
        if !e.cooperation.is_empty() {
            record(
                "Partners sharing services",
                "joint programmes",
                0,
                None,
                joint_partners as f64,
            )?;
        }
        report.years.push(row);
    }
    Ok(report)
}
