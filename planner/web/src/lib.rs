#![recursion_limit = "256"]
#[path = "../../src/annual.rs"]
mod annual;
#[path = "../../src/automation.rs"]
pub mod automation;
#[path = "../../src/benchmarks.rs"]
pub mod benchmarks;
#[path = "../../src/progress.rs"]
mod progress;
#[path = "../../src/residents.rs"]
pub mod residents;
// Browser bindings. All economic logic is compiled from the desktop source.
#[path = "../../src/claims.rs"]
pub mod claims;
#[path = "../../src/construction.rs"]
pub mod construction;
#[path = "../../src/credentials.rs"]
pub mod credentials;
mod data;
#[path = "../../src/decisions.rs"]
pub mod decisions;
#[path = "../../src/economy.rs"]
pub mod economy;
#[path = "../../src/engine.rs"]
pub mod engine;
#[path = "../../src/equipment.rs"]
pub mod equipment;
#[path = "../../src/evidence.rs"]
pub mod evidence;
#[path = "../../src/explore.rs"]
pub mod explore;
#[path = "../../src/frontier.rs"]
pub mod frontier;
#[path = "../../src/graph.rs"]
pub mod graph;
#[path = "../../src/grid_finance.rs"]
pub mod grid_finance;
#[path = "../../src/imports.rs"]
pub mod imports;
#[path = "../../src/industry.rs"]
pub mod industry;
#[path = "../../src/input_orders.rs"]
pub mod input_orders;
#[path = "../../src/inputs.rs"]
pub mod inputs;
#[path = "../../src/journal.rs"]
pub mod journal;
#[path = "../../src/makers.rs"]
pub mod makers;
#[path = "../../src/markets.rs"]
pub mod markets;
#[path = "../../src/materials.rs"]
pub mod materials;
#[path = "../../src/monthly.rs"]
pub mod monthly;
#[path = "../../src/national_accounts.rs"]
pub mod national_accounts;
#[path = "../../src/necessities.rs"]
mod necessities;
#[path = "../../src/networks.rs"]
pub mod networks;
#[path = "../../src/participation.rs"]
pub mod participation;
#[path = "../../src/places.rs"]
pub mod places;
#[path = "../../src/portfolio.rs"]
pub mod portfolio;
#[path = "../../src/power.rs"]
mod power;
#[path = "../../src/production.rs"]
pub mod production;
#[path = "../../src/projects.rs"]
pub mod projects;
#[path = "../../src/services.rs"]
pub mod services;
#[path = "../../src/settlement.rs"]
pub mod settlement;
#[path = "../../src/shocks.rs"]
pub mod shocks;
#[path = "../../src/suppliers.rs"]
pub mod suppliers;
#[path = "../../src/trade.rs"]
mod trade;
#[path = "../../src/transport.rs"]
mod transport;
#[path = "../../src/treasury.rs"]
pub mod treasury;
#[path = "../../src/utilities.rs"]
pub mod utilities;
#[path = "../../src/wallets.rs"]
pub mod wallets;
#[path = "../../src/workload.rs"]
pub mod workload;

use anyhow::{Context, Result, ensure};
use engine::{COUNT, Country, Grid, POLICIES, STRESSES};
use serde_json::{Value, json};
use std::{cell::RefCell, path::Path};

struct Session {
    country: Country,
    original: Grid,
    policies: Vec<frontier::Robust>,
    next: u32,
    interval: [u32; 2],
}

thread_local! {
    static BUFFER:RefCell<Vec<u8>>=const{RefCell::new(Vec::new())};
    static SESSION:RefCell<Option<Session>>=const{RefCell::new(None)};
}
// A single worker owns this instance. Pointers are valid until the next call.
#[unsafe(no_mangle)]
pub extern "C" fn allocate(len: usize) -> *mut u8 {
    BUFFER.with_borrow_mut(|v| {
        v.resize(len, 0);
        v.as_mut_ptr()
    })
}
#[unsafe(no_mangle)]
pub extern "C" fn output() -> *const u8 {
    BUFFER.with_borrow(|v| v.as_ptr())
}
#[unsafe(no_mangle)]
pub extern "C" fn request(action: u32, arg: u32) -> usize {
    let input = BUFFER.with_borrow_mut(std::mem::take);
    let reply = handle(action, arg, input).unwrap_or_else(|e| json!({"error":format!("{e:#}")}));
    BUFFER.with_borrow_mut(|v| {
        *v = serde_json::to_vec(&reply).unwrap();
        v.len()
    })
}
fn handle(action: u32, arg: u32, mut input: Vec<u8>) -> Result<Value> {
    let root = Path::new(".");
    if action == 0 {
        let boundary = arg as usize;
        ensure!(boundary > 0 && boundary < input.len(), "empty input");
        let bytes = input.split_off(boundary);
        data::store(String::from_utf8(input)?, bytes);
        SESSION.set(None);
        return Ok(Value::Null);
    }
    if (8..=10).contains(&action) {
        #[derive(serde::Deserialize)]
        struct Request {
            study: explore::Experiment,
            index: u64,
        }
        let Request { study, index } = serde_json::from_slice(&input)?;
        if action == 8 {
            return Ok(json!(study.count()?));
        }
        if action == 9 {
            return study.run(root, index);
        }
        let (plan, grid, changes) = study.select(index)?;
        return Ok(json!({"plan":plan,"grid":grid,"changes":changes}));
    }
    if action == 1 {
        let grid = if input.is_empty() {
            Grid::default()
        } else {
            serde_json::from_slice(&input)?
        };
        let country = Country::open(root, grid.clone())?;
        let v = json!({"grid":grid,"reference":engine::REFERENCE,"cases":shocks::CASES,
            "projectWeights":country.inputs.projects.area_weights(),
            "areas":country.areas,"boundaries":places::boundaries(root,&country.areas)?,
            "policies":POLICIES, "stresses":STRESSES, "networks":country.plans,"choices":COUNT,"priorities":engine::PRIORITIES,
            "industries":country.inputs.industries.iter().map(|s|&s.industry).collect::<Vec<_>>(),
            "householdTypes": country.inputs.basket.names,
            "markets":country.inputs.lines.iter().filter(|p|matches!(p.source,inputs::Source::Market{..})&&(p.opens!=u32::MAX||p.name=="Tourism & hospitality")).map(|p|&p.name).collect::<Vec<_>>(),
            "relationships":data::load::<graph::Link>(root,"relationships")?});
        SESSION.set(Some(Session {
            country,
            original: grid,
            policies: vec![],
            next: 0,
            interval: [0, POLICIES],
        }));
        return Ok(v);
    }
    SESSION.with_borrow_mut(|session| {
        let s = session
            .as_mut()
            .context("open the national catalogue first")?;
        let c = &mut s.country;
        match action {
            11 => {
                let study:decisions::Study=serde_json::from_slice(&input)?;
                decisions::run(root,&c.grid,arg,&study)
            }
            2 => {
                let (score, b) = c.replay(arg)?;
                let report=progress::report(&b,&c.grid.economy)?;
                let sourcing=imports::report(&b,&c.grid.economy)?;
                let net=networks::report(&b,c)?;
                Ok(json!({
                    "world_trials":benchmarks::report(&c.grid.economy,&b)?,
                    "networks":net.years,"city_rail":net.cities,
                    "cbi_imports":imports::cbi(),"import_products":sourcing.products,
                    "import_channels":sourcing.channels,"import_balance":sourcing.balance,
                    "progress":report.years, "outcomes":report.outcomes, "partnerships":report.partners,
                    "export_evidence": b.export_evidence, "national_comparisons": evidence::compare(c,arg,&b)?,
                    "score":score, "choice":c.choice(arg),"years":b.years,"monthly":materials::statements(&b.months,&b.processor_invoices),
                    "programme_annual":b.programme_annual,"national_accounts":b.national_accounts,"trade":trade::statements(&b.trade),"gateway_lines":b.gateway_lines,"gateway_skills":b.gateway_skills,"gateway_works":b.gateway_works,"market_work":b.market_work,"buyer_orders":b.buyer_orders,"market_attribution":b.market_attribution,"market_plans":b.market_plans,"claims":b.claims,"input_orders":b.input_orders,"grid_runoff":b.grid_runoff,"attainment":b.attainment,"activities":b.activities,"uses":b.uses,"prices":b.prices,"opportunities":b.opportunities,
                    "processors":b.processors,"processor_invoices":b.processor_invoices,
                    "equipment":b.equipment,"foreign_account":materials::statements(&b.foreign,&b.processor_invoices), "domestic_account":b.domestic,
                    "industrial_funding":b.industrial,"households":b.households,"statements":b.statements,"programme_regions":b.programme_regions,"machine_tools":b.machine_tools,"domestic_bids":b.domestic_bids,"makers":b.makers,"maker_sites":b.maker_sites,"applications":b.applications,"firms":b.firms,"project_funding":b.project_funding,"supply":b.supply,"retirements":b.retirements, "regional_provision":b.regions,
                    "visitor_routes":b.visitor_routes,"freight":b.freight,"transit_work":b.transit_work, "power_stations":b.power_stations, "necessities":b.necessities, "household_sales":b.household_sales,"household_deliveries":b.deliveries, "transition_support":b.benefits,
                    "resident_provision":b.provision,"worker_roles":b.work,"sourcing":b.sourcing,"automation":b.automation,"utilities":b.utilities,"transactions":b.transactions,"instructions":b.instructions,"cash_checks":b.cash_checks,"tasks":b.tasks,"public_services":b.public_services,"treasury":b.treasury,"personal_fx":b.personal_fx, "production":b.lines,"services":b.services,
                    "construction":b.works, "settlement":b.funding.months
                }))
            }
            3 => {
                ensure!((arg as usize) < shocks::CASES.len(), "invalid test");
                let grid = shocks::change(&s.original, arg as usize);
                grid.validate()?;
                if grid.economy.world.enabled {
                    // Requote the production line after changes to import prices.
                    *c=Country::open(root,grid)?;
                }else{c.grid = grid;}
                s.policies.clear();
                s.next = 0;
                Ok(json!({"grid":c.grid}))
            }
            4 => {
                // A worker owns a continuous range of policies for all stresses.
                ensure!(
                    arg == s.next && arg < STRESSES,
                    "unexpected comparison block"
                );
                let range: [u32; 2] = if input.is_empty() {
                    [0, POLICIES]
                } else {
                    serde_json::from_slice(&input)?
                };
                let [start, end] = range;
                ensure!(start < end && end <= POLICIES, "invalid policy interval");
                if arg == 0 {
                    s.interval = range;
                }
                ensure!(range == s.interval, "changed policy interval during search");
                for j in start..end {
                    let score = c.evaluate(arg * POLICIES + j);
                    if arg == 0 {
                        s.policies.push(frontier::Robust::new(score));
                    } else {
                        s.policies[(j - start) as usize].include(score);
                    }
                }
                s.next += 1;
                let mut result =
                    json!({"completed":s.next*(end-start),"total":STRESSES*(end-start)});
                if s.next == STRESSES {
                    if end - start == POLICIES {
                        result["frontier"] = json!(frontier::frontier(&s.policies));
                    }
                    result["policies"] = json!(s.policies);
                    s.policies.clear();
                    s.next = 0;
                }
                Ok(result)
            }
            5 => {
                c.verify()?;
                Ok(json!({"verified":engine::PATHS}))
            }
            6 => {
                ensure!(arg < COUNT, "invalid scenario");
                Ok(json!(c.evaluate(arg)))
            }
            7 => {
                let policies: Vec<frontier::Robust> = serde_json::from_slice(&input)?;
                ensure!(
                    policies.len() == POLICIES as usize
                        && policies.iter().enumerate().all(|(idx, p)| {
                            p.policy as usize == idx
                                && p.weakest_case < COUNT
                                && p.weakest_case % POLICIES == p.policy
                        }),
                    "incomplete or duplicate search partitions"
                );
                Ok(json!(frontier::frontier(&policies)))
            }
            _ => anyhow::bail!("unsupported request"),
        }
    })
}
