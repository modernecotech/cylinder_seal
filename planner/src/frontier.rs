use crate::engine::*;
use serde::{Deserialize, Serialize};
#[derive(Debug, Clone, Copy, Serialize, Deserialize, PartialEq)]
pub struct Robust {
    pub policy: u32,
    pub weakest_case: u32,
    pub worst_hdi: f64,
    pub mean_hdi: f64,
    pub wider_gaps: u32,
    pub household_bn: f64,
    pub net_fx_bn: f64,
    pub min_fx_bn: f64,
    pub pass: bool,
}
impl Robust {
    pub fn new(s: Score) -> Self {
        Self {
            policy: s.id % POLICIES,
            weakest_case: s.id,
            worst_hdi: s.hdi,
            mean_hdi: s.hdi / STRESSES as f64,
            wider_gaps: s.wider,
            household_bn: s.household_bn,
            net_fx_bn: s.net_fx_bn,
            min_fx_bn: s.min_fx_bn,
            pass: s.feasible(),
        }
    }
    pub fn include(&mut self, s: Score) {
        if s.hdi < self.worst_hdi {
            self.worst_hdi = s.hdi;
            self.weakest_case = s.id;
        }
        self.mean_hdi += s.hdi / STRESSES as f64;
        self.wider_gaps = self.wider_gaps.max(s.wider);
        self.household_bn = self.household_bn.min(s.household_bn);
        self.min_fx_bn = self.min_fx_bn.min(s.min_fx_bn);
        self.net_fx_bn = self.net_fx_bn.min(s.net_fx_bn);
        self.pass &= s.feasible();
    }
    fn dominates(&self, b: &Self) -> bool {
        // Ignore sub-dollar FX roundoff and HDI beyond nine decimal places.
        // Comparison uses rounded values only. Preserve the original metrics.
        let a = [
            self.worst_hdi,
            self.mean_hdi,
            -(self.wider_gaps as f64),
            self.household_bn,
            self.net_fx_bn,
            self.min_fx_bn,
        ];
        let b = [
            b.worst_hdi,
            b.mean_hdi,
            -(b.wider_gaps as f64),
            b.household_bn,
            b.net_fx_bn,
            b.min_fx_bn,
        ];
        let key = |x: f64| (x * 1e9).round();
        let mut better = false;
        for (x, y) in a.into_iter().zip(b) {
            if key(x) < key(y) {
                return false;
            }
            better |= key(x) > key(y);
        }
        better
    }
}
pub fn frontier(rows: &[Robust]) -> Vec<Robust> {
    let mut out: Vec<Robust> = Vec::new();
    for r in rows.iter().filter(|r| r.pass) {
        if out.iter().any(|q| q.dominates(r)) {
            continue;
        }
        out.retain(|q| !r.dominates(q));
        out.push(*r);
    }
    out.sort_by(|a, b| {
        b.worst_hdi
            .total_cmp(&a.worst_hdi)
            .then(a.policy.cmp(&b.policy))
    });
    out
}
