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
            pool,
            reach,
            cost,
            price_ratio,
            profile,
            gain,
            food,
            medical,
        } = p.source
        else {
            unreachable!()
        };
        let plan = &d.design.build;
        let t = (c.t + 1 + ahead) as i32;
        let year = 2026 + t;
        let start = (if p.name == "Tourism & hospitality" {
            2029
        } else {
            p.opens
        })
        .saturating_sub(if c.qualified { plan.lead } else { 0 })
        .max(2029);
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
        let channels = support * plan.channel / 100.;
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
        let base = cost * ((1. - gain - edge) / (1. - plan.rival / 100.)).powi(t);
        let relative = quote.delivered(base / (1. - plan.reaction / 100.)) * price_ratio;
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
            pool * e.new_orders_factor * (1. + e.annual_market_growth).powi(year - 2050)
        } else {
            0.
        };
        let loyalty = (p.renew + effect * (0.16 * service + 0.035 * terms) + 0.2 * (1. - relative))
            .clamp(0., 1.)
            * (0.35 + 0.65 * competitive);
        let repeat = (old.prior_paid * loyalty).min(pool).min(physical);
        let contested = (pool - repeat) * plan.contest / 100.;
        let reached = contested * (entry * reach * (1. + 1.75 * channels * effect)).min(1.);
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
    ratio: Option<f64>,
    sourced: f64,
    paid: f64,
    renewed: f64,
    generic_repeat: f64,
    fees: f64,
    prior_paid: f64,
    booking: crate::transport::Booking,
    installed: f64,
    pending: f64,
    ask: f64,
    delivered: f64,
    orders: f64,
    skill_gap: f64,
    network_gap: f64,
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
        if lag < YEARS - t {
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
    pub fn scale_exports(&mut self, fraction: f64, coverage: f64) {
        self.wear = 0.05 * (1. - coverage);
        for a in &mut self.lines.assets {
            a.ask *= fraction;
        }
    }
    pub fn site_bid(&self, index: usize) -> f64 {
        self.sites.assets[index].ask
    }
    pub fn delivered(&self, index: usize) -> f64 {
        self.lines.assets[index].delivered
    }
    pub fn repeat(&self, index: usize) -> f64 {
        self.lines.assets[index].repeat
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
        let rail = d.sites.iter().position(|s| s.id == "rail").unwrap();
        let reopened = self.sites.assets[rail].installed * d.sites[rail].cost / 1e9 + 1e-9
            >= crate::transport::RAIL_REHAB_BN;
        // Capture last year's paid business before any parent's current delivery changes.
        for a in &mut self.lines.assets {
            a.prior_paid = a.paid;
        }
        let expand = c.choice.pathway & 8 != 0;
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
                    if p.opens != u32::MAX {
                        tender = MarketBid::quote(d, e, c, p, old, 0);
                        commissioning = Some(MarketBid::quote(d, e, c, p, old, p.lag));
                    }
                }
                Source::Route {
                    parent,
                    share,
                    annual_slots,
                    ..
                } => {
                    // Share a single visitor budget. Route availability limits
                    // the offer independently of the national cost comparison.
                    let route_bid = |ahead| {
                        let mut bid = MarketBid::quote(d, e, c, &d.lines[parent], old, ahead);
                        bid.pool *= share;
                        bid.contested *= share;
                        bid.reached *= share;
                        bid.bids *= share;
                        bid.won *= share;
                        bid.repeat = bid.repeat.min(bid.pool);
                        bid.orders = (bid.repeat + bid.won).min(bid.pool);
                        if !expand {
                            bid.orders = bid.orders.min(annual_slots);
                        }
                        bid.repeat = bid.repeat.min(bid.orders);
                        bid
                    };
                    tender = route_bid(0);
                    commissioning = Some(route_bid(p.lag));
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
            let (additional, retained) = self.outreach.quote(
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
            let orders = orders + additional;
            let repeat = repeat + retained;
            a.tender = tender;
            a.ratio = commissioning.map(|o| o.relative);
            let forecast =
                commissioning.map_or(freight_order.unwrap_or(orders), |o| o.orders + additional);
            a.prospective = (forecast - a.installed - a.pending).max(0.) * p.cost;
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
            self.credentials.request(i, a.delivered);
        }
        self.credentials.dispatch(d);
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
                let uncollected = self.outreach.at_risk(&d.markets, i, a.orders, volume);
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
        q.dispatch = dispatch;
        q.export_loss_bn = shortfall.max(0.);
        for (i, p) in d.lines.iter().enumerate() {
            let (skills, network) = self.credentials.fractions(d, i);
            let (parents, rest) = self.lines.assets.split_at_mut(i);
            let a = &mut rest[0];
            if let Source::Workshop {
                parent,
                share,
                landed,
                alternative,
                ..
            } = p.source
            {
                // The same paid shipment must arrive before work can be sold.
                let cargo = &parents[parent];
                let unit = share * p.price / d.lines[parent].price * e.collections;
                let return_limit = cargo.repeat * unit;
                let repeat = a.repeat.min(return_limit);
                let accessible = repeat
                    + (cargo.delivered * unit - repeat).max(0.)
                        * (1. - landed / alternative).max(0.);
                a.repeat = repeat;
                a.delivered = a.delivered.min(accessible);
                a.ask = a
                    .ask
                    .min((accessible - a.installed - a.pending).max(0.) * p.cost);
                bids += a.ask;
            }
            a.skill_gap = a.delivered * (1. - skills);
            a.delivered -= a.skill_gap;
            a.network_gap = a.delivered * (1. - network.min(c.capacity_ratio) * dispatch);
            a.delivered -= a.network_gap;
            a.repeat = a.repeat.min(a.delivered);
            let (receipts, renewed, delivered_repeat) = if matches!(p.source, Source::Market { .. })
            {
                self.outreach.collect(
                    &d.markets,
                    e,
                    crate::markets::Delivery {
                        t,
                        line: i,
                        ordered: a.orders,
                        delivered: a.delivered,
                        generic_repeat: a.generic_repeat,
                        capacity: a.installed > 0.
                            && year
                                >= p.opens
                                    .saturating_sub(if c.qualified {
                                        d.design.build.lead
                                    } else {
                                        0
                                    })
                                    .max(2029)
                            && skills > 0.
                            && network > 0.
                            && c.capacity_ratio > 0.,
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
                a.delivered,
                a.repeat,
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
        let export_fraction = fill(c.budget * e.export_share, bids);
        for a in &mut self.lines.assets {
            a.ask *= export_fraction;
            q.export_cost += a.ask;
        }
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

        let flexible = (c.budget - q.export_cost).max(0.);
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
        q.export_fx = q.export_cost * share;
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
            a.sourced = if bill > 0. { made / bill } else { 0. };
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
                    imported: imports,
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
                    capital_bid_bn: a.ask,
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
                    investment_bn: investment,
                    imported_inputs_bn: imports,
                    iraqi_inputs_bn: made,
                    skills_gap_bn: a.skill_gap,
                    network_gap_bn: a.network_gap,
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
    let channels = d.design.build.channel / 100.;
    let service = d.design.build.service / 100.;
    installed * (0.012 * channels + 0.008 * service + 0.002 * terms)
        + 0.03 * channels * (delivered - repeat)
        + delivered * (0.01 * service + 0.015 * terms)
}
pub fn fill(available: f64, requested: f64) -> f64 {
    if requested > 0. {
        (available / requested).clamp(0., 1.)
    } else {
        1.
    }
}
