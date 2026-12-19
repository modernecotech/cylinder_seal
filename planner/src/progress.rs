//! National progress is a reading of settled accounts. No income, production,
//! diplomatic credit or additional sales are posted by this module.
use crate::{engine::Ledger, inputs::Economy, services::Catalogue};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::collections::{BTreeMap, BTreeSet};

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
    pub real_dividend_iqd: f64,
    pub real_common_iqd: f64,
    pub real_service_iqd: f64,
    pub real_extra_iqd: f64,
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
    pub higher_is_better: bool,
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
        let mut row = Progress {
            year,
            real_basic_iqd,
            real_dividend_iqd,
            real_common_iqd: real_basic_iqd + real_dividend_iqd,
            real_service_iqd: residents.iter().map(|p| p.service_real_iqd).sum::<f64>() / 12.,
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
        // Compare at the displayed precision. Zero to a positive value is a
        // gain even when a percentage change would have no denominator.
        let mut record =
            |measure, unit, decimals, higher_is_better: bool, value: f64| -> Result<()> {
                ensure!(value.is_finite(), "invalid progress measure {measure}");
                let opening = *initial.entry(measure).or_insert(value);
                let scale = 10_f64.powi(decimals);
                let delta = (value * scale).round() - (opening * scale).round();
                let signed = if higher_is_better { delta } else { -delta };
                let direction = if signed > 0. {
                    row.improved += 1;
                    1
                } else if signed < 0. {
                    row.declined += 1;
                    -1
                } else {
                    row.unchanged += 1;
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
        record("Basic order", "real IQD / month", 0, true, real_basic_iqd)?;
        record(
            "Common dividend",
            "real IQD / month",
            0,
            true,
            real_dividend_iqd,
        )?;
        record(
            "Wider provision met",
            "months",
            0,
            true,
            12. - y.provision_gaps as f64,
        )?;
        record(
            "Homes missing",
            "per 1,000 residents",
            2,
            false,
            y.housing_gap / y.residents_m / 1000.,
        )?;
        record(
            "Health service funding",
            "% of resident years",
            2,
            true,
            services.health_m * 100. / y.residents_m,
        )?;
        record(
            "Completed learning",
            "per 1,000 residents",
            2,
            true,
            services.completed_m * 1000. / y.residents_m,
        )?;
        record(
            "Shared minibus bookings",
            "per 1,000 residents",
            2,
            true,
            delivered("mobility_dispatch")?,
        )?;
        record(
            "Music attendance",
            "per 1,000 residents",
            2,
            true,
            delivered("culture_music")?,
        )?;
        record(
            "Marsh restoration",
            "m² per 1,000 residents",
            2,
            true,
            delivered("ecology_reeds")?,
        )?;
        record(
            "Ecological water deficit",
            "million m³",
            2,
            false,
            months.iter().map(|m| m.eco_gap_mm3).sum(),
        )?;
        record(
            "Essential power and water met",
            "months",
            0,
            true,
            months
                .iter()
                .filter(|m| m.essential_short_gwh <= 1e-6 && m.water_short_mm3 <= 1e-6)
                .count() as f64,
        )?;
        record(
            "Partners with repeat sales",
            "commercial programmes",
            0,
            true,
            repeat_partners as f64,
        )?;
        if !e.cooperation.is_empty() {
            record(
                "Partners sharing services",
                "joint programmes",
                0,
                true,
                joint_partners as f64,
            )?;
        }
        report.years.push(row);
    }
    Ok(report)
}
