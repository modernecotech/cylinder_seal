//! Read-only planning results. Never post projections to the transaction ledger.
use serde::{Deserialize, Serialize};
use std::collections::HashSet;

#[derive(Debug, Serialize, Deserialize)]
pub struct NationalReport {
    pub schema: String,
    pub kind: String,
    pub currency: String,
    pub cases: Vec<Scenario>,
}
#[derive(Debug, Serialize, Deserialize)]
pub struct Scenario {
    pub id: String,
    pub label: String,
    pub years: Vec<Annual>,
}
#[derive(Debug, Serialize, Deserialize)]
pub struct Annual {
    pub year: u16,
    pub residents_m: f64,
    pub households_m: f64,
    pub household_size: f64,
    pub adequate_homes_stock: f64,
    pub remaining_gap: f64,
    pub new_homes_completed_cumulative: f64,
    pub school_buildings_added_cumulative: f64,
    pub household_bn: f64,
    pub public_bn: f64,
    pub annual_combined_use_per_resident_usd: f64,
    pub annual_real_gdp_bn: f64,
    pub investment_bn: f64,
    pub inventory_bn: f64,
    pub opening_adjustment_bn: f64,
    pub exports_bn: f64,
    pub oil_bn: f64,
    pub imports_bn: f64,
    pub net_exports_bn: f64,
    pub inputs_bn: f64,
    pub fees_bn: f64,
    pub first_shortfall: Option<u16>,
}

impl NationalReport {
    pub fn parse(bytes: &[u8]) -> Result<Self, &'static str> {
        let report: Self =
            serde_json::from_slice(bytes).map_err(|_| "Malformed planning report")?;
        if report.schema != "cylinder-seal/iraq/1"
            || report.kind != "illustrative"
            || report.currency != "2024 USD"
            || report.cases.is_empty()
        {
            return Err("Unknown planning report");
        }
        let mut names = HashSet::new();
        for case in &report.cases {
            if case.id.trim().is_empty()
                || case.label.trim().is_empty()
                || !names.insert(&case.id)
                || case.years.len() != 25
            {
                return Err("Invalid population path");
            }
            let mut shortfall = None;
            for (index, y) in case.years.iter().enumerate() {
                if y.first_shortfall.is_some() && shortfall.is_none() {
                    shortfall = Some(y.year);
                }
                if y.year != 2026 + index as u16 || y.first_shortfall != shortfall || !y.balances()
                {
                    return Err("Unbalanced national year");
                }
            }
        }
        Ok(report)
    }
}

impl Annual {
    fn balances(&self) -> bool {
        let close = |a: f64, b: f64| (a - b).abs() < 0.00001;
        let consumption = self.household_bn + self.public_bn;
        let gdp = consumption
            + self.investment_bn
            + self.inventory_bn
            + self.opening_adjustment_bn
            + self.exports_bn
            + self.oil_bn
            - self.imports_bn;
        self.residents_m > 0.0
            && self.household_size > 0.0
            && [
                self.household_bn,
                self.public_bn,
                self.investment_bn,
                self.adequate_homes_stock,
                self.new_homes_completed_cumulative,
                self.school_buildings_added_cumulative,
                self.exports_bn,
                self.inputs_bn,
                self.fees_bn,
                self.oil_bn,
                self.imports_bn,
                self.remaining_gap,
            ]
            .iter()
            .all(|v| *v >= 0.0)
            && close(self.households_m * self.household_size, self.residents_m)
            && close(
                (self.households_m * 1e6 - self.adequate_homes_stock).max(0.),
                self.remaining_gap,
            )
            && close(
                consumption * 1000. / self.residents_m,
                self.annual_combined_use_per_resident_usd,
            )
            && close(
                self.exports_bn - self.inputs_bn - self.fees_bn,
                self.net_exports_bn,
            )
            && close(gdp, self.annual_real_gdp_bn)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use serde_json::json;
    #[test]
    fn reject_duplicate_population_and_double_counted_investment() {
        let years:Vec<_>=(2026..=2050).map(|year|json!({"year":year,"residents_m":50,"households_m":10,
           "household_size":5,"adequate_homes_stock":9e6,"remaining_gap":1e6,"new_homes_completed_cumulative":100,
           "school_buildings_added_cumulative":20,"household_bn":30,"public_bn":20,"investment_bn":10,
           "annual_combined_use_per_resident_usd":1000,"inventory_bn":0,"opening_adjustment_bn":0,
           "exports_bn":20,"oil_bn":10,"imports_bn":30,"net_exports_bn":14,"inputs_bn":5,"fees_bn":1,"annual_real_gdp_bn":60})).collect();
        let case = json!({"id":"example","label":"Example","years":years});
        let mut doc = json!({"kind":"illustrative","schema":"cylinder-seal/iraq/1","currency":"2024 USD","cases":[case]});
        let parse = |input: &serde_json::Value| NationalReport::parse(input.to_string().as_bytes());
        assert!(parse(&doc).is_ok());
        doc["cases"].as_array_mut().unwrap().push(case);
        assert!(parse(&doc).is_err());
        doc["cases"].as_array_mut().unwrap().pop();
        doc["cases"][0]["years"][1]["annual_real_gdp_bn"] = json!(70);
        assert!(parse(&doc).is_err());
    }
}
