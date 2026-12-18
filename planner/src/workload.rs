//! Employer quotes for the national shared AI host. These are distinct from
//! the dedicated AI and robotics investment path used by integrated plans.
use crate::data::read;
use anyhow::{Result, ensure};
use serde::{
    Deserialize, Deserializer, Serialize,
    de::{MapAccess, Visitor},
};
use std::{fmt, path::Path};

#[derive(Deserialize)]
struct Tariff {
    currency: String,
    energy: Energy,
}
#[derive(Deserialize)]
struct Energy {
    electricity_price_per_kwh: f64,
}
#[derive(Deserialize)]
struct Workload {
    contract: String,
    availability: f64,
    pue: f64,
    it_kwh_per_user_year: f64,
    support_usd_per_user_year: f64,
    imported_licence_usd_per_user_year: f64,
    training_usd_per_new_user: f64,
    max_facility_gwh_year: f64,
    equipment_life_years: u32,
    replacement_usd_per_seat: f64,
}
#[derive(Deserialize)]
struct Allocation {
    profits: f64,
    displacement: f64,
}
type Items = Vec<(String, [f64; 5])>;
// The source contract records bids in tender order. A map sorted by task
// would change the national ledger order even with identical economics.
fn tenders<'de, D: Deserializer<'de>>(d: D) -> Result<Items, D::Error> {
    struct Tenders;
    impl<'de> Visitor<'de> for Tenders {
        type Value = Items;
        fn expecting(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result {
            f.write_str("named AI bids")
        }
        fn visit_map<M: MapAccess<'de>>(self, mut m: M) -> Result<Items, M::Error> {
            let mut rows = vec![];
            while let Some(row) = m.next_entry()? {
                rows.push(row);
            }
            Ok(rows)
        }
    }
    d.deserialize_map(Tenders)
}
#[derive(Deserialize)]
struct Policy {
    start: u32,
    contract: String,
    allocation: Allocation,
    #[serde(deserialize_with = "tenders")]
    tasks: Items,
}

pub struct Host {
    tariff: f64,
    terms: Workload,
    policy: Policy,
}
#[derive(Serialize)]
pub struct Task {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub task: String,
    pub payer: &'static str,
    pub requested: f64,
    pub gross_usd_seat: f64,
    pub first_year_usd_seat: f64,
    pub admitted: bool,
    pub users: f64,
    pub affected_fte: f64,
    pub saved_fte: f64,
    pub review_fte: f64,
    pub error_fte: f64,
    pub net_fte: f64,
    pub lost_entry_roles: f64,
    pub cost_m: f64,
    pub net_payer_m: f64,
    pub rights: &'static str,
    pub ownership: f64,
}
impl Host {
    pub fn read(root: &Path) -> Result<Self> {
        let terms: Workload = serde_json::from_slice(&read(root.join("workload.json"))?)?;
        let policy: Policy = serde_json::from_slice(&read(root.join("policy.json"))?)?;
        let site: Tariff = serde_json::from_slice(&read(root.join("site.json"))?)?;
        let tariff = site.energy.electricity_price_per_kwh;
        ensure!(
            terms.contract == policy.contract
                && site.currency == "USD"
                && tariff >= 0.
                && terms.equipment_life_years > 0
                && terms.replacement_usd_per_seat > 0.
                && terms.pue >= 1.
                && (0.0..=1.).contains(&terms.availability)
                && terms.it_kwh_per_user_year > 0.
                && [
                    terms.support_usd_per_user_year,
                    terms.imported_licence_usd_per_user_year,
                    terms.training_usd_per_new_user,
                    terms.max_facility_gwh_year
                ]
                .iter()
                .all(|v| *v >= 0.)
                && !policy.tasks.is_empty()
                && policy
                    .tasks
                    .iter()
                    .all(|(k, v)| !k.is_empty() && v.iter().all(|x| (0.0..=1.).contains(x)))
                && (policy.tasks.iter().map(|(_, v)| v[0]).sum::<f64>() - 1.).abs() < 1e-9,
            "invalid shared AI tender"
        );
        Ok(Self {
            tariff,
            terms,
            policy,
        })
    }
    /// First-year offers. Economic admission alone does not place an order.
    /// The integrated policy has already routed tasks to the dedicated fleet.
    pub fn bids(
        &self,
        year: u32,
        wage: f64,
        import_price: f64,
        employed: f64,
        shared_fraction: f64,
        out: &mut Vec<Task>,
    ) {
        let h = &self.terms;
        let a = &self.policy.allocation;
        let kwh = h.it_kwh_per_user_year * h.pue;
        let cost = kwh * self.tariff
            + h.support_usd_per_user_year
            + h.training_usd_per_new_user
            + import_price
                * (h.imported_licence_usd_per_user_year
                    + h.replacement_usd_per_seat / h.equipment_life_years as f64);
        let reach = ((year + 1).saturating_sub(self.policy.start) as f64 / 10.).min(1.);
        let wanted = employed * shared_fraction * reach;
        let gain = |[_, exposure, saving, review, error]: [f64; 5]| {
            exposure * h.availability * (saving - review - error) * wage * a.profits
        };
        let requested = |v: [f64; 5]| if gain(v) >= cost { v[0] * wanted } else { 0. };
        let total = self.policy.tasks.iter().map(|(_, v)| requested(*v)).sum();
        let power = crate::production::fill(h.max_facility_gwh_year * 1e6 / kwh, total);
        for (task, v) in &self.policy.tasks {
            let [_, exposure, saving, review, error] = *v;
            let value = gain(*v);
            let seats = requested(*v);
            let users = seats * power;
            let affected = users * exposure * h.availability;
            let net = affected * (saving - review - error);
            out.push(Task {
                package: "integrated",
                scenario: "reference",
                year,
                task: task.clone(),
                payer: "employer",
                requested: seats,
                gross_usd_seat: value,
                first_year_usd_seat: cost,
                admitted: value >= cost,
                users,
                affected_fte: affected,
                saved_fte: affected * saving,
                review_fte: affected * review,
                error_fte: affected * error,
                net_fte: net,
                lost_entry_roles: (net * a.displacement * 0.35).max(0.),
                cost_m: users * cost / 1e6,
                net_payer_m: users * (value - cost) / 1e6,
                rights: "limited",
                ownership: 1.,
            });
        }
    }
}
