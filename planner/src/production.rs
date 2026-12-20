//! Capacity is ordered, settled and commissioned in different periods.
//! Quantities on export lines are annual constant-price USD bn equivalents.
use crate::{
    engine::{Choice, Line, YEARS},
    inputs::{Economy, Inputs, Source},
};

// Each customer budget can support renewals, competitive bids and
// residual outreach once. Estimate the bid again at commissioning using
// only the current physical site and terms. No future receipts are booked.
#[derive(Default, Clone, Copy)]
struct MarketBid {
    quote: crate::suppliers::Terms,
    pool: f64,
    repeat: f64,
    contested: f64,
    reached: f64,
    bids: f64,
    won: f64,
    orders: f64,
    physical: f64,
    relative: f64,
    channels: f64,
    service: f64,
    terms: f64,
}
impl MarketBid {
    fn quote(
        d: &Inputs,
        e: &Economy,
        c: &Context,
        p: &crate::inputs::Product,
        old: &Asset,
        ahead: usize,
    ) -> Self {
        let Source::Market {
            proposed,
            screen,
            pool,
            reach,
            cost,
            price_ratio,
            profile,
            gain,
            food,
            medical,
            ..
        } = p.source
        else {
            unreachable!()
        };
        let plan = &d.design.build;
        let t = (c.t + 1 + ahead) as i32;
        let year = 2026 + t;
        let start = if proposed {
            p.opens
        } else {
            (if p.name == "Tourism & hospitality" {
                2029
            } else {
                p.opens
            })
            .saturating_sub(if c.qualified { plan.lead } else { 0 })
            .max(2029)
        };
        let entry = if start <= 2050 {
            ((year - start as i32 + 1) as f64 / (2051 - start) as f64).clamp(0., 1.)
        } else {
            0.
        };
        let support = if old.installed > 0. || ahead > 0 {
            1.
        } else {
            0.
        };
        let channels = support * p.channels(d);
        let service = support * plan.service / 100.;
        let terms = if p.buyer_terms {
            support * plan.terms / 100.
        } else {
            0.
        };
        let quote = d
            .suppliers
            .quote(profile, c.site, e.machines.rival_price, old.sourced);
        let edge = plan.edge / 100. * (plan.robot / 10.).min(1.);
        // A new offer can improve its quote only after its first market year.
        // Do not give a 2040 entrant thirteen years of learning at launch.
        let base = if proposed && gain != 0. {
            cost * ((1. - edge) / (1. - plan.rival / 100.)).powi(t)
                * (1. - gain).powi((year - start as i32).max(0))
        } else {
            cost * ((1. - gain - edge) / (1. - plan.rival / 100.)).powi(t)
        };
        let relative = quote.delivered(base / (1. - plan.reaction / 100.)) * price_ratio;
        // Matched trials already include processing, freight, returns and
        // capital recovery. Do not stack the generic learning discount on them.
        let relative = screen.map_or(relative, |s| s.relative(price_ratio, year as u32));
        if screen.is_some_and(|s| !s.qualified || relative >= 1.) {
            return Self {
                quote,
                relative,
                ..Default::default()
            };
        }
        let competitive = ((1.18 - relative) / 0.28).clamp(0., 1.);
        let effect = plan.uplift / 100.;
        let physical = if medical {
            if year < 2035 {
                0.
            } else {
                plan.medical * 6.5 * c.health
            }
        } else if food {
            plan.food * 4.
        } else {
            f64::INFINITY
        };
        // The catalogue is denominated in 2050 buyer budgets.
        let pool = if entry > 0. && physical > 0. && e.annual_market_growth > -1. {
            let available = screen.map_or(pool, |s| pool * s.volume_share);
            available * e.new_orders_factor * (1. + e.annual_market_growth).powi(year - 2050)
        } else {
            0.
        };
        let loyalty = (p.renew + effect * (0.16 * service + 0.035 * terms) + 0.2 * (1. - relative))
            .clamp(0., 1.)
            * (0.35 + 0.65 * competitive);
        let repeat = (old.prior_paid * loyalty).min(pool).min(physical);
        let contested = (pool - repeat) * plan.contest / 100.;
        let reached = contested
            * (entry * reach * (1. - old.unproven) * (1. + 1.75 * channels * effect)).min(1.);
        let bids = reached * (0.6 + effect * (0.12 * service + 0.08 * channels)).min(1.);
        let won = bids
            * (0.29 + effect * (0.09 * service + 0.07 * terms) + 0.28 * (1. - relative))
                .clamp(0., 1.)
            * competitive;
        let orders = (repeat + won).min(physical);
        Self {
            quote,
            pool,
            repeat,
            contested,
            reached,
            bids,
            won,
            orders,
            physical,
            relative,
            channels,
            service,
            terms,
        }
    }
}

#[derive(Default, Clone)]
struct Asset {
    tender: MarketBid,
    prospective: f64,
    forecast_cost: f64,
    ratio: Option<f64>,
    sourced: f64,
    unproven: f64,
    local_inputs: [f64; 2],
    paid: f64,
    renewed: f64,
    generic_repeat: f64,
    marketed: f64,
    marketed_repeat: f64,
    fees: f64,
    prior_paid: f64,
    booking: crate::transport::Booking,
    installed: f64,
    pending: f64,
    ask: f64,
    requested: f64,
    transfer: f64,
    delivered: f64,
    orders: f64,
    requested_sales: f64,
    skill_gap: f64,
    network_gap: f64,
    dispatch_gap: f64,
    repeat: f64,
}
struct Queue {
    assets: Vec<Asset>,
    deliveries: Vec<f64>,
    width: usize,
}
impl Queue {
    fn new(n: usize, lag: usize) -> Self {
        let width = lag.min(YEARS) + 1;
        Self {
            assets: vec![Asset::default(); n],
            deliveries: vec![0.; width * n],
            width,
        }
    }
    fn open(&mut self, t: usize, decay: f64) {
        for (a, slots) in self
            .assets
            .iter_mut()
            .zip(self.deliveries.chunks_exact_mut(self.width))
        {
            let ready = std::mem::take(&mut slots[t % self.width]);
            a.pending = (a.pending - ready).max(0.);
            a.installed = a.installed * (1. - decay) + ready;
        }
    }
    fn buy(&mut self, i: usize, t: usize, lag: usize, amount: f64) {
        self.assets[i].pending += amount;
        // Post-horizon installations still occupy space in a dated bid.
        if lag < self.width {
            self.deliveries[i * self.width + (t + lag) % self.width] += amount;
        }
    }
}
pub struct Capital {
    pub credentials: crate::credentials::Academy,
    pub outreach: crate::markets::Campaign,
    pub sites: crate::construction::Sites,
    lines: Queue,
    makers: crate::makers::Network,

    pub domestic: f64,
    terminal: bool,

    local_orders: [f64; YEARS],
    wear: f64,

    pub purchased: f64,
}
#[derive(Default)]
pub struct Orders {
    pub staff_export_gap_bn: f64,
    pub owner_ratio: f64,
    pub export_margin: f64,
    pub dispatch: f64,
    pub export_loss_bn: f64,
    pub positive_margin: f64,
    pub receipts: f64,
    pub upkeep: f64,
    pub inputs: f64,
    pub service_inputs: f64,
    pub fees: f64,
    pub made_fraction: [f64; 2],

    pub services: f64,
    pub trips: f64,
    pub export_cost: f64,
    pub site_cost: f64,

    pub local_cost: f64,
    pub site_fx: f64,
    pub export_fx: f64,

    pub local_fx: f64,
    pub processors: f64,
    pub forward_tools: f64,
}
impl Orders {
    pub fn total(&self) -> f64 {
        self.export_cost + self.site_cost + self.local_cost
    }
    pub fn fx(&self) -> f64 {
        self.site_fx + self.export_fx + self.local_fx
    }
}
pub struct Context {
    pub export_liquidity_bn: f64,
    pub site: crate::suppliers::Site,
    pub qualified: bool,
    pub t: usize,
    pub choice: Choice,

    pub capacity_ratio: f64,
    pub work_share: f64,
    pub health: f64,
    pub budget: f64,
    pub homes_needed: f64,
    pub demand: f64,
    pub local_fraction: f64,

    pub station_bid: f64,
}
impl Capital {
    pub fn new(d: &Inputs, e: &Economy) -> Self {
        Self {
            sites: crate::construction::Sites::new(d, e),
            outreach: crate::markets::Campaign::new(&d.markets),
            credentials: crate::credentials::Academy::new(d),
            makers: crate::makers::Network::new(&d.makers),
            lines: Queue::new(d.lines.len(), d.lines.iter().map(|s| s.lag).max().unwrap()),

            terminal: false,
            domestic: d
                .design
                .opening
                .commissioned_plant(e.opening_non_oil_factor),

            local_orders: [0.; YEARS],
            wear: 0.,

            purchased: 0.,
        }
    }
    pub fn open(&mut self, t: usize, d: &Inputs, e: &Economy) -> f64 {
        // Sites can deliver their own service upon commissioning. General
        // plant receives the resulting output only at the annual close.
        let commissioned = self.sites.begin(d, e, t + 1);
        self.lines.open(t, self.wear);
        for (i, a) in self.lines.assets.iter().enumerate() {
            self.credentials.capacity(i, a.installed + a.pending);
        }

        if t > 0 {
            self.domestic += self.local_orders[t];
        }
        commissioned
    }
    #[allow(clippy::too_many_arguments)]
    pub fn referrals<const DETAIL: bool>(
        &mut self,
        d: &Inputs,
        e: &Economy,
        year: u32,
        grid: f64,
        offer: &crate::services::Offer,
        paid: &crate::services::Delivered,
        b: &mut crate::engine::Ledger,
    ) {
        self.makers.close::<DETAIL>(
            d,
            e,
            year,
            grid,
            &self.sites,
            offer,
            paid,
            |i| self.lines.assets[i].paid * 1e9 / d.lines[i].price * d.lines[i].renew,
            b,
        )
    }
    pub fn activity_signal(&mut self, line: usize, missing: f64) {
        self.lines.assets[line].unproven += missing;
    }
    pub fn supplier_experience(&mut self, line: usize, bid: f64, filled: f64) {
        let a = &mut self.lines.assets[line].local_inputs;
        a[0] += bid;
        a[1] += filled;
    }
    /// Tender at the expected opening date, using only the customers and
    /// outreach already funded when the investment decision is made.
    // All itineraries compete for a single visitor budget. Project repeat
    // orders against the whole commissioned portfolio, then distribute new
    // trips and investments by route. Existing visitors retain their route.
    fn travel(
        &self,
        d: &Inputs,
        e: &Economy,
        c: &Context,
        planning: bool,
    ) -> (MarketBid, f64, f64) {
        let routes = || {
            d.lines.iter().enumerate().filter_map(|(i, p)| {
                if let Source::Route { annual_slots, .. } = p.source {
                    Some((i, &self.lines.assets[i], annual_slots))
                } else {
                    None
                }
            })
        };
        let Some((i, _, _)) = routes().next() else {
            return (MarketBid::default(), 0., 0.);
        };
        let Source::Route { parent, .. } = d.lines[i].source else {
            unreachable!()
        };
        let limit = if c.choice.pathway & 8 == 0 {
            routes().map(|(_, _, n)| n).sum()
        } else {
            f64::INFINITY
        };
        let mut market = Asset::default();
        for (_, a, _) in routes() {
            market.sourced += a.installed * a.sourced;
            market.installed += a.installed;
            market.prior_paid += if planning { a.paid } else { a.prior_paid };
        }
        if market.installed > 0. {
            market.sourced /= market.installed;
        }
        let mut capacity = market.installed;
        let mut bid = MarketBid::quote(d, e, c, &d.lines[parent], &market, 0);
        bid.orders = bid.orders.min(limit);
        if planning {
            for ahead in 1..=d.lines[i].lag {
                for (j, _, _) in routes() {
                    capacity += self.lines.deliveries
                        [j * self.lines.width + (c.t + ahead) % self.lines.width];
                }
                bid = MarketBid::quote(d, e, c, &d.lines[parent], &market, ahead);
                bid.orders = bid.orders.min(limit);
                market.prior_paid = bid.orders.min(capacity);
            }
        }
        (
            bid,
            if planning {
                capacity
            } else {
                market.prior_paid
            },
            limit,
        )
    }
    pub fn rebid(&mut self, d: &Inputs, e: &Economy, c: &Context) -> f64 {
        // All six corridors bid on the same fleet. Move surplus vehicles
        // before purchasing more. No new load is created by this transfer.
        let mut fleet_net = 0.;
        let mut fleet_gross = 0.;
        for (p, a) in d.lines.iter().zip(&self.lines.assets) {
            if matches!(p.source, Source::Freight { .. }) {
                fleet_net += a.forecast_cost;
                fleet_gross += a.prospective;
            }
        }
        let mut bids = 0.;
        let (travel, rooms, limit) = self.travel(d, e, c, true);
        for (i, p) in d.lines.iter().enumerate() {
            let (parents, rest) = self.lines.assets.split_at_mut(i);
            let a = &mut rest[0];
            if matches!(p.source, Source::Freight { .. }) {
                let rate = fill(fleet_net.max(0.), fleet_gross);
                a.prospective *= rate;
                a.ask *= rate;
            }
            if matches!(p.source, Source::Market { proposed: true, .. }) && p.lag >= YEARS - c.t {
                // No within-horizon order can service this installation.
                a.ask = 0.;
                a.prospective = 0.;
            } else if matches!(p.source, Source::Market { .. }) && p.opens != u32::MAX {
                let mut dated = a.clone();
                let acquired = self.outreach.previous(&d.markets, i);
                let mut prior = a.paid;
                let mut capacity = a.installed;
                for ahead in 1..=p.lag {
                    capacity += self.lines.deliveries
                        [i * self.lines.width + (c.t + ahead) % self.lines.width];
                    dated.prior_paid = (prior - acquired).max(0.);
                    let future = MarketBid::quote(d, e, c, p, &dated, ahead);
                    let residual = (future.pool - future.repeat - future.reached).max(0.);
                    let (new, _) = self.outreach.quote::<false>(
                        &d.markets,
                        c.t + ahead,
                        i,
                        residual,
                        future.pool > 0.,
                    );
                    let order = (future.orders + new).min(future.physical);
                    prior = order.min(capacity);
                    if ahead == p.lag {
                        a.ratio = Some(future.relative);
                        a.prospective = (order - capacity).max(0.) * p.cost;
                        let net = e.collections - p.imported_cost(e) - charges(d, p, 1., 1., 0.);
                        a.ask = if !d.suppliers.screen()
                            || (future.relative <= 1. && net > 0.05 * p.cost)
                        {
                            a.prospective
                        } else {
                            0.
                        };
                    }
                }
            }
            if let Source::Route {
                share,
                annual_slots,
                ..
            } = p.source
            {
                a.ratio = Some(travel.relative);
                let weight = if limit.is_finite() {
                    annual_slots / limit
                } else {
                    share
                };
                a.prospective = (travel.orders - rooms).max(0.) * weight * p.cost;
                a.ask = if (!d.suppliers.screen() || travel.relative <= 1.)
                    && e.collections > p.imported_cost(e)
                {
                    a.prospective
                } else {
                    0.
                };
            }
            if let Source::Workshop {
                parent,
                share,
                landed,
                alternative,
                ..
            } = p.source
            {
                // Tender against the underlying paid cargo. Unsold capacity
                // and future uncollected traffic cannot justify a new shop.
                let cargo = &parents[parent];
                let unit = share * p.price / d.lines[parent].price;
                let repeat = (cargo.renewed * unit).min(a.paid * p.renew);
                let order = if a.booking.open && landed <= alternative {
                    repeat + (cargo.paid * unit - repeat).max(0.) * (1. - landed / alternative)
                } else {
                    0.
                };
                a.prospective = (order - a.installed - a.pending).max(0.) * p.cost;
                a.ask = if e.collections > p.imported_cost(e) {
                    a.prospective
                } else {
                    0.
                };
            }
            if let Source::Maker { index } = p.source {
                let (next, _) = self
                    .makers
                    .bid(&d.makers, index, a.paid, e.new_orders_factor);
                a.prospective = (next - a.installed - a.pending).max(0.) * p.cost;
                a.ask = if e.collections > p.imported_cost(e) {
                    a.prospective
                } else {
                    0.
                };
            }
            a.unproven = 0.;
            bids += a.ask;
        }
        bids
    }
    /// Unspent priority offers return to the same year's general ranking.
    /// A funded route purchases its share of the national itinerary mix.
    pub fn scale_exports(&mut self, d: &Inputs, e: &Economy, year: u32, funds: f64, coverage: f64) {
        self.wear = 0.05 * (1. - coverage);
        let lines = &mut self.lines.assets;
        let mut ranked = Vec::new();
        let (mut travel, mut goods) = (0., 0.);
        let mut travel_rate = 0.;
        for (i, (p, a)) in d.lines.iter().zip(lines.iter_mut()).enumerate() {
            a.requested = a.ask;
            a.ask = 0.;
            if let Source::Route { share, .. } = p.source {
                travel_rate += p.cost * share;
            }
            if a.requested <= 0. {
                continue;
            }
            if matches!(p.source, Source::Route { .. }) {
                travel += a.requested;
            }
            if matches!(p.source,Source::Market{channel,..} if channel>0.) {
                goods += a.requested;
            }
            ranked.push(i);
        }
        let score = |i: usize| {
            let p = &d.lines[i];
            let cost = if matches!(p.source, Source::Route { .. }) {
                travel_rate
            } else {
                p.cost
            };
            (e.collections - p.imported_cost(e) - charges(d, p, 1., 1., 0.)) / cost
        };
        ranked.sort_by(|&i, &j| score(j).total_cmp(&score(i)));
        let mut left = funds;
        let mut factories = if year <= e.works_advance_through {
            funds * e.factory_advance_share
        } else {
            0.
        };
        for &i in &ranked {
            if !d.lines[i].service {
                let amount = factories.min(lines[i].requested);
                lines[i].ask = amount;
                left -= amount;
                factories -= amount;
                if matches!(d.lines[i].source,Source::Market{channel,..} if channel>0.) {
                    goods -= amount;
                }
            }
        }
        let tourism = fill(left * e.visitor_priority, travel);
        let product = fill(left * e.related_product_priority, goods);
        for &i in &ranked {
            let rate = match d.lines[i].source {
                Source::Route { .. } => tourism,
                Source::Market { channel, .. } if channel > 0. => product,
                _ => continue,
            };
            let a = &mut lines[i];
            let extra = (a.requested - a.ask) * rate;
            left -= extra;
            a.ask += extra;
        }
        let mut routes = false;
        for &i in &ranked {
            if left <= 0. {
                break;
            }
            if matches!(d.lines[i].source, Source::Route { .. }) {
                if !routes {
                    let amount = left.min(travel * (1. - tourism));
                    for (p, a) in d.lines.iter().zip(lines.iter_mut()) {
                        if matches!(p.source, Source::Route { .. }) {
                            a.ask += amount * a.requested / travel;
                        }
                    }
                    left -= amount;
                    routes = true;
                }
            } else {
                let a = &mut lines[i];
                let amount = left.min(a.requested - a.ask);
                a.ask += amount;
                left -= amount;
            }
        }
    }
    pub fn site_bid(&self, index: usize) -> f64 {
        self.sites.assets[index].ask
    }
    pub fn delivered(&self, index: usize) -> f64 {
        self.lines.assets[index].delivered
    }
    pub fn collected(&self, index: usize) -> f64 {
        self.lines.assets[index].paid
    }
    pub fn repeat(&self, index: usize) -> f64 {
        self.lines.assets[index].renewed
    }
    pub fn operational(&self, index: usize) -> f64 {
        self.sites.assets[index].installed
    }
    pub fn units(&self, d: &Inputs, key: &str) -> f64 {
        self.sites.assets[d.sites.iter().position(|s| s.id == key).unwrap()].installed
    }
    pub fn reach(&self, d: &Inputs, key: &str) -> f64 {
        let index = d.sites.iter().position(|s| s.id == key).unwrap();
        self.sites.assets[index].installed / d.sites[index].quantity
    }
    pub fn orders(&mut self, d: &Inputs, e: &Economy, c: &Context) -> Orders {
        let t = c.t;
        let mut q = Orders::default();

        let mut bids = 0.;
        let year = 2027 + t as u32;

        let processing = c.choice.pathway & 1 != 0 && self.terminal;
        let reopened = self.sites.rail_rehab_bn + 1e-9 >= crate::transport::RAIL_REHAB_BN;
        // Capture last year's paid business before any parent's current delivery changes.
        for (i, a) in self.lines.assets.iter_mut().enumerate() {
            a.prior_paid = (a.paid - self.outreach.previous(&d.markets, i)).max(0.);
        }
        let (travel, returning, _) = self.travel(d, e, c, false);
        // Source units are last year's delivered units. Finish discovering orders
        // before overwriting any parent's volume.
        for (i, p) in d.lines.iter().enumerate() {
            let old = &self.lines.assets[i];

            let mut booking = crate::transport::Booking::default();
            let mut tender = MarketBid::default();
            let mut commissioning = None;
            let mut freight_order = None;
            match p.source {
                Source::Market { .. } => {
                    if p.name != "Tourism & hospitality" && p.name != "Logistics & distribution" {
                        tender = MarketBid::quote(d, e, c, p, old, 0);
                    }
                    if p.opens != u32::MAX
                        && !(matches!(p.source, Source::Market { proposed: true, .. })
                            && p.lag >= YEARS - c.t)
                    {
                        commissioning = Some(MarketBid::quote(d, e, c, p, old, p.lag));
                    }
                }
                Source::Route { share, .. } => {
                    let mut bid = travel;
                    bid.pool *= share;
                    bid.contested *= share;
                    bid.reached *= share;
                    bid.bids *= share;
                    bid.won *= share;
                    bid.repeat = if returning > 0. {
                        travel.repeat * old.prior_paid / returning
                    } else {
                        0.
                    };
                    bid.orders = bid.repeat + (travel.orders - travel.repeat).max(0.) * share;
                    tender = bid;
                    commissioning = Some(bid);
                }
                Source::Freight {
                    loads,
                    landed,
                    alternative,
                    rail,
                    ..
                } => {
                    booking.open = year >= p.opens && (!rail || reopened);
                    if year + p.lag as u32 >= p.opens
                        && (!rail || reopened)
                        && landed <= alternative
                    {
                        let future_pool = loads
                            * (1. + d.freight_growth).powi((year + p.lag as u32 - p.opens) as i32)
                            * p.price
                            / 1e9
                            * e.new_orders_factor;
                        let returning = (old.prior_paid * p.renew).min(future_pool);
                        freight_order = Some(
                            returning
                                + (future_pool - returning) * (1. - landed / alternative) * p.renew,
                        );
                    }
                    if booking.open {
                        booking.pool =
                            loads * (1. + d.freight_growth).powi((year - p.opens) as i32) * p.price
                                / 1e9
                                * e.new_orders_factor;
                        if landed <= alternative {
                            booking.returning = (old.prior_paid * p.renew).min(booking.pool);
                            booking.fresh = (booking.pool - booking.returning)
                                * (1. - landed / alternative)
                                * p.renew;
                        }
                    }
                }
                Source::Workshop {
                    parent,
                    share,
                    landed,
                    alternative,
                    ..
                } => {
                    booking.open = processing;
                    if processing && landed <= alternative {
                        let lane = &self.lines.assets[parent].booking;
                        let unit = share * p.price / d.lines[parent].price;
                        booking.pool = (lane.returning + lane.fresh) * unit;
                        booking.returning = (old.prior_paid * p.renew).min(lane.returning * unit);
                        booking.fresh =
                            (booking.pool - booking.returning) * (1. - landed / alternative);
                    }
                }
                Source::Maker { .. } => (),
            };
            // A repeat occupies a place in the same book. Only collected prior
            // business can renew. New awards depend on unserved demand.
            let book = tender.pool;
            let (orders, repeat) = match p.source {
                Source::Market { .. } | Source::Route { .. } => (tender.orders, tender.repeat),
                Source::Freight { .. } | Source::Workshop { .. } => {
                    (booking.returning + booking.fresh, booking.returning)
                }
                Source::Maker { index } => {
                    self.makers
                        .bid(&d.makers, index, old.prior_paid, e.new_orders_factor)
                }
            };
            // New customer programmes compete only for the still-unallocated
            // part of the product budget. Repeat business is already reserved.
            let eligible = (year >= p.opens || commissioning.is_some()) && book > 0.;
            let (additional, retained) = self.outreach.quote::<true>(
                &d.markets,
                t,
                i,
                if eligible {
                    (book
                        - if commissioning.is_some() {
                            tender.reached + repeat
                        } else {
                            orders
                        })
                    .max(0.)
                } else {
                    0.
                },
                eligible,
            );
            let a = &mut self.lines.assets[i];
            a.generic_repeat = repeat;
            // A contact cannot expand the physical food or medical service offer.
            a.requested_sales = tender.repeat + tender.won + additional;
            let orders = if matches!(p.source, Source::Market { .. }) {
                a.requested_sales.min(tender.physical)
            } else {
                orders + additional
            };
            let repeat = (repeat + retained).min(orders);

            // Lane, processing and creative bids have their own customer books.
            // Describe those offers without creating a second generic buyer pool.
            let direct = match p.source {
                Source::Maker { index } => Some((
                    d.makers.opening_ratio(index),
                    self.makers.prospects(&d.makers, index),
                )),
                Source::Freight {
                    landed,
                    alternative,
                    ..
                }
                | Source::Workshop {
                    landed,
                    alternative,
                    ..
                } => Some((
                    landed / alternative,
                    (booking.pool - booking.returning).max(0.),
                )),
                _ => None,
            };
            if let Some((ratio, prospects)) = direct {
                tender.relative = ratio;
                tender.contested = prospects;
                tender.reached = prospects;
                tender.bids = prospects;
                tender.won = orders - repeat;
            }
            a.tender = tender;
            a.ratio = commissioning
                .map(|o| o.relative)
                .or(direct.map(|(ratio, _)| ratio));
            let forecast =
                commissioning.map_or(freight_order.unwrap_or(orders), |o| o.orders + additional);
            a.forecast_cost = (forecast - a.installed - a.pending) * p.cost;
            a.prospective = a.forecast_cost.max(0.);
            a.ask = if (commissioning.is_some() || p.opens <= year.saturating_add(p.lag as u32))
                && (!d.suppliers.screen() || a.ratio.is_none_or(|r| r <= 1.))
                && e.collections > p.imported_cost(e)
            {
                a.prospective
            } else {
                0.
            };
            if !matches!(p.source, Source::Workshop { .. }) {
                bids += a.ask;
            }
            a.orders = if eligible || year >= p.opens {
                orders
            } else {
                0.
            };
            a.repeat = repeat;
            a.delivered = a.orders.min(a.installed);
            if let Source::Route {
                peak,
                peak_slots,
                quiet_slots,
                ..
            } = p.source
            {
                booking.peak = (a.orders * peak).min(a.installed * peak_slots);
                booking.quiet = (a.orders * (1. - peak)).min(a.installed * quiet_slots);
                a.delivered = booking.peak + booking.quiet;
            }
            a.booking = booking;
        }
        // Carriers share a single national fleet. Honour return traffic
        // before assigning remaining slots across new customers.
        let mut fleet = [0.; 3];
        for (a, p) in self.lines.assets.iter().zip(&d.lines) {
            if matches!(p.source, Source::Freight { .. }) {
                fleet[0] += a.installed;
                fleet[1] += a.booking.returning;
                fleet[2] += a.booking.fresh;
            }
        }
        for (i, (a, p)) in self.lines.assets.iter_mut().zip(&d.lines).enumerate() {
            if matches!(p.source, Source::Freight { .. }) {
                let before = a.installed;
                a.repeat = a.booking.returning * fill(fleet[0], fleet[1]);
                a.delivered = a.repeat + a.booking.fresh * fill(fleet[0] - fleet[1], fleet[2]);
                let excess = (fleet[0] - fleet[1] - fleet[2]).max(0.);
                a.installed = a.delivered
                    + if fleet[0] > 0. {
                        excess * before / fleet[0]
                    } else {
                        0.
                    };
                a.transfer = a.installed - before;
            }
            self.credentials.request(i, a.delivered, a.orders);
        }
        self.credentials.dispatch(d);
        // The same trunk roads and trained staff constrain every corridor.
        // Divide the usable slots only after those shared resources clear.
        let mut freight_rate = None;
        for (i, (a, p)) in self.lines.assets.iter_mut().zip(&d.lines).enumerate() {
            if matches!(p.source, Source::Freight { .. }) {
                let &mut (skill, network) =
                    freight_rate.get_or_insert_with(|| self.credentials.fractions(d, i));
                let rate = skill * network.min(c.capacity_ratio);
                if fleet[0] > 0. && rate > 0. && rate < 1. {
                    let usable = fleet[0].min(fleet[1] + fleet[2]) * rate;
                    let share = a.booking.returning * fill(usable, fleet[1])
                        + a.booking.fresh * fill(usable - fleet[1], fleet[2]);
                    let original = a.installed - a.transfer;
                    a.delivered = share / rate;
                    a.installed = a.delivered
                        + (fleet[0] - fleet[1] - fleet[2]).max(0.) * original / fleet[0];
                    a.transfer = a.installed - original;
                    a.repeat = a.booking.returning;
                }
            }
        }
        // Screen the whole portfolio against uncommitted FX and producer
        // cash. Profitable orders need no subsidy. Reserve the fraction of
        // a loss the two accounts can actually bear before collecting sales.
        let shortfall = d
            .lines
            .iter()
            .zip(&self.lines.assets)
            .enumerate()
            .map(|(i, (p, a))| {
                let (skill, network) = self.credentials.fractions(d, i);
                let volume = a.delivered * skill * network.min(c.capacity_ratio);
                let uncollected = self
                    .outreach
                    .at_risk(&d.markets, i, a.requested_sales, volume);
                let fee = charges(
                    d,
                    p,
                    a.installed * c.capacity_ratio,
                    volume,
                    a.repeat.min(volume),
                );
                volume * p.imported_cost(e) + fee - (volume - uncollected) * e.collections
            })
            .sum::<f64>();
        let dispatch = if shortfall > 0. {
            fill(c.export_liquidity_bn, shortfall)
        } else {
            1.
        };
        // FX and network access are checked first. Paid buyers cannot
        // receive an order that lacks a staffed production shift.
        let operable = dispatch;
        let dispatch = operable * c.work_share;
        // A reduced schedule still honours the common freight book in
        // renewal order. Redistribute actual loads across lanes after shifts
        // clear, preserving the mix on which the carrier quoted its fees.
        let freight_contract = freight_rate.map_or(0., |(skill, network)| {
            fleet[0].min(fleet[1] + fleet[2]) * skill * network.min(c.capacity_ratio)
        });
        let freight_volume = freight_contract * dispatch;
        q.dispatch = operable;
        q.export_loss_bn = shortfall.max(0.);
        for (i, p) in d.lines.iter().enumerate() {
            let (skills, network) = self.credentials.fractions(d, i);
            let (parents, rest) = self.lines.assets.split_at_mut(i);
            let a = &mut rest[0];
            if matches!(p.source, Source::Workshop { .. }) {
                bids += a.ask;
            }
            a.skill_gap = a.delivered * (1. - skills);
            a.delivered -= a.skill_gap;
            let contract = a.delivered * network.min(c.capacity_ratio);
            let repeat = self.outreach.booked_repeat(
                &d.markets,
                i,
                a.requested_sales,
                contract,
                a.generic_repeat,
                a.repeat,
            );
            if c.work_share < 1. {
                let booked = contract * operable;
                let fees = charges(
                    d,
                    p,
                    a.installed * c.capacity_ratio * operable,
                    booked,
                    repeat * operable,
                );
                q.staff_export_gap_bn +=
                    (1. - c.work_share) * (booked * (1. - p.imported_cost(e)) - fees).max(0.);
            }
            // Access to the physical network is distinct from liquidity,
            // utility interruptions and general workforce availability.
            a.network_gap = a.delivered * (1. - network);
            let undelivered = a.delivered * (1. - network.min(c.capacity_ratio) * dispatch);
            a.dispatch_gap = (undelivered - a.network_gap).max(0.);
            a.delivered -= undelivered;
            a.repeat = a.repeat.min(a.delivered);
            // Keep costs of booked processing even when a shipment fails
            // to arrive. Match repeats to the paid fraction of returning loads.
            a.marketed_repeat = repeat * dispatch;
            if matches!(p.source, Source::Freight { .. }) && dispatch < 1. && freight_contract > 0.
            {
                let repeated = a.booking.returning * fill(freight_volume, fleet[1]);
                let delivered =
                    repeated + a.booking.fresh * fill(freight_volume - fleet[1], fleet[2]);
                a.dispatch_gap += a.delivered - delivered;
                a.delivered = delivered;
                a.repeat = repeated;
                a.marketed_repeat = delivered * (fleet[1] / freight_contract).min(1.);
            }
            a.marketed = a.delivered;
            if let Source::Workshop {
                parent,
                share,
                landed,
                alternative,
                ..
            } = p.source
            {
                let cargo = &parents[parent];
                let unit = share * p.price / d.lines[parent].price;
                let returning = cargo.booking.returning;
                let repeat = if returning > 0. {
                    a.generic_repeat * cargo.renewed / returning
                } else {
                    0.
                };
                let available = repeat
                    + (cargo.paid * unit - repeat).max(0.) * (1. - landed / alternative).max(0.);
                a.repeat = a.repeat.min(repeat);
                a.delivered = a.delivered.min(available);
                a.dispatch_gap += a.marketed - a.delivered;
            }
            let (receipts, renewed, delivered_repeat) = if matches!(p.source, Source::Market { .. })
            {
                self.outreach.collect(
                    &d.markets,
                    e,
                    crate::markets::Delivery {
                        t,
                        line: i,
                        ordered: a.requested_sales,
                        delivered: a.delivered,
                        generic_repeat: a.generic_repeat,
                        capacity: a.installed > 0.,
                    },
                )
            } else {
                (
                    a.delivered * e.collections,
                    a.repeat * e.collections,
                    a.repeat,
                )
            };
            a.paid = receipts;
            a.renewed = renewed;
            a.repeat = delivered_repeat;

            // Channel and after-sales capacity are purchased for the installed
            // line for its operable share of the year. Acquisition applies
            // once to new deliveries. A failed
            // collection does not undo service already supplied to a buyer.
            a.fees = charges(
                d,
                p,
                a.installed * c.capacity_ratio * dispatch,
                a.marketed,
                a.marketed_repeat,
            );
            // Before local substitution, each operating line must provide
            // for upkeep, payroll and the export levy. Losses reduce the
            // portfolio's claim even if other lines are profitable.
            let operating = receipts - a.fees - a.delivered * p.imported_cost(e);
            let renewal = 0.05 * p.cost * a.installed;
            let margin = operating
                - renewal
                - 0.25 * operating.max(0.)
                - e.export_tax * (operating - renewal).max(0.);
            q.export_margin += margin;
            q.positive_margin += margin.max(0.);
            q.fees += a.fees;
            q.upkeep += 0.05 * p.cost * a.installed;
            q.receipts += receipts;
            q.inputs += a.delivered * p.imported_cost(e);
            if p.service {
                q.services += receipts;
                q.service_inputs += a.delivered * p.imported_cost(e);
            }
            if matches!(p.source, Source::Route { .. }) {
                q.trips += a.delivered * 1000. / p.price;
            }
            if matches!(p.source, Source::Freight { rail: true, .. }) && receipts > 0. {
                self.terminal = true;
            }
        }
        q.export_cost = bids;
        let mut sites = 0.;
        for (a, s) in self.sites.assets.iter_mut().zip(&d.sites) {
            let target = if s.id == "homes" {
                c.homes_needed
            } else {
                a.target
            };
            let remaining = (target - a.started).max(0.);
            a.ask = remaining * s.cost / 1e9;
            sites += a.ask;
        }

        let local = (c.demand - self.domestic).max(0.) * d.design.build.ratio
            + self.domestic * e.depreciation * d.design.build.ratio;

        let initial_export = q.export_cost.min(c.budget * e.export_fraction(year));
        let flexible = (c.budget - initial_export).max(0.);
        // Compare annual instalments on the outstanding site programme with
        // immediate orders. Rebid any unpaid share next year.
        let years = (YEARS - t) as f64;
        let annual_sites = sites / years.sqrt();
        // Close the forward grid deficit before allocating the residual budget.
        let reserve = c.station_bid.min(flexible);
        let ratio = fill(flexible - reserve, annual_sites + local);

        q.local_cost = local * ratio;
        let site_fraction = fill((flexible - reserve - q.local_cost).max(0.), sites);
        let progress = 1. - libm::pow(1. - (t + 1) as f64 / YEARS as f64, d.design.build.early);
        let share = (0.5 + (e.capital_import_share - 0.5) * progress) * (1. - c.local_fraction);
        for (a, s) in self.sites.assets.iter_mut().zip(&d.sites) {
            a.ask *= site_fraction;
            q.site_cost += a.ask;
            q.site_fx += a.ask * (1. - s.civil) * (1. - c.local_fraction);
        }
        q.export_fx = initial_export * share;
        q.local_fx = q.local_cost * share;

        q
    }
    pub fn settle<const DETAIL: bool>(
        &mut self,
        d: &Inputs,
        e: &Economy,
        c: &Context,
        q: &Orders,
        processing: &crate::materials::ResultOfProcessing,
        ledger: &mut crate::engine::Ledger,
    ) {
        let t = c.t;
        let year = 2027 + t as u32;
        for (i, p) in d.lines.iter().enumerate() {
            let a = &mut self.lines.assets[i];
            let investment = a.ask;
            let collected = a.paid;
            let bill = a.delivered * p.imported_cost(e);
            let made = bill * q.made_fraction[p.service as usize];
            let [domestic, fulfilled] = std::mem::take(&mut a.local_inputs);
            // After local processing, the next quote faces only the
            // remaining input exposure. The saving itself was settled once.
            let exposure = bill - processing.saving_for(d, i) + domestic;
            a.sourced = if exposure > 0. {
                ((made + fulfilled) / exposure).min(1.)
            } else {
                0.
            };
            let imports = bill - made * (1. - e.tool_raw_share - e.tool_advanced_share);
            let operating = collected - bill - a.fees;
            let upkeep = 0.05 * p.cost * a.installed;
            let margin = operating
                - upkeep
                - 0.25 * operating.max(0.)
                - e.export_tax * (operating - upkeep).max(0.);
            let after_claims = margin - margin.max(0.) * q.owner_ratio;
            self.outreach.post::<DETAIL>(
                &d.markets,
                ledger,
                crate::markets::Invoice {
                    index: i,
                    year,
                    paid: collected,
                    delivered: a.delivered,
                    imported: imports - processing.saving_for(d, i),
                    fees: a.fees,
                    after_claims,
                },
            );
            if DETAIL {
                let line = Line {
                    processor_saving_bn: 0.,
                    buyer_pool_bn: a.tender.pool,
                    generic_repeat_bn: a.generic_repeat,
                    contested_bn: a.tender.contested,
                    reached_bn: a.tender.reached,
                    bids_bn: a.tender.bids,
                    won_bn: a.tender.won,
                    relative_cost: a.tender.relative,
                    channels: a.tender.channels,
                    service: a.tender.service,
                    terms: a.tender.terms,
                    quote_fixed: a.tender.quote.fixed,
                    quote_external: a.tender.quote.external,
                    quote_freight: a.tender.quote.freight,
                    quote_water: a.tender.quote.water,
                    quote_power: a.tender.quote.power,
                    quote_saving: a.tender.quote.saving,
                    quote_rival: a.tender.quote.rival,
                    commissioning_ratio: a.ratio,
                    prospective_bn: a.prospective,
                    capital_bid_bn: a.requested,
                    pooled_capacity_bn: a.transfer,
                    owner_accrual_bn: margin - after_claims,
                    pathway: c.choice.pathway,
                    year: 2027 + t as u32,
                    product: p.name.clone(),
                    industry: d.industries[p.sector].industry.clone(),
                    eligible_orders_bn: a.orders,
                    capacity_bn: a.installed,
                    delivered_bn: a.delivered,
                    receipts_bn: collected,
                    net_fx_bn: collected - imports - a.fees,
                    fees_bn: a.fees,
                    repeat_bn: a.renewed,
                    delivered_repeat_bn: a.repeat,
                    marketed_bn: a.marketed,
                    marketed_repeat_bn: a.marketed_repeat,
                    investment_bn: investment,
                    imported_inputs_bn: imports,
                    iraqi_inputs_bn: made,
                    skills_gap_bn: a.skill_gap,
                    network_gap_bn: a.network_gap,
                    dispatch_gap_bn: a.dispatch_gap,
                };
                crate::transport::post(ledger, d, e, p, &line, a.booking);
                ledger.lines.push(line);
            }
            if let Source::Maker { index } = p.source {
                self.makers.sell::<DETAIL>(
                    &d.makers,
                    e,
                    index,
                    a.orders,
                    a.prior_paid,
                    a.paid,
                    a.renewed,
                    a.delivered,
                    ledger.lines.last(),
                    margin,
                    margin - after_claims,
                    &mut ledger.makers,
                );
            }
            self.lines.buy(i, t, p.lag, investment / p.cost);
            let a = &self.lines.assets[i];
            self.credentials.commit(i, a.installed + a.pending);
        }

        // Product totals and the gateway must value the same accepted
        // substitutions. Reclassify inputs before aggregating the branches.
        if DETAIL {
            crate::materials::adjust_lines(ledger, d, processing);
        }
        self.credentials
            .close::<DETAIL>(d, e, year, &mut self.sites, ledger);
        self.outreach.close::<DETAIL>(&d.markets, e, year, ledger);
        if t + 1 < YEARS {
            // Dedicated processors are part of national plant. They enter
            // the qualified supplier stock separately, never a second
            // investment invoice. Forward orders have no capacity yet.
            self.local_orders[t + 1] =
                (q.local_cost - q.forward_tools).max(0.) / d.design.build.ratio;
        }

        self.purchased = self.purchased * (1. - e.depreciation) + q.total();
    }
}
fn charges(
    d: &Inputs,
    p: &crate::inputs::Product,
    installed: f64,
    delivered: f64,
    repeat: f64,
) -> f64 {
    let terms = if p.buyer_terms {
        d.design.build.terms / 100.
    } else {
        0.
    };
    let channels = p.channels(d);
    let service = d.design.build.service / 100.;
    installed * (0.012 * channels + 0.008 * service + 0.002 * terms)
        + 0.03 * channels * (delivered - repeat)
        + delivered * (0.01 * service + 0.015 * terms)
}
#[cfg(test)]
#[test]
fn signed_orders_beyond_the_last_year_still_reduce_future_bids() {
    let mut q = Queue::new(1, 2);
    q.open(YEARS - 2, 0.);
    q.buy(0, YEARS - 2, 2, 10.);
    q.open(YEARS - 1, 0.);
    assert_eq!(q.assets[0].installed, 0.);
    assert_eq!(q.assets[0].pending, 10.);
    assert_eq!(q.deliveries[YEARS % q.width], 10.);
    q.open(YEARS, 0.);
    assert_eq!(q.assets[0].installed, 10.);
    assert_eq!(q.assets[0].pending, 0.);
}

pub fn fill(available: f64, requested: f64) -> f64 {
    if requested > 0. {
        (available / requested).clamp(0., 1.)
    } else {
        1.
    }
}
