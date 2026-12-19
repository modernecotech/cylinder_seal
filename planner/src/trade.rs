//! Reconcile route settlements to a single annual product book. Opening
//! capacity here covers new projects only. The existing export base settles
//! separately in the national foreign account.
use crate::{
    engine::Ledger,
    inputs::{Economy, Inputs, Source},
};
use anyhow::{Result, ensure};
use serde::Serialize;

#[derive(Default, Serialize)]
pub struct ProductAccount {
    pub upstream: Option<String>,
    pub upstream_ready: Option<bool>,
    pub unbooked_bn: f64,
    #[serde(skip)]
    quoted: bool,
    pub source: String,
    pub source_ready: bool,
    pub blocked_by_space_bn: f64,
    pub net_fx_per_capital: Option<f64>,
    pub work_coverage: Option<f64>,
    pub input_permission: Option<bool>,
    pub restricted_sale_bn: Option<f64>,
    pub blocked_by_inputs_bn: Option<f64>,
    pub operator: Option<&'static str>,
    pub tenure: Option<&'static str>,
    pub common_cost_bn: Option<f64>,
    pub unreached_bn: Option<f64>,
    pub buyer_pool_bn: Option<f64>,
    pub generic_repeat_bn: Option<f64>,
    pub visitor_trips_m: Option<f64>,
    pub contested_bn: f64,
    pub reached_bn: f64,
    pub bids_bn: f64,
    pub won_bn: f64,
    pub relative_cost: f64,
    pub channels: f64,
    pub service: f64,
    pub terms: f64,
    pub quote_fixed: f64,
    pub quote_external: f64,
    pub quote_freight: f64,
    pub quote_water: f64,
    pub quote_power: f64,
    pub quote_saving: f64,
    pub quote_rival: f64,
    pub commissioning_ratio: Option<f64>,
    pub prospective_bn: f64,

    pub year: u32,
    pub product: String,
    pub package: &'static str,
    pub currency: &'static str,
    pub population_case: &'static str,
    pub demand_bn: f64,
    pub capacity_bn: f64,
    pub commissioned_bn: f64,
    pub investment_bn: f64,
    pub active_cost_bn: f64,
    pub commissioned_cost_bn: f64,
    pub due_year: Option<u32>,
    pub requested_bn: f64,
    pub delivered_bn: f64,
    pub sold_bn: f64,
    pub repeat_bn: f64,
    pub new_bn: f64,
    pub uncollected_bn: f64,
    pub fees_bn: f64,
    pub inputs_bn: f64,
    pub iraqi_inputs_bn: f64,
    pub processor_saving_bn: f64,
    pub net_bn: f64,
    pub operating_bn: f64,
    pub upkeep_provision_bn: f64,
    pub payroll_provision_bn: f64,
    pub levy_provision_bn: f64,
    pub margin_bn: f64,
    pub owner_accrual_bn: f64,
    pub retained_margin_bn: f64,
    pub unit_price: Option<f64>,
    pub paid_units: Option<f64>,
    pub repeat_units: Option<f64>,
    pub new_units: Option<f64>,
    pub market_request_bn: Option<f64>,
    pub market_collected_bn: Option<f64>,
    pub market_repeat_bn: Option<f64>,
    pub market_paid_units: Option<f64>,
    pub market_repeat_units: Option<f64>,
    pub returned_bn: Option<f64>,
    pub skills_gap_bn: f64,
    pub network_gap_bn: f64,
    pub dispatch_gap_bn: f64,
}

/// Use the same sparse record for the browser, CSV and Parquet. A bid
/// that has no defined return is explicitly null. Before commissioning
/// there is no operator statement or price per sold unit to report.
pub fn statements(book: &[ProductAccount]) -> Vec<serde_json::Value> {
    book.iter().map(|r| {
        if r.year==2026 {
            return serde_json::json!({
                "year":r.year,"population_case":r.population_case,"currency":r.currency,"package":r.package,
                "product":r.product,"source":r.source,"source_ready":r.source_ready,
                "relative_cost":r.relative_cost,"channels":r.channels,"service":r.service,"terms":r.terms,
                "demand_bn":r.demand_bn,"repeat_bn":r.repeat_bn,"contested_bn":r.contested_bn,
                "reached_bn":r.reached_bn,"bids_bn":r.bids_bn,"won_bn":r.won_bn,
                "capacity_bn":r.capacity_bn,"sold_bn":r.sold_bn,"new_bn":r.new_bn,"fees_bn":r.fees_bn,
                "blocked_by_space_bn":r.blocked_by_space_bn,"commissioned_bn":r.commissioned_bn,
                "investment_bn":r.investment_bn,"inputs_bn":r.inputs_bn,"net_bn":r.net_bn,
                "net_fx_per_capital":r.net_fx_per_capital,"requested_bn":r.requested_bn
            });
        }
        let mut record = serde_json::json!(r);
        if !r.quoted { record.as_object_mut().unwrap().retain(|field,_| !field.starts_with("quote_")); }
        record.as_object_mut().unwrap().retain(|field,v|
            !v.is_null() || matches!(field.as_str(),"net_fx_per_capital"|"commissioning_ratio")
        );
        record
    }).collect()
}

fn eq(a: f64, b: f64) -> bool {
    (a - b).abs() < 1e-7 + 1e-10 * b.abs()
}

pub fn post(d: &Inputs, e: &Economy, b: &mut Ledger) -> Result<()> {
    ensure!(b.trade.is_empty(), "duplicate product book");
    let mut names = Vec::new();
    let mut parent = vec![usize::MAX; d.lines.len()];
    for (i, p) in d.lines.iter().enumerate() {
        if !matches!(p.source, Source::Route { .. } | Source::Freight { .. }) {
            parent[i] = names.len();
            names.push(p.name.as_str());
        }
    }
    for (i, p) in d.lines.iter().enumerate() {
        let name = match p.source {
            Source::Route { .. } => "Tourism & hospitality",
            Source::Freight { .. } => "Logistics & distribution",
            _ => continue,
        };
        parent[i] = names
            .iter()
            .position(|&n| n == name)
            .ok_or_else(|| anyhow::anyhow!("missing parent {name}"))?;
    }
    let width = names.len();
    let mut stock = vec![0.; d.lines.len()];
    let mut wear = 0.;
    let mut queue = vec![vec![0.; d.lines.len()]; b.years.len()];
    let empty = |year| {
        names
            .iter()
            .map(|name| ProductAccount {
                year,
                product: (*name).to_string(),
                source_ready: true,
                currency: "2024 USD",
                package: "build",
                population_case: "wpp2024",
                ..Default::default()
            })
            .collect::<Vec<_>>()
    };
    // The opening comparison is the published offer against its rival.
    // No commissioning, training, learning or sale has happened yet.
    let mut opening = empty(2026);
    for (i, p) in d.lines.iter().enumerate() {
        let ratio = match p.source {
            Source::Market {
                cost, price_ratio, ..
            } => cost * price_ratio,
            Source::Maker { index } => d.makers.opening_ratio(index),
            Source::Workshop {
                landed,
                alternative,
                ..
            } => landed / alternative,
            Source::Route { .. } | Source::Freight { .. } => continue,
        };
        ensure!(
            ratio.is_finite() && ratio > 0.,
            "missing opening comparison for {}",
            p.name
        );
        opening[parent[i]].relative_cost = ratio;
    }
    b.trade.extend(opening);
    for (t, y) in b.years.iter().enumerate() {
        let year = y.year;
        let mut rows = empty(year);
        // Aggregate monetary amounts before taking ratios. All six corridors
        // share one logistics account and the nine visitor routes share one
        // tourism account. Neither can spend the same buyer budget twice.
        let mut margin = vec![0.; width];
        let mut generic = vec![0.; width];
        let mut pool = vec![0.; width];
        let mut inputs_due = vec![0.; width];
        let lines = &b.lines[t * d.lines.len()..(t + 1) * d.lines.len()];
        ensure!(
            eq(lines.iter().map(|l| l.pooled_capacity_bn).sum(), 0.),
            "unbalanced freight fleet"
        );
        for (i, (l, p)) in lines.iter().zip(&d.lines).enumerate() {
            ensure!(
                matches!(p.source, Source::Freight { .. }) || l.pooled_capacity_bn == 0.,
                "invalid freight transfer"
            );
            let r = &mut rows[parent[i]];
            let ix = parent[i];
            // Carry an explicit dependency when the product needs a prior
            // venture or an incoming freight load. A repeat can be filled
            // from an existing customer relationship.
            match p.source {
                Source::Workshop { parent, .. } => {
                    r.upstream = Some(d.lines[parent].name.clone());
                    r.upstream_ready = Some(lines[parent].delivered_bn > 0.);
                }
                Source::Maker { .. } => {
                    let lot = b
                        .makers
                        .iter()
                        .find(|a| a.year == year && a.offer == p.name)
                        .ok_or_else(|| anyhow::anyhow!("missing maker {}", p.name))?;
                    r.upstream = Some(lot.source.clone());
                    r.upstream_ready = Some(lot.source_units > 0. || lot.requested > 0.);
                }
                Source::Route { .. } => {
                    *r.visitor_trips_m.get_or_insert(0.) += l.delivered_bn * 1000. / p.price;
                }
                Source::Market { .. } => {
                    generic[ix] = l.generic_repeat_bn;
                    pool[ix] = l.buyer_pool_bn;
                }
                Source::Freight { .. } => {}
            }
            // Re-price the actual capital bid at a full year of operation.
            // Variable costs here assume a new customer on every order.
            if l.capital_bid_bn > 0. {
                let channel = p.channels(d);
                let service = d.design.build.service / 100.;
                let terms = if p.buyer_terms {
                    d.design.build.terms / 100.
                } else {
                    0.
                };
                let support = 0.012 * channel + 0.008 * service + 0.002 * terms;
                let acquisition = 0.03 * channel + 0.01 * service + 0.015 * terms;
                let net = e.collections - p.imported_cost(e) - support - acquisition;
                let renewal = if d.suppliers.screen() { 0.05 } else { 0. };
                margin[ix] += l.capital_bid_bn * (net / p.cost - renewal);
            }
            inputs_due[ix] += l.delivered_bn * p.imported_cost(e);
            let ready = queue[t][i];
            stock[i] = stock[i] * (1. - wear) + ready + l.pooled_capacity_bn;
            ensure!(
                l.product == p.name && l.year == year && eq(stock[i], l.capacity_bn),
                "unfunded production {} {year}",
                p.name
            );
            if let Some(due) = queue.get_mut(t + p.lag) {
                due[i] += l.investment_bn / p.cost;
            }
            if r.product == p.name {
                r.quoted =
                    d.suppliers.terms(&p.name).is_some() && p.name != "Logistics & distribution";
                r.unit_price = (p.price > 0.).then_some(p.price);
                r.contested_bn = l.contested_bn;
                r.reached_bn = l.reached_bn;
                r.bids_bn = l.bids_bn;
                r.won_bn = l.won_bn;
                r.relative_cost = l.relative_cost;
                r.channels = l.channels;
                r.service = l.service;
                r.terms = l.terms;
                r.quote_fixed = l.quote_fixed;
                r.quote_external = l.quote_external;
                r.quote_freight = l.quote_freight;
                r.quote_water = l.quote_water;
                r.quote_power = l.quote_power;
                r.quote_saving = l.quote_saving;
                r.quote_rival = l.quote_rival;
                r.commissioning_ratio = l.commissioning_ratio;
                r.prospective_bn = l.prospective_bn;
            }
            if let Source::Freight { .. } = p.source {
                r.unit_price = Some(p.price);
                let lane = b
                    .freight
                    .iter()
                    .find(|f| f.year == year && f.book == p.name)
                    .ok_or_else(|| anyhow::anyhow!("missing freight booking {} {year}", p.name))?;
                r.due_year = Some(year + p.lag as u32);
                if lane.open {
                    r.relative_cost = r
                        .commissioning_ratio
                        .map_or(lane.ratio, |prev| prev.min(lane.ratio));
                    r.commissioning_ratio = Some(r.relative_cost);
                }
                r.contested_bn += l.contested_bn;
                r.reached_bn += l.reached_bn;
                r.bids_bn += l.bids_bn;
                r.won_bn += l.won_bn;
                r.prospective_bn += l.prospective_bn;
            }
            if matches!(p.source, Source::Route { .. }) {
                r.channels = l.channels;
                r.service = l.service;
                r.terms = l.terms;
                r.due_year = Some(year + p.lag as u32);
                r.contested_bn += l.contested_bn;
                r.reached_bn += l.reached_bn;
                r.bids_bn += l.bids_bn;
                r.won_bn += l.won_bn;
                r.prospective_bn += l.prospective_bn;
                r.commissioning_ratio = l.commissioning_ratio;
                r.relative_cost = l.relative_cost;
                r.quote_fixed = l.quote_fixed;
                r.quote_external = l.quote_external;
                r.quote_freight = l.quote_freight;
                r.quote_power = l.quote_power;
                r.quote_water = l.quote_water;
                r.quote_saving = l.quote_saving;
                r.quote_rival = l.quote_rival;
            }
            r.capacity_bn += l.capacity_bn;
            r.commissioned_bn += ready;
            r.investment_bn += l.investment_bn;
            r.requested_bn += l.capital_bid_bn;
            r.active_cost_bn += l.capacity_bn * p.cost;
            r.commissioned_cost_bn += ready * p.cost;
            r.demand_bn += l.eligible_orders_bn;
            r.delivered_bn += l.delivered_bn;
            r.sold_bn += l.receipts_bn;
            r.repeat_bn += l.repeat_bn;
            r.inputs_bn += l.imported_inputs_bn;
            r.iraqi_inputs_bn += l.iraqi_inputs_bn;
            r.processor_saving_bn += l.processor_saving_bn;
            r.fees_bn += l.fees_bn;
            r.skills_gap_bn += l.skills_gap_bn;
            r.network_gap_bn += l.network_gap_bn;
            r.dispatch_gap_bn += l.dispatch_gap_bn;
            // A routed product has different unit prices or lead times on
            // individual lines. Do not divide all sales by a catalogue price.
            if r.product == p.name
                && !matches!(
                    r.product.as_str(),
                    "Tourism & hospitality" | "Logistics & distribution"
                )
            {
                r.due_year = Some(year + p.lag as u32);
                r.unit_price = (p.price > 0.).then_some(p.price);
            }
            let operating = l.receipts_bn - l.fees_bn - l.delivered_bn * p.imported_cost(e);
            let upkeep = 0.05 * p.cost * l.capacity_bn;
            r.operating_bn += operating;
            r.upkeep_provision_bn += upkeep;
            r.payroll_provision_bn += 0.25 * operating.max(0.);
            r.levy_provision_bn += e.export_tax * (operating - upkeep).max(0.);
            r.owner_accrual_bn += l.owner_accrual_bn;
        }
        wear = if y.upkeep_bn > 0. {
            0.05 * (1. - (y.renewal_paid_bn / y.upkeep_bn).min(1.))
        } else {
            0.
        };
        let mut pilot_shipments = vec![0.; width];
        for s in b.buyer_orders.iter().filter(|s| s.year == year) {
            let ix = names
                .iter()
                .position(|&n| n == s.product)
                .ok_or_else(|| anyhow::anyhow!("unknown buyer product {}", s.product))?;
            let r = &mut rows[ix];
            r.uncollected_bn += s.unpaid_bn;
            pilot_shipments[ix] += s.delivered_bn;
            r.buyer_pool_bn = Some(pool[ix]);
            r.generic_repeat_bn = Some(generic[ix]);
            r.unreached_bn = Some((pool[ix] - generic[ix] - r.reached_bn).max(0.));
            *r.market_request_bn.get_or_insert(generic[ix] + r.won_bn) += s.order_bn;
            *r.market_collected_bn.get_or_insert(0.) += s.collected_bn;
            *r.market_repeat_bn.get_or_insert(0.) += s.repeat_collected_bn;
            *r.returned_bn.get_or_insert(0.) += s.returned_bn;
            *r.market_paid_units.get_or_insert(0.) += s.paid_units;
            if s.price > 0. {
                *r.market_repeat_units.get_or_insert(0.) += s.repeat_collected_bn * 1e9 / s.price;
            }
        }
        for (ix, (r, g)) in rows
            .iter_mut()
            .zip(&b.gateway_lines[t * width..(t + 1) * width])
            .enumerate()
        {
            if (r.upstream.is_some() || r.product == "Logistics & distribution")
                && r.capacity_bn > 0.
            {
                r.channels = d.design.build.channel / 100.;
                r.service = d.design.build.service / 100.;
                r.terms = d.design.build.terms / 100.;
            }
            r.operator = Some("catalogue producers");
            r.tenure = Some("equity");
            r.common_cost_bn = Some(r.active_cost_bn * e.export_common_share);
            if r.requested_bn > 0. {
                r.net_fx_per_capital = Some(margin[ix] / r.requested_bn);
            }
            // Booking, specialist qualifications, infrastructure and final
            // dispatch have distinct causes. Only a factory allocation can
            // displace an accepted order for lack of floor space.
            let staffed = r.delivered_bn + r.dispatch_gap_bn;
            let booked = staffed + r.network_gap_bn + r.skills_gap_bn;
            r.work_coverage = Some(y.private_work_share);
            r.unbooked_bn = (r.demand_bn - booked).max(0.);
            // Check actual settlement after Iraqi substitution. The FX paid
            // includes the raw and high-tech content of locally sourced inputs.
            let local = r.iraqi_inputs_bn * (1. - e.tool_raw_share - e.tool_advanced_share);
            let permitted = eq(inputs_due[ix], r.inputs_bn + local + r.processor_saving_bn);
            r.input_permission = Some(permitted);
            r.restricted_sale_bn = Some(if permitted { 0. } else { staffed });
            r.blocked_by_inputs_bn = Some((staffed - r.delivered_bn).max(0.));
            ensure!(
                permitted && eq(r.demand_bn, booked + r.unbooked_bn + r.blocked_by_space_bn),
                "unreconciled orders or inputs for {} {year}",
                r.product
            );
            r.new_bn = (r.sold_bn - r.repeat_bn).max(0.);
            r.uncollected_bn +=
                (r.delivered_bn - pilot_shipments[ix]).max(0.) * (1. - e.collections);
            r.net_bn = r.sold_bn - r.inputs_bn - r.fees_bn;
            r.margin_bn = r.operating_bn
                - r.upkeep_provision_bn
                - r.payroll_provision_bn
                - r.levy_provision_bn;
            r.retained_margin_bn = r.margin_bn - r.owner_accrual_bn;
            if let Some(price) = r.unit_price {
                let units = |gross: f64, named: Option<f64>, qty: Option<f64>| {
                    (gross - named.unwrap_or_default()).max(0.) * 1e9 / price
                        + qty.unwrap_or_default()
                };
                let paid = units(r.sold_bn, r.market_collected_bn, r.market_paid_units);
                let repeat = units(r.repeat_bn, r.market_repeat_bn, r.market_repeat_units);
                r.paid_units = Some(paid);
                r.repeat_units = Some(repeat);
                r.new_units = Some((paid - repeat).max(0.));
            }
            ensure!(
                r.product == g.product
                    && eq(r.sold_bn, g.receipts_bn)
                    && eq(r.net_bn, g.net_fx_bn)
                    && eq(r.investment_bn, g.investment_bn)
                    && eq(r.capacity_bn, g.available_bn)
                    && eq(r.new_bn + r.repeat_bn, r.sold_bn)
                    && eq(
                        r.uncollected_bn + r.sold_bn + r.returned_bn.unwrap_or_default(),
                        r.delivered_bn
                    )
                    && r.market_collected_bn.unwrap_or_default() <= r.sold_bn + 1e-7
                    && r.investment_bn <= r.requested_bn + 1e-7,
                "unbalanced product {} {year}",
                r.product
            );
        }
        b.trade.extend(rows);
    }
    Ok(())
}
