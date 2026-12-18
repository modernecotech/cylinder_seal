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
        if low < 1e-10 {
            Purchase {
                ordinary: self.ordinary,
                ..Default::default()
            }
        } else {
            quote(low)
        }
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
