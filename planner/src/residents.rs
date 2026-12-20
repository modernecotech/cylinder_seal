//! Physical orders and household balances. Amounts are in billions of 2024
//! dollar equivalents except for explicit IQD, FX and quantity fields.
use crate::{
    engine::YEARS,
    inputs::{Design, Economy, Essential},
};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};

pub const N: usize = 10;
pub type Mix = [f64; N];
#[derive(Deserialize)]
pub struct Shares {
    pub public_start: [f64; 5],
    pub public_end: [f64; 5],
    pub household_start: Mix,
    pub household_end: Mix,
}
pub struct Requirement {
    pub residents_m: f64,
    pub annual_usd: f64,
    pub direct_m: f64,
    pub price: f64,
}
pub struct Basket {
    preferences: Option<Mix>,
    // One is the existing mix of products. Additional relative weights
    // redirect discretionary purchases after entry, without raising budgets.
    assortment: [Mix; YEARS],
    pub names: [String; N],
    pub start: Mix,
    pub end: Mix,
    pub minimum: Mix,
    pub unit_price: Mix,
    pub units: [String; N],
}
impl Basket {
    pub fn read(design: &Design, lines: Vec<Essential>) -> Result<Self> {
        let start = design.shares.household_start.map(|v| v / 100.);
        let end = design.shares.household_end.map(|v| v / 100.);
        let mut units: [String; N] = Default::default();
        let mut minimum = [0.; N];
        let mut unit_price = [0.; N];
        for line in lines {
            let i = design
                .household_types
                .iter()
                .position(|n| *n == line.category)
                .context("unknown essential")?;
            ensure!(
                minimum[i] == 0. && line.monthly_units > 0. && line.unit_usd_2024 > 0.,
                "invalid physical order"
            );
            ensure!(!line.unit.is_empty(), "missing physical unit");
            units[i] = line.unit;
            minimum[i] = line.monthly_units;
            unit_price[i] = line.unit_usd_2024;
        }
        for shares in [start, end] {
            ensure!(
                valid_mix(&shares) && (0..N).all(|i| minimum[i] == 0. || shares[i] > 0.),
                "invalid protected shares"
            );
        }
        ensure!(minimum.iter().any(|v| *v > 0.), "missing protected orders");
        Ok(Self {
            preferences: None,
            assortment: [[1.; N]; YEARS],
            names: design.household_types.clone(),
            start,
            end,
            minimum,
            unit_price,
            units,
        })
    }
    pub fn apply_preferences(&mut self, e: &Economy) -> Result<()> {
        let mut seen = std::collections::BTreeSet::new();
        for item in &e.portfolio.household_offers {
            let k = self
                .names
                .iter()
                .position(|s| s == &item.category)
                .context("unknown household category")?;
            ensure!(
                !item.name.trim().is_empty()
                    && seen.insert(
                        item.name
                            .split_whitespace()
                            .collect::<Vec<_>>()
                            .join(" ")
                            .to_lowercase()
                    )
                    && !item.unit.trim().is_empty()
                    && item.price_usd.is_finite()
                    && item.price_usd > 0.
                    && item.first_year >= 2027
                    && item.weight.is_finite()
                    && item.weight >= 0.,
                "invalid or duplicate household offer {}",
                item.name
            );
            for year in item.first_year..=2050 {
                let w = &mut self.assortment[(year - 2027) as usize][k];
                *w += item.weight;
                ensure!(w.is_finite(), "non-finite total category weight");
            }
        }
        let weights = &e.portfolio.household_weights;
        if weights.is_empty() {
            return Ok(());
        }
        let mut wants = e.optional_mix.unwrap_or(self.end);
        for (name, &weight) in weights {
            let k = self
                .names
                .iter()
                .position(|n| n == name)
                .with_context(|| format!("unknown household need {name}"))?;
            ensure!(weight >= 0., "negative household weight");
            wants[k] *= weight;
        }
        let sum = wants.iter().sum::<f64>();
        ensure!(
            sum > 0. && sum.is_finite(),
            "household weights need a positive total"
        );
        self.preferences = Some(wants.map(|x| x / sum));
        Ok(())
    }
    pub fn apply_standards(&mut self, e: &Economy) -> Result<()> {
        let Some(rules) = &e.response else {
            return Ok(());
        };
        for v in &rules.standards {
            let i = self
                .names
                .iter()
                .position(|k| k == &v.category)
                .context("unknown household category")?;
            ensure!(
                self.start[i] > 0.
                    && self.end[i] > 0.
                    && !v.unit.trim().is_empty()
                    && (self.units[i].is_empty() || self.units[i] == v.unit),
                "invalid or inconsistent household unit"
            );
            self.units[i] = v.unit.clone();
        }
        Ok(())
    }
    pub fn terms(&self, e: &Economy, year: u32, i: usize) -> (f64, f64) {
        e.response
            .as_ref()
            .and_then(|r| {
                r.standards
                    .iter()
                    .filter(|v| v.category == self.names[i] && v.from <= year)
                    .max_by_key(|v| v.from)
            })
            .map_or((self.minimum[i], self.unit_price[i]), |v| {
                (v.monthly_units, v.unit_usd)
            })
    }
    pub fn plan(
        &self,
        t: usize,
        e: &Economy,
        need: Requirement,
        supply: Mix,
        capacity: f64,
        potential: f64,
    ) -> Orders {
        let residents = need.residents_m;
        let progress = (t + 1) as f64 / YEARS as f64;
        let interpolate =
            |end: Mix| std::array::from_fn(|i| self.start[i] + progress * (end[i] - self.start[i]));
        let basic: Mix = interpolate(self.end);
        let mut wants = interpolate(self.preferences.or(e.optional_mix).unwrap_or(self.end));
        if !e.portfolio.household_offers.is_empty() {
            let mix = self.assortment[t];
            if mix.iter().any(|&w| w != 1.) {
                for (v, w) in wants.iter_mut().zip(mix) {
                    *v *= w;
                }
                let total = wants.iter().sum::<f64>();
                wants = wants.map(|v| v / total);
            }
        }
        // Preserve the reference basket for unmodified rights. A new physical
        // requirement can raise its own line without multiplying all the others.
        let dated = e.response.as_ref().is_some_and(|r| !r.standards.is_empty());
        let year = 2027 + t as u32;
        let floor = (0..N)
            .filter(|&i| {
                self.minimum[i] > 0.
                    && !(dated && self.terms(e, year, i) != (self.minimum[i], self.unit_price[i]))
            })
            .map(|i| self.minimum[i] * self.unit_price[i] / basic[i])
            .fold(0., f64::max);
        // A delivered service can cover part of the basket. It cannot
        // replace food or clothing. The choice component may follow the retail index.
        let choice = e.nominal_choice(need.price) / e.iqd_per_usd / need.price;
        let balance = (e.basic_monthly_usd.unwrap_or(need.annual_usd / 12.)
            - need.direct_m / residents)
            .max(0.);
        let common = (balance + choice).max(floor);
        let supplement = e.care_supplement_share * e.care_cost_iqd / e.iqd_per_usd;
        let mut due = (common + supplement) * residents * 12. / 1000.;
        let mut requested = basic.map(|x| x * due);
        if dated {
            for (i, line) in requested.iter_mut().enumerate() {
                let (qty, price) = self.terms(e, year, i);
                let extra = (qty * price * residents * 12. / 1000. - *line).max(0.);
                due += extra;
                *line += extra;
            }
        }
        let available = supply.map(|s| s * capacity);
        let local: Mix = std::array::from_fn(|i| requested[i].min(available[i]));
        let remaining: Mix = std::array::from_fn(|i| (available[i] - local[i]).max(0.));
        let local_total = local.iter().sum::<f64>();
        let optional: Mix = std::array::from_fn(|i| (wants[i] * potential).min(remaining[i]));
        Orders {
            wants,
            requested,
            local,
            available,
            due,
            local_total,
            optional_total: optional.iter().sum(),
        }
    }
}
pub fn valid_mix(m: &Mix) -> bool {
    m.iter().all(|s| s.is_finite() && *s >= 0.) && (m.iter().sum::<f64>() - 1.).abs() < 1e-9
}
#[derive(Default)]
pub struct Retarget {
    pub forward: Mix,
    pub released: Mix,
    pub supply: Mix,
    pub basic: Mix,
    pub extra: Mix,
}
pub struct Orders {
    pub wants: Mix,
    pub requested: Mix,
    pub local: Mix,
    pub available: Mix,
    pub due: f64,
    pub local_total: f64,
    pub optional_total: f64,
}
impl Orders {
    pub fn wallet(&self, request: f64) -> Mix {
        std::array::from_fn(|i| {
            (self.wants[i] * request).min((self.available[i] - self.local[i]).max(0.))
        })
    }
    /// Protect each domestic line in full even if its FX bill went unpaid.
    /// Wallet purchases and local substitutions already used physical units.
    /// Allocate the remaining shared plant across matching requests only.
    pub fn additional(&self, wallet: Mix, idle: f64, ordered: f64) -> Mix {
        let matched: Mix = std::array::from_fn(|i| {
            let free = (self.available[i] - self.requested[i] - wallet[i]).max(0.);
            free.min(self.wants[i] * ordered)
        });
        let total = matched.iter().sum::<f64>();
        let share = if total > idle {
            idle.max(0.) / total
        } else {
            1.
        };
        matched.map(|v| v * share)
    }
    /// Historical replication only. Offer only residual categories from the quote which backed the
    /// protected order. Later commitments reduce all residual offers first.
    pub fn study_additional(
        &self,
        supply: Mix,
        ready: f64,
        idle: f64,
        ordered: f64,
        paid: f64,
    ) -> Mix {
        if self.local_total * paid + 1e-9 < self.due {
            return [0.; N];
        }
        let residual: Mix =
            std::array::from_fn(|i| (ready * supply[i] - self.local[i] * paid).max(0.));
        let total = residual.iter().sum::<f64>();
        if total <= 0. {
            return [0.; N];
        }
        let scale = (idle.min(ready - self.local_total * paid) / total).clamp(0., 1.);
        std::array::from_fn(|i| (self.wants[i] * ordered).min(residual[i] * scale))
    }
}

#[derive(Default)]
pub struct Shortages {
    pub basic: Mix,
    pub family: Mix,
    pub pressure: f64,
}
impl Shortages {
    pub fn settle(
        &mut self,
        orders: &Orders,
        fill: f64,
        optional: Mix,
        extra: f64,
        family: f64,
        pool: f64,
        replicate_study: bool,
    ) {
        self.pressure = self.pressure.max(if pool > 0. {
            orders.due / pool
        } else {
            f64::INFINITY
        });
        for (i, amount) in optional.into_iter().enumerate() {
            self.basic[i] += (orders.requested[i] - orders.local[i] * fill).max(0.) / 12.;
            if !replicate_study || orders.local_total * fill + 1e-9 >= orders.due {
                self.family[i] += (orders.wants[i] * family - amount * extra).max(0.) / 12.;
            }
        }
    }
    // Paid tooling follows real, unmet orders. Ahead of the next year we
    // can move idle capacity towards the published protected mix.
    pub fn retarget(
        &self,
        t: usize,
        basket: &Basket,
        supply: Mix,
        tooling: f64,
        capacity: f64,
    ) -> Retarget {
        let mut result = Retarget {
            supply,
            ..Default::default()
        };
        if capacity <= 0. || tooling <= 0. {
            return result;
        }
        let mut room = tooling.min(capacity);
        for (claims, funded, eligible) in [
            (self.basic, &mut result.basic, true),
            (self.family, &mut result.extra, t + 1 < YEARS),
        ] {
            let total = claims.iter().sum::<f64>();
            if eligible && total > 1e-9 {
                let used = room.min(total);
                for i in 0..N {
                    funded[i] = used * claims[i] / total;
                    result.supply[i] += used / capacity * (claims[i] / total - supply[i]);
                }
                room -= used;
            }
        }
        if room <= 0. || !self.pressure.is_finite() || t + 1 >= YEARS {
            return result;
        }
        let change: Mix = std::array::from_fn(|i| {
            let current =
                basket.start[i] + (basket.end[i] - basket.start[i]) * (t + 1) as f64 / YEARS as f64;
            (self.pressure * current.max(basket.end[i]) - result.supply[i]) * capacity
        });
        let need = change.iter().map(|a| a.max(0.)).sum::<f64>();
        let spare = change.iter().map(|a| (-a).max(0.)).sum::<f64>();
        let moved = room.min(need).min(spare);
        if moved > 0. {
            for (i, gap) in change.into_iter().enumerate() {
                result.forward[i] = moved * gap.max(0.) / need;
                result.released[i] = moved * (-gap).max(0.) / spare;
                result.supply[i] += (result.forward[i] - result.released[i]) / capacity;
            }
        }
        result
    }
}
#[derive(Serialize)]
pub struct Delivery {
    pub year: u32,
    pub month: u32,
    pub category: String,
    pub people_m: f64,
    pub protected_due_m: f64,
    pub domestic_m: f64,
    pub imported_m: f64,
    pub optional_m: f64,
    pub wallet_local_m: f64,
    pub wallet_imported_m: f64,
    pub required_units: Option<f64>,
    pub domestic_units: Option<f64>,
    pub delivered_units: Option<f64>,
    pub price_index: f64,
    pub issue_iqd_m: f64,
    pub supply_share: f64,
    pub optional_share: f64,
}
/// Subaccounts of the settled discretionary basket, in constant 2024 USD.
/// The base order and protected physical minima never enter the allocation.
#[derive(Serialize)]
pub struct HouseholdSale {
    pub year: u32,
    pub month: u32,
    pub category: String,
    pub product: String,
    pub unit: String,
    pub share: f64,
    pub optional_m: f64,
    pub local_wallet_m: f64,
    pub import_wallet_m: f64,
    pub domestic_units: f64,
    pub domestic_issue_iqd_m: f64,
}
impl Basket {
    pub fn sales(&self, e: &Economy, deliveries: &[Delivery]) -> Result<Vec<HouseholdSale>> {
        if e.portfolio.household_offers.is_empty() {
            return Ok(vec![]);
        }
        let mut rows = Vec::new();
        for (i, d) in deliveries.iter().enumerate() {
            let mut accounted = 0.;
            for item in e
                .portfolio
                .household_offers
                .iter()
                .filter(|p| p.category == d.category && p.first_year <= d.year)
            {
                let share = item.weight / self.assortment[(d.year - 2027) as usize][i % N];
                accounted += share;
                let domestic_units =
                    (d.optional_m + d.wallet_local_m) * share * 1e6 / item.price_usd;
                ensure!(domestic_units.is_finite(), "invalid units in {}", item.name);
                rows.push(HouseholdSale {
                    year: d.year,
                    month: d.month,
                    category: d.category.clone(),
                    product: item.name.clone(),
                    unit: item.unit.clone(),
                    share,
                    optional_m: d.optional_m * share,
                    local_wallet_m: d.wallet_local_m * share,
                    import_wallet_m: d.wallet_imported_m * share,
                    domestic_units,
                    domestic_issue_iqd_m: d.optional_m * share * d.price_index * e.iqd_per_usd,
                });
            }
            ensure!(
                accounted <= 1. + 1e-9,
                "household offers exceed category spending"
            );
        }
        Ok(rows)
    }
}
#[derive(Default)]
pub struct Mutual {
    pub reserve: f64,
    pub outstanding: f64,
}
#[derive(Default, Serialize)]
pub struct Benefit {
    pub people: f64,
    pub opening_rights_m: f64,
    pub rights_paid_m: f64,
    pub rights_outstanding_m: f64,
    pub replaced_m: f64,
    pub loss_m: f64,
    pub offset_m: f64,
    pub floor_gap_m: f64,
    pub target_reserve_m: f64,
    pub assessment_gap_m: f64,
    pub estimated_due_m: f64,
    // The public model opens no private employment or learning registers.
    pub registered_loss_m: f64,
    pub registered_due_m: f64,
    pub registered_paid_m: f64,
    pub linked_residents: u64,
    pub learning_places: u64,
    pub completed: u64,
    pub training_cost_m: f64,
    pub available_m: f64,
    pub taper: f64,
    pub year: u32,
    pub month: u32,
    pub opening_claim_m: f64,
    pub opening_reserve_m: f64,
    pub due_m: f64,
    pub assessment_m: f64,
    pub contribution_m: f64,
    pub paid_m: f64,
    pub prior_paid_m: f64,
    pub closing_reserve_m: f64,
    pub outstanding_m: f64,
}
impl Mutual {
    pub fn assessment(&self, due: f64, e: &Economy) -> f64 {
        (self.outstanding + due + due * e.reserve_cycles - self.reserve).max(0.) * e.collection_rate
    }
    pub fn pay(&mut self, year: u32, month: u32, due: f64, available: f64, e: &Economy) -> Benefit {
        let prior = self.outstanding;
        let opening = self.reserve;
        let call = (prior + due + due * e.reserve_cycles - opening).max(0.);
        let contribution = available.max(0.).min(self.assessment(due, e));
        let paid = (opening + contribution).min(prior + due);
        self.reserve = opening + contribution - paid;
        self.outstanding = prior + due - paid;
        Benefit {
            year,
            month,
            opening_claim_m: prior * 1000.,
            opening_reserve_m: opening * 1000.,
            due_m: due * 1000.,
            assessment_m: call * 1000.,
            contribution_m: contribution * 1000.,
            paid_m: paid * 1000.,
            prior_paid_m: paid.min(prior) * 1000.,
            closing_reserve_m: self.reserve * 1000.,
            outstanding_m: self.outstanding * 1000.,
            available_m: available.max(0.) * 1000.,
            target_reserve_m: due * e.reserve_cycles * 1000.,
            assessment_gap_m: (call - contribution) * 1000.,
            estimated_due_m: due * 1000.,
            taper: e.taper,
            ..Default::default()
        }
    }
}
#[derive(Serialize)]
pub struct PersonalFx {
    pub people: f64,
    pub rate: f64,
    pub linked_wages_usd_m: f64,
    pub linked_transfers_usd_m: f64,
    pub year: u32,
    pub month: u32,
    pub opening_usd_m: f64,
    pub foreign_wage_usd_m: f64,
    pub remittance_usd_m: f64,
    pub requested_usd_m: f64,
    pub sold_usd_m: f64,
    pub converted_iqd_m: f64,
    pub spent_usd_m: f64,
    pub closing_usd_m: f64,
}
pub fn exchange(year: u32, month: u32, people: f64, balance: &mut f64, e: &Economy) -> PersonalFx {
    let opening = *balance;
    let wages = e.foreign_wages_bn / 12.;
    let transfers = e.remittances_bn / 12.;
    let order = e.resident_fx_sales_bn / 12.;
    let sold = order.min(opening + wages + transfers);
    let spent = (e.private_fx_spending_bn / 12.).min((opening + wages + transfers - sold).max(0.));
    *balance = opening + wages + transfers - sold - spent;
    PersonalFx {
        // No linked private register is open in the public national simulation.
        people,
        rate: e.iqd_per_usd,
        linked_wages_usd_m: 0.,
        linked_transfers_usd_m: 0.,
        year,
        month,
        opening_usd_m: opening * 1000.,
        foreign_wage_usd_m: wages * 1000.,
        remittance_usd_m: transfers * 1000.,
        requested_usd_m: order * 1000.,
        sold_usd_m: sold * 1000.,
        converted_iqd_m: sold * e.iqd_per_usd * 1000.,
        spent_usd_m: spent * 1000.,
        closing_usd_m: *balance * 1000.,
    }
}
pub fn next_price(
    price: f64,
    orders: f64,
    delivered: f64,
    used: f64,
    capacity: f64,
    e: &Economy,
) -> f64 {
    let rationed = if orders > 0. {
        (orders - delivered).max(0.) / orders
    } else {
        0.
    };
    let utilisation = if capacity > 0. { used / capacity } else { 0. };
    price
        * libm::exp(
            e.price_response * (utilisation - e.normal_use + rationed)
                - e.price_reversion * libm::log(price),
        )
}

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Local {
    pub price: f64,
    pub access: f64,
    pub wait_days: f64,
    pub agreed_days: f64,
    pub quality: bool,
}
impl Local {
    pub fn validate(&self) -> bool {
        self.price > 0.
            && self.price.is_finite()
            && (0.0..=1.).contains(&self.access)
            && self.wait_days >= 0.
            && self.agreed_days >= 0.
            && self.wait_days.is_finite()
            && self.agreed_days.is_finite()
    }
}
#[derive(Serialize)]
pub struct Regional {
    pub census_people: f64,
    pub common_iqd: f64,
    pub common_coverage: f64,
    pub delivered_real_iqd: f64,
    pub reference_real_iqd: f64,
    pub local_evidence: &'static str,
    pub financial_coverage: bool,
    pub physical_access: &'static str,
    pub year: u32,
    pub month: u32,
    pub area: String,
    pub people: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
    pub local_price: f64,
    pub need_iqd: f64,
    pub service_real_iqd: f64,
    pub coverage: f64,
    pub gap_iqd: f64,
    // Model coefficient used to value the service. Evidence is nullable
    // even when the national case assumes the full provision is usable.
    pub service_access: f64,
    pub reported_access: Option<f64>,
    pub quality: Option<bool>,
    pub wait_days: Option<f64>,
    pub agreed_days: Option<f64>,
}
pub fn regions(country: &crate::engine::Country, book: &mut crate::engine::Ledger) {
    let total = country.areas.iter().map(|a| a.residents).sum::<f64>();
    let e = &country.grid.economy;
    book.basket_real_iqd = e
        .basic_monthly_usd
        .unwrap_or(country.inputs.services.annual_basket / 12.)
        * e.iqd_per_usd;
    for ((m, lines), payment) in book
        .months
        .iter()
        .zip(book.deliveries.as_chunks::<N>().0)
        .zip(&book.benefits)
    {
        let y = &book.years[(m.year - 2027) as usize];
        let direct = m.direct_service_m * m.rate / y.residents_m;
        let due = (lines.iter().map(|d| d.protected_due_m).sum::<f64>() * m.rate / y.residents_m
            - e.care_cost_iqd * e.care_supplement_share)
            .max(0.);
        let short = lines
            .iter()
            .any(|l| l.domestic_m + 1e-6 < l.protected_due_m);
        let previous = book.regions.len().checked_sub(country.areas.len());
        for (idx, a) in country.areas.iter().enumerate() {
            let loc = e.local.get(&a.id).or_else(|| e.local.get("Iraq"));
            let access = loc.map(|l| {
                if l.quality && l.wait_days <= l.agreed_days {
                    l.access
                } else {
                    0.
                }
            });
            let price = m.retail_price * loc.map_or(1., |l| l.price);
            let cost = (due + direct) * price;
            let services = direct * access.unwrap_or(1.);
            let delivered = m.base_iqd + services * price;
            let real = delivered / price;
            let released = if m.month == 1 { y.released_fte_m } else { 0. };
            let reference = if let Some(prev) = previous.filter(|_| y.exposed_fte_m > 0.) {
                let prior = &book.regions[prev + idx];
                let continuing = y.exposed_fte_m - released;
                (prior.reference_real_iqd * continuing + prior.delivered_real_iqd * released)
                    / y.exposed_fte_m
            } else {
                real
            };
            let financial_coverage = cost - delivered < 1e-5 && !short && m.basic == 1;
            book.regions.push(Regional {
                census_people: a.residents,
                common_iqd: m.base_iqd + m.dividend_iqd,
                common_coverage: if cost > 0. {
                    (delivered / cost).min(1.)
                } else {
                    1.
                },
                delivered_real_iqd: real,
                reference_real_iqd: reference,
                local_evidence: if loc.is_some() { "scenario" } else { "unknown" },
                financial_coverage,
                physical_access: if financial_coverage {
                    "unverified"
                } else {
                    "short"
                },
                year: payment.year,
                month: payment.month,
                area: a.id.clone(),
                people: y.residents_m * 1e6 * a.residents / total,
                base_iqd: m.base_iqd,
                dividend_iqd: m.dividend_iqd,
                local_price: price,
                need_iqd: cost,
                service_real_iqd: services,
                coverage: if cost > 0. {
                    (delivered / cost).min(1.)
                } else {
                    1.
                },
                gap_iqd: (cost - delivered).max(0.),
                service_access: access.unwrap_or(1.),
                reported_access: access,
                quality: loc.map(|l| l.quality),
                wait_days: loc.map(|l| l.wait_days),
                agreed_days: loc.map(|l| l.agreed_days),
            });
        }
        let regions = &book.regions[book.regions.len() - country.areas.len()..];
        let people = y.residents_m * 1e6;
        let i = book.provision.len();
        let jobs = &book.work[i];
        let terms = &country.inputs.fiscal;
        let children = people * age_share(m.year, terms.child_share, [0.329, 0.301, 0.274]);
        let older = people * age_share(m.year, terms.older_share, [0.040, 0.057, 0.074]);
        let working_age = people - children - older;
        let size = crate::construction::size(&country.inputs, e, (m.year - 2026) as usize);
        let households_m = y.residents_m / size;
        let short_people = regions
            .iter()
            .filter(|r| !r.financial_coverage)
            .map(|r| r.people)
            .sum();
        let basic = m.base_iqd * y.residents_m / m.rate;
        let common = basic + m.dividend_paid_m;
        let spent = (m.wallet_local_m + m.wallet_imported_m) * m.retail_price;
        book.provision.push(Provision {
            year: m.year,
            month: m.month,
            people,
            base_iqd: m.base_iqd,
            dividend_iqd: m.dividend_iqd,
            common_iqd: m.base_iqd + m.dividend_iqd,
            basic_m: basic,
            care_m: (m.current_issue_m - basic).max(0.),
            dividend_m: m.dividend_paid_m,
            common_m: common,
            children,
            working_age,
            older,
            households_m,
            mean_household_iqd: common * m.rate / households_m,
            child_common_m: common * children / people,
            working_age_common_m: common * working_age / people,
            older_common_m: common * older / people,
            net_hours_share: if jobs.work_h > 0. {
                (jobs.saved_h - jobs.operation_h).max(0.) / jobs.work_h
            } else {
                0.
            },
            elective_m: m.family_issue_m,
            catchup_m: m.claim_issue_m,
            settled_orders_m: m.issued_m,
            national_price: m.retail_price,
            service_real_iqd: direct,
            basic_gap_m: regions.iter().map(|a| a.gap_iqd * a.people).sum::<f64>() / m.rate / 1e6,
            improvement_iqd: regions
                .iter()
                .map(|a| {
                    (a.delivered_real_iqd - a.reference_real_iqd).max(0.) * a.local_price * a.people
                })
                .sum::<f64>()
                / people,
            // All household ownership and technology receipts. The equal cash
            // dividend above is only one component of this reconciliation.
            distribution_m: m.programme_dividend_m
                + m.common_dividend_m
                + m.technology_return_m
                + m.resident_distribution_m,
            // Only a traced food processing margin can enter this subset.
            gain_dividend_m: m.gain_dividend_paid_m,
            opening_wallet_m: m.opening_wallet_m,
            other_income_m: jobs.private_pay_m
                + book.treasury[i].household_m()
                + m.programme_protection_m
                + m.programme_dividend_m
                + m.common_dividend_m
                + m.technology_return_m
                + m.personal_conversion_m
                + payment.paid_m
                + m.resident_distribution_m,
            ordinary_spent_m: spent,
            closing_wallet_m: m.savings_m,
            transition_m: payment.paid_m,
            conversion_m: m.personal_conversion_m,
            payroll_m: jobs.payroll_m,
            missing_goods: crate::necessities::post(country, m, lines, &mut book.necessities),
            short_people,
            financial_coverage: short_people == 0.,
            worst_coverage: regions.iter().map(|a| a.coverage).fold(1., f64::min),
            physical_access: if short_people > 0. {
                "short"
            } else {
                "unverified"
            },
        });
    }
}

pub fn reconcile(book: &crate::engine::Ledger, e: &Economy) -> Result<()> {
    let count = 12 * YEARS;
    ensure!(
        book.deliveries.len() == count * N
            && book.benefits.len() == count
            && book.personal_fx.len() == count
            && book.regions.len() == count * 18
            && book.work.len() == count
            && book.provision.len() == count,
        "incomplete resident accounts"
    );
    let mut previous_fte = 0.;
    let mut exposed = 0.;
    let mut insured = 0.;
    let mut reserve = 0.;
    let mut pending = 0.;
    let mut held = e.opening_private_fx_bn * 1000.;
    let mut price = 1.;
    let eq = |a: f64, b: f64| (a - b).abs() < 1e-6 + 1e-12 * b.abs();
    for (i, m) in book.months.iter().enumerate() {
        let goods = &book.deliveries[i * N..(i + 1) * N];
        let sum = |f: fn(&Delivery) -> f64| goods.iter().map(f).sum::<f64>();
        let b = &book.benefits[i];
        let fx = &book.personal_fx[i];
        let areas = &book.regions[i * 18..(i + 1) * 18];
        let work = &book.work[i];
        let share = &book.provision[i];
        let paid = &book.treasury[i];
        let pair = (m.year, m.month);
        let covered = if exposed > 0. {
            work.care_transfer_fte * insured * m.retail_price / exposed
        } else {
            0.
        };
        let remaining = if work.insured_real_m > 0. {
            (1. - covered / (work.insured_real_m * m.retail_price)).clamp(0., 1.)
        } else {
            1.
        };
        let carried = if exposed > 0. {
            insured * (exposed - work.returning_fte) / exposed
        } else {
            0.
        };
        ensure!(
            pair == (work.year, work.month)
                && eq(work.private_pay_m, m.private_earnings_m)
                && eq(work.public_pay_m, paid.salary_m)
                && eq(work.payroll_m, work.private_pay_m + work.public_pay_m)
                && eq(work.paid_h, work.paid_fte * work.full_time_month_h)
                && eq(work.paid_fte, work.private_paid_fte + work.public_paid_fte)
                && eq(work.care_posts_fte, m.care_posts_fte)
                && eq(work.prior_paid_fte, previous_fte)
                && eq(work.opening_exposed_fte, exposed)
                && work.released_fte <= previous_fte + 1e-6
                && work.returning_fte <= exposed + 1e-6
                && eq(
                    exposed + work.released_fte - work.returning_fte,
                    work.exposed_fte
                )
                && eq(carried + work.new_lost_real_m, work.insured_real_m)
                && eq(work.care_transfer_fte, m.care_transfer_fte)
                && work.care_transfer_fte <= exposed - work.returning_fte + 1e-6
                && eq(b.replaced_m, covered)
                && eq(
                    b.loss_m + b.replaced_m,
                    work.insured_real_m * m.retail_price
                )
                && eq(
                    b.offset_m,
                    remaining * share.improvement_iqd * work.exposed_fte / m.rate / 1e6
                )
                && eq(
                    b.floor_gap_m,
                    remaining * share.basic_gap_m * work.exposed_fte / share.people
                ),
            "unreconciled payroll or insurance entitlement at {}-{:02}",
            m.year,
            m.month
        );
        previous_fte = work.private_paid_fte;
        exposed = work.exposed_fte;
        insured = work.insured_real_m;
        ensure!(
            pair == (share.year, share.month)
                && eq(
                    share.people,
                    share.children + share.working_age + share.older
                )
                && eq(share.basic_m + share.care_m, m.current_issue_m)
                && eq(share.common_m, share.basic_m + m.dividend_paid_m)
                && eq(
                    share.common_m,
                    share.child_common_m + share.working_age_common_m + share.older_common_m
                )
                && eq(
                    share.common_iqd,
                    share.common_m * m.rate * 1e6 / share.people
                )
                && eq(
                    share.ordinary_spent_m,
                    (m.ordinary_filled_m - m.food_rebate_m) * m.retail_price
                )
                && eq(
                    share.opening_wallet_m + share.other_income_m - share.ordinary_spent_m,
                    share.closing_wallet_m
                )
                && eq(share.transition_m, b.paid_m)
                && eq(share.conversion_m, fx.sold_usd_m)
                && eq(share.payroll_m, work.payroll_m),
            "unreconciled common share or resident wallet at {}-{:02}",
            m.year,
            m.month
        );
        ensure!(
            goods.iter().all(|r| (r.year, r.month) == (m.year, m.month)
                && r.domestic_m + r.imported_m <= r.protected_due_m + 1e-6
                && eq(
                    r.issue_iqd_m,
                    (r.domestic_m + r.optional_m) * r.price_index * m.rate
                )
                && (m.basic == 0
                    || r.required_units
                        .is_none_or(|v| r.delivered_units.is_some_and(|u| u + 1e-7 >= v))))
                && eq(sum(|d| d.issue_iqd_m) / m.rate, m.issued_m)
                && eq(sum(|d| d.domestic_m), m.domestic_order_m)
                && eq(sum(|d| d.imported_m), m.imported_order_m)
                && eq(sum(|d| d.wallet_local_m), m.wallet_local_m)
                && eq(sum(|d| d.wallet_imported_m), m.wallet_imported_m)
                && eq(sum(|d| d.supply_share), 1.)
                && eq(sum(|d| d.optional_share), 1.)
                && eq(price, m.retail_price)
                && m.next_price > 0.
                && m.next_price.is_finite(),
            "household allocation failed in month {}",
            i + 1
        );
        price = m.next_price;
        ensure!(
            eq(
                areas.iter().map(|r| r.people).sum(),
                book.years[i / 12].residents_m * 1e6
            ) && areas.iter().all(|a| a.base_iqd == m.base_iqd
                && a.dividend_iqd == m.dividend_iqd
                && (a.year, a.month) == (m.year, m.month)),
            "regional entitlement mismatch in month {}",
            i + 1
        );
        ensure!(
            b.contribution_m <= b.available_m + 1e-7
                && eq(b.available_m, m.worker_liquidity_m)
                && eq(b.opening_claim_m, pending)
                && eq(b.opening_reserve_m, reserve)
                && eq(
                    b.opening_reserve_m + b.contribution_m - b.paid_m,
                    b.closing_reserve_m
                )
                && eq(b.opening_claim_m + b.due_m - b.paid_m, b.outstanding_m)
                && eq(b.prior_paid_m, b.paid_m.min(pending)),
            "insurance imbalance in month {}",
            i + 1
        );
        reserve = b.closing_reserve_m;
        pending = b.outstanding_m;
        ensure!(
            eq(fx.opening_usd_m, held)
                && eq(
                    held + fx.foreign_wage_usd_m + fx.remittance_usd_m
                        - fx.sold_usd_m
                        - fx.spent_usd_m,
                    fx.closing_usd_m
                )
                && fx.closing_usd_m >= -1e-7
                && eq(fx.sold_usd_m, m.personal_conversion_m)
                && eq(fx.sold_usd_m * m.rate, fx.converted_iqd_m),
            "private FX imbalance in month {}",
            i + 1
        );
        held = fx.closing_usd_m;
    }
    Ok(())
}

#[derive(Serialize)]
pub struct Work {
    pub year: u32,
    pub month: u32,
    pub people: f64,
    pub conventional_fte: f64,
    pub public_offered_fte: f64,
    pub public_paid_fte: f64,
    pub public_retained_fte: f64,
    pub private_accepted_fte: f64,
    pub private_paid_fte: f64,
    pub declined_fte: f64,
    pub paid_fte: f64,
    pub paid_h: f64,
    pub full_time_month_h: f64,
    pub price: f64,
    pub work_h: f64,
    pub saved_h: f64,
    pub operation_h: f64,
    pub reassigned_h: f64,
    pub prior_paid_fte: f64,
    pub opening_exposed_fte: f64,
    pub released_fte: f64,
    pub returning_fte: f64,
    pub exposed_fte: f64,
    pub new_lost_real_m: f64,
    pub insured_real_m: f64,
    pub private_pay_m: f64,
    pub public_pay_m: f64,
    pub payroll_m: f64,
    pub salary_arrears_m: f64,
    pub salary_repaid_m: f64,
    pub pensions_m: f64,
    pub pension_arrears_m: f64,
    pub private_pay_gap_m: f64,
    pub care_posts_fte: f64,
    pub care_transfer_fte: f64,
}
#[derive(Serialize)]
pub struct Provision {
    pub year: u32,
    pub month: u32,
    pub people: f64,
    pub base_iqd: f64,
    pub dividend_iqd: f64,
    pub common_iqd: f64,
    pub basic_m: f64,
    pub care_m: f64,
    pub dividend_m: f64,
    pub common_m: f64,
    pub children: f64,
    pub working_age: f64,
    pub older: f64,
    pub households_m: f64,
    pub mean_household_iqd: f64,
    pub child_common_m: f64,
    pub working_age_common_m: f64,
    pub older_common_m: f64,
    pub net_hours_share: f64,
    pub elective_m: f64,
    pub catchup_m: f64,
    pub settled_orders_m: f64,
    pub national_price: f64,
    pub service_real_iqd: f64,
    pub basic_gap_m: f64,
    pub improvement_iqd: f64,
    pub distribution_m: f64,
    pub gain_dividend_m: f64,
    pub opening_wallet_m: f64,
    pub other_income_m: f64,
    pub ordinary_spent_m: f64,
    pub closing_wallet_m: f64,
    pub transition_m: f64,
    pub conversion_m: f64,
    pub payroll_m: f64,
    pub short_people: f64,
    pub worst_coverage: f64,
    pub missing_goods: usize,
    pub financial_coverage: bool,
    pub physical_access: &'static str,
}
/// Compensate additions when combining accounts with different scales.
pub(crate) fn accurate_sum(xs: impl IntoIterator<Item = f64>) -> f64 {
    let (mut sum, mut correction) = (0_f64, 0.);
    for x in xs {
        let next = sum + x;
        correction += if sum.abs() >= x.abs() {
            (sum - next) + x
        } else {
            (x - next) + sum
        };
        sum = next;
    }
    sum + correction
}
/// Retain fractional persons when allocating the three national age shares.
pub(crate) fn population(terms: &crate::treasury::Terms, year: u32, total: f64) -> f64 {
    let child = age_share(year, terms.child_share, [0.329, 0.301, 0.274]);
    let older = age_share(year, terms.older_share, [0.040, 0.057, 0.074]);
    accurate_sum([total * child, total * (1. - child - older), total * older])
}
pub fn age_share(year: u32, start: f64, [a, b, c]: [f64; 3]) -> f64 {
    let t = year - 2026;
    match t {
        0..=4 => start + (a - start) * t as f64 / 4.,
        5..=14 => a + (b - a) * ((t - 4) as f64 / 10.),
        _ => b + (c - b) * ((t - 14) as f64 / 10.),
    }
}
/// Real common provision in force before an earnings loss. The region
/// mix is fixed by the census. Neither elective orders nor a future
/// dividend can retire a claim against today's loss.
#[derive(Default)]
pub struct Benchmark {
    prior: [f64; 18],
    reference: [f64; 18],
    active: bool,
}
impl Benchmark {
    pub fn release(&mut self, exposed: f64, new: f64) {
        self.active = exposed > 0.;
        if self.active && new > 0. {
            for (base, prev) in self.reference.iter_mut().zip(self.prior) {
                *base = (*base * (exposed - new) + new * prev) / exposed;
            }
        }
    }
    pub fn value(
        &mut self,
        country: &crate::engine::Country,
        base: f64,
        due: f64,
        direct: f64,
        price: f64,
    ) -> (f64, f64) {
        let e = &country.grid.economy;
        let mut result = (0., 0.);
        let national = e.local.is_empty();
        for (i, a) in country.areas.iter().enumerate() {
            let loc = e.local.get(&a.id).or_else(|| e.local.get("Iraq"));
            let quote = price * loc.map_or(1., |r| r.price);
            let access = loc.map_or(1., |r| {
                if r.quality && r.wait_days <= r.agreed_days {
                    r.access
                } else {
                    0.
                }
            });
            let delivered = base + direct * access * quote;
            let real = delivered / quote;
            self.prior[i] = real;
            if !self.active {
                self.reference[i] = real;
            }
            let weight = if national {
                1.
            } else {
                a.residents / country.inputs.fiscal.census
            };
            result.0 += weight * (real - self.reference[i]).max(0.) * quote;
            result.1 += weight * ((due + direct) * quote - delivered).max(0.);
            if national {
                break;
            }
        }
        result
    }
}
