//! Full-population reporting breakdown of the settled resident wallets.
//! These are accounting allocations, never simulated people or a sample.
//! Published per-person figures are IQD. Aggregates are millions of 2024 USD.
use crate::{
    engine::{Country, Ledger},
    necessities::{LABELS, distribution},
    production::fill,
};
use anyhow::{Result, ensure};
use serde::Serialize;

/// Open-wallet pair from national/iraq/life/__init__.py. Both offers
/// include delivery and delay, last four years and have equal quality.
/// Compare only the voluntary part of a payment already received.
pub fn choose(e: &crate::inputs::Economy, maintenance: f64) -> crate::inputs::WalletChoice {
    use crate::inputs::WalletChoice::*;
    if e.wallet_choice != Compare {
        return e.wallet_choice;
    }
    let local = (100. + 2. + 2. + maintenance) / 4.;
    let landed = (90. * e.imported_price + 2. + 2. + 12.) / 4.;
    if local.min(landed) > 32. {
        Decline
    } else if local < landed {
        Local
    } else if local > landed {
        Foreign
    } else {
        Split
    }
}

#[derive(Serialize, Default)]
pub struct Annual {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub group: &'static str,
    pub people: f64,
    pub income_usd_person: f64,
    pub bill_relief_usd_person: f64,
    pub spending_usd_person: f64,
    pub worker_return_usd_household: f64,
    pub eligible_dividend_usd: f64,
    pub care_cost_iqd: f64,
    pub base_due_iqd: f64,
    pub due_iqd: f64,
    pub opening_m: f64,
    pub balance_m: f64,
    pub received_m: f64,
    pub purchases_m: f64,
    pub guarantee_m: f64,
    pub losses_m: f64,
    pub unmet_m: f64,
    pub months_short: u32,
    pub earnings_m: f64,
    pub dividend_m: f64,
    pub legacy_support_m: f64,
    pub catchup_m: f64,
    pub family_m: f64,
    pub prior_wage_m: f64,
    pub necessities_m: f64,
    pub unmet_essentials_m: f64,
    pub extra_goods_m: f64,
    pub experiences_m: f64,
    pub enterprise_saving_m: f64,
    pub voluntary_saving_m: f64,
    pub rebate_m: f64,
    pub actual_usd_person: f64,
    pub unmet_usd_person: f64,
    pub guaranteed_iqd_month: f64,
    pub zero_earnings_gap_iqd_month: f64,
    pub wallet_iqd_person: f64,
    pub price_index: f64,
    pub real_income_usd: f64,
    pub basket_usd: f64,
    pub cash_after_basket_usd: f64,
    pub rights: &'static str,
    pub ownership: f64,
}
#[derive(Serialize, Default)]
pub struct Statement {
    pub package: &'static str,
    pub scenario: &'static str,
    pub year: u32,
    pub month: u32,
    pub group: &'static str,
    pub people: f64,
    pub opening_iqd: f64,
    pub base_catchup_iqd: f64,
    pub care_catchup_iqd: f64,
    pub salary_catchup_iqd: f64,
    pub pensions_catchup_iqd: f64,
    pub transfers_catchup_iqd: f64,
    pub essential_iqd: f64,
    pub unmet_essential_iqd: f64,
    pub experiences_iqd: f64,
    pub extra_goods_iqd: f64,
    pub voluntary_saving_iqd: f64,
    pub entitlement_iqd: f64,
    pub guaranteed_iqd: f64,
    pub issued_iqd: f64,
    pub current_issue_iqd: f64,
    pub claim_issue_iqd: f64,
    pub family_iqd: f64,
    pub technology_return_iqd: f64,
    pub retail_price: f64,
    pub real_purchase_iqd: f64,
    pub tracked_open_iqd: f64,
    pub tracked_wages_iqd: f64,
    pub tracked_spent_iqd: f64,
    pub tracked_saved_iqd: f64,
    pub ordinary_spent_iqd: f64,
    pub savings_order_iqd: f64,
    pub savings_spent_iqd: f64,
    pub other_income_iqd: f64,
    pub spent_iqd: f64,
    pub closing_iqd: f64,
    pub direct_iqd: f64,
    pub care_cost_iqd: f64,
    pub choice_iqd: f64,
    pub required_iqd: f64,
    pub no_earnings_gap_iqd: f64,
    pub food_rebate_iqd: f64,
    pub unfilled_iqd: f64,
    pub joint_access: Option<f64>,
    pub private_pay_iqd: f64,
    pub linked_credit_iqd: f64,
    pub rights: &'static str,
    pub ownership: f64,
}

fn close(x: f64, y: f64) -> bool {
    (x - y).abs() < 1e-6 + 1e-11 * y.abs()
}

// Separate changes to basic bills from discretionary rebates. Both
// calculations use the same supplier invoices as the household wallets.
#[derive(Default, Debug)]
pub(crate) struct Relief {
    pub energy: f64,
    pub food: f64,
    pub fees: f64,
}
impl Relief {
    pub fn total(&self) -> f64 {
        self.energy + self.food - self.fees
    }
    pub fn invoices<'a>(
        c: &Country,
        firms: impl Iterator<Item = &'a crate::projects::Firm>,
    ) -> Self {
        let mut result = Self::default();
        for r in firms {
            result.add(c.inputs.projects.energy_cost, r);
        }
        result
    }
    pub(crate) fn add(&mut self, energy_cost: f64, r: &crate::projects::Firm) {
        self.energy += (r.saving + r.discharge) * energy_cost * 0.58;
        self.food += r.food_saved_t * 190. / 1e6;
        self.fees += r.fee
            * match r.id {
                "roof" | "water" | "crops" => 0.26,
                "care" => 1.,
                _ => 0.,
            };
    }
}

pub fn post(c: &Country, b: &mut Ledger) -> Result<()> {
    let e = &c.grid.economy;
    let p = &c.inputs.fiscal;
    let shares = distribution(p.reporting_shares, e.care_supplement_share);
    let weighted = |weights: [f64; 4]| {
        let total = shares.iter().zip(weights).map(|(n, w)| n * w).sum::<f64>();
        std::array::from_fn::<_, 4, _>(|i| weights[i] / total)
    };
    let wage = weighted(p.wage_weights);
    let cost = weighted(p.cost_weights);
    let reach = weighted(p.service_weights);
    let mut savings = shares.map(|v| v * p.savings);
    let mut tags = [0.; 4];
    // An aggregate FX sale does not identify a payee. The unlinked balance
    // stays in the national wallet, outside attributed income and pay.
    let mut unlinked = 0.;
    let mut claims = b.claims.iter().peekable();
    ensure!(
        b.households.is_empty() && b.statements.is_empty(),
        "duplicate resident statements"
    );
    for (t, y) in b.years.iter().enumerate() {
        let year = y.year;
        let firms = || b.firms.iter().filter(|f| f.year == year);
        let relief = b.equipment[t].saved_m + Relief::invoices(c, firms()).total();
        let mut groups: [Annual; 4] = std::array::from_fn(|i| {
            let bills = relief * reach[i] / y.residents_m;
            let care = if i == 3 { e.care_cost_iqd } else { 0. };
            Annual {
                year,
                group: LABELS[i],
                package: "integrated",
                scenario: "reference",
                rights: "limited",
                ownership: 1.,
                people: shares[i]
                    * crate::residents::population(p, year, c.inputs.pop[t + 1].total),
                opening_m: savings[i],
                care_cost_iqd: care,
                bill_relief_usd_person: bills,
                spending_usd_person: p.spending_usd * cost[i] - bills + 12. * care / e.iqd_per_usd,
                eligible_dividend_usd: y.programme_dividends_bn * 1e3 / y.residents_m,
                worker_return_usd_household: firms().map(|f| f.worker).sum::<f64>() * reach[i]
                    / b.provision[t * 12].households_m,
                ..Default::default()
            }
        });
        let mut prices = 0.;
        for j in t * 12..(t + 1) * 12 {
            let m = &mut b.months[j];
            let r = &b.treasury[j];
            let w = &b.provision[j];
            let work = &b.work[j];
            let price = m.retail_price;
            prices += price / 12.;
            let month = m.month;
            let mut old = [[0.; 5]; 4];
            while claims
                .peek()
                .is_some_and(|a| (a.year, a.month) == (year, month))
            {
                let a = claims.next().unwrap();
                let i = LABELS.iter().position(|n| *n == a.group).unwrap();
                let k = match a.kind {
                    "base" => 0,
                    "care" => 1,
                    "salary" => 2,
                    "pensions" => 3,
                    "transfers" => 4,
                    _ => anyhow::bail!("unexpected arrears class"),
                };
                old[i][k] += a.paid_m;
            }
            let balance = w.opening_wallet_m;
            let order = m.ordinary_orders_m * price;
            let paid = w.ordinary_spent_m;
            let fraction = if order > 0. { paid / order } else { 0. };
            let draw_rate = if balance > 0. {
                m.savings_orders_m / balance
            } else {
                0.
            };
            let required = b.deliveries[j * 10..(j + 1) * 10]
                .iter()
                .map(|r| r.protected_due_m * price)
                .sum::<f64>();
            let care_total =
                y.residents_m * e.care_supplement_share * e.care_cost_iqd * price / m.rate;
            let cover = fill(m.current_issue_m, required);
            let unlinked_draw = unlinked * draw_rate;
            let unlinked_payment = unlinked_draw * fraction;
            unlinked += m.personal_conversion_m - unlinked_payment;
            m.required_m = required;
            m.living_gap_m = 0.;
            m.unmet_survey_m = 0.;
            // Deduct the part of the savings order left unfilled or rebated.
            m.savings_spent_m = m.savings_orders_m * fraction;
            let mut debit = unlinked_payment;
            let mut income = m.personal_conversion_m;
            let mut issue = 0.;
            let mut cash = 0.;
            let mut request_sum = unlinked_draw;
            let mut spent_tag = 0.;
            for (i, h) in groups.iter_mut().enumerate() {
                if h.people == 0. {
                    continue;
                }
                let share = shares[i];
                let earnings_share = share * wage[i];
                let scale = m.rate * 1e6 / h.people;
                let open = savings[i];
                let [base, care, salary, pensions, transfers] = old[i];
                let earned = work.payroll_m * earnings_share + salary;
                let legacy = (r.pensions_m + r.transfers_m + m.programme_protection_m) * share
                    + pensions
                    + transfers;
                let dividend = (m.programme_dividend_m
                    + m.common_dividend_m
                    + m.technology_return_m
                    + m.resident_distribution_m)
                    * share;
                let cash_in = earned + legacy + dividend;
                let draw = open * draw_rate;
                let declined = m.wallet_declined_m * price * share;
                let request = cash_in * (1. - e.savings_rate) + draw - declined;
                let gross = request * fraction;
                let to_save = cash_in * e.savings_rate + declined;
                let transition = w.transition_m * earnings_share;
                let other = cash_in + transition;
                let due = (required - care_total).max(0.) * share
                    + if i == 3 { care_total.min(required) } else { 0. };
                let current = due * cover;
                let family = m.family_issue_m * share;
                let catchup = base + care;
                let delivered = current + family + catchup;
                let purchases = gross + delivered;
                let received = other + delivered;
                let gap = (due - current).max(0.);

                let relief = if order > 0. {
                    m.food_rebate_m * price * request / order
                } else {
                    0.
                };
                // Commodity rebates reduce the debit. Split the physical
                // volume at its pre-rebate price after the unmet basic order.
                let essentials = (due - e.nominal_choice(price) / scale - relief).max(0.);
                let extras = (gross + relief - gap).max(0.);
                let experiences = extras * e.experience_share;
                let goods = extras - experiences;
                let missed = (essentials - purchases).max(0.);
                h.rebate_m += relief / price;
                let unfilled = (request - gross - relief).max(0.);
                let before = tags[i];
                let tagged = m.tracked_wages_m * earnings_share;

                let returned = respent(before + tagged, open + cash_in, gross);
                tags[i] = before + tagged - returned;
                savings[i] = open + other - gross;
                h.balance_m = savings[i];
                h.received_m += received;
                h.purchases_m += purchases;
                h.guarantee_m += current;
                h.losses_m += gap;
                h.months_short += u32::from(gap > 1e-8);
                h.earnings_m += earned;
                h.dividend_m += dividend;
                h.legacy_support_m += legacy + catchup;
                h.catchup_m += catchup;
                h.family_m += family;
                h.prior_wage_m += salary;
                h.necessities_m += essentials.min(purchases);
                h.unmet_essentials_m += missed;
                h.extra_goods_m += goods;
                h.experiences_m += experiences / price;
                h.voluntary_saving_m += to_save;
                h.enterprise_saving_m += to_save * 0.15;
                let short = (due - open - cash_in - current).max(0.);
                h.unmet_m += short + unfilled;
                m.unmet_survey_m += short;
                m.living_gap_m += gap;
                h.due_iqd = due * scale;
                h.base_due_iqd = (h.due_iqd - h.care_cost_iqd * price).max(0.);
                debit += gross;
                income += other;
                issue += delivered;
                cash += savings[i];
                request_sum += request;
                spent_tag += returned;
                ensure!(
                    savings[i] >= -1e-6 && close(open + received - purchases, savings[i]),
                    "negative or unbalanced wallet {year}-{month} {}",
                    h.group
                );
                b.statements.push(Statement {
                    year,
                    month,
                    package: "integrated",
                    scenario: "reference",
                    rights: "limited",
                    ownership: 1.,
                    people: h.people,
                    group: h.group,
                    opening_iqd: open * scale,
                    base_catchup_iqd: base * scale,
                    care_catchup_iqd: care * scale,
                    salary_catchup_iqd: salary * scale,
                    pensions_catchup_iqd: pensions * scale,
                    transfers_catchup_iqd: transfers * scale,
                    essential_iqd: essentials * scale,
                    unmet_essential_iqd: missed * scale,
                    experiences_iqd: experiences * scale,
                    extra_goods_iqd: goods * scale,
                    voluntary_saving_iqd: to_save * scale,
                    entitlement_iqd: h.due_iqd,
                    guaranteed_iqd: current * scale,
                    issued_iqd: delivered * scale,
                    current_issue_iqd: current * scale,
                    claim_issue_iqd: catchup * scale,
                    family_iqd: family * scale,
                    technology_return_iqd: m.technology_return_m * share * scale,
                    retail_price: price,
                    real_purchase_iqd: purchases * scale / price,
                    tracked_open_iqd: before * scale,
                    tracked_wages_iqd: tagged * scale,
                    tracked_spent_iqd: returned * scale,
                    tracked_saved_iqd: tags[i] * scale,
                    food_rebate_iqd: relief * scale,
                    ordinary_spent_iqd: gross * scale,
                    savings_order_iqd: draw * scale,
                    savings_spent_iqd: draw * fraction * scale,
                    other_income_iqd: other * scale,
                    spent_iqd: purchases * scale,
                    closing_iqd: savings[i] * scale,
                    direct_iqd: m.direct_service_m * share * scale,
                    care_cost_iqd: h.care_cost_iqd,
                    choice_iqd: e.nominal_choice(price),
                    required_iqd: due * scale,
                    no_earnings_gap_iqd: gap * scale,
                    unfilled_iqd: unfilled * scale,
                    private_pay_iqd: work.private_pay_m * earnings_share * scale,
                    ..Default::default()
                });
            }
            m.household_gap_m = m.unmet_survey_m + m.unfilled_orders_m * price;
            for (label, x, z) in [
                (
                    "common provision",
                    m.required_m,
                    m.current_issue_m + m.living_gap_m,
                ),
                ("income", income, w.other_income_m),
                ("tag", spent_tag, m.tracked_spent_m),
                ("issue", issue, m.issued_m),
                ("balance", cash + unlinked, w.closing_wallet_m),
                ("orders", request_sum, order),
                ("spent", debit, paid),
            ] {
                ensure!(
                    close(x, z),
                    "household {label} mismatch {year}-{month} {x} vs {z}"
                );
            }
        }
        for mut h in groups {
            if h.people == 0. {
                continue;
            }
            let per = 1e6 / h.people;
            ensure!(
                close(h.opening_m + h.received_m - h.purchases_m, h.balance_m),
                "annual wallet {year}"
            );
            h.income_usd_person = h.received_m * per;
            h.actual_usd_person = h.purchases_m * per;
            h.unmet_usd_person = h.unmet_m * per;
            h.guaranteed_iqd_month = h.guarantee_m * per * e.iqd_per_usd / 12.;
            h.zero_earnings_gap_iqd_month = h.losses_m * per * e.iqd_per_usd / 12.;
            h.wallet_iqd_person = h.balance_m * per * e.iqd_per_usd;
            h.bill_relief_usd_person += h.rebate_m * per;
            h.basket_usd = (c.inputs.services.annual_basket - h.bill_relief_usd_person) * prices;
            h.price_index = h.basket_usd / c.inputs.services.annual_basket;
            ensure!(h.price_index > 0., "nonpositive basket quote");
            h.real_income_usd = h.income_usd_person / h.price_index;
            h.cash_after_basket_usd = h.income_usd_person - h.basket_usd;
            b.households.push(h);
        }
    }
    ensure!(claims.next().is_none(), "unposted claims");
    Ok(())
}

// Tags are a share of money already in circulation. A household spends only
// out of its own balance. New transition and FX credits arrive after shopping.
fn respent(held: f64, cash: f64, spent: f64) -> f64 {
    if cash > 0. {
        held.min(spent * (held / cash).min(1.))
    } else {
        0.
    }
}
pub struct Holdings {
    shares: [f64; 4],
    pay: [f64; 4],
    savings: [f64; 4],
    tags: [f64; 4],
}
pub struct Month {
    pub payroll: f64,
    pub income: f64,
    pub tagged: f64,
    pub order: f64,
    pub declined: f64,
    pub spent: f64,
    pub draw_rate: f64,
    pub spend: f64,
}
impl Holdings {
    pub fn new(t: &crate::treasury::Terms, e: &crate::inputs::Economy) -> Self {
        let shares = distribution(t.reporting_shares, e.care_supplement_share);
        let mut pay = std::array::from_fn(|i| shares[i] * t.wage_weights[i]);
        let sum = pay.iter().sum::<f64>();
        pay = pay.map(|s| s / sum);
        Self {
            shares,
            pay,
            savings: shares.map(|s| s * t.savings / 1000.),
            tags: [0.; 4],
        }
    }
    /// Insurance closes after the month's purchases. It can finance
    /// next month's orders once the mutual has actually paid it.
    pub fn credit_transition(&mut self, amount: f64) {
        for (wallet, weight) in self.savings.iter_mut().zip(self.pay) {
            *wallet += amount * weight;
        }
    }
    pub fn clear(&mut self, m: Month) -> f64 {
        let mut returned = 0.;
        let ratio = if m.order > 0. { m.spent / m.order } else { 0. };
        for i in 0..4 {
            let incoming = m.payroll * self.pay[i] + (m.income - m.payroll) * self.shares[i];
            let held = self.tags[i] + m.tagged * self.pay[i];
            let paid = ratio
                * (m.spend * incoming + m.draw_rate * self.savings[i]
                    - m.declined * self.shares[i]);
            let cash = self.savings[i] + incoming;
            let amount = respent(held, cash, paid);
            self.savings[i] = cash - paid;
            self.tags[i] = held - amount;
            returned += amount;
        }
        returned
    }
}
