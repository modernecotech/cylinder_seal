//! Load and join national evidence once. No forecast or settlement tables here.
use crate::{data::load, engine::YEARS};
use anyhow::{Context, Result, ensure};
use serde::{Deserialize, Serialize};
use std::path::Path;

#[derive(Debug, Default, Copy, Clone, Serialize, Deserialize, PartialEq)]
#[serde(rename_all = "lowercase")]
pub enum WalletChoice {
    #[default]
    Compare,
    Foreign,
    Split,
    #[serde(rename = "home", alias = "local")]
    Local,
    Decline,
}
#[derive(Debug, Clone, Serialize, Deserialize, PartialEq)]
#[serde(default, deny_unknown_fields)]
pub struct Economy {
    #[serde(skip_serializing_if = "Option::is_none")]
    pub response: Option<crate::decisions::Rules>,
    pub portfolio: crate::portfolio::Portfolio,
    pub world: crate::benchmarks::Policy,
    /// None reproduces the original machinery-dependent distribution rule.
    pub resident_dividend_share: Option<f64>,
    pub cooperation: Vec<crate::progress::Agreement>,
    pub evidence: crate::evidence::Register,
    pub population_spread: f64,
    pub industry: crate::industry::Terms,
    pub input_plants: std::collections::BTreeMap<String, crate::input_orders::Plant>,
    pub input_order_share: f64,
    pub grid_finance: crate::grid_finance::Terms,
    /// Installed floorspace benchmark in national/iraq/life/front_load.json.
    /// Comparing it with deliveries does not impose a second production limit.
    pub works_advance_years: usize,
    pub works_advance_through: u32,
    pub factory_output_usd_m2: f64,
    pub population_targets_m: [f64; 3],
    pub local: std::collections::BTreeMap<String, crate::residents::Local>,
    pub equipment_build_years: u32,
    pub optional_mix: Option<crate::residents::Mix>,
    pub foreign_wages_bn: f64,
    pub remittances_bn: f64,
    pub private_fx_spending_bn: f64,
    pub opening_private_fx_bn: f64,
    pub collection_rate: f64,
    pub reserve_cycles: f64,
    pub replacement_rate: f64,
    pub taper: f64,
    pub sales_tax: f64,
    pub normal_use: f64,
    pub price_response: f64,
    pub price_reversion: f64,
    pub iqd_per_usd: f64,
    pub initial_reserves_bn: f64,
    pub oil_fraction: f64,
    pub oil_exit_year: u32,
    pub existing_exports_fraction: f64,
    pub new_orders_factor: f64,
    pub collections: f64,
    pub export_indirect_inputs: f64,
    pub export_service_pct: f64,
    pub fund_outreach: bool,
    pub outreach_reinvestment: f64,
    pub imported_price: f64,
    pub processor_expansion: f64,
    pub processor_returns: f64,
    pub investment_share: f64,
    pub mature_investment_share: f64,
    pub investment_advance: f64,
    pub withdrawal_from: u32,
    pub export_share: f64,
    pub mature_export_share: f64,
    pub factory_advance_share: f64,
    pub visitor_priority: f64,
    pub related_product_priority: f64,
    pub works_from: u32,
    pub fulfilled_works_share: f64,
    pub shortage_works_share: f64,
    pub housing_priority: f64,
    pub tooling_retention: f64,
    pub equipment_financed: f64,
    pub essential_shortfall_financed: f64,
    pub reference_term_years: u32,
    pub reference_interest: f64,
    pub capital_import_share: f64,
    pub domestic_inputs_share: f64,
    pub import_fallback: f64,
    pub basic_monthly_usd: Option<f64>,
    pub choice_iqd: f64,
    /// Preserve opening purchasing power of the choice component of an order.
    /// This changes demand only. Delivery and settlement still have to clear.
    pub index_choice: bool,
    pub care_cost_iqd: f64,
    pub care_supplement_share: f64,
    pub service_turns: f64,
    pub supplier_experience_bn: f64,
    pub supplier_elasticity: f64,
    pub networks: crate::networks::Plan,
    pub replacement_test: crate::imports::Test,
    pub make_local: crate::imports::Preference,
    pub local_bids: crate::industry::LocalBids,
    pub tool_raw_share: f64,
    pub tool_advanced_share: f64,
    pub care_budget_share: f64,
    pub volunteer_hours: Option<f64>,
    pub resident_orders_fraction: f64,
    /// Historical replication only. Replays the annual lag and national stop.
    pub replicate_study: bool,
    /// Separate monthly request per resident in IQD. None follows current
    /// voluntary local wallet demand at the selected relative scale.
    pub additional_request_iqd: Option<f64>,
    pub transit: Vec<crate::services::TransitBid>,
    pub local_transit_equipment: bool,
    pub annual_trains_per_route: f64,
    pub transit_access: Vec<crate::progress::Access>,
    pub savings_rate: f64,
    pub withdrawal_rate: f64,
    pub payroll_share: f64,
    pub return_share: f64,
    pub supplier_redemption: f64,
    pub release_retained_cash: bool,
    pub wallet_share: f64,
    pub wallet_choice: WalletChoice,
    pub service_pass_through: f64,
    pub repair_distribution: f64,
    pub local_technology_share: f64,
    pub technology_share: f64,
    pub public_redeployment: f64,
    pub automation_efficiency: f64,
    pub specialist_share: f64,
    pub specialist_completion: f64,
    pub adult_tutorials: bool,
    pub specialist_places: f64,
    pub specialist_course_usd: f64,
    pub annual_wage_usd: Option<f64>,
    pub oil_share: f64,
    pub export_tax: f64,
    pub export_payout: f64,
    pub export_common_share: f64,
    pub remittance_lag: bool,
    pub receipt_bridge: bool,
    pub initial_grid_mw: f64,
    pub flexible_power: f64,
    pub river_inflow: f64,
    pub cooling_demand: f64,
    pub opening_non_oil_factor: f64,
    pub usd_per_kw: Option<f64>,
    pub annual_maintenance: f64,
    pub depreciation: f64,
    pub resident_fx_sales_bn: f64,
    pub opening_homes_m: Option<f64>,
    pub inherited_ready_m: f64,
    pub inherited_unfinished_m: f64,
    pub finishing_usd: f64,
    pub serviced_home_usd: f64,
    pub experience_share: f64,
    pub people_per_home: Option<f64>,
    pub opening_fte_m: Option<f64>,
    /// Let unfilled orders draw additional willing shifts beyond the
    /// conventional job path, without creating additional demand.
    pub flexible_shifts: bool,
    pub care_mentor_hours: f64,
    pub care_mentor_share: f64,
    pub care_retention: f64,
    pub care_completion: f64,
    pub care_take_up: f64,
    pub machines: crate::suppliers::Policy,
    pub all_ventures: bool,
    pub desert_consent: bool,
    pub reclaimed_water: f64,
    pub buyer_waits: bool,
    pub transfer_uptake: f64,
    pub grid_load_per_investment: f64,
    pub freight_on_time: Option<f64>,
    pub border_hours: Option<f64>,

    pub public_service_scale: f64,
    pub attainment_share: f64,
    pub partnership_capacity_share: f64,
    pub partnership_local_share: f64,
    pub existing_input_share: f64,
    pub annual_market_growth: f64,
}
impl Default for Economy {
    fn default() -> Self {
        Self {
            response: None,
            industry: Default::default(),
            portfolio: Default::default(),
            world: Default::default(),
            resident_dividend_share: None,
            cooperation: Vec::new(),
            input_plants: Default::default(),
            evidence: Default::default(),
            population_spread: 0.10,
            input_order_share: 0.01,
            grid_finance: Default::default(),
            works_advance_years: 6,
            works_advance_through: 2031,
            factory_output_usd_m2: 2500.,
            population_targets_m: [51.937208, 62.223211, 71.928750],
            local: Default::default(),
            equipment_build_years: 2,
            optional_mix: None,
            foreign_wages_bn: 0.0645,
            remittances_bn: 0.6318,
            private_fx_spending_bn: 0.,
            opening_private_fx_bn: 0.,
            reserve_cycles: 1.,
            collection_rate: 1.,
            replacement_rate: 1.,
            taper: 1.,
            sales_tax: 0.15,
            normal_use: 0.9,
            price_response: 0.08,
            price_reversion: 0.025,
            iqd_per_usd: 1300.,
            initial_reserves_bn: 40.,
            oil_fraction: 1_243_496_885. / 1_234_294_152.,
            oil_exit_year: 2050,
            existing_exports_fraction: 1.,
            new_orders_factor: 1.,
            // Named buyers already specify collection and returns risk.
            // Only apply an additional default shock when requested.
            collections: 1.,
            export_indirect_inputs: 0.08,
            // Published expansion terms in national/iraq/life/publish.py.
            export_service_pct: 200.,
            fund_outreach: true,
            outreach_reinvestment: 0.5,
            imported_price: 1.,
            processor_expansion: 0.05,
            processor_returns: 0.,
            investment_share: 0.48,
            mature_investment_share: 0.52,
            investment_advance: 0.25,
            withdrawal_from: 2034,
            export_share: 0.35,
            mature_export_share: 0.15,
            factory_advance_share: 0.25,
            // Gradual promotion in scripts/visitor_economy.py
            visitor_priority: 0.02,
            related_product_priority: 0.05,
            // Works plan in prosperity.json and gateway tooling retention.
            works_from: 2034,
            fulfilled_works_share: 0.95,
            shortage_works_share: 0.60,
            housing_priority: 0.95,
            tooling_retention: 1.,
            equipment_financed: 1.,
            essential_shortfall_financed: 1.,
            reference_term_years: 8,
            reference_interest: 0.04,
            capital_import_share: 0.4,
            // Optional additional foreign content. The national reference
            // charges specific foreign invoices, with no blanket second bill.
            domestic_inputs_share: 0.,
            import_fallback: 0.85,
            basic_monthly_usd: None,
            choice_iqd: 20000.,
            index_choice: false,
            care_cost_iqd: 25000.,
            care_supplement_share: 0.05,
            service_turns: 2.,
            // Equipment terms from the national resident-demand sourcing rule.
            supplier_experience_bn: 50.,
            supplier_elasticity: 0.12,
            networks: Default::default(),
            replacement_test: Default::default(),
            make_local: Default::default(),
            local_bids: Default::default(),
            tool_raw_share: 0.12,
            tool_advanced_share: 0.05,
            care_budget_share: 0.60,
            volunteer_hours: None,
            resident_orders_fraction: 1.,
            replicate_study: false,
            additional_request_iqd: None,
            transit: crate::services::transit_offers(),
            local_transit_equipment: true,
            // OpenSourceRail Baghdad planning offer. A shared timetable, not ridership.
            annual_trains_per_route: 46_020_000. / 350.25,
            transit_access: Vec::new(),
            savings_rate: 0.4,
            withdrawal_rate: 0.02,
            supplier_redemption: 1.,
            release_retained_cash: true,
            wallet_share: 0.05,
            wallet_choice: WalletChoice::Compare,
            service_pass_through: 1.,
            repair_distribution: 0.1,
            payroll_share: 0.25,
            return_share: 0.25,
            local_technology_share: 1.,
            technology_share: 0.20,
            public_redeployment: 1.,
            automation_efficiency: 0.9,
            // The build case uses the expanded mentor offer (scripts/gateway.py).
            specialist_share: 0.05,
            specialist_completion: 0.85,
            adult_tutorials: false,
            specialist_places: 500.,
            specialist_course_usd: 3000.,
            annual_wage_usd: None,
            oil_share: 0.95,
            export_tax: 0.35,
            export_payout: 0.75,
            export_common_share: 1.,
            remittance_lag: false,
            receipt_bridge: true,
            initial_grid_mw: 28000.,
            flexible_power: 0.75,
            river_inflow: 1.,
            cooling_demand: 1.,
            opening_non_oil_factor: 1.015,
            usd_per_kw: None,
            annual_maintenance: 0.03,
            depreciation: 0.04,
            resident_fx_sales_bn: 0.,
            opening_homes_m: None,
            inherited_ready_m: 1.,
            inherited_unfinished_m: 1.,
            finishing_usd: 27500.,
            serviced_home_usd: 30000.,
            experience_share: 0.30,
            people_per_home: None,
            opening_fte_m: None,
            flexible_shifts: false,
            care_mentor_hours: 40.,
            care_mentor_share: 1.,
            care_retention: 0.98,
            care_completion: 0.9,
            care_take_up: 1.,
            machines: Default::default(),
            all_ventures: false,
            desert_consent: true,
            reclaimed_water: 1.,
            buyer_waits: true,
            transfer_uptake: 1.,
            // Optional stress on top of metered demand. A financial investment is not a load.
            grid_load_per_investment: 0.,
            // Shared-terminal case in the national makers study. Null restores catalogue terms.
            freight_on_time: Some(0.98),
            border_hours: Some(2.),

            public_service_scale: 1.,
            // Study-year contracts tendered in scripts/local_value.py.
            attainment_share: 1.,
            partnership_capacity_share: 0.09,
            partnership_local_share: 0.02,
            existing_input_share: 0.28,
            annual_market_growth: 0.03,
        }
    }
}
impl Economy {
    pub fn nominal_choice(&self, retail_price: f64) -> f64 {
        if self.index_choice {
            self.choice_iqd * retail_price
        } else {
            self.choice_iqd
        }
    }
    // Front-loaded tenders end with the infrastructure advance. The service
    // programme continues to bid for its own share of expansion capital.
    pub fn export_fraction(&self, year: u32) -> f64 {
        if year <= self.works_advance_through {
            self.export_share.max(self.mature_export_share)
        } else {
            self.mature_export_share
        }
    }

    pub fn validate(&self) -> Result<()> {
        self.networks.validate()?;
        self.replacement_test.validate()?;
        self.make_local.validate()?;
        ensure!(
            (0.0..1.0).contains(&self.population_spread),
            "population spread must keep the lower path positive"
        );
        ensure!(
            self.specialist_places.is_finite()
                && self.specialist_places >= 0.
                && self.specialist_course_usd.is_finite()
                && self.specialist_course_usd >= 0.,
            "invalid tuition or capacity"
        );
        ensure!(
            self.tool_raw_share >= 0.
                && self.tool_advanced_share >= 0.
                && self.tool_raw_share + self.tool_advanced_share < 1.,
            "invalid service tool import shares"
        );
        ensure!(
            [
                self.iqd_per_usd,
                self.imported_price,
                self.basic_monthly_usd.unwrap_or(1.),
                self.service_turns,
                self.care_mentor_hours,
                self.supplier_experience_bn,
                self.annual_wage_usd.unwrap_or(1.),
                self.initial_grid_mw,
                self.usd_per_kw.unwrap_or(1.),
                self.finishing_usd,
                self.serviced_home_usd,
                self.people_per_home.unwrap_or(1.)
            ]
            .iter()
            .all(|x| *x > 0. && x.is_finite())
                && [
                    self.reclaimed_water,
                    self.processor_expansion,
                    self.supplier_elasticity,
                    self.initial_reserves_bn,
                    self.private_fx_spending_bn,
                    self.opening_private_fx_bn,
                    self.remittances_bn,
                    self.foreign_wages_bn,
                    self.reserve_cycles,
                    self.resident_orders_fraction,
                    self.additional_request_iqd.unwrap_or_default(),
                    self.annual_trains_per_route,
                    self.price_response,
                    self.price_reversion,
                    self.river_inflow,
                    self.cooling_demand,
                    self.opening_non_oil_factor,
                    self.factory_output_usd_m2,
                    self.oil_fraction,
                    self.existing_exports_fraction,
                    self.new_orders_factor,
                    self.export_service_pct,
                    self.investment_share,
                    self.mature_investment_share,
                    self.reference_interest,
                    self.automation_efficiency,
                    self.resident_fx_sales_bn,
                    self.opening_fte_m.unwrap_or_default(),
                    self.grid_load_per_investment,
                    self.border_hours.unwrap_or_default(),
                    self.public_service_scale,
                    self.choice_iqd,
                    self.care_cost_iqd,
                    self.volunteer_hours.unwrap_or_default(),
                    self.inherited_ready_m,
                    self.inherited_unfinished_m,
                    self.opening_homes_m.unwrap_or_default()
                ]
                .iter()
                .all(|x| *x >= 0. && x.is_finite())
                && [
                    self.experience_share,
                    self.processor_returns,
                    self.flexible_power,
                    self.freight_on_time.unwrap_or_default(),
                    self.oil_share,
                    self.export_tax,
                    self.export_payout,
                    self.export_common_share,
                    self.care_mentor_share,
                    self.care_retention,
                    self.care_completion,
                    self.care_take_up,
                    self.transfer_uptake,
                    self.care_budget_share,
                    self.care_supplement_share,
                    self.collection_rate,
                    self.taper,
                    self.replacement_rate,
                    self.normal_use,
                    self.sales_tax,
                    self.attainment_share,
                    self.partnership_local_share,
                    self.partnership_capacity_share,
                    self.existing_input_share,
                    self.collections,
                    self.export_indirect_inputs,
                    self.resident_dividend_share.unwrap_or_default(),
                    self.outreach_reinvestment,
                    self.equipment_financed,
                    self.essential_shortfall_financed,
                    self.investment_advance,
                    self.export_share,
                    self.mature_export_share,
                    self.visitor_priority,
                    self.related_product_priority,
                    self.visitor_priority + self.related_product_priority,
                    self.factory_advance_share,
                    self.fulfilled_works_share,
                    self.shortage_works_share,
                    self.housing_priority,
                    self.tooling_retention,
                    self.capital_import_share,
                    self.domestic_inputs_share,
                    self.import_fallback,
                    self.savings_rate,
                    self.withdrawal_rate,
                    self.supplier_redemption,
                    self.wallet_share,
                    self.service_pass_through,
                    self.repair_distribution,
                    self.payroll_share,
                    self.return_share,
                    self.local_technology_share,
                    self.technology_share,
                    self.public_redeployment,
                    self.automation_efficiency,
                    self.specialist_share,
                    self.specialist_completion,
                    self.annual_maintenance,
                    self.depreciation
                ]
                .iter()
                .all(|x| (0.0..=1.).contains(x))
                && self
                    .optional_mix
                    .as_ref()
                    .is_none_or(crate::residents::valid_mix)
                && self.grid_finance.valid()
                && (0. ..=1.).contains(&self.input_order_share)
                && self.industry.validate()
                && self
                    .population_targets_m
                    .iter()
                    .all(|v| v.is_finite() && *v > 0.)
                && self.local.values().all(|l| l.validate())
                && self.annual_market_growth >= -1.
                && self.annual_market_growth.is_finite()
                && self.equipment_build_years > 0
                && self
                    .equipment_build_years
                    .checked_add(24)
                    .and_then(|n| n.checked_mul(12))
                    .is_some()
                && self.reference_term_years > 0
                && self.reference_term_years.checked_mul(12).is_some(),
            "invalid economic inputs"
        );
        Ok(())
    }
}
macro_rules! record {
    ($name:ident {$( $(#[$attr:meta])* $key:ident : $ty:ty),*}) => {
        #[derive(Deserialize)]
        pub struct $name { $( $(#[$attr])* pub $key:$ty),* }
    };
}
record!(Population {
    year: u32,
    total: f64,
    age_5_24: f64,
    age_20_24: f64,
    age_25_plus: f64
});
record!(Site {
    name: String,
    unit: String,
    output: f64,
    id: String,
    quantity: f64,
    cost: f64,
    lag: usize,
    civil: f64,
    operations: f64
});
record!(Offer{terms:bool,name:String,year:u32,capital:f64,inputs:f64,pool:f64,reach:f64,cost:f64,gain:f64,unit_price:f64,reference_price:Option<f64>,loyalty:f64,factory:bool,eligibility:String,limit:Option<String>});
record!(Industry {
    task: String,
    industry: String,
    network: String,
    specialists_per_bn: f64,
    units_per_bn: f64,
    employed_2021: f64
});
record!(Branch {
    product: String,
    industry: String
});
record!(Workshop {
    work_h: f64,
    transfer_h: f64,
    book: String,
    offer: String,
    industry: String,
    fit: f64,
    fee_usd: f64,
    alternative_usd: f64,
    parts_usd: f64,
    capital_usd: f64,
    booking_usd: f64,
    renew: f64
});
record!(Lane {
    mode: String,
    via: String,
    tonnes: f64,
    book: String,
    opens: u32,
    loads: f64,
    other_cost: f64,
    hours: f64,
    hour_value: f64,
    alternative: f64
});
record!(Venture {
    unit: String,
    buyer: String,
    source: String,
    offer: String,
    industry: String,
    factory: u32,
    source_units_per_bid: f64,
    win: f64,
    units_per_contract: f64,
    price_usd: f64,
    rival_usd: f64,
    capital_usd: f64,
    parts_usd: f64,
    renew: f64
});
record!(Census {
    census: f64,
    households: f64
});
record!(Opening {
    year: u32,
    gdp: f64,
    oil: f64,
    x: f64,
    imp: f64,
    pop: f64,

    i: f64
});
record!(Build {
    edge: f64,
    rival: f64,
    reaction: f64,
    uplift: f64,
    contest: f64,
    food: f64,
    medical: f64,
    lag: usize,
    price: f64,
    recover: f64,
    learning: f64,
    #[serde(rename = "buildShare")]
    build_share: f64,
    priority: f64,
    #[serde(rename = "floorGain")]
    floor_gain: f64,
    attend: f64,
    #[serde(rename = "reachRights")]
    reach_rights: f64,
    channel: f64,
    service: f64,
    terms: f64,
    eff: f64,
    robot: f64,
    lead: u32,
    hold: u32,
    domestic: f64,
    tooling: f64,
    early: f64,
    gap: f64,
    size: f64,
    retire: f64,
    ratio: f64
});
#[derive(Deserialize)]
pub struct Design {
    pub population: Census,
    pub opening: Opening,
    pub build: Build,
    #[serde(rename = "householdTypes")]
    pub household_types: [String; crate::residents::N],
    #[serde(rename = "civicTypes")]
    pub public_types: [String; 5],
    pub shares: crate::residents::Shares,
}
record!(Levels {
    life_years: f64,
    expected_school_years: f64,
    mean_school_years: f64
});
record!(Peer {
    hdi: f64,
    hdi_2000: f64
});
record!(Modernisation {
    robot: f64,
    eff: f64
});
record!(Development {
    investment: Modernisation,
    foreign_share: f64,
    norway: Peer,
    iraq: Anchor,
    reference_outcomes: Levels
});
record!(Anchor {
    life_years: f64,
    expected_school_years: f64,
    mean_school_years: f64,
    gni_ppp: f64
});
record!(Essential {
    unit: String,
    category: String,
    monthly_units: f64,
    unit_usd_2024: f64
});
record!(Supplier {
    line: String,
    foreign_hours: f64,
    local_hours: f64,
    desk_hours: f64,
    foreign_days: f64,
    input_share: f64,
    lot_usd: f64,
    fee_usd: f64,
    local_days: f64,
    covered_days: f64,
    day_usd: f64
});
record!(Service {
    existing_operators: f64,
    road_slots: f64,
    fee: f64,
    foreign_cost: f64,
    capital_per_annual_load: f64,
    on_time: f64,
    border_hours: f64,
    late_hours: f64,
    growth: f64
});
record!(Crossroads { service: Service });
record!(VisitorPolicy {
    channel_pct: f64,
    visitor_share: f64,
    product_share: f64,
    occupancy: f64,
    people_per_room: f64,
    build_years: usize
});
type Route = (String, String, String, f64, f64, f64, f64, f64, f64);
record!(Season {
    peak_capacity_share: f64,
    resident_reservation: f64
});
record!(TripCost {
    transfers: f64,
    water_waste_power: f64,
    sites_and_access: f64,
    training_and_booking: f64
});
record!(Tourism{products:Vec<[String;4]>,policy:VisitorPolicy,routes:Vec<Route>,per_annual_trip_usd:TripCost});

pub enum Source {
    Market {
        proposed: bool,
        screen: Option<crate::benchmarks::Screen>,
        pool: f64,
        reach: f64,
        channel: f64,
        cost: f64,
        price_ratio: f64,
        profile: Option<usize>,
        food: bool,
        gain: f64,
        medical: bool,
    },
    Route {
        parent: usize,
        share: f64,
        annual_slots: f64,
        nights: f64,
        room_year: f64,
        peak: f64,
        peak_slots: f64,
        quiet_slots: f64,
        costs: [f64; 5],
    },
    Freight {
        loads: f64,
        via: String,
        rail: bool,
        tonnes: f64,
        hours: f64,
        hour_value: f64,
        landed: f64,
        alternative: f64,
    },
    Workshop {
        parent: usize,
        share: f64,
        added_h: f64,
        landed: f64,
        alternative: f64,
    },
    Maker {
        index: usize,
    },
}
pub struct Product {
    pub buyer_terms: bool,
    pub name: String,
    pub sector: usize,
    pub opens: u32,
    pub price: f64,
    pub cost: f64,
    pub inputs: f64,
    pub lag: usize,
    pub renew: f64,
    pub service: bool,
    pub source: Source,
}
impl Product {
    /// Same bill for dispatch, substitution, operating costs and net FX.
    /// The reference study adds eight percentage points to the direct
    /// input ratio. Allow alternative indirect requirements in the grid.
    pub fn imported_cost(&self, e: &Economy) -> f64 {
        (self.inputs + e.export_indirect_inputs) * e.imported_price
    }
}
impl Product {
    pub fn channels(&self, d: &Inputs) -> f64 {
        let extra = match self.source {
            Source::Market { channel, .. } => channel,
            Source::Route { parent, .. } => return d.lines[parent].channels(d),
            _ => 0.,
        };
        d.design.build.channel.max(extra) / 100.
    }
}
pub struct Inputs {
    pub guests_per_room: f64,
    pub layout: crate::networks::Layout,
    pub freight_staff: f64,
    pub road_rights_bn: f64,
    pub task_for_sector: Vec<usize>,
    pub markets: crate::markets::Catalogue,
    pub materials: crate::materials::Atlas,
    pub input_orders: crate::input_orders::Book,

    pub programmes: crate::participation::Catalogue,
    pub utilities: crate::utilities::System,
    pub projects: crate::projects::Catalogue,
    pub makers: crate::makers::Catalogue,
    pub host: crate::workload::Host,
    pub automation: crate::automation::Catalogue,
    pub fiscal: crate::treasury::Terms,
    pub services: crate::services::Catalogue,
    pub design: Design,
    pub dev: Development,
    pub pop: Vec<Population>,
    pub sites: Vec<Site>,
    pub industries: Vec<Industry>,
    pub lines: Vec<Product>,
    pub network: Vec<usize>,
    pub freight_growth: f64,
    pub suppliers: crate::suppliers::Catalogue,
    pub basket: crate::residents::Basket,
}
impl Inputs {
    pub fn read(root: &Path, e: &Economy) -> Result<Self> {
        let utilities = crate::utilities::System::read(root)?;
        let host = crate::workload::Host::read(root)?;
        let fiscal = crate::treasury::Terms::read(root)?;
        let layout = crate::networks::Layout::read(root, &e.networks)?;
        let mut services =
            crate::services::Catalogue::read(root, &e.portfolio, &e.transit, e.replicate_study)?;
        services.networks(&e.networks, &layout.resin)?;
        crate::progress::validate(&e.cooperation, &services)?;
        let mut design: Design =
            serde_json::from_slice(&crate::data::read(root.join("design.json"))?)?;
        let dev: Development =
            serde_json::from_slice(&crate::data::read(root.join("development.json"))?)?;
        // The national development policy overrides the generic construction
        // catalogue. Its robot allocation is an offer against paid growth.
        let modern = &dev.investment;
        ensure!(
            (0.0..=100.).contains(&modern.robot) && modern.eff.is_finite() && modern.eff >= 0.,
            "invalid development investment policy"
        );
        design.build.service = e.export_service_pct;
        design.build.robot = if let Some(share) = e.portfolio.automation_investment_share {
            ensure!(
                (0.0..=1.).contains(&share),
                "automation investment share must be in 0..=1"
            );
            share * 100.
        } else {
            modern.robot
        };
        design.build.eff = modern.eff;
        let tourism: Tourism =
            serde_json::from_slice(&crate::data::read(root.join("visitor_economy.json"))?)?;
        let mut service = serde_json::from_slice::<Crossroads>(&crate::data::read(
            root.join("crossroads.json"),
        )?)?
        .service;
        service.on_time = e.freight_on_time.unwrap_or(service.on_time);
        service.border_hours = e.border_hours.unwrap_or(service.border_hours);
        let mut pop: Vec<Population> = load(root, "demography")?;
        ensure!(
            pop.len() == YEARS + 1
                && pop
                    .iter()
                    .enumerate()
                    .all(|(i, p)| p.year == 2026 + i as u32
                        && p.total >= p.age_5_24 + p.age_25_plus
                        && p.age_5_24 >= p.age_20_24
                        && p.age_25_plus > 0.),
            "invalid age structure"
        );
        // National projection anchors determine the population. The annual
        // schooling source supplies the age shares within that total.
        let [a, b, c] = e.population_targets_m;
        let anchors = [(2026, design.opening.pop), (2030, a), (2040, b), (2050, c)];
        for r in &mut pop {
            let window = anchors
                .windows(2)
                .find(|w| r.year <= w[1].0)
                .context("population outside projection")?;
            let (first, opening) = window[0];
            let (last, closing) = window[1];
            let total = (opening
                + (closing - opening) * ((r.year - first) as f64 / (last - first) as f64))
                * 1e6;
            let ratio = total / r.total;
            r.total = total;
            r.age_5_24 *= ratio;
            r.age_20_24 *= ratio;
            r.age_25_plus *= ratio;
        }
        ensure!(
            dev.foreign_share > 0. && dev.foreign_share < 1.,
            "invalid joint contract split"
        );
        let mut sites: Vec<Site> = load(root, "sites")?;
        if e.networks.city_rail {
            let transit = sites
                .iter_mut()
                .find(|s| s.id == "transit")
                .context("missing urban transit")?;
            transit.quantity = transit.quantity.max(layout.km);
        }
        let mut industries: Vec<Industry> = load(root, "sectors")?;
        e.portfolio.extend_sectors(&mut industries)?;
        let site = |id: &str| {
            sites
                .iter()
                .position(|s| s.id == id)
                .with_context(|| format!("missing site {id}"))
        };
        let sector = |name: &str| {
            industries
                .iter()
                .position(|i| i.industry == name)
                .with_context(|| format!("missing sector {name}"))
        };
        for name in [
            "homes",
            "repairs",
            "centres",
            "clinics",
            "beds",
            "schools",
            "campuses",
            "sanitation",
            "roads",
            "rail",
            "transit",
        ] {
            let row = &sites[site(name)?];
            ensure!(
                row.quantity > 0. || matches!(name, "homes" | "repairs"),
                "missing site quantity for {name}"
            );
        }
        ensure!(
            design.opening.gdp > design.opening.oil
                && design.opening.i > 0.
                && design.build.lag > 0
                && design.build.rival < 100.
                && design.build.reaction < 100.
                && design.build.ratio > 0.
                && design.build.size > 0.
                && (0.0..=100.).contains(&design.build.priority)
                && design.build.floor_gain >= -100.
                && (0.0..=100.).contains(&design.build.retire),
            "invalid national opening assumptions"
        );
        let task_for_sector = industries
            .iter()
            .map(|s| {
                crate::automation::TASKS
                    .iter()
                    .position(|&t| t == s.task)
                    .context("unmapped specialist task")
            })
            .collect::<Result<Vec<_>>>()?;
        ensure!(
            service.existing_operators >= 0. && service.road_slots >= 0.,
            "invalid freight opening assets"
        );
        let network = industries
            .iter()
            .map(|i| site(&i.network))
            .collect::<Result<Vec<_>>>()?;
        let suppliers = crate::suppliers::Catalogue::read(root, e)?;
        let branches: Vec<Branch> = load(root, "products")?;
        let mut lines = Vec::new();
        let mut travel = None;
        for o in load::<Offer>(root, "offers")? {
            let branch = branches
                .iter()
                .find(|b| b.product == o.name)
                .context("missing product sector")?;
            let industry = sector(&branch.industry)?;
            let price_ratio = if let Some(base) = o.reference_price {
                o.unit_price / base
            } else {
                1.
            };
            let visitors = o.limit.as_deref() == Some("visitors");
            if visitors {
                travel = Some((industry, lines.len(), o.inputs));
            }
            // Visitor routes replace the general tourism line. Do not sell the same trip twice.
            // The six freight lanes settle the logistics catalogue line.
            let profile = suppliers.terms(&o.name);
            let eligible = matches!(o.eligibility.as_str(), "ordinary" | "access")
                && !visitors
                && o.name != "Logistics & distribution";
            lines.push(Product {
                name: o.name.clone(),
                sector: industry,
                opens: if eligible { o.year } else { u32::MAX },
                price: o.unit_price,
                cost: o.capital,
                inputs: o.inputs,
                lag: design.build.lag,
                renew: o.loyalty,
                service: !o.factory,
                buyer_terms: o.terms,
                source: Source::Market {
                    proposed: false,
                    screen: None,
                    pool: o.pool,
                    reach: o.reach,
                    channel: if visitors || tourism.products.iter().any(|row| row[0] == o.name) {
                        tourism.policy.channel_pct
                    } else {
                        0.
                    },
                    cost: o.cost,
                    price_ratio,
                    profile,
                    food: o.limit.as_deref() == Some("food"),
                    gain: o.gain,
                    medical: o.limit.as_deref() == Some("patients"),
                },
            });
        }
        ensure!(
            lines.iter().any(|l| l.name == "Logistics & distribution")
                && lines.iter().any(|l| l.name == "Tourism & hospitality"),
            "missing freight or visitor qualifications"
        );
        let (sector_id, parent, inputs) = travel.context("missing tourism line")?;
        let season: Season = serde_json::from_slice(&crate::data::read(root.join("policy.json"))?)?;
        let costs = tourism.per_annual_trip_usd;
        let shift = e.portfolio.visitor_rescheduling;
        let room_factor = 1. + e.portfolio.room_cost_change;
        ensure!(
            (0.0..=1.).contains(&shift) && room_factor.is_finite() && room_factor > 0.,
            "invalid visitor rescheduling share or room cost change"
        );
        ensure!(
            [
                season.peak_capacity_share,
                season.resident_reservation,
                tourism.policy.occupancy,
                tourism.policy.visitor_share + tourism.policy.product_share,
                tourism.policy.visitor_share,
                tourism.policy.product_share,
                service.on_time
            ]
            .into_iter()
            .all(|x| (0.0..=1.).contains(&x))
                && tourism.policy.occupancy > 0.
                && tourism.policy.people_per_room > 0.
                && tourism.routes.len() == 9
                && (tourism.routes.iter().map(|r| r.3).sum::<f64>() - 100.).abs() < 1e-9,
            "invalid visitor or transport terms"
        );
        for (name, _, _, weight, nights, spend, room, peak, slots) in tourism.routes {
            ensure!(
                [nights, spend, room, weight, slots]
                    .into_iter()
                    .all(|x| x > 0.)
                    && (0.0..=1.).contains(&peak),
                "invalid route price, demand or opening"
            );
            let price = nights * spend;
            let room_year =
                365. * tourism.policy.occupancy * tourism.policy.people_per_room / nights;
            let parts = [
                room * room_factor / room_year,
                costs.transfers,
                costs.water_waste_power,
                costs.sites_and_access,
                costs.training_and_booking,
            ];
            ensure!(
                parts.iter().all(|v| v.is_finite() && *v >= 0.),
                "negative cost of route facilities"
            );
            // Calendar-bound pilgrimage and habitat-sensitive visits cannot
            // be moved by flexible event tickets. Keep the resident reservation.
            let peak = if matches!(name.as_str(), "Pilgrimage" | "Marsh ecology") {
                peak
            } else {
                peak * (1. - shift)
            };
            lines.push(Product {
                name,
                sector: sector_id,
                opens: 2028,
                price,
                cost: parts.iter().sum::<f64>() / price,
                inputs,
                lag: tourism.policy.build_years,
                renew: 0.36,
                service: true,
                buyer_terms: false,
                source: Source::Route {
                    parent,
                    share: weight / 100.,
                    annual_slots: slots * price / 1e9,
                    nights,
                    room_year,
                    peak,
                    peak_slots: season.peak_capacity_share * (1. - season.resident_reservation),
                    quiet_slots: 1. - season.peak_capacity_share,
                    costs: parts,
                },
            });
        }
        for l in load::<Lane>(root, "corridors")? {
            ensure!(
                matches!(l.mode.as_str(), "rail" | "road")
                    && l.tonnes > 0.
                    && l.loads >= 0.
                    && l.alternative > 0.
                    && l.hour_value >= 0.
                    && l.hours >= 0.
                    && l.other_cost >= 0.
                    && service.fee > 0.
                    && service.growth > -1.,
                "invalid freight lane"
            );
            let hours =
                l.hours + service.border_hours + (1. - service.on_time) * service.late_hours;
            let landed = l.other_cost + service.fee + l.hour_value * hours;
            lines.push(Product {
                name: l.book,
                sector: sector("Transport and storage")?,
                opens: l.opens,
                price: service.fee,
                cost: service.capital_per_annual_load / service.fee,
                inputs: service.foreign_cost / service.fee,
                lag: 1,
                renew: service.on_time,
                service: true,
                buyer_terms: true,
                source: Source::Freight {
                    loads: l.loads,
                    via: l.via,
                    rail: l.mode == "rail",
                    tonnes: l.tonnes,
                    hours,
                    hour_value: l.hour_value,
                    landed,
                    alternative: l.alternative,
                },
            });
        }
        let mut makers = crate::makers::Catalogue::read(root, &sites, &services)?;
        makers.load(root, &mut lines, e, sector)?;
        for w in load::<Workshop>(root, "workshops")? {
            let parent = lines
                .iter()
                .position(|p| p.name == w.book)
                .context("missing lane")?;
            let Source::Freight { hour_value, .. } = lines[parent].source else {
                anyhow::bail!("workshop requires a freight route")
            };
            ensure!(
                w.fee_usd > 0.
                    && w.booking_usd >= 0.
                    && w.alternative_usd > 0.
                    && w.work_h >= 0.
                    && w.transfer_h >= 0.
                    && (0.0..=1.).contains(&w.fit),
                "invalid processing quote"
            );
            let fee = w.fee_usd + w.booking_usd;
            let added_h = (w.work_h - w.transfer_h).max(0.);
            let landed = fee + added_h * hour_value;
            lines.push(Product {
                name: w.offer,
                sector: sector(&w.industry)?,
                opens: lines[parent].opens + 1,
                price: fee,
                cost: w.capital_usd / fee,
                inputs: w.parts_usd / fee,
                lag: 1,
                renew: w.renew,
                service: w.industry == "Information and communication",
                buyer_terms: true,
                source: Source::Workshop {
                    parent,
                    share: w.fit,
                    added_h,
                    landed,
                    alternative: w.alternative_usd,
                },
            });
        }
        e.portfolio.apply(&mut lines, &industries)?;
        crate::benchmarks::split(e, &mut lines)?;
        ensure!(
            [
                design.build.channel,
                design.build.service,
                design.build.terms
            ]
            .iter()
            .all(|v| *v >= 0.)
                && sites.iter().any(|s| s.id == "rail")
                && !branches.is_empty()
                && !industries.is_empty()
                && sites.iter().all(|s| s.lag > 0 && s.cost > 0.)
                && lines.iter().all(|p| p.lag > 0
                    && p.cost > 0.
                    && (0.0..=1.).contains(&p.inputs)
                    && (0.0..=1.).contains(&p.renew)),
            "invalid catalogue"
        );
        ensure!(
            (0.0..=100.).contains(&design.build.tooling),
            "invalid national tooling share"
        );

        let materials = crate::materials::Atlas::read(root, &sites, &lines, &design)?;
        let mut basket = crate::residents::Basket::read(&design, load(root, "essentials")?)?;
        basket.apply_preferences(e)?;
        basket.apply_standards(e)?;
        Ok(Self {
            markets: crate::markets::Catalogue::read(root, &lines)?,
            input_orders: crate::input_orders::Book::new(&materials, &e.input_plants)?,
            materials,

            programmes: crate::participation::Catalogue::read(root, &sites, &lines)?,
            utilities,
            projects: crate::projects::Catalogue::read(root)?,
            makers,
            host,
            layout,
            automation: crate::automation::Catalogue::read(root)?.with_pue(e.networks.pue),
            fiscal,
            services,
            design,
            dev,
            pop,
            sites,
            industries,
            guests_per_room: tourism.policy.people_per_room,
            lines,
            network,
            freight_growth: service.growth,
            freight_staff: service.existing_operators,
            road_rights_bn: service.road_slots * service.fee / 1e9,
            task_for_sector,
            suppliers,
            basket,
        })
    }
}
