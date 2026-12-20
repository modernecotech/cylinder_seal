//! A local installation and imported kit form one purchase. Credit is
//! non-revolving. An invoice cannot draw more than its imported component.
use serde::{Deserialize, Serialize};

#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(deny_unknown_fields)]
pub struct Terms {
    pub start: u32,
    pub orders_bn: Vec<f64>,
    pub import_share: f64,
    pub line_bn: f64,
    pub cover_months: f64,
}
impl Default for Terms {
    fn default() -> Self {
        // Shared-terminal study's opening contract. These are offers, not results.
        Self {
            start: 2027,
            orders_bn: vec![62., 67., 59.5, 33., 28.5],
            import_share: 0.85,
            line_bn: 212.5,
            cover_months: 10.,
        }
    }
}
impl Terms {
    pub fn validate(&self) -> bool {
        (2027..=2050).contains(&self.start)
            && self.orders_bn.len() <= 2051 - self.start as usize
            && self.orders_bn.iter().all(|n| n.is_finite() && *n >= 0.)
            && self.import_share > 0.
            && self.import_share < 1.
            && self.line_bn.is_finite()
            && self.line_bn >= 0.
            && self.cover_months.is_finite()
            && self.cover_months >= 0.
    }
    pub fn ask(&self, year: u32) -> f64 {
        year.checked_sub(self.start)
            .and_then(|i| self.orders_bn.get(i as usize))
            .copied()
            .unwrap_or(0.)
            / 12.
    }
}
pub struct Resources {
    pub ordinary: f64,
    pub renewal: f64,
    pub kit: f64,
    pub room: f64,
    pub fx: f64,
    pub cash: f64,
    pub cover: f64,
    pub unused: f64,
}
#[derive(Default)]
pub struct Purchase {
    pub ordinary: f64,
    pub industry: f64,
    pub draw: f64,
    pub imported: f64,
}
impl Resources {
    pub fn buy(&self, request: f64, share: f64) -> Purchase {
        let quote = |x: f64| {
            let normal = if self.kit >= 1. {
                self.ordinary
            } else {
                self.ordinary
                    .min(((self.room - x * (1. - share)) / (1. - self.kit)).max(0.))
            };
            let own = (self.fx - normal * self.kit).max(0.);
            let draw = self
                .unused
                .min((x * share - (own - self.cover).max(0.)).max(0.));
            Purchase {
                ordinary: normal,
                industry: x,
                draw,
                imported: x * share,
            }
        };
        let fits = |p: &Purchase| {
            p.imported <= (self.fx - p.ordinary * self.kit).max(0.) + p.draw
                && p.ordinary + p.industry - p.draw <= self.cash
        };
        let keep = self.ordinary.min(self.renewal);
        let mut high = request.min((self.room - keep * (1. - self.kit)).max(0.) / (1. - share));
        let mut low = 0.;
        let full = quote(high);
        if fits(&full) {
            return full;
        }
        // Bisect to the representable precision of the invoice.
        for _ in 0..f64::MANTISSA_DIGITS {
            let mid = (low + high) * 0.5;
            if fits(&quote(mid)) {
                low = mid;
            } else {
                high = mid;
            }
        }
        if low < 1e-10 { quote(0.) } else { quote(low) }
    }
}

#[derive(Serialize)]
pub struct Funding {
    pub year: u32,
    pub month: u32,
    pub opens: u32,
    pub requested_m: f64,
    pub bought_m: f64,
    pub imports_m: f64,
    pub domestic_m: f64,
    pub credit_m: f64,
    pub unused_m: f64,
    pub deferred_m: f64,
    pub ordinary_m: f64,
}

/// Solve I = rate * (confirmed value + I * domestic share) - existing contracts.
/// Where the denominator vanishes there is no finite target. Only paid inputs,
/// free installation capacity and available cash can authorise an order.
pub fn investment_target(value: f64, rate: f64, contracts: f64, kit: f64) -> f64 {
    let need = rate * value - contracts;
    if need <= 0. {
        0.
    } else if rate * (1. - kit) >= 1. {
        f64::INFINITY
    } else {
        need / (1. - rate * (1. - kit))
    }
}

/// Reopen only existing import invoices. All five users draw on the
/// same tooling, and the local part draws on the same spare plant.
/// Units are billions of 2024 USD equivalents per month.
#[derive(Default, Debug, Clone, Copy)]
pub struct Bids {
    pub machines: f64,
    pub factory: f64,
    pub household: f64,
    pub service: f64,
    pub business: f64,
}
/// Permit Iraqi tenders against funded invoices. These switches do not
/// shut existing factories or cancel the buyer's underlying order.
#[derive(Clone, Copy, Debug, Serialize, Deserialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub struct LocalBids {
    pub household: bool,
    pub machines: bool,
    pub service: bool,
    pub factory: bool,
    pub business: bool,
}
impl Default for LocalBids {
    fn default() -> Self {
        Self {
            household: true,
            machines: true,
            service: true,
            factory: true,
            business: true,
        }
    }
}
impl LocalBids {
    pub fn invite(self, invoice: Bids) -> Bids {
        Bids {
            household: if self.household {
                invoice.household
            } else {
                0.
            },
            machines: if self.machines { invoice.machines } else { 0. },
            service: if self.service { invoice.service } else { 0. },
            factory: if self.factory { invoice.factory } else { 0. },
            business: if self.business { invoice.business } else { 0. },
        }
    }
}
impl Bids {
    pub fn total(self) -> f64 {
        self.machines + self.factory + self.household + self.service + self.business
    }
    /// Reserve only actual requests against one shared shop floor. The
    /// residual competition cannot use the same machine or order twice.
    pub fn prioritise(
        mut self,
        qualified: f64,
        idle: f64,
        local: f64,
        households: bool,
        fleet: f64,
    ) -> (Self, f64) {
        if !households && fleet == 0. {
            return (self.clear(qualified, idle, local), 0.);
        }
        let available = qualified.max(0.).min(idle.max(0.) / local);
        let first = if households {
            self.household.min(available)
        } else {
            0.
        };
        let vehicles = fleet.min(self.machines).min((available - first).max(0.));
        self.household -= first;
        self.machines = (self.machines - fleet).max(0.);
        let mut made = self.clear((available - first - vehicles).max(0.), idle, local);
        made.household += first;
        made.machines += vehicles;
        (made, vehicles)
    }
    pub fn clear(self, qualified: f64, idle: f64, local: f64) -> Self {
        let available = qualified.max(0.).min(idle.max(0.) / local);
        let goods = self.machines + self.factory + self.household + self.service;
        let ration = crate::production::fill(available, goods);
        Self {
            machines: self.machines * ration,
            factory: self.factory * ration,
            household: self.household * ration,
            service: self.service * ration,
            business: self.business.min((available - goods * ration).max(0.)),
        }
    }
}

#[derive(Serialize)]
pub struct Sourcing {
    pub year: u32,
    pub month: u32,
    pub source_service_m: f64,
    pub source_qualified_m: f64,
    pub source_spare_m: f64,
    pub source_saved_m: f64,
    pub source_raw_m: f64,
    pub source_advanced_m: f64,
    pub source_delivered_m: f64,
    pub source_machines_orders_m: f64,
    pub source_machines_m: f64,
    pub source_machine_saving_m: f64,
    pub source_household_m: f64,
    pub source_household_saving_m: f64,
    pub source_service_orders_m: f64,
    pub source_household_orders_m: f64,
    pub source_factory_orders_m: f64,
    pub source_business_orders_m: f64,
    pub source_factory_m: f64,
    pub source_business_m: f64,
    pub source_export_saving_m: f64,
    pub source_extra_capital_m: f64,
    pub source_prior_sales_m: f64,
    pub source_factor: f64,
    pub source_service_saving_m: f64,
}
impl From<&crate::engine::Month> for Sourcing {
    fn from(m: &crate::engine::Month) -> Self {
        Self {
            year: m.year,
            month: m.month,
            source_service_m: m.source_service_m,
            source_qualified_m: m.source_qualified_m,
            source_spare_m: m.source_spare_m,
            source_saved_m: m.source_saved_m,
            source_raw_m: m.source_raw_m,
            source_advanced_m: m.source_advanced_m,
            source_delivered_m: m.source_delivered_m,
            source_machines_orders_m: m.source_machines_orders_m,
            source_machines_m: m.source_machines_m,
            source_machine_saving_m: m.source_machine_saving_m,
            source_household_m: m.source_household_m,
            source_household_saving_m: m.source_household_saving_m,
            source_service_orders_m: m.source_service_orders_m,
            source_household_orders_m: m.source_household_orders_m,
            source_factory_orders_m: m.source_factory_orders_m,
            source_business_orders_m: m.source_business_orders_m,
            source_factory_m: m.source_factory_m,
            source_business_m: m.source_business_m,
            source_export_saving_m: m.source_export_saving_m,
            source_extra_capital_m: m.source_extra_capital_m,
            source_prior_sales_m: m.source_prior_sales_m,
            source_factor: m.source_factor,
            source_service_saving_m: m.source_service_saving_m,
        }
    }
}

pub fn audit(book: &crate::engine::Ledger, e: &crate::inputs::Economy) -> anyhow::Result<()> {
    let close = |a: f64, b: f64| (a - b).abs() <= 1e-6 + 1e-12 * b.abs();
    let local = 1. - e.tool_raw_share - e.tool_advanced_share;
    let mut previous = 0.;
    anyhow::ensure!(
        book.sourcing.len() == book.months.len(),
        "missing sourcing records"
    );
    for (m, x) in book.months.iter().zip(&book.sourcing) {
        let orders = [
            (x.source_machines_m, x.source_machines_orders_m),
            (x.source_service_m, x.source_service_orders_m),
            (x.source_household_m, x.source_household_orders_m),
            (x.source_factory_m, x.source_factory_orders_m),
            (x.source_business_m, x.source_business_orders_m),
        ];
        let delivered = orders.iter().map(|p| p.0).sum::<f64>();
        anyhow::ensure!(
            (m.year, m.month) == (x.year, x.month)
                && orders
                    .iter()
                    .all(|(n, ord)| *n >= -1e-7 && *n <= *ord + 1e-6)
                && m.foreign_system_lot_m >= 0.
                && m.foreign_system_lot_m <= m.foreign_system_bid_m + 1e-6
                && m.foreign_system_lot_m + x.source_machines_m
                    <= x.source_machines_orders_m + 1e-6
                && close(x.source_prior_sales_m, previous)
                && close(delivered, x.source_delivered_m)
                && close(
                    x.source_machines_orders_m,
                    m.other_investment_m * m.machinery_share
                )
                && close(
                    x.source_machines_orders_m - x.source_machine_saving_m,
                    m.capital_imports_m + m.local_capital_saving_m
                        - m.programme_machinery_m
                        - book.foreign[((m.year - 2027) * 12 + m.month - 1) as usize]
                            .industrial_imports_m
                )
                && close(delivered * local, x.source_saved_m)
                && close(x.source_raw_m, delivered * e.tool_raw_share)
                && close(x.source_advanced_m, delivered * e.tool_advanced_share)
                && close(
                    x.source_saved_m,
                    x.source_household_saving_m
                        + x.source_export_saving_m
                        + x.source_service_saving_m
                        + x.source_machine_saving_m
                )
                && close(x.source_saved_m, m.source_saved_m)
                && delivered <= x.source_qualified_m + 1e-6
                && x.source_saved_m + x.source_extra_capital_m * (1. - m.machinery_share)
                    <= x.source_spare_m + 1e-6,
            "incorrect import replacement at {}-{:02}",
            m.year,
            m.month
        );
        previous = x.source_saved_m;
    }
    for (y, period) in book
        .years
        .iter()
        .zip(book.sourcing.as_chunks::<12>().0.iter())
    {
        let total = |f: fn(&Sourcing) -> f64| period.iter().map(f).sum::<f64>() / 1e3;
        anyhow::ensure!(
            close(y.source_machines_bn, total(|m| m.source_machines_m))
                && close(
                    y.system_import_lots_bn,
                    book.months.as_chunks::<12>().0[(y.year - 2027) as usize]
                        .iter()
                        .map(|m| m.foreign_system_lot_m)
                        .sum::<f64>()
                        / 1e3
                )
                && (y.pathway & 4 != 0
                    || y.ai_fx_bn + y.robotics_fx_bn
                        <= y.source_machines_orders_bn - y.source_machines_bn + 1e-6)
                && close(
                    y.source_machines_orders_bn,
                    total(|m| m.source_machines_orders_m)
                )
                && close(y.source_factory_bn, total(|m| m.source_factory_m))
                && close(y.source_business_bn, total(|m| m.source_business_m))
                && close(y.source_household_bn, total(|m| m.source_household_m))
                && close(y.source_service_bn, total(|m| m.source_service_m))
                && close(
                    y.investment_bn,
                    y.growth_capital_bn
                        + y.qualification_bn
                        + y.renewal_paid_bn
                        + y.industrial_order_bn
                        + book.months.as_chunks::<12>().0[(y.year - 2027) as usize]
                            .iter()
                            .map(|r| r.programme_capital_m)
                            .sum::<f64>()
                            / 1e3
                ),
            "annual capital or supplier balance failed in {}",
            y.year
        );
    }
    Ok(())
}
