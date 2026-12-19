//! New generating plant only. Existing generation is metered in utilities.
//! Local and imported capital draw on the same settled invoices as machinery.
use crate::{
    data,
    engine::{Country, Ledger, YEARS},
    inputs::Economy,
};
use anyhow::{Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;

/// External project commitments authorise work. National budgets still pay
/// each instalment and provide operating labour, cooling and maintenance.
#[derive(Clone, Debug, PartialEq, Serialize, Deserialize)]
#[serde(deny_unknown_fields)]
pub struct Project {
    pub id: String,
    pub site: String,
    pub funding_ref: String,
    pub connection_ref: String,
    pub funded_year: u32,
    pub connection_year: u32,
    pub mw: f64,
    pub local_m: f64,
    pub imports_m: f64,
    pub installation_h: f64,
    pub build_gwh: f64,
    pub build_mm3: f64,
    pub annual_upkeep_m: f64,
    pub annual_operating_h: f64,
    pub annual_cooling_mm3: f64,
}
impl Project {
    pub fn validate(&self) -> Result<()> {
        ensure!(
            !self.id.trim().is_empty()
                && !self.site.trim().is_empty()
                && self.funded_year > 0
                && self.connection_year >= 2029
                && [
                    self.mw,
                    self.local_m,
                    self.imports_m,
                    self.installation_h,
                    self.build_gwh,
                    self.build_mm3,
                    self.annual_upkeep_m,
                    self.annual_operating_h,
                    self.annual_cooling_mm3
                ]
                .iter()
                .all(|n| n.is_finite() && *n >= 0.),
            "invalid power project {}",
            self.id
        );
        Ok(())
    }
    pub fn authorised(&self, year: u32, p: &Terms, e: &Economy) -> f64 {
        if self.connection_year != year + 2
            || self.funded_year > year
            || self.funding_ref.trim().is_empty()
            || self.connection_ref.trim().is_empty()
        {
            return 0.;
        }
        let build = Budget {
            local_m: self.local_m,
            imports_m: self.imports_m,
            hours: self.installation_h,
            gwh: self.build_gwh,
            mm3: self.build_mm3,
        };
        let operating = p.operation(e);
        let upkeep = Budget {
            local_m: self.annual_upkeep_m,
            hours: self.annual_operating_h,
            mm3: self.annual_cooling_mm3,
            ..Default::default()
        };
        upkeep.units(
            Budget {
                local_m: operating.money(),
                imports_m: 0.,
                ..operating
            },
            build.units(p.quote(e), self.mw),
        )
    }
}
#[derive(Deserialize)]
struct Source {
    grid: Plant,
    closure_share: f64,
    pumping_kwh_m3: f64,
    treatment_kwh_m3: f64,
}
#[derive(Deserialize)]
struct Plant {
    stages: [f64; 2],
    life: usize,
    build_m: f64,
    build_import: f64,
    build_hours: f64,
    build_gwh: f64,
    build_mm3: f64,
    upkeep_m: f64,
    upkeep_import: f64,
    hours: f64,
    capacity_factor: f64,
    auxiliary: f64,
    network_loss: f64,
    water_m3_mwh: f64,
    consumed_share: f64,
    storage_mwh: f64,
    cycles: f64,
    roundtrip: f64,
    direct_share: f64,
}
pub struct Terms {
    p: Plant,
    autonomy: f64,
    closure: f64,
    gross: f64,
    internal: f64,
    charge: f64,
    discharge: f64,
    curtailed: f64,
    loss: f64,
    net: f64,
    water: f64,
}
#[derive(Default, Clone, Copy)]
pub struct Budget {
    pub local_m: f64,
    pub imports_m: f64,
    pub hours: f64,
    pub gwh: f64,
    pub mm3: f64,
}
impl Budget {
    pub fn units(&self, unit: Self, requested: f64) -> f64 {
        let mut n = requested;
        for (have, need) in [
            (self.local_m, unit.local_m),
            (self.imports_m, unit.imports_m),
            (self.hours, unit.hours),
            (self.gwh, unit.gwh),
            (self.mm3, unit.mm3),
        ] {
            if need > 0. {
                n = n.min(have / need);
            }
        }
        n.max(0.)
    }
    fn money(&self) -> f64 {
        self.local_m + self.imports_m
    }
}
impl Terms {
    pub fn read(root: &Path) -> Result<Self> {
        let src: Source = serde_json::from_slice(&data::read(root.join("energy.json"))?)?;
        let plans: serde_json::Value =
            serde_json::from_slice(&data::read(root.join("plans.json"))?)?;
        let autonomy = plans["defaults"]["autonomy"]
            .as_f64()
            .ok_or_else(|| anyhow::anyhow!("missing grid sourcing terms"))?;
        let p = src.grid;
        ensure!(
            p.life > 0
                && p.life <= usize::MAX - YEARS
                && p.stages[0] > 0.
                && p.stages[1] > 0.
                && (p.stages.iter().sum::<f64>() - 1.).abs() < 1e-10
                && [
                    p.build_import,
                    p.upkeep_import,
                    p.capacity_factor,
                    p.auxiliary,
                    p.network_loss,
                    p.direct_share,
                    p.consumed_share,
                    p.roundtrip,
                    autonomy
                ]
                .iter()
                .all(|x| (0.0..=1.).contains(x))
                && [
                    p.build_m,
                    p.build_hours,
                    p.build_gwh,
                    p.build_mm3,
                    p.upkeep_m,
                    p.hours,
                    p.storage_mwh,
                    p.cycles,
                    p.water_m3_mwh,
                    src.pumping_kwh_m3,
                    src.treatment_kwh_m3,
                    src.closure_share
                ]
                .iter()
                .all(|x| *x >= 0.),
            "invalid plant inputs"
        );
        let gross = 8.76 * p.capacity_factor;
        let water = gross * p.water_m3_mwh / 1000.;
        let internal = gross * p.auxiliary
            + water * (src.pumping_kwh_m3 + (1. - p.consumed_share) * src.treatment_kwh_m3);
        let available = gross - internal;
        let direct = available * p.direct_share;
        let charge = (available - direct).min(p.storage_mwh * p.cycles / 1000.);
        let discharge = charge * p.roundtrip;
        let curtailed = available - direct - charge;
        let loss = (direct + discharge) * p.network_loss;
        let net = direct + discharge - loss;
        ensure!(
            net > 0. && p.build_m > 0.,
            "plant cannot supply electricity"
        );
        Ok(Self {
            p,
            autonomy,
            closure: src.closure_share,
            gross,
            internal,
            charge,
            discharge,
            curtailed,
            loss,
            net,
            water,
        })
    }
    pub fn quote(&self, e: &Economy) -> Budget {
        let switch = 0.35 * self.autonomy;
        let unit = e.usd_per_kw.map_or(self.p.build_m, |v| v / 1000.);
        let imports_m = unit * self.p.build_import * (1. - switch) * e.imported_price;
        let civil = unit * (1. - self.p.build_import * (1. - 1.2 * switch));
        Budget {
            local_m: civil + self.closure * (civil + imports_m),
            imports_m,
            hours: self.p.build_hours * (1. + switch),
            gwh: self.p.build_gwh,
            mm3: self.p.build_mm3,
        }
    }
    fn operation(&self, e: &Economy) -> Budget {
        let switch = 0.35 * self.autonomy;
        Budget {
            local_m: self.p.upkeep_m * (1. - self.p.upkeep_import * (1. - 1.2 * switch)),
            imports_m: self.p.upkeep_m * self.p.upkeep_import * (1. - switch) * e.imported_price,
            hours: self.p.hours * (1. + switch),
            mm3: self.water,
            gwh: 0.,
        }
    }
    pub(crate) fn peak_stage(&self) -> f64 {
        self.p.stages[0].max(self.p.stages[1])
    }
    pub fn per_mw(&self) -> f64 {
        self.net
    }
}
#[derive(Default, Clone, Copy)]
struct Stage {
    mw: f64,
    remaining: f64,
}
#[derive(Default)]
pub struct Fleet {
    active: f64,
    completed: f64,
    // The final bid still sees two construction years and two cycles of
    // overlapping replacements beyond the published calendar.
    retired: [f64; YEARS + 6],
    queue: [Stage; YEARS],
}
#[derive(Default, Serialize)]
pub struct Account {
    pub year: u32,
    pub commissioned_mw: f64,
    pub retired_mw: f64,
    pub online_mw: f64,
    pub running_mw: f64,
    pub offline_mw: f64,
    pub gross_gwh: f64,
    pub internal_gwh: f64,
    pub charge_gwh: f64,
    pub discharge_gwh: f64,
    pub curtailed_gwh: f64,
    pub network_loss_gwh: f64,
    pub supply_gwh: f64,
    pub cooling_mm3: f64,
    pub upkeep_local_m: f64,
    pub upkeep_fx_m: f64,
    pub operating_h: f64,
    pub requested_mw: f64,
    pub unconstrained_request_mw: f64,
    pub project_eligible_mw: f64,
    pub project_required: bool,
    pub advance_replacement_mw: f64,
    pub started_mw: f64,
    pub completed_mw: f64,
    pub pipeline_mw: f64,
    pub prior_due_m: f64,
    pub prior_paid_m: f64,
    pub capital_m: f64,
    pub machinery_m: f64,
    pub imported_m: f64,
    pub domestic_m: f64,
    pub construction_gwh: f64,
    pub construction_mm3: f64,
    pub installation_h: f64,
    pub closure_provision_m: f64,
    pub outstanding_m: f64,
}
impl Fleet {
    pub fn open(&mut self, t: usize, p: &Terms, e: &Economy, b: Budget) -> Account {
        self.active = (self.active + self.completed - self.retired[t]).max(0.);
        let unit = p.operation(e);
        let running = b.units(unit, self.active);
        let commissioned_mw = std::mem::take(&mut self.completed);
        if t + p.p.life < self.retired.len() {
            self.retired[t + p.p.life] = commissioned_mw;
        }
        Account {
            year: 2027 + t as u32,
            commissioned_mw,
            retired_mw: self.retired[t],
            online_mw: self.active,
            running_mw: running,
            offline_mw: self.active - running,
            gross_gwh: p.gross * running,
            internal_gwh: p.internal * running,
            charge_gwh: p.charge * running,
            discharge_gwh: p.discharge * running,
            curtailed_gwh: p.curtailed * running,
            network_loss_gwh: p.loss * running,
            supply_gwh: p.net * running,
            cooling_mm3: p.water * running,
            upkeep_local_m: unit.local_m * running,
            upkeep_fx_m: unit.imports_m * running,
            operating_h: unit.hours * running,
            ..Default::default()
        }
    }
    pub fn request(
        &self,
        p: &Terms,
        t: usize,
        target_mw: f64,
        a: &mut Account,
        unit: Budget,
        e: &Economy,
    ) -> f64 {
        let retiring = self.retired[t + 1..t + 3].iter().sum::<f64>();
        // Offer early replacement over the next two construction cycles.
        a.advance_replacement_mw = self
            .retired
            .iter()
            .enumerate()
            .skip(t + 3)
            .map(|(retire, mw)| mw * (1. - (retire - t - 2) as f64 / 4.).max(0.))
            .sum();
        let ordered = self.queue[..t].iter().map(|q| q.mw).sum::<f64>();
        let outstanding = self.queue[..t].iter().map(|q| q.remaining).sum::<f64>();
        a.requested_mw =
            (target_mw + a.advance_replacement_mw - (self.active - retiring).max(0.) - ordered)
                .max(0.);
        a.unconstrained_request_mw = a.requested_mw;
        a.project_required = e.evidence.require_grid_projects;
        a.project_eligible_mw = e
            .evidence
            .grid_projects
            .iter()
            .map(|j| j.authorised(a.year, p, e))
            .sum();
        if a.project_required {
            a.requested_mw = a.requested_mw.min(a.project_eligible_mw);
        }
        a.prior_due_m = outstanding * unit.money();
        (outstanding + a.requested_mw * p.p.stages[0]) * unit.money()
    }
    /// Work already started has priority. Partial payment carries the balance
    /// forward and never releases a fraction of a station into today's supply.
    pub fn build(
        &mut self,
        p: &Terms,
        a: &mut Account,
        b: Budget,
        unit: Budget,
        local_saving: f64,
    ) {
        let t = (a.year - 2027) as usize;
        let mut left = b.units(
            unit,
            a.prior_due_m / unit.money() + a.requested_mw * p.p.stages[0],
        );
        for q in &mut self.queue[..t] {
            if q.mw == 0. {
                continue;
            }
            let paid = q.remaining.min(left);
            q.remaining -= paid;
            left -= paid;
            a.prior_paid_m += paid * unit.money();
            if q.remaining < 1e-10 && paid > 0. {
                self.completed += q.mw;
                *q = Stage::default();
            }
        }
        a.completed_mw = self.completed;
        a.started_mw = a.requested_mw.min(left / p.p.stages[0]);
        self.queue[t] = Stage {
            mw: a.started_mw,
            remaining: a.started_mw * p.p.stages[1],
        };
        a.pipeline_mw = self.queue[..=t].iter().map(|q| q.mw).sum();
        a.outstanding_m = self.queue[..=t]
            .iter()
            .map(|q| q.remaining * unit.money())
            .sum();
        let stages = a.prior_paid_m / unit.money() + a.started_mw * p.p.stages[0];
        a.capital_m = stages * unit.money();
        a.machinery_m = stages * unit.imports_m;
        a.imported_m = a.machinery_m * (1. - local_saving);
        a.domestic_m = a.capital_m - a.imported_m;
        a.installation_h = stages * unit.hours;
        a.construction_gwh = stages * unit.gwh;
        a.construction_mm3 = stages * unit.mm3;
        a.closure_provision_m = a.capital_m * p.closure / (1. + p.closure);
    }
}
/// Construction electricity comes first from leftover generation. The
/// balance must fit inside the already served industrial allocation.
pub fn meter(b: &mut Ledger, t: usize, station: &Account, room: (f64, f64)) {
    let scale = |paid: f64, total: f64| if total > 0. { paid / total } else { 0. };
    let power = scale(station.construction_gwh, room.0);
    // Workshops have fixed delivery months. Allocate the remaining water
    // across operation, cooling and construction on the same monthly profile.
    let available = &b.utilities[t * 12..];
    let water = scale(
        station.construction_mm3 + available.iter().map(|u| u.task_water_mm3).sum::<f64>(),
        available
            .iter()
            .map(|u| (u.task_room_mm3 - u.shop_mm3).max(0.))
            .sum(),
    );
    let build_fraction = scale(
        station.construction_mm3,
        station.construction_mm3 + available.iter().map(|u| u.task_water_mm3).sum::<f64>(),
    );
    for (m, u) in b.months[t * 12..]
        .iter_mut()
        .zip(&mut b.utilities[t * 12..])
    {
        u.build_gwh = power
            * (u.task_room_gwh - u.task_gwh - u.shifted_gwh - u.care_grid_gwh - u.shop_gwh).max(0.);
        u.build_surplus_gwh = u.build_gwh.min(u.curtailed_gwh.max(0.));
        u.curtailed_gwh -= u.build_surplus_gwh;
        let total = water * (u.task_room_mm3 - u.shop_mm3).max(0.);
        let change = total - u.task_water_mm3;
        u.build_mm3 = total * build_fraction;
        u.task_water_mm3 = total;
        u.spill_mm3 -= change;
        u.withdrawn_mm3 += change;
        u.consumed_mm3 += change;
        m.task_water_mm3 = u.task_water_mm3;
        m.task_build_gwh = u.build_gwh;
    }
}
pub fn audit(c: &Country, b: &Ledger) -> Result<()> {
    ensure!(
        b.power_stations.len() == YEARS,
        "incomplete station accounts"
    );
    let (mut pending, mut live, mut ready, mut due) = (0., 0., 0., 0.);
    let eq = |a: f64, b: f64| (a - b).abs() < 1e-6 + 1e-12 * b.abs();
    let life = c.inputs.utilities.stations.life();
    for (t, a) in b.power_stations.iter().enumerate() {
        let y = &b.years[t];
        let u = &b.utilities[t * 12..t * 12 + 12];
        let m = &b.months[t * 12..t * 12 + 12];
        let retire = if t >= life {
            b.power_stations[t - life].commissioned_mw
        } else {
            0.
        };
        ensure!(
            a.year == y.year
                && eq(ready, a.commissioned_mw)
                && eq(ready, y.commissioned_mw)
                && eq(retire, a.retired_mw)
                && eq(a.online_mw, live + ready - retire)
                && eq(a.online_mw, a.running_mw + a.offline_mw)
                && eq(a.prior_due_m, due)
                && a.completed_mw <= pending + 1e-6
                && eq(pending + a.started_mw - a.completed_mw, a.pipeline_mw)
                && a.started_mw <= a.requested_mw + 1e-6
                && (!a.project_required || a.started_mw <= a.project_eligible_mw + 1e-6)
                && a.prior_paid_m <= due + 1e-6
                && eq(a.capital_m, a.imported_m + a.domestic_m)
                && a.imported_m <= a.machinery_m + 1e-6
                && a.capital_m + y.task_capital_bn * 1000. <= y.growth_capital_bn * 1000. + 1e-5
                && eq(a.upkeep_local_m, m.iter().map(|x| x.station_local_m).sum())
                && eq(a.upkeep_fx_m, m.iter().map(|x| x.station_imports_m).sum())
                && eq(
                    a.gross_gwh,
                    a.internal_gwh + a.charge_gwh - a.discharge_gwh
                        + a.curtailed_gwh
                        + a.network_loss_gwh
                        + a.supply_gwh
                )
                && eq(a.supply_gwh, u.iter().map(|x| x.commissioned_gwh).sum())
                && eq(a.construction_gwh, u.iter().map(|x| x.build_gwh).sum())
                && eq(a.construction_mm3, u.iter().map(|x| x.build_mm3).sum())
                && eq(a.cooling_mm3, u.iter().map(|x| x.cooling_mm3).sum()),
            "station stock, input or financing difference in {}",
            a.year
        );
        pending = a.pipeline_mw;
        live = a.online_mw;
        ready = a.completed_mw;
        due = a.outstanding_m;
    }
    Ok(())
}
impl Terms {
    pub fn life(&self) -> usize {
        self.p.life
    }
}
