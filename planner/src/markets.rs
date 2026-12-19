//! Export development in the national settlement. Work budgets are USD millions
//! equivalent, buyer sales are USD billions, prices are USD per physical unit.
//! Prospects are scenario inputs. Only collected deliveries become receipts.
use crate::{
    data,
    engine::{Ledger, YEARS},
    inputs::{Economy, Product},
};
use anyhow::{Context, Result, ensure};
use serde::{
    Deserialize, Deserializer, Serialize,
    de::{MapAccess, Visitor},
};
use std::{
    collections::{BTreeMap, BTreeSet},
    path::Path,
};

// Preserve the public proposal's ordering on both builds.
fn pairs<'de, D: Deserializer<'de>, T: Deserialize<'de>>(
    d: D,
) -> Result<Vec<(String, T)>, D::Error> {
    struct Ordered<T>(std::marker::PhantomData<T>);
    impl<'de, T: Deserialize<'de>> Visitor<'de> for Ordered<T> {
        type Value = Vec<(String, T)>;
        fn expecting(&self, f: &mut std::fmt::Formatter) -> std::fmt::Result {
            f.write_str("named proposal lines")
        }
        fn visit_map<M: MapAccess<'de>>(self, mut m: M) -> Result<Self::Value, M::Error> {
            let mut items = Vec::new();
            while let Some(entry) = m.next_entry()? {
                items.push(entry)
            }
            Ok(items)
        }
    }
    d.deserialize_map(Ordered(std::marker::PhantomData))
}
#[derive(Deserialize)]
struct Plan {
    #[serde(deserialize_with = "pairs")]
    projects: Vec<(String, Project)>,
    buyers: Vec<Buyer>,
    response: f64,
}
#[derive(Deserialize)]
struct Project {
    lead: String,
    activity: String,
    benefit: String,
    start: u32,
    end: u32,
    lag: usize,
    #[serde(deserialize_with = "pairs")]
    lines: Vec<(String, [f64; 2])>,
}
#[derive(Deserialize)]
struct Expansion {
    programmes: Vec<Partner>,
}
#[derive(Deserialize)]
struct Partner {
    project: String,
    lead: String,
    activity: String,
    benefit: String,
    lag: usize,
    bid_m: f64,
}
#[derive(Deserialize)]
struct Route {
    id: String,
    partner: String,
    product: String,
    buyer: String,
    route: String,
    rival: String,
    unit: String,
    price: f64,
    rival_price: f64,
    prospects: f64,
    contacts: f64,
    trial: f64,
    renewal: f64,
}
#[derive(Deserialize, PartialEq)]
struct Buyer {
    id: String,
    project: String,
    destination: String,
    distributor: String,
    evidence: String,
    buyer: String,
    alternative: String,
    product: String,
    unit: String,
    price: f64,
    rival: f64,
    budget_m: f64,
    buyers: f64,
    contacts: f64,
    qualification: f64,
    trial_units: f64,
    repeat_units: f64,
    renewal: f64,
    returns: f64,
    collection: f64,
    duty: f64,
    preference: f64,
    origin_verified: bool,
    utilisation: f64,
    delivery: f64,
    documents: f64,
    delay: f64,
    testing: f64,
    permitted: bool,
    #[serde(deserialize_with = "pairs")]
    channels: Vec<(String, f64)>,
}
impl Buyer {
    fn border(&self) -> (f64, f64) {
        let rate = if self.origin_verified {
            self.duty - (self.duty - self.preference).max(0.) * self.utilisation
        } else {
            self.duty
        };
        (
            rate,
            self.price * (1. + rate) + self.delivery + self.documents + self.delay + self.testing,
        )
    }
}
struct Offer {
    buyer: Buyer,
    project: usize,
    line: usize,
    rate: f64,
    landed: f64,
}
struct Programme {
    label: String,
    terms: Project,
    local: f64,
    foreign: f64,
}
pub struct Catalogue {
    programmes: Vec<Programme>,
    offers: Vec<Offer>,
    by_line: Vec<Vec<usize>>,
    budget: Vec<f64>,
    response: f64,
}
fn identity(name: &str) -> String {
    name.split_whitespace()
        .collect::<Vec<_>>()
        .join(" ")
        .to_lowercase()
}
impl Catalogue {
    pub fn read(root: &Path, lines: &[Product]) -> Result<Self> {
        let mut plan: Plan = serde_json::from_slice(&data::read(root.join("relationships.json"))?)?;
        let expansion: Expansion =
            serde_json::from_slice(&data::read(root.join("overseas.json"))?)?;
        let template = plan
            .projects
            .iter()
            .find(|(n, _)| n == "Jordan")
            .context("Jordan office")?
            .1
            .lines
            .clone();
        let base = template.iter().flat_map(|(_, w)| w).sum::<f64>();
        for p in expansion.programmes {
            plan.projects.push((
                p.project,
                Project {
                    lead: p.lead,
                    activity: p.activity,
                    benefit: p.benefit,
                    start: 2027,
                    end: 2050,
                    lag: p.lag,
                    lines: template
                        .iter()
                        .map(|(k, v)| {
                            (
                                k.clone(),
                                v.map(|x| (x * p.bid_m / base * 1e8).round() / 1e8),
                            )
                        })
                        .collect(),
                },
            ))
        }
        let mut programmes = Vec::new();
        let mut names = BTreeSet::new();
        for (label, terms) in plan.projects {
            ensure!(
                names.insert(identity(&label))
                    && terms.start <= terms.end
                    && terms.lag > 0
                    && terms
                        .lines
                        .iter()
                        .flat_map(|(_, a)| a)
                        .all(|x| x.is_finite() && *x >= 0.),
                "invalid commercial programme"
            );
            let local = terms.lines.iter().map(|(_, v)| v[0]).sum::<f64>();
            let foreign = terms.lines.iter().map(|(_, v)| v[1]).sum::<f64>();
            ensure!(local + foreign > 0., "empty programme");
            programmes.push(Programme {
                label,
                terms,
                local,
                foreign,
            });
        }
        for r in data::load::<Route>(root, "outreach")? {
            let goods = !lines
                .iter()
                .find(|l| l.name == r.product)
                .context("unknown export offer")?
                .service;
            let lead = programmes
                .iter()
                .find(|p| p.label == r.partner)
                .context("missing project")?
                .terms
                .lead
                .clone();
            plan.buyers.push(Buyer {
                evidence: format!("Hypothetical prospect list {}", r.id),
                id: r.id,
                project: r.partner.clone(),
                destination: r.partner,
                distributor: r.route.clone(),
                buyer: r.buyer,
                alternative: r.rival,
                product: r.product,
                unit: r.unit,
                price: r.price,
                rival: r.rival_price,
                budget_m: r.price * r.prospects * r.renewal / 1e6,
                buyers: r.prospects,
                contacts: r.contacts,
                qualification: 0.5,
                trial_units: r.trial,
                repeat_units: r.renewal,
                renewal: 0.72,
                returns: if goods { 0.03 } else { 0.01 },
                collection: 0.97,
                duty: 0.,
                preference: 0.,
                origin_verified: false,
                utilisation: 0.,
                delivery: if goods { r.price * 0.06 } else { 0. },
                documents: 0.01 * r.price,
                delay: 0.,
                testing: 0.,
                permitted: true,
                channels: vec![
                    ("Commercial office".into(), 0.2),
                    (r.route, 0.35),
                    (lead, 0.45),
                ],
            });
        }
        let mut bids = Self {
            programmes,
            offers: vec![],
            by_line: vec![vec![]; lines.len()],
            budget: vec![0.; lines.len()],
            response: plan.response,
        };
        ensure!(
            (0. ..=1.).contains(&bids.response),
            "invalid market response"
        );
        let mut seen = BTreeMap::new();
        for b in plan.buyers {
            bids.add(b, &mut seen, lines)?;
        }
        Ok(bids)
    }
    fn add(
        &mut self,
        mut b: Buyer,
        seen: &mut BTreeMap<String, usize>,
        lines: &[Product],
    ) -> Result<()> {
        let key = identity(&b.id);
        let proof = identity(&b.evidence);
        ensure!(
            !key.is_empty() && !proof.is_empty(),
            "missing buyer or evidence"
        );
        if let Some(&i) = seen.get(&key) {
            let old = &self.offers[i].buyer;
            b.destination.clone_from(&old.destination);
            b.distributor.clone_from(&old.distributor);
            ensure!(&b == old, "conflicting budgets for {}", b.id);
            return Ok(());
        }
        ensure!(
            !self
                .offers
                .iter()
                .any(|o| identity(&o.buyer.evidence) == proof),
            "buyer evidence already in use"
        );
        let line = lines
            .iter()
            .position(|l| l.name == b.product)
            .context("missing export product")?;
        let project = self
            .programmes
            .iter()
            .position(|p| p.label == b.project)
            .context("missing export project")?;
        let (rate, landed) = b.border();
        ensure!(
            [
                b.price,
                b.rival,
                b.budget_m,
                b.buyers,
                b.trial_units,
                b.repeat_units,
                landed
            ]
            .iter()
            .all(|v| v.is_finite() && *v > 0.)
                && [
                    b.contacts,
                    b.duty,
                    b.preference,
                    b.delay,
                    b.testing,
                    b.delivery,
                    b.documents
                ]
                .iter()
                .all(|v| v.is_finite() && *v >= 0.)
                && [
                    b.returns,
                    b.renewal,
                    b.qualification,
                    b.collection,
                    b.utilisation
                ]
                .iter()
                .all(|v| (0. ..=1.).contains(v))
                && b.channels.iter().all(|(_, w)| *w >= 0.)
                && (b.channels.iter().map(|(_, w)| w).sum::<f64>() - 1.).abs() < 1e-9,
            "invalid terms for {}",
            b.id
        );
        seen.insert(key, self.offers.len());
        self.budget[line] += b.budget_m;
        self.by_line[line].push(self.offers.len());
        self.offers.push(Offer {
            buyer: b,
            project,
            line,
            rate,
            landed,
        });
        Ok(())
    }
}

#[derive(Serialize)]
pub struct Work {
    pub year: u32,
    pub month: u32,
    pub project: String,
    pub purpose: String,
    lead: String,
    activity: String,
    partner_benefit: String,
    local_bid_m: f64,
    foreign_bid_m: f64,
    pub funded_share: f64,
    pub domestic_iqd_m: f64,
    pub foreign_usd_m: f64,
    earliest_response: u32,
    decision: &'static str,
}
#[derive(Serialize)]
pub struct Sale {
    pub year: u32,
    pub buyer_id: String,
    pub project: String,
    pub product: String,
    buyer: String,
    destination: String,
    distributor: String,
    alternative: String,
    evidence: String,
    unit: String,
    pub price: f64,
    rival: f64,
    landed: f64,
    duty: f64,
    avoided_duty_per_unit: f64,
    budget_m: f64,
    prior_paid_buyers: f64,
    pub funded_share: f64,
    previously_acquired: f64,
    contacts: f64,
    qualified: f64,
    trial_buyers: f64,
    renewal_buyers: f64,
    trial_order_units: f64,
    repeat_order_units: f64,
    pub order_bn: f64,
    repeat_bn: f64,
    loss: &'static str,
    delivery_share: f64,
    pub delivered_bn: f64,
    pub returned_bn: f64,
    pub(crate) unpaid_bn: f64,
    paid_buyers: f64,
    pub collected_bn: f64,
    pub repeat_collected_bn: f64,
    first_collected_bn: f64,
    pub paid_units: f64,
    lost_capacity_bn: f64,
    imports_bn: f64,
    fees_bn: f64,
    retained_bn: f64,
}
#[derive(Serialize)]
pub struct Credit {
    pub year: u32,
    buyer_id: String,
    channel: String,
    pub credited_bn: f64,
}
#[derive(Serialize)]
pub struct Bid {
    pub year: u32,
    pub project: String,
    prior_scale: f64,
    pub work_paid_m: f64,
    pub collected_m: f64,
    pub retained_margin_m: f64,
    margin_less_work_m: f64,
    delivery_share: f64,
    contact_room_m: f64,
    pub next_bid_m: f64,
    first_response: Option<u32>,
    decision: &'static str,
}
#[derive(Default, Clone, Copy)]
struct Quote {
    known: f64,
    prior: f64,
    funded: f64,
    budget: f64,
    contacts: f64,
    qualified: f64,
    trials: f64,
    renewals: f64,
    trial_units: f64,
    repeat_units: f64,
    ordered: f64,
    repeated: f64,
    loss: &'static str,
    share: f64,
    collected: f64,
    paid: f64,
    repeat: f64,
}
#[derive(Default, Clone)]
struct Customer {
    active: f64,
    won: f64,
    quote: Quote,
}
#[derive(Default, Clone)]
struct Office {
    scale: f64,
    first: Option<u32>,
    funded: [f64; YEARS],
    ready: bool,
    spent: f64,
    room: f64,
    asked: f64,
    delivered: f64,
    paid: f64,
    margin: f64,
}
pub struct Campaign {
    customers: Vec<Customer>,
    offices: Vec<Office>,
    local: f64,
    foreign: f64,
}
pub struct Terms {
    pub index: usize,
    pub local_bn: f64,
    pub available_bn: f64,
}
#[derive(Default)]
pub struct Payment {
    pub local_m: f64,
    pub fx_m: f64,
    pub domestic_room_m: f64,
    pub foreign_room_m: f64,
}
pub struct Delivery {
    pub t: usize,
    pub line: usize,
    pub ordered: f64,
    pub delivered: f64,
    pub generic_repeat: f64,
    pub capacity: bool,
}
impl Campaign {
    pub fn new(c: &Catalogue) -> Self {
        Self {
            customers: vec![Customer::default(); c.offers.len()],
            offices: vec![
                Office {
                    scale: 1.,
                    ..Office::default()
                };
                c.programmes.len()
            ],
            local: 0.,
            foreign: 0.,
        }
    }
    pub fn previous(&self, c: &Catalogue, i: usize) -> f64 {
        c.by_line[i]
            .iter()
            .map(|&j| self.customers[j].quote.collected)
            .sum()
    }
    pub fn quote<const RECORD: bool>(
        &mut self,
        c: &Catalogue,
        t: usize,
        line: usize,
        pool: f64,
        open: bool,
    ) -> (f64, f64) {
        if c.by_line[line].is_empty() {
            return (0., 0.);
        }
        let portion = (pool * 1000. / c.budget[line]).clamp(0., 1.);
        let mut total = 0.;
        let mut repeat = 0.;
        for &i in &c.by_line[line] {
            let offer = &c.offers[i];
            let b = &offer.buyer;
            let customer = &mut self.customers[i];
            let office = &self.offices[offer.project];
            let lag = c.programmes[offer.project].terms.lag;
            let funded = t
                .checked_sub(lag)
                .and_then(|k| office.funded.get(k))
                .copied()
                .unwrap_or_default();
            let permitted = open && b.permitted;
            let contacts = (b.buyers - customer.won).max(0.).min(b.contacts * funded);
            let qualified = contacts * b.qualification * c.response;
            let trials = if permitted {
                qualified * b.rival / (offer.landed + b.rival)
            } else {
                0.
            };
            let renewals = if permitted {
                customer.active * b.renewal * (b.rival / offer.landed).min(1.)
            } else {
                0.
            };
            let budget = b.budget_m * portion;
            let limit = budget * 1e6 / offer.landed;
            let repeat_units = limit.min(renewals * b.repeat_units);
            let trial_units = (limit - repeat_units).max(0.).min(trials * b.trial_units);
            let ordered = (trial_units + repeat_units) * b.price / 1e9;
            let repeated = repeat_units * b.price / 1e9;
            let loss = if !b.permitted {
                "access"
            } else if !open {
                "not open"
            } else if funded == 0. {
                "no funded contacts"
            } else if qualified == 0. {
                "no response"
            } else if trial_units < trials * b.trial_units {
                "buyer budget"
            } else {
                "competing supplier"
            };
            if RECORD {
                customer.quote = Quote {
                    known: customer.won,
                    prior: customer.active,
                    funded,
                    budget,
                    contacts,
                    qualified,
                    trials,
                    renewals,
                    trial_units,
                    repeat_units,
                    ordered,
                    repeated,
                    loss,
                    ..Quote::default()
                };
            }
            total += ordered;
            repeat += repeated;
        }
        (total, repeat)
    }
    // All orders share their parent line's actual delivery fraction.
    // Forecast collections before committing working capital. This read-only
    // quote cannot enrol a customer, renew a contract or pay a fee.
    pub fn at_risk(&self, c: &Catalogue, line: usize, ordered: f64, delivery: f64) -> f64 {
        if ordered <= 0. {
            return 0.;
        }
        c.by_line[line]
            .iter()
            .map(|&i| {
                let b = &c.offers[i].buyer;
                self.customers[i].quote.ordered
                    * (delivery / ordered)
                    * (1. - (1. - b.returns) * b.collection)
            })
            .sum()
    }
    /// Selling costs use the contracted repeat mix, before interrupted
    /// shifts or collection failures change the mix of paid renewals.
    pub fn booked_repeat(
        &self,
        c: &Catalogue,
        line: usize,
        requested: f64,
        booked: f64,
        generic: f64,
        repeat: f64,
    ) -> f64 {
        if requested <= 0. || c.by_line[line].is_empty() {
            return booked.min(repeat);
        }
        let share = booked / requested;
        let mut residual = booked;
        let mut retained = 0.;
        for &index in &c.by_line[line] {
            let q = &self.customers[index].quote;
            residual -= q.ordered * share;
            retained += q.repeated * share;
        }
        retained + residual.max(0.).min(generic)
    }
    pub fn collect(&mut self, c: &Catalogue, e: &Economy, d: Delivery) -> (f64, f64, f64) {
        let mut ordinary = d.delivered;
        let share = if d.ordered > 0. {
            d.delivered / d.ordered
        } else {
            0.
        };
        let mut receipts = 0.;
        let mut renewed = 0.;
        let mut delivered_repeat = 0.;
        for &i in &c.by_line[d.line] {
            let offer = &c.offers[i];
            let b = &offer.buyer;
            let state = &mut self.customers[i];
            let q = &mut state.quote;
            q.share = share;
            let shipped = q.ordered * share;
            ordinary -= shipped;
            let fraction = (1. - b.returns) * b.collection * e.collections;
            q.collected = shipped * fraction;
            q.repeat = q.repeated * share * fraction;
            let first = q.trial_units / b.trial_units * share * fraction;
            q.paid = first + q.repeat_units / b.repeat_units * share * fraction;
            state.active = q.paid;
            state.won += first;
            receipts += q.collected;
            renewed += q.repeat;
            delivered_repeat += q.repeated * share;
            let office = &mut self.offices[offer.project];
            office.asked += q.ordered;
            office.delivered += shipped;
            office.paid += q.collected;
            if d.capacity && b.permitted && b.contacts > 0. {
                if !office.ready {
                    office.ready = true;
                    let p = &c.programmes[offer.project];
                    let year = 2027 + d.t as u32;
                    if (p.terms.start..=p.terms.end).contains(&year) {
                        self.local += p.local * office.scale;
                        self.foreign += p.foreign * office.scale;
                    }
                }
                office.room = office.room.max((b.buyers - state.won) / b.contacts);
            }
        }
        let other = ordinary.max(0.) * e.collections;
        (
            receipts + other,
            renewed + other.min(d.generic_repeat * e.collections),
            delivered_repeat + ordinary.max(0.).min(d.generic_repeat),
        )
    }
    // Local work already has an invoice in public contracts. Only the
    // incremental overseas invoice is debited here.
    pub fn commission<const DETAIL: bool>(
        &mut self,
        c: &Catalogue,
        e: &Economy,
        terms: Terms,
        ledger: &mut Ledger,
    ) -> Payment {
        let t = terms.index / 12;
        let year = 2027 + t as u32;
        let month = (terms.index % 12 + 1) as u32;
        let domestic = terms.local_bn * 1000. * 0.5;
        let foreign = terms.available_bn.max(0.) * 1000.;
        let fraction = if !e.fund_outreach {
            0.
        } else {
            crate::production::fill(domestic, self.local / 12.)
                .min(crate::production::fill(foreign, self.foreign / 12.))
        };
        for (p, office) in c.programmes.iter().zip(&mut self.offices) {
            let b = &p.terms;
            if !(b.start..=b.end).contains(&year) {
                continue;
            }
            let f = if office.ready { fraction } else { 0. };
            let w = office.scale * f / 12.;
            if w > 0. {
                office.first.get_or_insert(year + b.lag as u32);
            }
            office.funded[t] += w;
            office.spent += w * (p.local + p.foreign);
            if DETAIL {
                let decision = if !e.fund_outreach {
                    "not funded"
                } else if !office.ready {
                    "await capacity"
                } else if office.scale == 0. {
                    "no follow-up bid"
                } else if f == 1. {
                    "contracted"
                } else {
                    "cash shortfall"
                };
                for (line, v) in &b.lines {
                    ledger.market_work.push(Work {
                        year,
                        month,
                        project: p.label.clone(),
                        purpose: line.clone(),
                        lead: b.lead.clone(),
                        activity: b.activity.clone(),
                        partner_benefit: b.benefit.clone(),
                        local_bid_m: v[0] * office.scale / 12.,
                        foreign_bid_m: v[1] * office.scale / 12.,
                        funded_share: f,
                        domestic_iqd_m: v[0] * w * e.iqd_per_usd,
                        foreign_usd_m: v[1] * w,
                        earliest_response: year + b.lag as u32,
                        decision,
                    });
                }
            }
        }
        Payment {
            local_m: self.local * fraction / 12.,
            fx_m: self.foreign * fraction / 12.,
            domestic_room_m: domestic,
            foreign_room_m: foreign,
        }
    }

    pub fn post<const DETAIL: bool>(&mut self, c: &Catalogue, ledger: &mut Ledger, line: Invoice) {
        for &i in &c.by_line[line.index] {
            let o = &c.offers[i];
            let b = &o.buyer;
            let q = self.customers[i].quote;
            let gross = q.share * q.ordered;
            let supplied = if line.delivered > 0. {
                gross / line.delivered
            } else {
                0.
            };
            if line.paid > 0. {
                self.offices[o.project].margin +=
                    line.after_claims * q.collected / line.paid * 1000.;
            }
            if !DETAIL {
                continue;
            }
            let returned = gross * b.returns;
            let imports = line.imported * supplied;
            let fees = line.fees * supplied;
            ledger.buyer_orders.push(Sale {
                year: line.year,
                buyer_id: b.id.clone(),
                project: b.project.clone(),
                product: b.product.clone(),
                buyer: b.buyer.clone(),
                destination: b.destination.clone(),
                distributor: b.distributor.clone(),
                alternative: b.alternative.clone(),
                evidence: b.evidence.clone(),
                unit: b.unit.clone(),
                price: b.price,
                rival: b.rival,
                landed: o.landed,
                duty: o.rate,
                avoided_duty_per_unit: (b.duty - o.rate) * b.price,
                budget_m: q.budget,
                prior_paid_buyers: q.prior,
                funded_share: q.funded,
                previously_acquired: q.known,
                contacts: q.contacts,
                qualified: q.qualified,
                trial_buyers: q.trials,
                renewal_buyers: q.renewals,
                trial_order_units: q.trial_units,
                repeat_order_units: q.repeat_units,
                order_bn: q.ordered,
                repeat_bn: q.repeated,
                loss: q.loss,
                delivery_share: q.share,
                delivered_bn: gross,
                returned_bn: returned,
                unpaid_bn: (gross - returned - q.collected).max(0.),
                paid_buyers: q.paid,
                collected_bn: q.collected,
                repeat_collected_bn: q.repeat,
                first_collected_bn: q.collected - q.repeat,
                paid_units: q.collected * 1e9 / b.price,
                lost_capacity_bn: q.ordered - gross,
                imports_bn: imports,
                fees_bn: fees,
                retained_bn: q.collected - imports - fees,
            });
            for (channel, weight) in &b.channels {
                ledger.market_attribution.push(Credit {
                    year: line.year,
                    buyer_id: b.id.clone(),
                    channel: channel.clone(),
                    credited_bn: weight * q.collected,
                });
            }
        }
    }
    pub fn close<const DETAIL: bool>(
        &mut self,
        c: &Catalogue,
        e: &Economy,
        year: u32,
        ledger: &mut Ledger,
    ) {
        for (office, p) in self.offices.iter_mut().zip(&c.programmes) {
            let delivery = if office.asked > 0. {
                office.delivered / office.asked
            } else {
                0.
            };
            let base = p.local + p.foreign;
            let room = base * office.room;
            let (bid, reason) = if !e.fund_outreach {
                (0., "not funded")
            } else if year >= p.terms.end {
                (0., "complete")
            } else if office.first.is_none_or(|k| k > year) {
                (base, "launch")
            } else {
                let amount = room.min(office.margin.max(0.) * delivery * e.outreach_reinvestment);
                (
                    amount,
                    if amount > 0. {
                        "follow-up"
                    } else {
                        "no qualifying earnings or remaining contacts"
                    },
                )
            };
            if DETAIL {
                ledger.market_plans.push(Bid {
                    year,
                    project: p.label.clone(),
                    prior_scale: office.scale,
                    work_paid_m: office.spent,
                    collected_m: office.paid * 1000.,
                    retained_margin_m: office.margin,
                    margin_less_work_m: office.margin - office.spent,
                    delivery_share: delivery,
                    contact_room_m: room,
                    next_bid_m: bid,
                    first_response: office.first,
                    decision: reason,
                });
            }
            *office = Office {
                first: office.first,
                funded: office.funded,
                scale: bid / base,
                ..Office::default()
            };
        }
        self.local = 0.;
        self.foreign = 0.;
    }
}
pub struct Invoice {
    pub index: usize,
    pub year: u32,
    pub paid: f64,
    pub delivered: f64,
    pub imported: f64,
    pub fees: f64,
    pub after_claims: f64,
}
impl Catalogue {
    pub fn audit(&self, ledger: &Ledger, e: &Economy, lines: &[Product]) -> Result<()> {
        let eq = |a: f64, b: f64| (a - b).abs() < 1e-7 + 1e-12 * b.abs();
        let mut work = ledger.market_work.iter();
        let mut sales = ledger.buyer_orders.iter();
        let mut credits = ledger.market_attribution.iter();
        let mut plans = ledger.market_plans.iter();
        let mut acquired = vec![0.; self.offers.len()];
        let mut active = vec![0.; self.offers.len()];
        let mut funded = vec![[0.; YEARS]; self.programmes.len()];
        for t in 0..YEARS {
            let year = t as u32 + 2027;
            let mut spent = vec![0.; self.programmes.len()];
            let mut paid = vec![0.; self.programmes.len()];
            for m in &ledger.months[12 * t..12 * t + 12] {
                let (mut local, mut fx) = (0., 0.);
                for (i, p) in self.programmes.iter().enumerate() {
                    if !(p.terms.start..=p.terms.end).contains(&year) {
                        continue;
                    }
                    for (purpose, _) in &p.terms.lines {
                        let w = work.next().context("missing commercial work")?;
                        ensure!(
                            w.year == year
                                && w.month == m.month
                                && w.project == p.label
                                && w.purpose == *purpose
                                && (0. ..=1.).contains(&w.funded_share)
                                && eq(
                                    w.local_bid_m * w.funded_share * e.iqd_per_usd,
                                    w.domestic_iqd_m
                                )
                                && eq(w.foreign_bid_m * w.funded_share, w.foreign_usd_m),
                            "unreconciled commercial work"
                        );
                        let amount = w.domestic_iqd_m / e.iqd_per_usd + w.foreign_usd_m;
                        funded[i][t] += amount / (p.local + p.foreign);
                        spent[i] += amount;
                        local += w.domestic_iqd_m / e.iqd_per_usd;
                        fx += w.foreign_usd_m;
                    }
                }
                ensure!(
                    eq(local, m.market_local_m)
                        && eq(fx, m.market_fx_m)
                        && local <= m.market_local_available_m + 1e-7
                        && fx <= m.market_fx_available_m + 1e-7
                        && fx <= m.fees_m + 1e-7,
                    "overcommitted market work"
                );
            }
            for (index, line) in ledger.lines[t * lines.len()..(t + 1) * lines.len()]
                .iter()
                .enumerate()
            {
                let (mut volume, mut receipts) = (0., 0.);
                for &i in &self.by_line[index] {
                    let o = &self.offers[i];
                    let b = &o.buyer;
                    let s = sales.next().context("missing buyer order")?;
                    let lag = self.programmes[o.project].terms.lag;
                    let fraction = t.checked_sub(lag).map_or(0., |k| funded[o.project][k]);
                    ensure!(
                        s.year == year
                            && o.line == index
                            && s.product == line.product
                            && s.buyer_id == b.id
                            && s.project == b.project
                            && eq(s.funded_share, fraction)
                            && eq(s.previously_acquired, acquired[i])
                            && eq(s.prior_paid_buyers, active[i])
                            && s.contacts <= fraction * b.contacts + 1e-7
                            && s.contacts + acquired[i] <= b.buyers + 1e-7
                            && (s.trial_order_units + s.repeat_order_units) * s.landed
                                <= s.budget_m * 1e6 + 1e-5
                            && eq(s.delivered_bn, s.collected_bn + s.unpaid_bn + s.returned_bn)
                            && eq(s.collected_bn, s.paid_units * s.price / 1e9)
                            && eq(s.first_collected_bn + s.repeat_collected_bn, s.collected_bn)
                            && eq(s.retained_bn, s.collected_bn - s.imports_bn - s.fees_bn)
                            && eq(s.order_bn, s.delivered_bn + s.lost_capacity_bn),
                        "unbalanced export order {}",
                        b.id
                    );
                    acquired[i] += s.first_collected_bn * 1e9 / b.price / b.trial_units;
                    active[i] = s.paid_buyers;
                    volume += s.delivered_bn;
                    receipts += s.collected_bn;
                    paid[o.project] += s.collected_bn * 1000.;
                    for (channel, w) in &b.channels {
                        let a = credits.next().context("missing channel")?;
                        ensure!(
                            a.year == year
                                && a.buyer_id == b.id
                                && a.channel == *channel
                                && eq(a.credited_bn, s.collected_bn * w),
                            "duplicate attribution"
                        )
                    }
                }
                ensure!(
                    volume <= line.delivered_bn + 1e-9 && receipts <= line.receipts_bn + 1e-9,
                    "buyer exceeds parent supply"
                )
            }
            for (i, p) in self.programmes.iter().enumerate() {
                let b = plans.next().context("missing marketing bid")?;
                ensure!(
                    b.year == year
                        && b.project == p.label
                        && eq(b.work_paid_m, spent[i])
                        && eq(b.collected_m, paid[i])
                        && eq(b.margin_less_work_m, b.retained_margin_m - spent[i]),
                    "unbalanced market plan"
                )
            }
        }
        ensure!(
            work.next().is_none()
                && sales.next().is_none()
                && credits.next().is_none()
                && plans.next().is_none(),
            "unassigned market record"
        );
        Ok(())
    }
}
