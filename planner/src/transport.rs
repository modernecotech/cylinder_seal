//! Subledgers of the national production book. A ticket, handling fee or
//! processing invoice is collected exactly once. Cargo value is never income.
use crate::{
    engine::{Country, Ledger, Line, YEARS},
    inputs::{Economy, Inputs, Product, Source},
};
use anyhow::{Result, ensure};
use serde::Serialize;

// Cumulative paid rehabilitation bill in the national gateway, 2024 USD bn.
pub const RAIL_REHAB_BN: f64 = 0.930;
#[derive(Clone, Copy, Default)]
pub struct Booking {
    pub open: bool,
    pub pool: f64,
    pub returning: f64,
    pub fresh: f64,
    pub peak: f64,
    pub quiet: f64,
}

#[derive(Serialize)]
pub struct Visit {
    pub year: u32,
    pub route: String,
    pub nights_per_trip: f64,
    pub package_usd: f64,
    pub room_nights: f64,
    pub peak_demand_share: f64,
    pub peak_slots: f64,
    pub off_peak_slots: f64,
    pub meals: f64,
    pub transfer_legs: f64,
    pub activity_places: f64,
    pub service_hours: f64,
    pub water_m3: f64,
    pub power_kwh: f64,
    pub waste_kg: f64,
    pub lodging_bn: f64,
    pub catering_bn: f64,
    pub mobility_bn: f64,
    pub experiences_bn: f64,
    pub retail_bn: f64,
    pub operating_imports_bn: f64,
    pub selling_bn: f64,
    pub operating_net_fx_bn: f64,
    pub build_fx_bn: f64,
    pub build_local_iqd_m: f64,
    pub requested_trips: f64,
    pub available_trips: f64,
    pub open_rooms: f64,
    pub peak_bookings: f64,
    pub other_bookings: f64,
    pub booked_bn: f64,
    pub repeat_bn: f64,
    pub trips: f64,
    pub guest_nights: f64,
    pub sales_bn: f64,
    pub transfers_bn: f64,
    pub water_waste_power_bn: f64,
    pub sites_and_access_bn: f64,
    pub training_and_booking_bn: f64,
    pub rooms_bn: f64,
    pub capital_bn: f64,
    pub room_starts: f64,
    pub due_year: u32,
}
#[derive(Serialize)]
pub struct Shipment {
    pub year: u32,
    pub book: String,
    pub via: String,
    pub mode: &'static str,
    pub open: bool,
    pub pool: f64,
    pub expected_hours: f64,
    pub through_cost: f64,
    pub alternative: f64,
    pub ratio: f64,
    pub returning: f64,
    pub fresh: f64,
    pub payload_t: f64,
    pub moved: f64,
    pub handled_t: f64,
    pub paid_loads: f64,
    pub repeat_paid: f64,
    pub receipts_bn: f64,
    pub inputs_bn: f64,
    pub on_time_loads: f64,
}
#[derive(Serialize)]
pub struct Work {
    pub year: u32,
    pub book: String,
    pub offer: String,
    pub fee_usd: f64,
    pub added_h: f64,
    pub cost_usd: f64,
    pub alternative_usd: f64,
    pub saving_usd: f64,
    pub ratio: f64,
    pub returned: f64,
    pub suitable: f64,
    pub requested: f64,
    pub available: f64,
    pub delivered: f64,
    pub paid: f64,
    pub repeat_paid: f64,
    pub added_load_hours: f64,
    pub buyer_saving_bn: f64,
    pub domestic_parts_bn: f64,
    pub direct_value_bn: f64,
    pub investment_bn: f64,
    pub sold_bn: f64,
    pub inputs_bn: f64,
    pub fees_bn: f64,
    pub net_bn: f64,
    pub iraqi_inputs_bn: f64,
    pub payroll_provision_bn: f64,
    pub upkeep_provision_bn: f64,
    pub levy_provision_bn: f64,
    pub owner_accrual_bn: f64,
    pub retained_margin_bn: f64,
}
pub fn post(b: &mut Ledger, d: &Inputs, e: &Economy, p: &Product, line: &Line, order: Booking) {
    let year = line.year;
    let units = 1e9 / p.price;
    let delivered = line.delivered_bn * units;
    let paid = line.receipts_bn * units;
    let capacity = line.capacity_bn * units;
    match p.source {
        Source::Route {
            nights,
            room_year,
            peak,
            peak_slots,
            quiet_slots,
            costs,
            ..
        } => {
            let starts = line.investment_bn / p.cost * units;
            let [
                rooms_bn,
                transfers_bn,
                water_waste_power_bn,
                sites_and_access_bn,
                training_and_booking_bn,
            ] = costs.map(|v| v * starts / 1e9);
            // Requirements, NOT extra sales or a claim of site availability.
            // The package mix partitions the same receipts exactly once.
            let stays = delivered * nights;
            let receipts = line.receipts_bn;
            let mix = match p.name.as_str() {
                "Pilgrimage" => [40., 18., 25., 2., 15.],
                "Food and fashion" => [27., 26., 11., 12., 24.],
                "Music, sport and festivals" => [30., 18., 12., 30., 10.],
                "Diaspora visits" => [23., 25., 17., 10., 25.],
                "Business and learning" => [38., 20., 12., 24., 6.],
                _ => [36., 22., 15., 19., 8.],
            };
            let [
                lodging_bn,
                catering_bn,
                mobility_bn,
                experiences_bn,
                retail_bn,
            ] = mix.map(|pct| receipts * pct / 100.);
            b.visitor_routes.push(Visit {
                nights_per_trip: nights,
                package_usd: p.price,
                room_nights: stays / d.guests_per_room,
                peak_demand_share: peak,
                peak_slots: capacity * peak_slots,
                off_peak_slots: capacity * quiet_slots,
                meals: 3. * stays,
                transfer_legs: 2. * delivered,
                activity_places: stays * if p.name == "Pilgrimage" { 0. } else { 0.5 },
                service_hours: 2. * stays + delivered,
                water_m3: 0.15 * stays,
                power_kwh: 18. * stays,
                waste_kg: 1.2 * stays,
                lodging_bn,
                catering_bn,
                mobility_bn,
                experiences_bn,
                retail_bn,
                operating_imports_bn: line.imported_inputs_bn,
                selling_bn: line.fees_bn,
                operating_net_fx_bn: line.net_fx_bn,
                // Allocated from the residual construction pool after settlement.
                build_fx_bn: 0.,
                build_local_iqd_m: 0.,
                year,
                route: p.name.clone(),
                requested_trips: line.eligible_orders_bn * units,
                available_trips: capacity,
                open_rooms: capacity / room_year,
                peak_bookings: order.peak * units,
                other_bookings: order.quiet * units,
                booked_bn: order.peak + order.quiet,
                repeat_bn: line.repeat_bn,
                trips: delivered,
                guest_nights: delivered * nights,
                sales_bn: line.receipts_bn,
                transfers_bn,
                water_waste_power_bn,
                sites_and_access_bn,
                training_and_booking_bn,
                rooms_bn,
                capital_bn: line.investment_bn,
                room_starts: starts / room_year,
                due_year: year + p.lag as u32,
            });
        }
        Source::Freight {
            ref via,
            rail,
            tonnes,
            hours,
            landed,
            alternative,
            ..
        } => {
            b.freight.push(Shipment {
                year,
                book: p.name.clone(),
                via: via.clone(),
                mode: if rail { "rail" } else { "road" },
                open: order.open,
                pool: order.pool * units,
                expected_hours: hours,
                through_cost: landed,
                alternative,
                ratio: landed / alternative,
                returning: order.returning * units,
                fresh: order.fresh * units,
                payload_t: tonnes,
                moved: delivered,
                handled_t: delivered * tonnes,
                paid_loads: paid,
                repeat_paid: line.repeat_bn * units,
                receipts_bn: line.receipts_bn,
                inputs_bn: line.imported_inputs_bn,
                on_time_loads: delivered * p.renew,
            });
        }
        Source::Workshop {
            parent,
            share,
            added_h,
            landed,
            alternative,
        } => {
            let lane = &d.lines[parent];
            let cargo = &b.lines[(year - 2027) as usize * d.lines.len() + parent];
            let domestic_parts_bn =
                line.iraqi_inputs_bn * (1. - e.tool_raw_share - e.tool_advanced_share);
            let direct_value_bn = line.net_fx_bn - domestic_parts_bn;
            let upkeep_provision_bn = 0.05 * p.cost * line.capacity_bn;
            let payroll_provision_bn = 0.25 * direct_value_bn.max(0.);
            let levy_provision_bn = e.export_tax * (direct_value_bn - upkeep_provision_bn).max(0.);
            let margin =
                direct_value_bn - upkeep_provision_bn - payroll_provision_bn - levy_provision_bn;
            // The catalogue attributes the actual national ownership claim
            // in proportion to positive margins. A workshop has no second pool.
            let owner_accrual_bn = line.owner_accrual_bn;
            b.transit_work.push(Work {
                year,
                book: lane.name.clone(),
                offer: p.name.clone(),
                fee_usd: p.price,
                added_h,
                cost_usd: landed,
                alternative_usd: alternative,
                saving_usd: alternative - landed,
                ratio: landed / alternative,
                returned: cargo.repeat_bn * 1e9 / lane.price,
                suitable: cargo.receipts_bn * 1e9 / lane.price * share,
                requested: line.eligible_orders_bn * units,
                available: capacity,
                delivered,
                paid,
                repeat_paid: line.repeat_bn * units,
                added_load_hours: delivered * added_h,
                buyer_saving_bn: delivered * (alternative - landed) / 1e9,
                domestic_parts_bn,
                direct_value_bn,
                investment_bn: line.investment_bn,
                sold_bn: line.receipts_bn,
                inputs_bn: line.imported_inputs_bn,
                fees_bn: line.fees_bn,
                net_bn: line.net_fx_bn,
                iraqi_inputs_bn: line.iraqi_inputs_bn,
                payroll_provision_bn,
                upkeep_provision_bn,
                levy_provision_bn,
                owner_accrual_bn,
                retained_margin_bn: margin - owner_accrual_bn,
            });
        }
        _ => {}
    }
}

pub fn audit(c: &Country, b: &Ledger) -> Result<()> {
    let d = &c.inputs;
    let e = &c.grid.economy;
    let eq = |x: f64, y: f64| (x - y).abs() < 1e-6 + 1e-12 * y.abs();
    ensure!(
        b.visitor_routes.len() == 9 * YEARS
            && b.freight.len() == 6 * YEARS
            && b.transit_work.len() == 6 * YEARS,
        "incomplete transport records"
    );
    let mut visits = b.visitor_routes.iter();
    let mut lanes = b.freight.iter();
    let mut workshops = b.transit_work.iter();
    let mut terminal = false;
    for (t, year) in b.years.iter().enumerate() {
        let mut trips = 0.;
        let mut rail_paid = false;
        let lines = &b.lines[t * d.lines.len()..(t + 1) * d.lines.len()];
        let months = &b.foreign[12 * t..12 * (t + 1)];
        ensure!(
            eq(
                lines.iter().map(|l| l.fees_bn).sum::<f64>()
                    + b.months[t * 12..(t + 1) * 12]
                        .iter()
                        .map(|m| m.market_fx_m)
                        .sum::<f64>()
                        / 1e3,
                months.iter().map(|m| m.fees_m).sum::<f64>() / 1000.
            ),
            "unreconciled selling expenses in {}",
            year.year
        );
        for (p, r) in d.lines.iter().zip(lines) {
            let terms = if p.buyer_terms {
                d.design.build.terms / 100.
            } else {
                0.
            };
            let channel = p.channels(d);
            let support = d.design.build.service / 100.;
            let recurring = r.capacity_bn
                * b.utilities[t * 12].uptime
                * b.months[t * 12].export_dispatch
                * year.private_work_share
                * (0.012 * channel + 0.008 * support + 0.002 * terms);
            let repeat = r.delivered_repeat_bn;
            ensure!(
                repeat <= r.delivered_bn + 1e-9 && r.repeat_bn <= repeat * e.collections + 1e-9,
                "repeat receipts exceed delivered orders"
            );
            ensure!(
                r.marketed_repeat_bn <= r.marketed_bn + 1e-9
                    && r.marketed_bn >= r.delivered_bn - 1e-9
                    && (matches!(p.source, Source::Workshop { .. })
                        || eq(r.marketed_bn, r.delivered_bn)),
                "invalid booked processing"
            );
            let variable = 0.03 * channel * (r.marketed_bn - r.marketed_repeat_bn)
                + r.marketed_bn * (0.01 * support + 0.015 * terms);
            ensure!(
                eq(r.fees_bn, recurring + variable),
                "unreconciled market support {} in {}",
                r.product,
                year.year
            );

            match p.source {
                Source::Route {
                    peak_slots,
                    quiet_slots,
                    nights,
                    room_year,
                    costs,
                    ..
                } => {
                    let v = visits
                        .next()
                        .ok_or_else(|| anyhow::anyhow!("missing route"))?;
                    trips += v.trips;
                    ensure!(
                        v.year == year.year
                            && v.route == r.product
                            && eq(v.sales_bn, r.receipts_bn)
                            && eq(
                                v.sales_bn,
                                v.lodging_bn
                                    + v.catering_bn
                                    + v.mobility_bn
                                    + v.experiences_bn
                                    + v.retail_bn
                            )
                            && eq(
                                v.operating_net_fx_bn,
                                v.sales_bn - v.operating_imports_bn - v.selling_bn
                            )
                            && eq(
                                v.build_fx_bn + v.build_local_iqd_m / e.iqd_per_usd / 1e3,
                                v.capital_bn
                            )
                            && eq(v.room_nights * d.guests_per_room, v.guest_nights)
                            && eq(
                                v.booked_bn,
                                (v.peak_bookings + v.other_bookings) * p.price / 1e9
                            )
                            && eq(v.capital_bn, r.investment_bn)
                            && eq(v.repeat_bn, r.repeat_bn)
                            && eq(v.trips * p.price / 1e9, r.delivered_bn)
                            && eq(v.open_rooms * room_year, v.available_trips)
                            && eq(v.guest_nights, v.trips * nights)
                            && v.peak_bookings <= v.available_trips * peak_slots + 1e-6
                            && v.other_bookings <= v.available_trips * quiet_slots + 1e-6
                            && v.trips <= v.peak_bookings + v.other_bookings + 1e-6
                            && v.peak_bookings + v.other_bookings <= v.requested_trips + 1e-6
                            && eq(
                                v.rooms_bn
                                    + v.transfers_bn
                                    + v.water_waste_power_bn
                                    + v.sites_and_access_bn
                                    + v.training_and_booking_bn,
                                r.investment_bn
                            )
                            && eq(v.rooms_bn, v.room_starts * room_year * costs[0] / 1e9)
                            && v.due_year == year.year + p.lag as u32,
                        "visitor account {} in {}",
                        r.product,
                        year.year
                    );
                }
                Source::Freight { rail, .. } => {
                    let l = lanes
                        .next()
                        .ok_or_else(|| anyhow::anyhow!("missing lane"))?;
                    rail_paid |= rail && l.paid_loads > 0.;
                    ensure!(
                        l.year == year.year
                            && l.book == r.product
                            && eq(l.receipts_bn, r.receipts_bn)
                            && eq(l.paid_loads * p.price / 1e9, r.receipts_bn)
                            && eq(l.moved * p.price / 1e9, r.delivered_bn)
                            && eq(l.moved * l.payload_t, l.handled_t)
                            && l.paid_loads <= l.moved + 1e-6
                            && l.moved <= l.returning + l.fresh + 1e-6
                            && l.returning + l.fresh <= l.pool + 1e-6
                            && l.repeat_paid <= l.returning + 1e-6
                            && (l.open || l.pool == 0.)
                            && (l.ratio <= 1. || l.moved == 0.),
                        "freight account {} in {}",
                        r.product,
                        year.year
                    );
                }
                Source::Workshop { parent, share, .. } => {
                    let w = workshops
                        .next()
                        .ok_or_else(|| anyhow::anyhow!("missing handling work"))?;
                    ensure!(
                        w.year == year.year
                            && w.offer == r.product
                            && w.book == d.lines[parent].name
                            && eq(
                                w.suitable,
                                lines[parent].receipts_bn * 1e9 / d.lines[parent].price * share
                            )
                            && w.delivered <= w.suitable + 1e-6
                            && w.paid <= w.delivered + 1e-6
                            && w.repeat_paid <= w.returned * share + 1e-6
                            && eq(w.paid, w.delivered * e.collections)
                            && eq(w.sold_bn, w.paid * w.fee_usd / 1e9)
                            && eq(w.sold_bn, r.receipts_bn)
                            && eq(w.direct_value_bn, w.net_bn - w.domestic_parts_bn)
                            && eq(w.net_bn, w.sold_bn - w.inputs_bn - w.fees_bn)
                            && eq(
                                w.direct_value_bn,
                                w.payroll_provision_bn
                                    + w.upkeep_provision_bn
                                    + w.levy_provision_bn
                                    + w.owner_accrual_bn
                                    + w.retained_margin_bn
                            )
                            && (terminal || w.delivered == 0.),
                        "transit processing {} in {}",
                        r.product,
                        year.year
                    );
                }
                _ => {}
            }
        }
        terminal |= rail_paid;
        ensure!(
            eq(trips / 1e6, year.visitor_trips_m),
            "national trip mismatch"
        );
    }
    Ok(())
}
