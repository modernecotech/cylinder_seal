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
    pub names: [String; N],
    pub start: Mix,
    pub end: Mix,
    pub minimum: Mix,
    pub unit_price: Mix,
}
impl Basket {
    pub fn read(design: &Design, lines: Vec<Essential>) -> Result<Self> {
        let start = design.shares.household_start.map(|v| v / 100.);
        let end = design.shares.household_end.map(|v| v / 100.);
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
            names: design.household_types.clone(),
            start,
            end,
            minimum,
            unit_price,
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
        let wants = interpolate(e.optional_mix.unwrap_or(self.end));
        let floor = (0..N)
            .filter(|&i| self.minimum[i] > 0.)
            .map(|i| self.minimum[i] * self.unit_price[i] / basic[i])
            .fold(0., f64::max);
        // A delivered service can cover part of the basket. It cannot
        // replace food or clothing. Choice is a fixed nominal entitlement.
        let choice = e.choice_iqd / e.iqd_per_usd / need.price;
        let balance = (e.basic_monthly_usd.unwrap_or(need.annual_usd / 12.)
            - need.direct_m / residents)
            .max(0.);
        let common = (balance + choice).max(floor);
        let supplement = e.care_supplement_share * e.care_cost_iqd / e.iqd_per_usd;
        let due = (common + supplement) * residents * 12. / 1000.;
        let requested = basic.map(|x| x * due);
        let available = supply.map(|s| s * capacity);
        let local: Mix = std::array::from_fn(|i| requested[i].min(available[i]));
        let remaining: Mix = std::array::from_fn(|i| (available[i] - local[i]).max(0.));
        let local_total = local.iter().sum::<f64>();
        let optional: Mix = std::array::from_fn(|i| (wants[i] * potential).min(remaining[i]));
        Orders {
            wants,
            requested,
            local,
            optional,
            available,
            due,
            local_total,
            optional_total: optional.iter().sum(),
            potential,
        }
    }
}
pub fn valid_mix(m: &Mix) -> bool {
    m.iter().all(|s| s.is_finite() && *s >= 0.) && (m.iter().sum::<f64>() - 1.).abs() < 1e-9
}
pub struct Orders {
    pub wants: Mix,
    pub requested: Mix,
    pub local: Mix,
    pub available: Mix,
    pub optional: Mix,
    pub due: f64,
    pub local_total: f64,
    pub optional_total: f64,
    pub potential: f64,
}
impl Orders {
    pub fn wallet(&self, request: f64) -> Mix {
        std::array::from_fn(|i| {
            (self.wants[i] * request)
                .min((self.available[i] - self.local[i] - self.optional[i]).max(0.))
        })
    }
    // Retool only with paid installations. A switch of product does not grow total capacity.
    pub fn retarget(
        &self,
        supply: Mix,
        tooling: f64,
        capacity: f64,
        wallet: f64,
        bought: Mix,
    ) -> Mix {
        if capacity <= 0. || tooling <= 0. {
            return supply;
        }
        let basic: Mix = std::array::from_fn(|i| (self.requested[i] - self.local[i]).max(0.));
        let discretionary: Mix = std::array::from_fn(|i| {
            (self.wants[i] * (self.potential + wallet) - self.optional[i] - bought[i]).max(0.)
        });
        let mut next = supply;
        let mut room = tooling.min(capacity);
        for claims in [basic, discretionary] {
            let total = claims.iter().sum::<f64>();
            if total > 0. {
                let used = room.min(total);
                for i in 0..N {
                    next[i] += used / capacity * (claims[i] / total - supply[i]);
                }
                room -= used;
            }
        }
        next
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
    pub fn pay(&mut self, year: u32, month: u32, due: f64, available: f64, e: &Economy) -> Benefit {
        let prior = self.outstanding;
        let opening = self.reserve;
        let call = (prior + due + due * e.reserve_cycles - opening).max(0.);
        let contribution = available.max(0.).min(call * e.collection_rate);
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
        * (e.price_response * (utilisation - e.normal_use + rationed)
            - e.price_reversion * price.ln())
        .exp()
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
    pub service_access: Option<f64>,
    pub quality: Option<bool>,
    pub wait_days: Option<f64>,
    pub agreed_days: Option<f64>,
}
pub fn regions(country: &crate::engine::Country, book: &mut crate::engine::Ledger) {
    let total = country.areas.iter().map(|a| a.residents).sum::<f64>();
    let e = &country.grid.economy;
    for ((m, lines), payment) in book
        .months
        .iter()
        .zip(book.deliveries.as_chunks::<N>().0)
        .zip(&book.benefits)
    {
        let y = &book.years[(m.year - 2027) as usize];
        let direct = m.direct_service_m * m.rate / y.residents_m;
        let due = lines.iter().map(|d| d.protected_due_m).sum::<f64>() * m.rate / y.residents_m;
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
                service_access: access,
                quality: loc.map(|l| l.quality),
                wait_days: loc.map(|l| l.wait_days),
                agreed_days: loc.map(|l| l.agreed_days),
            });
        }
    }
}

pub fn reconcile(book: &crate::engine::Ledger, e: &Economy) -> Result<()> {
    let count = 12 * YEARS;
    ensure!(
        book.deliveries.len() == count * N
            && book.benefits.len() == count
            && book.personal_fx.len() == count
            && book.regions.len() == count * 18,
        "incomplete resident accounts"
    );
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
            eq(b.opening_claim_m, pending)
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
