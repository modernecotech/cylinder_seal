use crate::{data, engine::*, graph::Network, places, search};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use rayon::prelude::*;
use std::{fs, path::Path, sync::OnceLock};

// Only the frozen study fixtures use the earlier service catalogue and
// annual, all-or-nothing issuer. All other runs use live planner defaults.
fn historical_edit(edit: impl FnOnce(&mut crate::inputs::Economy)) -> Country {
    edited(|e| {
        e.replicate_study = true;
        e.transit.clear();
        edit(e)
    })
}
fn historical() -> &'static Country {
    static OLD: OnceLock<Country> = OnceLock::new();
    OLD.get_or_init(|| historical_edit(|_| {}))
}

fn country() -> &'static Country {
    static COUNTRY: OnceLock<Country> = OnceLock::new();
    COUNTRY.get_or_init(|| Country::open(Path::new("iraq"), Grid::default()).unwrap())
}
#[test]
fn map_weights_reproduce_regional_commitments_and_power() {
    let c = country();
    let weights = c.inputs.projects.area_weights();
    assert_eq!(weights.len(), 13);
    for line in weights.values() {
        assert_eq!(line.len(), 18);
        assert!(line.values().all(|&w| (0.0..=1.0).contains(&w)));
        assert!((line.values().sum::<f64>() - 1.).abs() < 1e-12);
    }
    assert_eq!(weights["desal"]["Basra"], 1.);
    let (_, book) = c.replay(REFERENCE).unwrap();
    for r in &book.programme_regions {
        let mut capital = 0.;
        let mut solar = 0.;
        for firm in book.firms.iter().filter(|s| s.year == r.year) {
            let share = weights[firm.id][r.area.as_str()];
            capital += share * firm.committed_m;
            solar += share * firm.solar;
        }
        assert!((capital - r.allocation_m).abs() < 1e-8);
        assert!((solar - r.pv_gwh).abs() < 1e-8);
    }
}

#[test]
fn all_areas_all_periods_no_sample() {
    let c = historical();
    assert_eq!(c.areas.len(), 18);
    assert_eq!(c.areas.iter().map(|a| a.residents).sum::<f64>(), 46118793.);
    c.verify().unwrap();
    let mut source = csv::Reader::from_reader(&include_bytes!("../tests/reference/annual.csv")[..]);
    let mut expected = source.deserialize::<(u32, u32, String, f64)>();
    for i in 0..PATHS as u32 {
        let (s, p) = c.replay(REFERENCE - 31 + i).unwrap();
        assert_eq!(p.months.len(), 288);
        assert_eq!(p.years.len(), 24);
        assert_eq!(p.lines.len(), 24 * (60 + 9 + 6 + 6 + 6));
        assert!((p.years[23].residents_m - 71.928750).abs() < 1e-8);
        assert_eq!(s, c.evaluate(REFERENCE - 31 + i));
        assert!(
            (p.months
                .iter()
                .map(|m| m.reserves_m / 1e3)
                .fold(f64::INFINITY, f64::min)
                - s.min_fx_bn)
                .abs()
                < 1e-8
        );
        for y in p.years {
            let actual = serde_json::to_value(&y).unwrap();
            let mut measures = std::collections::BTreeSet::new();
            for _ in 0..12 {
                let (path, year, key, value) = expected.next().unwrap().unwrap();
                assert_eq!((path, year), (i, y.year));
                let observed = actual[&key].as_f64().unwrap();
                assert!(
                    (observed - value).abs() <= 1e-7 + value.abs() * 1e-12,
                    "path {path}, year {year}, {key} expected {value}, calculated {observed}"
                );
                assert!(measures.insert(key));
            }
            assert!((y.household_bn * 1000. / y.residents_m - y.purchases_per_person).abs() < 1e-6);
        }
    }
    assert!(expected.next().is_none());
}

#[test]
fn authorisations_and_cash_remain_separate() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let mut instructions = std::collections::HashMap::new();
    for p in &b.instructions {
        assert!(instructions.insert(p.transaction_id.as_str(), p).is_none());
    }
    assert!(b.transactions.iter().all(|p| p.usd_m > 0.));
    for m in &b.months {
        let id = |item: &str| format!("{}-{:02}/{item}", m.year, m.month);
        assert_eq!(
            instructions[id("ordinary customs duty").as_str()].usd_m,
            m.customs_paid_m
        );
        assert_eq!(
            instructions[id("personal FX conversion").as_str()].usd_m,
            m.personal_conversion_m
        );
        let paid = b
            .transactions
            .iter()
            .filter(|p| {
                p.year == m.year
                    && p.month == m.month
                    && matches!(p.item, "export costs" | "overseas sales and support")
            })
            .map(|p| p.usd_m)
            .sum::<f64>();
        assert!((paid - instructions[id("export costs").as_str()].usd_m).abs() < 1e-7);
        assert!(!instructions.contains_key(id("export payroll FX sale").as_str()));
    }
}

#[test]
fn missing_equipment_credit_carries_unfunded_bridge_rights_forward() {
    let c = historical_edit(|e| e.equipment_financed = 0.);
    let (_, b) = c.replay(REFERENCE).unwrap();
    let mut pending = 0.;
    let mut short = false;
    for (m, t) in b.months.iter().zip(&b.benefits) {
        assert!((pending - t.opening_claim_m).abs() < 1e-7);
        assert!(t.contribution_m <= m.worker_liquidity_m + 1e-7);
        assert!(t.paid_m <= t.opening_reserve_m + t.contribution_m + 1e-7);
        pending = t.outstanding_m;
        short |= pending > 1e-7;
    }
    assert!(short);
}

#[test]
fn cumulative_cash_currency_and_principal_balance() {
    let c = country();
    for path in 0..32 {
        for credit in 0..4 {
            let (_, p) = c.replay(REFERENCE - 31 + path + credit * 2048).unwrap();
            let mut cash = p.years[0].opening_fx_bn * 1e3;
            let mut debt = 0.;
            let mut issued = 0.;
            for m in p.funding.months {
                cash += m.exports_m - m.imports_m + m.other_net_m + m.draw_m
                    - m.principal_m
                    - m.interest_m;
                debt += m.draw_m - m.principal_m;
                issued += m.issued_iqd_tn - m.retired_iqd_tn;
                assert!((cash - m.closing_fx_m).abs() < 1e-6 && (debt - m.debt_m).abs() < 1e-6);
                assert!((issued - m.outstanding_iqd_tn).abs() < 1e-6);
            }
        }
    }
}
#[test]
fn credit_reaches_output_and_service_allocation_reaches_exports() {
    let c = country();
    let short = c.evaluate(REFERENCE + 2048);
    let original = c.evaluate(REFERENCE);
    let (_, a) = c.replay(REFERENCE + 2048).unwrap();
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert!(b.years.iter().any(|y| y.draw_bn > 0.));
    assert_ne!(a.funding.interest_bn, b.funding.interest_bn);
    assert_ne!(short.household_bn, original.household_bn);
    assert_ne!(c.evaluate(REFERENCE - 128).exports_bn, original.exports_bn);
}
#[test]
fn service_assignment_stays_within_paid_places_and_every_month() {
    let c = country();
    for stress in [0, REF_STRESS, STRESSES - 1] {
        for policy in [0, 31, 999, POLICIES - 1] {
            let id = stress * POLICIES + policy;
            let choice = c.choice(id);
            let (_, book) = c.replay(id).unwrap();
            for (r, y) in book.services.iter().zip(book.years) {
                assert!(r.assigned_m <= y.budget_m + 1e-7 && r.logistics_m <= r.assigned_m + 1e-7);
                assert!(r.health_m <= y.health + 1e-7 && r.completed_m <= y.adults + 1e-7);
                assert!(r.adults_m + r.youth_m <= y.places * choice.shifts as f64 + 1e-7);
                assert!((r.paid_m - r.assigned_m - r.unassigned_m).abs() < 1e-7);
            }
        }
    }
}
#[test]
fn geographic_assignment_changes_cost_and_reach() {
    let c = country();
    assert!(c.plans.windows(2).all(|p| p[0].mean_km > p[1].mean_km));
    assert_eq!(c.plans[3].farthest_km, 0.);
    let one = c.evaluate(REFERENCE - 96);
    let all = c.evaluate(REFERENCE);
    assert_ne!(one.logistics_bn, all.logistics_bn);
    // Force a binding service allocation. At the default appropriation both
    // networks can afford the same places even at the highest bid.
    let constrained = edited(|e| e.attainment_share = 0.15);
    let busy = (STRESSES - 1) * POLICIES + 511;
    assert!(
        constrained.evaluate(busy - 96).health_years_m < constrained.evaluate(busy).health_years_m
    );
}
#[test]
fn graph_traces_capability_without_creating_a_sale() {
    let n = Network::open(&country().root).unwrap();
    let links = n.trace("Silica sands", 2);
    assert!(
        links
            .iter()
            .any(|(_, r)| r.target == "Solar cells & panels")
    );
    assert!(links.iter().any(|(_, r)| r.target == "Module tester"));
    assert!(n.trace("not in the register", 2).is_empty());
}
#[test]
fn invalid_parameters_and_incomplete_package_rejected() {
    let grid = Grid {
        contract_years: [5, 0, 8],
        ..Grid::default()
    };
    assert!(grid.validate().is_err());
    let dir = tempfile::tempdir().unwrap();
    let root = &country().root;
    for f in fs::read_dir(root).unwrap() {
        let file = f.unwrap();
        fs::copy(file.path(), dir.path().join(file.file_name())).unwrap();
    }
    data::verify(dir.path()).unwrap();
    fs::write(dir.path().join("offers.parquet"), b"broken").unwrap();
    assert!(data::verify(dir.path()).is_err());
}
#[test]
fn replay_export_keeps_whole_map_and_all_accounts() {
    let dir = tempfile::tempdir().unwrap();
    let out = dir.path().join("plan");
    let c = country();
    assert!(search::detail(c, COUNT, &out).is_err());
    search::detail(c, REFERENCE, &out).unwrap();
    assert!(search::detail(c, REFERENCE, &out).is_err());
    for (file, n) in [("services.csv", 24), ("settlement.csv", 288)] {
        assert_eq!(
            csv::Reader::from_path(out.join(file))
                .unwrap()
                .records()
                .count(),
            n
        );
    }
    let claims = ParquetRecordBatchReaderBuilder::try_new(
        fs::File::open(out.join("claims.parquet")).unwrap(),
    )
    .unwrap();
    assert_eq!(claims.metadata().file_metadata().num_rows(), 0);
    assert_eq!(claims.schema().fields().len(), 7);
    let geo = ParquetRecordBatchReaderBuilder::try_new(
        fs::File::open(out.join("access.geoparquet")).unwrap(),
    )
    .unwrap();
    let meta = geo.metadata().file_metadata();
    assert_eq!(meta.num_rows(), 18);
    assert!(
        meta.key_value_metadata()
            .unwrap()
            .iter()
            .any(|k| k.key == "geo" && k.value.as_ref().unwrap().contains("Polygon"))
    );
    assert_eq!(places::boundaries(&c.root, &c.areas).unwrap().len(), 18);
}
#[test]
fn same_choices_across_worker_counts() {
    let c = country();
    let run = |n| {
        rayon::ThreadPoolBuilder::new()
            .num_threads(n)
            .build()
            .unwrap()
            .install(|| {
                (0..POLICIES)
                    .into_par_iter()
                    .map(|i| c.evaluate(i + REF_STRESS * POLICIES))
                    .collect::<Vec<_>>()
            })
    };
    assert_eq!(run(1), run(4));
}
#[test]
fn sql_reads_registered_tables_and_refuses_writes() {
    let root = country();
    let mut rows = Vec::new();
    data::query(
        root,
        None,
        "select count(*) as products from products",
        &mut rows,
    )
    .unwrap();
    assert_eq!(String::from_utf8(rows).unwrap().trim(), "products\n60");
    assert!(data::query(root, None, "drop table products", Vec::new()).is_err());
}

fn edited(edit: impl FnOnce(&mut crate::inputs::Economy)) -> Country {
    let mut g = Grid::default();
    edit(&mut g.economy);
    Country::open(Path::new("iraq"), g).unwrap()
}
#[test]
fn no_buyers_no_receipts_no_repeats() {
    let c = edited(|e| {
        e.new_orders_factor = 0.;
        e.existing_exports_fraction = 0.;
    });
    let (s, p) = c.replay(REFERENCE).unwrap();
    assert_eq!(s.exports_bn, 0.);
    assert!(
        p.lines
            .iter()
            .all(|r| r.receipts_bn == 0. && r.repeat_bn == 0. && r.investment_bn == 0.)
    );
    assert!(s.deferred_capital_bn > 0.);
    // Oil continues to pay down credit. Unpurchased service inputs
    // still prevent a pass after the last dollar of reserves is used.
    let short = p
        .months
        .iter()
        .map(|m| {
            (m.contract_bid_fx_m + m.partnership_foreign_m
                - m.service_imports_m
                - m.source_service_saving_m)
                .max(0.)
        })
        .sum::<f64>()
        / 1000.;
    assert!(short > 0. && (s.service_fx_gap_bn - short).abs() < 1e-7 && !s.feasible());
    let drawn = p.months.iter().map(|m| m.bridge_draw_m).sum::<f64>();
    let paid = p.months.iter().map(|m| m.bridge_principal_m).sum::<f64>();
    assert!(drawn > 0. && (drawn - paid - s.closing_debt_bn * 1000.).abs() < 1e-6);
    assert!(s.peak_arrears_bn < 1e-9 && s.closing_debt_bn < 1e-9);
}
#[test]
fn imported_shortfall_does_not_create_dinars_or_conceal_default() {
    for allow in [0., 1.] {
        let c = edited(|e| {
            e.initial_reserves_bn = 0.;
            e.oil_fraction = 0.;
            e.existing_exports_fraction = 0.;
            e.new_orders_factor = 0.;
            e.essential_shortfall_financed = allow;
            e.equipment_financed = 0.;
            e.basic_monthly_usd = Some(400.);
            e.domestic_inputs_share = 0.18;
        });
        let (s, p) = c.replay(REFERENCE).unwrap();
        assert!(!s.feasible() && s.deferred_capital_bn > 0.);
        assert!(p.months.iter().all(|m| {
            (m.domestic_order_m * m.retail_price - m.current_issue_m).abs() < 1e-6
                && m.equipment_draw_m == 0.
                && m.reserves_m.abs() < 1e-7
        }));
        if allow == 0. {
            assert_eq!(s.basic, 288);
            assert!(p.months.iter().all(|m| m.issued_m == 0.));
        } else {
            assert_eq!(s.basic, 0);
            assert!(s.peak_arrears_bn > 0.);
            assert!(p.months[0].imported_order_m > 0. && p.months[0].essential_draw_m > 0.);
        }
    }
}
#[test]
fn no_inputs_from_previous_solutions_and_no_early_output() {
    let c = country();
    for f in ["annual", "monthly", "production"] {
        assert!(!crate::data::TABLES.contains(&f));
        assert!(!c.root.join(format!("{f}.parquet")).exists());
    }
    let (_, p) = c.replay(REFERENCE).unwrap();
    for r in &p.works {
        let open = p
            .works
            .iter()
            .filter(|x| x.site == r.site && x.commission_year <= r.year)
            .map(|x| x.ordered)
            .sum::<f64>();
        assert!((open - r.available).abs() < 1e-6);
    }
    let (_, without) = edited(|e| e.investment_share = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(without.lines.iter().all(|l| l.delivered_bn == 0.));
    assert!(
        without
            .years
            .iter()
            .all(|y| y.commissioned_mw == 0. && y.automation_stock_bn == 0.)
    );
    assert!(p.years[1].automation_stock_bn > 0.);
    assert!(
        p.years[0].commissioned_mw == 0.
            && p.years[1].commissioned_mw == 0.
            && p.years[2].commissioned_mw == 0.
            && p.years[3].commissioned_mw > 0.
    );
    assert!(p.lines.iter().any(|l| l.repeat_bn > 0.));
}
#[test]
fn controls_change_real_quantities_and_finance() {
    let base = country().evaluate(REFERENCE);
    for bit in 0..5 {
        let other = country().evaluate(REFERENCE ^ (1 << bit));
        assert_ne!(other.household_bn, base.household_bn);
    }
    for edit in [
        (|e: &mut crate::inputs::Economy| e.automation_efficiency = 0.)
            as fn(&mut crate::inputs::Economy),
        |e| e.imported_price = 1.8,
        |e| e.new_orders_factor = 0.2,
        |e| e.oil_fraction = 0.,
        |e| e.equipment_financed = 0.,
    ] {
        let (s, _) = edited(edit).replay(REFERENCE).unwrap();
        assert_ne!(s.household_bn, base.household_bn);
    }
}

#[test]
fn stressed_accounts_and_reference_totals() {
    let c = country();
    let (_, p) = c.replay(REFERENCE).unwrap();
    let end = &p.years[23];
    assert!(end.real_gdp_bn.is_finite() && end.reference_hdi.is_finite());
    let q = Country::open(&c.root, crate::stress::change(&c.grid, 8)).unwrap();
    let (s, b) = q.replay(REFERENCE).unwrap();
    // Service, household and equipment imports use the
    // opening reserves. Reconstruct the exhaustion date independently.
    let mut fx = b.months[0].opening_fx_m;
    let mut exhausted = None;
    for (index, m) in b.months.iter().enumerate() {
        fx += m.personal_conversion_m - m.imports_m;
        assert!(fx >= -1e-6 && (fx - m.reserves_m).abs() < 1e-6);
        if fx < 1e-6 {
            exhausted.get_or_insert(index);
        }
    }
    assert_eq!(exhausted, Some(10));
    assert_eq!(s.basic, 278);
    assert_eq!(b.months.iter().position(|m| m.basic == 0), Some(10));
    assert!(b.months.iter().all(|m| m.bridge_draw_m == 0.));
}

#[test]
fn digital_issue_excludes_imports_and_each_draw_amortises_once() {
    let c = country();
    let (_, p) = c.replay(REFERENCE).unwrap();
    let term = c.grid.economy.reference_term_years as usize * 12;
    for (i, m) in p.months.iter().enumerate() {
        let due = p.months[..i]
            .iter()
            .enumerate()
            .map(|(j, r)| {
                let first = (j / 12 + c.grid.economy.equipment_build_years as usize) * 12;
                let equipment = if (first..first + term).contains(&i) {
                    r.equipment_draw_m
                } else {
                    0.
                };
                let urgent = if i <= j + term {
                    r.essential_draw_m
                } else {
                    0.
                };
                (equipment + urgent) / term as f64
            })
            .sum::<f64>();
        assert!((m.bridge_principal_m - due).abs() < 1e-6);
        assert!((m.issued_m - m.domestic_order_m * m.retail_price - m.family_issue_m).abs() < 1e-6);
    }
    let foreign = edited(|e| {
        e.basic_monthly_usd = Some(500.);
        e.resident_fx_sales_bn = 1.2;
    });
    let (_, p) = foreign.replay(REFERENCE).unwrap();
    let m = &p.months[0];
    assert!(m.imported_order_m > 0. && m.personal_conversion_m > 0.);
    assert!((m.issued_m - m.domestic_order_m * m.retail_price - m.family_issue_m).abs() < 1e-6);
}

#[test]
fn absent_work_or_optional_demand_cannot_erase_physical_needs() {
    let c = edited(|e| {
        e.opening_fte_m = Some(0.);
        e.care_take_up = 0.;
        e.optional_mix = Some([0., 0., 0., 0., 0., 1., 0., 0., 0., 0.]);
        e.basic_monthly_usd = Some(1.);
    });
    let (_, b) = c.replay(REFERENCE).unwrap();
    for m in &b.months {
        assert!(m.domestic_order_m + m.imported_order_m > 0.);
    }
    for row in &b.deliveries[b.deliveries.len() - 10..] {
        if let Some(required) = row.required_units {
            assert!(row.protected_due_m > 0. && row.optional_m == 0.);
            if b.months.last().unwrap().basic == 1 {
                assert!(row.delivered_units.unwrap() + 1e-8 >= required);
            }
        }
    }
}
#[test]
fn real_supply_and_insurance_remain_separate() {
    let mut fund = crate::residents::Mutual::default();
    let e = crate::inputs::Economy::default();
    let short = fund.pay(2027, 1, 1., 0.25, &e);
    let paid = fund.pay(2027, 2, 0., 1., &e);
    assert_eq!(short.outstanding_m, 750.);
    assert_eq!(paid.prior_paid_m, 750.);
    assert_eq!(paid.paid_m, 750.);
    assert_eq!(paid.outstanding_m, 0.);
    let c = edited(|e| {
        e.local.insert(
            "Anbar".into(),
            crate::residents::Local {
                price: 1.25,
                access: 1.,
                quality: true,
                wait_days: 3.,
                agreed_days: 2.,
            },
        );
        e.resident_fx_sales_bn = 100.;
    });
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.regions.len(), 18 * 288);
    let a = b.regions.iter().find(|r| r.area == "Anbar").unwrap();
    assert_eq!(a.service_access, 0.);
    assert_eq!(a.reported_access, Some(0.));
    assert!(a.gap_iqd > 0.);
    assert!(
        b.regions
            .iter()
            .filter(|r| r.area != "Anbar")
            .all(|r| r.reported_access.is_none()
                && r.service_access == 1.
                && r.local_evidence == "unknown")
    );
    for f in &b.personal_fx {
        assert!(f.sold_usd_m < f.requested_usd_m && f.closing_usd_m.abs() < 1e-10);
    }
}
#[test]
fn verify_opening_credit_and_orders() {
    let terms = crate::industry::Terms::default();
    let mut r = crate::industry::Resources {
        ordinary: 3.,
        renewal: 1.,
        kit: 0.25,
        room: 3.,
        fx: 10.,
        cash: 10.,
        unused: terms.line_bn,
        cover: 10.,
    };
    let full = r.buy(terms.ask(2027), terms.import_share);
    assert!((full.draw - 62. * 0.85 / 12.).abs() < 1e-10);
    r.unused = 0.;
    r.fx = 0.;
    let none = r.buy(terms.ask(2027), terms.import_share);
    assert_eq!(none.industry, 0.);
    r.fx = 10.;
    r.room = 0.75;
    assert_eq!(r.buy(terms.ask(2027), terms.import_share).industry, 0.);
}

#[test]
fn national_demand_and_domestic_statements_from_settled_invoices() {
    use crate::settlement::{Demand, Domestic};
    #[derive(serde::Deserialize)]
    struct Invoices {
        year: u32,
        month: u32,
        private_use_m: f64,
        consumer_imports_m: f64,
        public_use_m: f64,
        service_imports_m: f64,
        investment_m: f64,
        capital_imports_m: f64,
        operating_imports_m: f64,
        issued_m: f64,
        current_issue_m: f64,
        claim_issue_m: f64,
        family_issue_m: f64,
        family_retired_m: f64,
        retired_m: f64,
        issue_stock_m: f64,
        retail_price: f64,
        ordinary_local_m: f64,
        family_orders_m: f64,
        people: f64,
    }
    let mut input =
        csv::Reader::from_reader(&include_bytes!("../tests/reference/domestic-inputs.csv")[..]);
    let mut expected =
        csv::Reader::from_reader(&include_bytes!("../tests/reference/domestic-expected.csv")[..]);
    let mut output = csv::Writer::from_writer(Vec::new());
    let mut history = Demand::default();
    let (mut base, mut ordinary) = (0., 0.);
    let mut count = 0;
    for row in input.deserialize::<Invoices>() {
        let x = row.unwrap();
        assert_eq!(x.month, count % 12 + 1);
        assert_eq!(x.year, count / 12 + 2027);
        let bid = history.orders(x.people, 1.) / 12.;
        assert!(
            (bid - x.family_orders_m).abs() < 1e-6,
            "family order in {}",
            count
        );
        base += x.current_issue_m / x.retail_price;
        ordinary += x.ordinary_local_m;
        if x.month == 12 {
            history.close(base, ordinary, x.people);
            (base, ordinary) = (0., 0.);
        }
        let m = Month {
            year: x.year,
            month: x.month,
            rate: 1300.,
            private_use_m: x.private_use_m,
            consumer_imports_m: x.consumer_imports_m,
            public_use_m: x.public_use_m,
            service_imports_m: x.service_imports_m,
            investment_m: x.investment_m,
            capital_imports_m: x.capital_imports_m,
            operating_imports_m: x.operating_imports_m,
            issued_m: x.issued_m,
            current_issue_m: x.current_issue_m,
            claim_issue_m: x.claim_issue_m,
            family_issue_m: x.family_issue_m,
            family_retired_m: x.family_retired_m,
            retired_m: x.retired_m,
            issue_stock_m: x.issue_stock_m,
            ..Default::default()
        };
        output.serialize(Domestic::statement(&m)).unwrap();
        count += 1;
    }
    assert_eq!(count, 288);
    let mut actual = csv::Reader::from_reader(std::io::Cursor::new(output.into_inner().unwrap()));
    assert_eq!(actual.headers().unwrap(), expected.headers().unwrap());
    let mut pairs = 0;
    for (a, b) in actual.records().zip(expected.records()) {
        let (a, b) = (a.unwrap(), b.unwrap());
        for (v, w) in a.iter().zip(&b) {
            let (v, w) = (v.parse::<f64>().unwrap(), w.parse::<f64>().unwrap());
            assert!(
                (v - w).abs() <= 1e-7 + 1e-12 * w.abs(),
                "{pairs}: {v} vs {w}"
            );
            pairs += 1;
        }
    }
    assert_eq!(pairs, 288 * 18);
}

#[test]
fn no_retirement_from_new_issuance_and_wallet_never_draws_twice() {
    use crate::settlement::{Circulation, Wallet};
    let e = crate::inputs::Economy::default();
    let mut c = Circulation {
        opening: 0.,
        saved: 0.,
        payroll: 80.,
        wallet: 100.,
        purchases: 60.,
        local: 50.,
        treasury_room: 5.,
        retained: 100.,
        family: 100.,
    };
    assert_eq!(c.trace(&e).retired(), 0.);
    c.opening = 100.;
    c.saved = 30.;
    let r = c.trace(&e);
    assert_eq!(r.wages, 20.);
    assert_eq!(r.saved, 20.);
    assert_eq!(r.supplier, 45.);
    assert_eq!(r.public, 5.);
    assert_eq!(r.merchant, 25. * 0.85 * 0.25);
    c.local = 0.;
    assert_eq!(c.trace(&e).merchant, 0.);
    let a = Wallet {
        opening: 100.,
        received: 80.,
        need: 90.,
    };
    assert_eq!(a.order(0.6, 0.1), (99., 9.));
    assert_eq!(a.order(0.6, 1.), (180., 90.));
}

#[test]
fn only_funded_sales_investment_and_prior_month_returns() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert!(b.months.iter().any(|m| m.sales_investment_m > 0.));
    assert!(b.months.iter().any(|m| m.dividend_reserved_m > 0.));
    assert!(b.months[..24].iter().all(|m| m.family_orders_m > 0.));
    assert!(
        b.months
            .iter()
            .all(|m| m.sales_machinery_m <= m.sales_investment_m
                && m.sales_investment_m <= m.investment_m + 1e-7)
    );
    b.months[13].resident_distribution_m += 1.;
    assert!(crate::settlement::audit(&b).is_err());
    b.months[13].resident_distribution_m -= 1.;
    b.foreign[0].opening_fx_m += 1.;
    assert!(crate::settlement::audit(&b).is_err());
}

#[test]
fn opening_public_accounts_and_cash_do_not_duplicate_exports_or_salary() {
    let (_, mut b) = country().replay(REFERENCE).unwrap();
    let m = &b.months[0];
    let f = &b.treasury[0];
    for (x, y) in [
        (m.opening_wallet_m, 3200.),
        (m.private_earnings_m, 3166.4237720447272),
        (m.public_use_m, 5112.726362088722),
        (m.equipment_draw_m, 4391.666666666667),
        (f.oil_cost_m, 660.8910487327657),
        (f.oil_m, 7220.234707405466),
        (f.tax_m, 270.9),
        (f.interest_m, 160.25641025641025),
        (f.debt_m, 130185.69421878582),
        (f.bank_cash_m, 19092.54988377828),
    ] {
        assert!((x - y).abs() < 1e-7, "opening account {x} vs {y}");
    }
    assert_eq!(f.receipt_draw_m, 0.);
    b.treasury[100].salary_m += 1.;
    assert!(crate::treasury::audit(&country().inputs.fiscal, &b).is_err());
}

#[test]
fn collateral_uses_only_unsettled_oil_and_is_repaid_once() {
    let lag = edited(|e| e.remittance_lag = true);
    let (_, b) = lag.replay(REFERENCE).unwrap();
    let [a, next, ..] = b.treasury.as_slice() else {
        panic!("missing months")
    };
    assert_eq!(a.oil_m, 0.);
    assert!(a.receipt_draw_m > 0. && a.receipt_draw_m <= a.oil_due_m);
    assert_eq!(a.oil_allocated_m, next.oil_m);
    assert_eq!(a.receipt_draw_m, next.receipt_repaid_m);
    let dry = edited(|e| {
        e.remittance_lag = true;
        e.oil_fraction = 0.;
    });
    let (_, b) = dry.replay(REFERENCE).unwrap();
    assert!(
        b.treasury
            .iter()
            .all(|m| m.oil_m == 0. && m.receipt_draw_m == 0.)
    );
    assert!(b.treasury.iter().any(|m| m.arrears_m > 0.));
    let disabled = edited(|e| {
        e.remittance_lag = true;
        e.receipt_bridge = false;
    });
    let (_, b) = disabled.replay(REFERENCE).unwrap();
    assert!(b.treasury[0].salary_gap_m > 0. && b.treasury.iter().all(|m| m.receipt_draw_m == 0.));
}

#[test]
fn paid_service_units_reconcile_and_replace_only_covered_needs() {
    let c = historical();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let services = &b.public_services;
    assert_eq!(services.len(), 94 * 24);
    assert_eq!(
        services[..94]
            .iter()
            .filter(|x| x.method != "Standard")
            .count(),
        18
    );
    let m = &b.months[0];
    for (got, want) in [
        (m.service_imports_m, 140.6954008443555),
        (m.direct_service_m, 1050.9831938317598),
        (m.contract_paid_h, 169519684.2186056),
        (m.current_issue_m, 7888.473083449457),
        (m.ordinary_orders_m, 5980.623493996067),
        (b.years[0].debt_bn, 52.7),
    ] {
        assert!((got - want).abs() < 1e-6, "{got} versus {want}");
    }
    let (_, without) = historical_edit(|e| e.public_service_scale = 0.)
        .replay(REFERENCE)
        .unwrap();
    let zero = &without.months[0];
    assert_eq!(zero.direct_service_m, 0.);
    assert_eq!(zero.service_imports_m, 0.);
    assert!((zero.current_issue_m - m.current_issue_m - m.direct_service_m).abs() < 1e-6);
    assert_eq!(zero.private_earnings_m, m.private_earnings_m);
    let (_, single) = historical_edit(|e| e.service_turns = 1.)
        .replay(REFERENCE)
        .unwrap();
    assert!(
        single
            .public_services
            .iter()
            .all(|x| x.method == "Standard")
    );
    assert!(single.months[0].service_imports_m > m.service_imports_m);
    b.public_services[200].imports_m += 1.;
    assert!(c.inputs.services.audit(&b).is_err());
}

#[test]
fn service_tools_follow_the_months_of_delivery() {
    let (_, b) = historical().replay(REFERENCE).unwrap();
    // The pinned study's first year with a varying split between the
    // regular contracts and additional care. Annual proration charges
    // another service's imported components to visits.
    let visits = b
        .public_services
        .iter()
        .find(|s| s.year == 2031 && s.activity == "care_visits")
        .unwrap();
    assert!((visits.tool_local_m - 3.7654306004405638).abs() < 1e-8);
    assert!((visits.imports_m - 190.65820913607385).abs() < 1e-8);
    for year in &b.years {
        let services = b.public_services.iter().filter(|s| s.year == year.year);
        let awards = b.months.iter().filter(|m| m.year == year.year);
        let local = services.map(|s| s.tool_local_m).sum::<f64>();
        assert!((local - awards.map(|m| m.source_service_m).sum::<f64>()).abs() < 1e-6);
    }
}

#[test]
fn tools_need_installed_capability_and_participation_is_optional() {
    let c = country();
    let e = &c.grid.economy;
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert!(
        b.public_services[..c.inputs.services.service_count()]
            .iter()
            .all(|x| x.tool_local_m == 0. && x.machine_h == 0.)
    );
    assert!(
        b.public_services
            .iter()
            .any(|x| x.tool_local_m > 0. && x.routine_h > 0.)
    );
    for (m, t) in b.months.iter().zip(&b.treasury) {
        assert!(m.source_service_m <= m.service_tool_bid_m + 1e-6);
        assert!(
            (m.source_service_saving_m
                - m.source_service_m * (1. - e.tool_raw_share - e.tool_advanced_share))
                .abs()
                < 1e-6
        );
        assert!(
            m.service_imports_m + m.source_service_saving_m
                <= m.contract_bid_fx_m + m.partnership_foreign_m + 1e-6
        );
        assert!(m.direct_service_m <= t.services_m + 1e-6);
    }
    let (_, no) = edited(|e| {
        e.local_technology_share = 0.;
        e.volunteer_hours = Some(0.)
    })
    .replay(REFERENCE)
    .unwrap();
    assert!(
        no.public_services
            .iter()
            .all(|x| x.voluntary_h.abs() < 1e-6 && x.tool_local_m == 0.)
    );
    assert!(no.public_services.iter().any(|x| x.paid_h > 0.));
}

#[test]
fn shared_ai_quotes_are_repriced_without_double_adoption() {
    let c = country();
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.tasks.len(), 7 * 24);
    assert!(
        b.tasks
            .iter()
            .all(|r| r.users == 0. && r.cost_m == 0. && r.net_fte == 0.)
    );
    assert!(b.tasks.iter().any(|r| r.admitted));
    assert!(b.tasks.iter().any(|r| !r.admitted));
    let mut bids = Vec::new();
    c.inputs.host.bids(
        2050,
        c.inputs.fiscal.wage,
        1.,
        b.years[23].paid_fte_m * 1e6,
        1.,
        &mut bids,
    );
    assert!(
        bids.iter()
            .any(|r| r.users > 0. && r.net_fte > 0. && r.cost_m > 0.)
    );
    for r in &bids {
        assert!((r.saved_fte - r.review_fte - r.error_fte - r.net_fte).abs() < 1e-6);
        assert!(r.users <= r.requested && r.net_payer_m >= 0.);
    }
    let (_, dear) = edited(|e| e.imported_price = 1.5)
        .replay(REFERENCE)
        .unwrap();
    assert!(dear.tasks[0].first_year_usd_seat > b.tasks[0].first_year_usd_seat);
}

#[test]
fn unfilled_local_orders_are_neither_free_imports_nor_new_issue() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let (_, no) = edited(|e| e.import_fallback = 0.)
        .replay(REFERENCE)
        .unwrap();
    let m = &b.months[0];
    let n = &no.months[0];
    assert!(m.basket_fallback_m > 0. && n.basket_fallback_m == 0.);
    assert!((m.wallet_imported_m - n.wallet_imported_m - m.basket_fallback_m).abs() < 1e-6);
    assert_eq!(m.current_issue_m, n.current_issue_m);
    assert_eq!(m.wallet_local_m, n.wallet_local_m);
    assert!((n.savings_m - m.savings_m - m.basket_fallback_m).abs() < 1e-6);
}

#[test]
fn every_posting_identifies_both_parties_and_preserves_currency() {
    let (_, book) = country().replay(REFERENCE).unwrap();
    let mut ids = std::collections::BTreeSet::new();
    assert_eq!(book.cash_checks.len(), 288);
    for p in &book.transactions {
        assert!(ids.insert(&p.transaction_id) && p.payer != p.recipient && p.usd_m > 0.);
        assert_eq!(p.iqd_m, p.usd_m * country().grid.economy.iqd_per_usd);
        if p.payer == "external" || p.recipient == "external" {
            assert_eq!(p.currency, "USD");
        }
    }
    for (i, m) in book.months.iter().enumerate() {
        let check = &book.cash_checks[i];
        assert!((check.wallet_change_m - (m.savings_m - m.opening_wallet_m)).abs() < 1e-6);
        assert!(
            (check.producer_journal_change_m
                - check.producer_retained_change_m
                - check.producer_difference_m)
                .abs()
                < 1e-6
        );
    }
    let mut tampered = book;
    tampered.transactions.clear();
    tampered.cash_checks.clear();
    tampered.months[180].expansion_charge_m += 1.;
    assert!(crate::journal::post(&mut tampered, &country().grid.economy).is_err());
}

#[test]
fn opening_dispatch_tracks_national_weather_water_and_plant() {
    let (_, b) = historical().replay(REFERENCE).unwrap();
    let mut reader =
        csv::Reader::from_reader(include_bytes!("../tests/reference/dispatch.csv").as_slice());
    let columns = reader.headers().unwrap().clone();
    let mut count = 0;
    for (i, r) in reader.records().enumerate() {
        let observed = serde_json::to_value(b.utilities[i]).unwrap();
        for (column, expected) in columns.iter().zip(r.unwrap().iter()) {
            let value = if column == "domestic_capacity_m" {
                b.months[i].domestic_capacity_m
            } else if column == "withdrawn_mm3" {
                b.utilities[i].withdrawn_mm3 - b.utilities[i].task_water_mm3
            } else if column == "spill_mm3" {
                b.utilities[i].spill_mm3 + b.utilities[i].task_water_mm3
            } else {
                observed[column].as_f64().unwrap()
            };
            assert!(
                (value - expected.parse::<f64>().unwrap()).abs() < 1e-7,
                "{column} at month {} got {value} expected {expected}",
                i + 1
            );
        }
        count += 1;
    }
    assert_eq!(count, 12);
    let january = &b.months[0];
    assert!((january.private_use_m - 13269.703906539595).abs() < 1e-7);
    assert!((january.basket_fallback_m - 3396.5584684669325).abs() < 1e-7);
    assert_eq!(january.operating_imports_m, 0.);
    let (_, extra) = edited(|e| e.domestic_inputs_share = 0.18)
        .replay(REFERENCE)
        .unwrap();
    assert!(extra.months[0].operating_imports_m > 0.);
    assert!(extra.months[0].reserves_m < january.reserves_m);
}

#[test]
fn offpeak_reallocates_energy_and_stations_wait_for_commissioning() {
    let (_, mut b) = country().replay(REFERENCE).unwrap();
    let (_, fixed) = edited(|e| e.flexible_power = 0.).replay(REFERENCE).unwrap();
    for (m, f) in b.utilities[..12].iter().zip(&fixed.utilities) {
        assert_eq!(m.generation_gwh, f.generation_gwh);
        assert_eq!(f.shifted_gwh, 0.);
        assert!(
            (m.shifted_gwh + m.curtailed_gwh + m.build_surplus_gwh
                - f.curtailed_gwh
                - f.build_surplus_gwh)
                .abs()
                < 1e-7
        );
        assert!(m.capacity() >= f.capacity());
    }
    assert!(b.utilities[0].capacity() > fixed.utilities[0].capacity());
    assert!(
        b.utilities[..24]
            .iter()
            .all(|r| r.commissioned_gwh.abs() < 1e-7)
    );
    assert_eq!(b.utilities[24].commissioned_gwh, 0.);
    assert!(b.utilities[36].commissioned_gwh > 0.);
    b.utilities[7].served_gwh += 1.;
    assert!(crate::utilities::audit(&b).is_err());
}

#[test]
fn water_shortage_protects_households_and_lowers_available_output() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let (_, dry) = edited(|e| e.river_inflow = 0.32).replay(REFERENCE).unwrap();
    let d = &dry.utilities[0];
    assert_eq!(d.municipal_short_mm3, 0.);
    assert!(d.process_short_mm3 > 0. && d.farm_mm3 == 0.);
    assert!(dry.months[0].domestic_capacity_m < b.months[0].domestic_capacity_m);
    let (_, hot) = edited(|e| e.cooling_demand = 1.4)
        .replay(REFERENCE)
        .unwrap();
    assert!(hot.utilities[6].initial_load_gwh > b.utilities[6].initial_load_gwh);
    assert!(hot.years[0].power_ratio < b.years[0].power_ratio);
    // A higher peak increases the bid. Unfunded orders cannot enter the grid.
    assert!(hot.power_stations[0].requested_mw > b.power_stations[0].requested_mw);
    assert!(
        hot.power_stations
            .iter()
            .zip(&b.power_stations)
            .any(|(h, b)| (h.commissioned_mw - b.commissioned_mw).abs() > 1e-6)
    );
}

#[test]
fn income_investment_and_provision_reconcile_from_opening_balances() {
    // Compare the joined replay. No settled values enter the simulation.
    let (_, b) = historical().replay(REFERENCE).unwrap();
    let mut checks = 0;
    for (source, fields) in [
        (
            &include_bytes!("../tests/reference/income.csv")[..],
            "private_earnings_m opening_wallet_m household_cash_change_m savings_m firm_cash_change_m firm_cash_m care_hire_pay_m care_posts_fte contract_paid_h direct_service_m equipment_imports_m source_household_orders_m seller_collected_m seller_inputs_m seller_fees_m seller_shortfall_m seller_net_fx_m seller_other_fx_m export_payroll_exchange_m export_payroll_iqd_m task_imports_m task_gwh",
        ),
        (
            &include_bytes!("../tests/reference/monthly.csv")[..],
            "ordinary_orders_m ordinary_filled_m domestic_capacity_m idle_m bridge_draw_m bridge_interest_m bridge_principal_m bridge_debt_m",
        ),
        (
            &include_bytes!("../tests/reference/domestic-inputs.csv")[..],
            "private_use_m consumer_imports_m public_use_m service_imports_m investment_m capital_imports_m operating_imports_m current_issue_m issued_m retired_m issue_stock_m retail_price",
        ),
        (
            &include_bytes!("../tests/reference/receipts.csv")[..],
            "exports_m imports_m reserves_m net_productive_m dividend_reserved_m resident_distribution_m",
        ),
    ] {
        let mut rows = csv::Reader::from_reader(source);
        let columns = rows.headers().unwrap().clone();
        for (i, row) in rows.records().enumerate() {
            let r = row.unwrap();
            let m = serde_json::to_value(&b.months[i]).unwrap();
            assert_eq!(b.months[i].year, r[0].parse::<u32>().unwrap());
            assert_eq!(b.months[i].month, r[1].parse::<u32>().unwrap());
            for key in fields.split_whitespace() {
                let a = m[key].as_f64().unwrap();
                let x = r[columns.iter().position(|k| k == key).unwrap()]
                    .parse::<f64>()
                    .unwrap();
                assert!(
                    (a - x).abs() <= 1e-7 + x.abs() * 1e-12,
                    "{}-{} {key}: {a} vs {x}",
                    b.months[i].year,
                    b.months[i].month
                );
                checks += 1;
            }
        }
    }
    assert_eq!(checks, 288 * 48);
    assert!(
        b.cash_checks
            .iter()
            .all(|c| c.producer_difference_m.abs() < 1e-6)
    );
}

#[test]
fn qualified_staff_and_mentoring_cannot_be_borrowed_from_future_months() {
    let c = historical();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let first = &b.months[0];
    assert_eq!(first.care_posts_fte, 0.);
    assert!((first.care_graduated_fte - 28325.68449951591).abs() < 1e-6);
    let second = &b.months[1];
    assert_eq!(second.care_qualified_fte, first.care_next_fte);
    assert!((second.care_hire_pay_m - 20.536121262149035).abs() < 1e-7);
    let no_training = historical_edit(|e| {
        e.care_completion = 0.;
        e.public_redeployment = 0.;
    })
    .replay(REFERENCE)
    .unwrap()
    .1;
    assert!(
        no_training
            .months
            .iter()
            .all(|m| m.care_posts_fte == 0. && m.extra_care_h == 0.)
    );
    assert_eq!(b.months[1].base_iqd, no_training.months[1].base_iqd);
    b.months[1].care_qualified_fte += 1.;
    assert!(crate::economy::reconcile(c, &b).is_err());
}

#[test]
fn paid_task_vintages_and_handover_recompute_the_opening_year() {
    let (_, b) = historical().replay(REFERENCE).unwrap();
    let reference: serde_json::Value =
        serde_json::from_slice(include_bytes!("../tests/reference/opening-records.json")).unwrap();
    let mut count = 0;
    for (name, records) in [
        (
            "programme_necessities",
            serde_json::to_value(&b.necessities[..96]).unwrap(),
        ),
        (
            "programme_worker_roles",
            serde_json::to_value(&b.work[..12]).unwrap(),
        ),
        (
            "programme_automation",
            serde_json::to_value(&b.automation[..12]).unwrap(),
        ),
        (
            "programme_resident_provision",
            serde_json::to_value(&b.provision[..12]).unwrap(),
        ),
    ] {
        let expected = reference[name].as_array().unwrap();
        assert_eq!(
            expected.len(),
            if name == "programme_necessities" {
                96
            } else {
                12
            }
        );
        for (index, row) in expected.iter().enumerate() {
            for (key, x) in row.as_object().unwrap() {
                let y = &records[index][key];
                if let Some(number) = x.as_f64() {
                    assert!(
                        (y.as_f64().unwrap() - number).abs() < 1e-7 + 1e-12 * number.abs(),
                        "{name} row {index} {key}"
                    );
                } else {
                    assert_eq!(x, y, "{name} row {index} {key}");
                }
                count += 1;
            }
        }
    }
    assert_eq!(count, 12 * (35 + 46 + 40 + 8 * 13));
}
#[test]
fn explicit_automation_budget_can_replace_the_study_bid_in_both_directions() {
    let costs = |share| {
        let c = edited(|e| e.portfolio.automation_investment_share = Some(share));
        let (_, b) = c.replay(REFERENCE).unwrap();
        b.years
            .iter()
            .map(|y| y.task_capital_bn)
            .collect::<Vec<_>>()
    };
    assert!(costs(0.).iter().all(|x| *x == 0.));
    assert_ne!(costs(0.15)[..5], costs(0.25)[..5]);
    let mut g = Grid::default();
    g.economy.portfolio.automation_investment_share = Some(1.01);
    assert!(Country::open(Path::new("iraq"), g).is_err());
}

#[test]
fn production_backing_does_not_count_the_same_order_or_worker_twice() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert!(b.work.iter().any(|w| w.released_fte > 0.));
    assert!(b.work.iter().any(|w| w.reassigned_h > 0.));
    assert!(b.months.iter().any(|m| m.source_machines_m > 1.));
    let e = &c.grid.economy;
    b.sourcing[10].source_saved_m += 1.;
    assert!(crate::industry::audit(&b, e).is_err());
    b.work[1].released_fte += 1.;
    assert!(crate::residents::reconcile(&b, e).is_err());
    b.months[12].task_water_mm3 += 0.1;
    assert!(crate::automation::audit(&c.inputs.automation, &b).is_err());
    let (_, other) = edited(|e| e.automation_efficiency = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(
        other
            .years
            .iter()
            .all(|y| y.task_saved_h == 0. && y.task_capital_bn == 0.)
    );
    assert!(
        other
            .work
            .iter()
            .all(|w| w.reassigned_h == 0. && w.released_fte == 0.)
    );
}

#[test]
fn domestic_quantities_exclude_imports_and_optional_issues() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.necessities.len(), 2304);
    for (batch, deliveries) in b
        .necessities
        .as_chunks::<8>()
        .0
        .iter()
        .zip(b.deliveries.as_chunks::<10>().0.iter())
    {
        for (group, order) in batch
            .as_chunks::<4>()
            .0
            .iter()
            .zip(deliveries.iter().filter(|o| o.required_units.is_some()))
        {
            assert_eq!(group[0].current_order_iqd, group[2].current_order_iqd);
            assert!(group[3].current_order_iqd >= group[0].current_order_iqd);
            let units = group.iter().map(|r| r.local_units * r.people).sum::<f64>()
                / (order.people_m * 1e6);
            assert!((order.domestic_units.unwrap() - units).abs() < 1e-8);
        }
    }
    b.necessities[1].current_order_iqd += 1.;
    assert!(crate::necessities::audit(c, &b).is_err());
}
#[test]
fn a_changed_supplement_share_cannot_remove_residents() {
    for eligible in [0., 0.4, 0.8, 1.] {
        let c = edited(|e| e.care_supplement_share = eligible);
        let (_, b) = c.replay(REFERENCE).unwrap();
        let p = b.provision[0].people;
        let food: Vec<_> = b
            .necessities
            .iter()
            .filter(|r| r.year == 2027 && r.month == 1 && r.category == b.necessities[0].category)
            .collect();
        assert!((food.iter().map(|r| r.people).sum::<f64>() - p).abs() < 1e-6);
        assert!(
            (food
                .iter()
                .filter(|r| r.group == crate::necessities::LABELS[3])
                .map(|r| r.people)
                .sum::<f64>()
                - p * eligible)
                .abs()
                < 1e-6
        );
    }
}

#[test]
fn paid_generation_requires_both_stages_and_a_commissioning_boundary() {
    let c = historical();
    let (_, mut book) = c.replay(REFERENCE).unwrap();
    let records: serde_json::Value =
        serde_json::from_slice(include_bytes!("../tests/reference/opening-grid.json")).unwrap();
    let first = &book.power_stations[0];
    let compare = |expected: &serde_json::Value, actual: serde_json::Value| {
        for (k, v) in expected.as_object().unwrap() {
            let reference = v.as_f64().unwrap();
            assert!(
                (actual[k].as_f64().unwrap() - reference).abs() < 1e-7 + 1e-12 * reference.abs(),
                "{k}"
            );
        }
    };
    compare(&records["annual"], serde_json::to_value(first).unwrap());
    for (index, row) in records["monthly"].as_array().unwrap().iter().enumerate() {
        compare(row, serde_json::to_value(&book.months[index]).unwrap());
    }
    let second = &book.power_stations[1];
    assert!(second.prior_paid_m > 0. && second.prior_paid_m < second.prior_due_m);
    assert_eq!(second.completed_mw, 0.);
    assert_eq!(book.power_stations[2].completed_mw, first.started_mw);
    assert_eq!(book.power_stations[3].commissioned_mw, first.started_mw);
    assert_eq!(
        book.power_stations[3 + c.inputs.utilities.stations.life()].retired_mw,
        first.started_mw
    );
    book.power_stations[2].online_mw += 1.;
    assert!(crate::power::audit(c, &book).is_err());
}

#[test]
fn dry_months_do_not_consume_water_or_close_wetter_months() {
    let c = edited(|e| e.river_inflow = 0.70);
    let (_, book) = c.replay(REFERENCE).unwrap();
    assert!(
        book.utilities[12..24]
            .iter()
            .any(|u| u.task_room_mm3 < 1e-7)
    );
    assert!(
        book.utilities[12..24]
            .iter()
            .any(|u| u.task_water_mm3 > 0.01)
    );
    assert!(
        book.utilities
            .iter()
            .all(|u| u.task_water_mm3 <= u.task_room_mm3 + 1e-7)
    );
    for u in &book.utilities {
        if u.task_room_mm3 < 1e-7 {
            assert!(u.task_water_mm3 < 1e-7);
        }
        assert!(
            u.build_gwh + u.shifted_gwh + u.care_grid_gwh + u.task_gwh <= u.task_room_gwh + 1e-6
        );
    }
}

#[test]
fn route_bookings_need_paid_capacity_and_own_costs() {
    let c = historical();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let reference: serde_json::Value =
        serde_json::from_slice(include_bytes!("../tests/reference/opening-transport.json"))
            .unwrap();
    let mut fields = 0;
    for (key, rows) in [
        (
            "programme_visitor_routes",
            serde_json::to_value(&b.visitor_routes[..9]).unwrap(),
        ),
        (
            "programme_freight",
            serde_json::to_value(&b.freight[..6]).unwrap(),
        ),
        (
            "programme_transit_work",
            serde_json::to_value(&b.transit_work[..6]).unwrap(),
        ),
    ] {
        for (i, row) in reference[key].as_array().unwrap().iter().enumerate() {
            for (col, value) in row.as_object().unwrap() {
                let got = &rows[i][col];
                if let Some(x) = value.as_f64() {
                    assert!(
                        (x - got.as_f64().unwrap()).abs() < 1e-7 + 1e-12 * x.abs(),
                        "{key} {i} {col}"
                    );
                } else {
                    assert_eq!(value, got);
                }
                fields += 1;
            }
        }
    }
    assert_eq!(fields, 486);
    assert!(
        b.lines
            .iter()
            .filter(|r| matches!(
                r.product.as_str(),
                "Tourism & hospitality" | "Logistics & distribution"
            ))
            .all(|r| r.investment_bn == 0. && r.receipts_bn == 0.)
    );
    assert!(b.visitor_routes.iter().any(|v| v.transfers_bn > 0.
        && v.sites_and_access_bn > 0.
        && v.training_and_booking_bn > 0.
        && v.rooms_bn < v.capital_bn));
    assert!(
        b.visitor_routes
            .iter()
            .all(|v| v.year >= 2030 || v.trips == 0.)
    );
    assert!(
        b.visitor_routes
            .iter()
            .any(|v| v.trips > 0. && v.sales_bn > 0.)
    );
    b.lines.last_mut().unwrap().fees_bn += 1.;
    assert!(crate::transport::audit(c, &b).is_err());
    b.lines.last_mut().unwrap().fees_bn -= 1.;
    b.visitor_routes.last_mut().unwrap().peak_bookings += 1e9;
    assert!(crate::transport::audit(c, &b).is_err());
}
#[test]
fn paid_freight_precedes_work_and_total_cargo_is_never_receipts() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let (_, slow) = edited(|e| {
        e.freight_on_time = Some(0.65);
        e.border_hours = Some(48.);
    })
    .replay(REFERENCE)
    .unwrap();
    let loads = |a: &Ledger| a.freight.iter().map(|f| f.paid_loads).sum::<f64>();
    assert!(loads(&b) > loads(&slow) && loads(&slow) > 0.);
    let first = b
        .freight
        .iter()
        .find(|r| r.mode == "rail" && r.paid_loads > 0.)
        .unwrap()
        .year;
    assert!(b.transit_work.iter().any(|r| r.paid > 0.));
    assert!(
        b.transit_work
            .iter()
            .all(|r| r.year > first || r.sold_bn == 0.)
    );
    let (_, empty) = edited(|e| e.freight_on_time = Some(0.))
        .replay(REFERENCE)
        .unwrap();
    assert_eq!(loads(&empty), 0.);
    assert!(
        empty
            .transit_work
            .iter()
            .all(|r| r.delivered == 0. && r.investment_bn == 0.)
    );
    let (_, disabled) = c.replay(REFERENCE - 1).unwrap();
    assert!(
        disabled
            .transit_work
            .iter()
            .all(|r| r.paid == 0. && r.investment_bn == 0.)
    );
    b.transit_work.last_mut().unwrap().suitable += 1.;
    assert!(crate::transport::audit(c, &b).is_err());
}

#[test]
fn non_crude_exchange_funds_only_existing_payroll_once() {
    let (_, mut b) = historical().replay(REFERENCE).unwrap();
    let mut csv = csv::Reader::from_reader(
        include_bytes!("../tests/reference/opening-exporter.csv").as_slice(),
    );
    let header = csv.headers().unwrap().clone();
    assert_eq!(header.len(), 32);
    let expected = csv.records().collect::<Result<Vec<_>, _>>().unwrap();
    assert_eq!(expected.len(), 12);
    for (i, row) in expected.iter().enumerate() {
        let fx = serde_json::to_value(&b.foreign[i]).unwrap();
        for (k, x) in header.iter().zip(row) {
            let value = x.parse::<f64>().unwrap();
            assert!(
                (value - fx[k].as_f64().unwrap()).abs() < 1e-7 + value.abs() * 1e-12,
                "{k} at {i}"
            );
        }
    }
    for (m, f) in b.months.iter().zip(&b.foreign) {
        let amount = |name: &str, currency: &str| {
            b.transactions
                .iter()
                .filter(|p| p.year == m.year && p.month == m.month && p.item == name)
                .map(|p| {
                    assert_eq!(p.currency, currency);
                    p.usd_m
                })
                .sum::<f64>()
        };
        let sold = amount("export payroll FX sale", "USD");
        let bought = amount("export payroll IQD settlement", "IQD");
        assert!((sold - bought).abs() < 1e-7);
        assert!((sold - f.export_payroll_exchange_m).abs() < 1e-7);
        assert!((amount("private earnings", "IQD") - m.private_earnings_m).abs() < 1e-7);
        assert!(sold <= m.private_earnings_m + 1e-7 && sold <= f.seller_net_fx_m + 1e-7);
    }
    // The national reference can use all net receipts for payroll. Test
    // the unconverted balance in a full-country run with no initial jobs.
    for f in &b.foreign {
        assert!(
            (f.seller_other_fx_m + f.export_payroll_exchange_m - f.seller_net_fx_m.max(0.)).abs()
                < 1e-7
        );
    }
    let (_, idle) = edited(|e| {
        e.opening_fte_m = Some(0.);
        e.care_take_up = 0.;
    })
    .replay(REFERENCE)
    .unwrap();
    let f = &idle.foreign[0];
    assert_eq!(idle.work[0].private_paid_fte, 0.);
    assert_eq!(idle.months[0].private_earnings_m, 0.);
    assert!(idle.months[0].current_issue_m > 0.);
    assert!(f.seller_other_fx_m > 0.);
    assert_eq!(f.export_payroll_exchange_m, 0.);
    assert_eq!(f.seller_other_fx_m, f.seller_net_fx_m);
    b.foreign[0].export_payroll_iqd_m += 1.;
    assert!(crate::settlement::audit(&b).is_err());
}

#[test]
fn maintenance_contracts_require_qualification_a_winning_price_and_payment() {
    let c = country();
    let terms = &c.inputs.services.equipment;
    let pop = c.inputs.pop[5].total;
    let places = terms.places(1000., 0., 1.);
    assert_eq!(terms.places(1000., 1000., 1.), 0.);
    assert_eq!(terms.places(1000., 0., 0.), 0.);
    // The study specifies a USD 200 import and USD 100 local bid.
    let early = terms.quote(2030, pop, places, 1.);
    assert_eq!(early.local_bn, 0.);
    let tie = terms.quote(2031, pop, places, 0.5);
    assert_eq!(tie.local_bn, 0.);
    let mut award = terms.quote(2031, pop, places, 1.);
    assert!(award.local_bn > 0.);
    assert_eq!(award.foreign_bn, 0.);
    for _ in 0..12 {
        award.settle(award.local_bn / 2., 0.);
    }
    let partial = award.finish();
    assert!((partial.domestic - partial.required * 0.5).abs() < 1e-6);
    assert!((partial.unmet - partial.domestic).abs() < 1e-6);
    assert!((partial.payment_m - partial.domestic * 100. / 1e6).abs() < 1e-6);
    assert!((partial.renewal_m - 0.4 * partial.payment_m).abs() < 1e-6);

    let (_, mut book) = c.replay(REFERENCE).unwrap();
    assert!(book.equipment.iter().any(|r| r.domestic > 0.));
    assert!(book.equipment.iter().any(|r| r.imported > 0.));
    assert!((book.months[0].equipment_imports_m - 40.70505485276911).abs() < 1e-7);
    let overlapping = book.months[0].equipment_imports_m;
    book.months[0].source_household_orders_m += overlapping;
    assert!(crate::equipment::audit(&book, terms).is_err());
}

#[test]
fn inherited_homes_require_finishing_and_do_not_become_new_starts() {
    let c = historical();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.works.len(), 800);
    let y = &b.years[0];
    assert!((y.finishing_bn - 0.6511507057670934).abs() < 1e-8);
    assert!((y.housing_gap - 1603552.9948533606).abs() < 1e-4);
    let opening = b
        .works
        .iter()
        .find(|w| w.year == 2027 && w.id == "homes")
        .unwrap();
    assert_eq!(opening.starts, 0.);
    assert!((opening.ready - 23678.20748244).abs() < 1e-6);
    let (_, no_funds) = historical_edit(|e| e.investment_share = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(no_funds.years.iter().all(|r| r.finishing_bn == 0.));
    let (_, finished) = historical_edit(|e| {
        e.inherited_ready_m = 2.;
        e.inherited_unfinished_m = 0.;
    })
    .replay(REFERENCE)
    .unwrap();
    assert!(finished.years[0].housing_gap < y.housing_gap && finished.years[0].finishing_bn == 0.);
    b.works
        .iter_mut()
        .find(|w| w.year == 2027 && w.id == "homes")
        .unwrap()
        .ready += 1.;
    assert!(crate::construction::audit(&b, &c.inputs, &c.grid.economy).is_err());
}
#[test]
fn processing_savings_need_net_accepted_output_and_a_remaining_invoice() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.opportunities.len(), 1875);
    assert_eq!(b.processors.len(), 100);
    for (resource, start) in [
        ("Cement", 2029),
        ("Gypsum", 2029),
        ("Steel", 2031),
        ("Ammonia and urea industry", 2031),
    ] {
        let r = b
            .processors
            .iter()
            .find(|r| r.resource == resource && r.plant_paid_bn > 0.)
            .unwrap();
        assert_eq!((r.year, r.opening_year), (start, Some(start + 3)));
        assert!(b.processor_invoices.iter().any(|r| r.resource == resource
            && r.year >= start + 3
            && r.saving_m > 0.
            && r.saving_m < r.displaced_m));
    }
    let (_, rejected) = edited(|e| e.processor_returns = 1.)
        .replay(REFERENCE)
        .unwrap();
    assert!(rejected.processor_invoices.is_empty());
    assert!(rejected.years.iter().all(|y| y.local_input_saving_bn == 0.));
    let (_, off) = edited(|e| e.processor_expansion = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(off.processor_invoices.is_empty());
    assert!(
        b.years
            .iter()
            .zip(&off.years)
            .all(|(x, y)| x.year >= 2029 || x.closing_fx_bn == y.closing_fx_bn)
    );
    b.processor_invoices[0].displaced_m *= 2.;
    assert!(crate::materials::audit(&b, &c.grid.economy).is_err());
}
#[test]
fn paid_outings_reallocate_existing_use_and_joint_programmes_cannot_borrow() {
    let c = historical();
    let (s, mut b) = c.replay(REFERENCE).unwrap();
    let (alternative, no_outings) = historical_edit(|e| e.experience_share = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert_eq!(s, alternative);
    assert!(b.uses[23].use_bn > no_outings.uses[23].use_bn);
    assert_eq!(b.uses.len(), 471);
    assert!((b.uses[15].use_bn - 38.590047113276206).abs() < 1e-8);
    assert_eq!(b.activities.len(), 350);
    assert_eq!(b.prices.len(), 75);
    assert_eq!(b.attainment.len(), 24);
    assert!(
        b.attainment
            .iter()
            .all(|r| r.goal == 0.992 && r.hdi.is_finite())
    );
    let p = b
        .foreign
        .iter_mut()
        .find(|f| f.partnership_foreign_m > 0.)
        .unwrap();
    p.partnership_fx_m = p.partnership_floor_m;
    assert!(crate::settlement::audit(&b).is_err());
    b.uses[15].use_bn += 1.;
    assert!(crate::participation::audit(&b).is_err());
}

#[test]
fn national_arrears_reconcile_and_care_claims_never_cross_eligibility() {
    let c = country();
    let q = Country::open(&c.root, crate::stress::change(&c.grid, 8)).unwrap();
    let (_, b) = q.replay(REFERENCE).unwrap();
    let mut public = 0.;
    let mut protected = 0.;
    let mut care = 0.;
    for event in b.claims {
        let net = event.created_m - event.paid_m;
        match event.kind {
            "salary" | "pensions" | "transfers" => public += net,
            "base" => protected += net,
            "care" => {
                assert_eq!(event.group, crate::necessities::LABELS[3]);
                care += net;
            }
            _ => panic!("unclassified right"),
        }
    }
    let x = b.treasury.last().unwrap();
    assert!(public > 0. && protected > 0. && care > 0.);
    assert!(
        (public - x.salary_arrears_m - x.pension_arrears_m - x.transfer_arrears_m).abs() < 1e-5
    );
    let missed = b
        .deliveries
        .iter()
        .map(|d| (d.protected_due_m - d.domestic_m - d.imported_m).max(0.) * d.price_index)
        .sum::<f64>();
    assert!((protected + care - missed).abs() < 1e-5);
}

#[test]
fn overseas_buyers_pay_once_and_renew_only_after_collection() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert_eq!(
        (
            b.market_work.len(),
            b.market_plans.len(),
            b.buyer_orders.len(),
            b.market_attribution.len()
        ),
        (24 * 12 * 11 * 7, 24 * 11, 24 * 26, 24 * 26 * 3)
    );
    let open = b
        .market_work
        .iter()
        .find(|x| x.funded_share > 0.)
        .unwrap()
        .year;
    assert!(
        b.buyer_orders
            .iter()
            .filter(|x| x.year <= open)
            .all(|x| x.collected_bn == 0.)
    );
    assert!(
        b.buyer_orders
            .iter()
            .any(|x| x.collected_bn > 0. && x.collected_bn < x.delivered_bn)
    );
    assert!(b.buyer_orders.iter().any(|x| x.repeat_collected_bn > 0.));
    assert!(
        b.market_plans
            .iter()
            .any(|x| x.collected_m > 0. && x.next_bid_m > 0.)
    );
    b.market_attribution[0].credited_bn += 1.;
    assert!(
        c.inputs
            .markets
            .audit(&b, &c.grid.economy, &c.inputs.lines)
            .is_err()
    );
    let mut grid = c.grid.clone();
    grid.economy.fund_outreach = false;
    let no = Country::open(&c.root, grid)
        .unwrap()
        .replay(REFERENCE)
        .unwrap()
        .1;
    assert!(
        no.market_plans
            .iter()
            .all(|x| x.work_paid_m == 0. && x.collected_m == 0. && x.next_bid_m == 0.)
    );
    assert!(
        no.months
            .iter()
            .all(|x| x.market_fx_m == 0. && x.market_local_m == 0.)
    );
    assert!(
        no.buyer_orders
            .iter()
            .all(|x| x.delivered_bn == 0. && x.collected_bn == 0.)
    );
    assert!(no.years.last().unwrap().exports_bn > 0.);
    assert_ne!(
        b.years.last().unwrap().closing_fx_bn,
        no.years.last().unwrap().closing_fx_bn
    );
}

#[test]
fn uncollected_exports_cannot_finance_renewals() {
    let c = country();
    let mut grid = c.grid.clone();
    grid.economy.collections = 0.;
    let b = Country::open(&c.root, grid)
        .unwrap()
        .replay(REFERENCE)
        .unwrap()
        .1;
    assert!(
        b.buyer_orders
            .iter()
            .all(|x| x.collected_bn == 0. && x.repeat_collected_bn == 0.)
    );
    assert!(b.market_attribution.iter().all(|x| x.credited_bn == 0.));
}

#[test]
fn tuition_uses_paid_places_and_graduates_are_available_next_year() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let course = b.gateway_skills.iter().find(|r| r.enrolled > 0.).unwrap();
    let next = b
        .gateway_skills
        .iter()
        .find(|r| r.product == course.product && r.year == course.year + 1)
        .unwrap();
    assert!(course.tuition_m > 0. && course.qualified_next_year > 0.);
    assert!(
        (course.available_specialists + course.qualified_next_year - next.available_specialists)
            .abs()
            < 1e-9
    );
    assert!(
        b.gateway_works
            .iter()
            .any(|n| n.required_operating > n.base_units && n.added_target > 0.)
    );
    assert!(
        b.gateway_skills
            .iter()
            .any(|r| r.saved_fraction > 0. && r.capacity_bn > 0.)
    );
    b.months
        .iter_mut()
        .find(|m| m.specialist_paid_m > 0.)
        .unwrap()
        .specialist_paid_m = 0.;
    assert!(crate::credentials::audit(&c.inputs, &c.grid.economy, &b).is_err());
    let mut g = c.grid.clone();
    g.economy.specialist_places = 0.;
    let alt = Country::open(&c.root, g)
        .unwrap()
        .replay(REFERENCE)
        .unwrap()
        .1;
    assert!(alt.gateway_skills.iter().any(|r| r.awaiting_seat > 0.));
    assert!(
        alt.gateway_skills
            .iter()
            .all(|r| r.qualified_next_year == 0. && r.enrolled == 0.)
    );
    assert!(alt.months.iter().all(|m| m.specialist_paid_m == 0.));
    assert!(alt.years.last().unwrap().exports_bn < b.years.last().unwrap().exports_bn);
}

#[test]
fn product_credentials_require_paid_places_and_independent_network_access() {
    let c = country();
    let (_, without) = c.replay(REFERENCE).unwrap();
    let mut g = c.grid.clone();
    g.economy.adult_tutorials = true;
    let mut b = Country::open(&c.root, g)
        .unwrap()
        .replay(REFERENCE)
        .unwrap()
        .1;
    assert!(
        without
            .gateway_skills
            .iter()
            .all(|r| r.supported_completions == 0.)
    );
    assert!(
        b.gateway_skills
            .iter()
            .any(|r| r.supported_completions > 0.)
    );
    assert_ne!(
        b.years.last().unwrap().exports_bn,
        without.years.last().unwrap().exports_bn
    );
    let empty = b
        .gateway_skills
        .iter()
        .find(|q| q.year == 2027 && q.product == "Logistics & distribution")
        .unwrap();
    assert_eq!(empty.available_specialists, c.inputs.freight_staff);
    assert_eq!(b.gateway_lines.len(), b.gateway_skills.len());
    assert!(
        b.gateway_lines
            .iter()
            .all(|r| r.specialists_used <= r.qualified + 1e-7)
    );
    b.gateway_lines[0].delivered_bn += 1.;
    assert!(crate::credentials::audit(&c.inputs, &c.grid.economy, &b).is_err());
}

#[test]
fn integrated_projects_require_funded_vintages_and_balance_all_cashflows() {
    let c = historical();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let check = |b: &Ledger| crate::projects::audit(b, &c.inputs.projects);
    check(&b).unwrap();
    assert_eq!(b.applications.len(), 13 * 24);
    assert_eq!(b.project_funding.len(), 24);
    assert_eq!(b.supply.len(), 24 + b.firms.len());
    assert_eq!(b.project_funding[0].purchase_imports_m, 0.);
    assert!((b.project_funding[1].purchase_imports_m - 914.1496764811197).abs() < 1e-6);
    assert!((b.months[12].programme_net_jobs + 3896.1440270181956).abs() < 1e-6);
    b.months[12].programme_machinery_m += 1.;
    assert!(check(&b).is_err());
    b.months[12].programme_machinery_m -= 1.;
    b.treasury[12].new_credit_m += 1.;
    assert!(check(&b).is_err());
    b.treasury[12].new_credit_m -= 1.;
    b.firms[1].closing_fund += 1.;
    assert!(check(&b).is_err());
    b.firms[1].closing_fund -= 1.;
    b.retirements[0].retired_t += 1.;
    assert!(check(&b).is_err());
    b.retirements[0].retired_t -= 1.;
    check(&b).unwrap();
    b.supply[1].home_use += 1.;
    assert!(check(&b).is_err());
}

#[test]
fn transfer_decisions_are_voluntary_and_do_not_extinguish_insurance() {
    let c = country();
    let mut grid = c.grid.clone();
    grid.economy.transfer_uptake = 0.;
    let (_, without) = Country::open(&c.root, grid)
        .unwrap()
        .replay(REFERENCE)
        .unwrap();
    let (_, with) = c.replay(REFERENCE).unwrap();
    assert!(
        without
            .work
            .iter()
            .all(|w| w.care_transfer_fte == 0. && w.returning_fte == 0.)
    );
    assert!(without.work.iter().any(|w| w.insured_real_m > 0.));
    assert!(with.work.windows(2).any(|w| w[0].care_transfer_fte > 0.
        && w[1].opening_exposed_fte > 0.
        && w[1].insured_real_m > 0.));
}

#[test]
fn maker_receipts_require_completed_host_work_and_unique_first_payments() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.makers.len(), 144);
    assert_eq!(b.maker_sites.len(), 938);
    assert_eq!(b.gateway_lines.len(), 1728);
    assert!(b.makers.iter().any(|r| r.stage > 1 && r.first_paid > 0.));
    let check = |b: &Ledger| crate::makers::audit(&c.inputs, &c.grid.economy, b);
    b.maker_sites[0].delivered += 10.;
    assert!(check(&b).is_err());
    b.maker_sites[0].delivered -= 10.;
    check(&b).unwrap();
    b.makers
        .iter_mut()
        .find(|r| r.stage > 1 && r.paid > 0.)
        .unwrap()
        .source_units += 1.;
    assert!(check(&b).is_err());
    let (_, none) = edited(|e| e.desert_consent = false)
        .replay(REFERENCE)
        .unwrap();
    assert!(
        none.maker_sites.is_empty()
            && none
                .makers
                .iter()
                .all(|r| r.sold_bn == 0. && r.investment_bn == 0.)
    );
    let (_, dry) = edited(|e| e.reclaimed_water = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(dry.maker_sites.iter().all(|r| r.reuse_m3 == 0.));
    assert!(dry.maker_sites.iter().any(|r| r.ha > 0.));
    let (_, leave) = edited(|e| e.buyer_waits = false).replay(REFERENCE).unwrap();
    assert!(leave.makers.iter().all(|r| r.carried == 0.));
    let broader = edited(|e| e.all_ventures = true);
    let (score, all) = broader.replay(REFERENCE).unwrap();
    assert_eq!(score, broader.evaluate(REFERENCE));
    assert_eq!(all.makers.len(), 39 * 24);
    assert_eq!(all.lines.len(), 120 * 24);
    assert_eq!(all.gateway_skills.len(), 105 * 24);
}

#[test]
fn machine_supplier_vintages_require_local_tools_power_water_and_single_payment() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.domestic_bids.len(), 360);
    assert_eq!(b.machine_tools.len(), 144);
    let first = b
        .machine_tools
        .iter()
        .find(|s| s.installed_next_bn > 0.)
        .unwrap()
        .year;
    assert!(
        b.machine_tools
            .iter()
            .all(|r| r.year > first || r.delivered_bn == 0.)
    );
    assert!(
        b.machine_tools
            .iter()
            .any(|r| r.made_on_iraqi_tools_bn > 0.)
    );
    let check = |b: &Ledger| crate::suppliers::audit(&c.inputs.suppliers, &c.grid.economy, b);
    b.months[12].shop_tool_h += 1.;
    assert!(check(&b).is_err());
    b.months[12].shop_tool_h -= 1.;
    check(&b).unwrap();
    b.machine_tools[0].import_capacity_bn += 1.;
    assert!(check(&b).is_err());
    let (_, only_import) =
        edited(|e| e.machines.procurement = crate::suppliers::Procurement::Import)
            .replay(REFERENCE)
            .unwrap();
    assert!(
        only_import
            .machine_tools
            .iter()
            .all(|r| r.made_on_iraqi_tools_bn == 0. && r.tool_local_bn == 0.)
    );
    let (_, assembly) =
        edited(|e| e.machines.procurement = crate::suppliers::Procurement::Assembly)
            .replay(REFERENCE)
            .unwrap();
    assert!(
        assembly
            .machine_tools
            .iter()
            .all(|r| r.manufacture_next_bn == 0. && r.independent_next_bn == 0.)
    );
    let (_, shortage) = edited(|e| e.machines.parts = 0.).replay(REFERENCE).unwrap();
    assert_ne!(
        shortage.years[23].dedicated_fx_bn,
        b.years[23].dedicated_fx_bn
    );
}

#[test]
fn all_resident_statements_reconcile_without_imputing_personal_fx() {
    let c = historical();
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.statements.len(), 1152);
    assert_eq!(b.households.len(), 96);
    assert_eq!(b.programme_regions.len(), 432);
    assert!((b.programme_regions[7].city_cash_m - 52.14134596887803).abs() < 1e-8);
    assert!((b.statements[4].tracked_spent_iqd - 2566.7645426538866).abs() < 1e-6);
    for (i, rows) in b.statements.as_chunks::<4>().0.iter().enumerate() {
        let total = |f: fn(&crate::wallets::Statement) -> f64| {
            rows.iter().map(|r| r.people * f(r)).sum::<f64>() / 1e6 / b.months[i].rate
        };
        let m = &b.months[i];
        assert!((total(|r| r.current_issue_iqd) - m.current_issue_m).abs() < 1e-6);
        assert!((total(|r| r.tracked_saved_iqd) - m.tracked_saved_m).abs() < 1e-6);
        assert!((total(|r| r.closing_iqd) - m.savings_m).abs() < 1e-6);
        for r in rows {
            assert!(r.tracked_saved_iqd <= r.closing_iqd + 1e-5);
            assert!(
                (r.opening_iqd + r.other_income_iqd + r.issued_iqd - r.spent_iqd - r.closing_iqd)
                    .abs()
                    < 1e-4
            );
        }
    }
    let (_, fx) = historical_edit(|e| {
        e.resident_fx_sales_bn = 0.01;
        e.care_supplement_share = 0.;
    })
    .replay(REFERENCE)
    .unwrap();
    assert_eq!(fx.statements.len(), 3 * 288);
    assert!(fx.statements.iter().all(|r| r.linked_credit_iqd == 0.));
    assert!(fx.months.iter().any(|m| m.personal_conversion_m > 0.));
}

#[test]
fn supplier_qualification_and_external_bills_follow_the_national_calendar() {
    let (_, b) = historical().replay(REFERENCE).unwrap();
    // Pinned national replay. The programme kit and its operating imports
    // first enter the partnership reserve in the second year.
    assert!((b.foreign[12].partnership_bills_m - 12657.649916134833).abs() < 1e-6);
    // The first commissioned industrial orders are eligible in 2029 even
    // when dispatch is restricted. The line still needs spare plant to sell.
    assert!(b.utilities[24].uptime < 1.);
    assert!((b.months[24].source_qualified_m - 1307.0908471318257).abs() < 1e-6);
    assert_eq!(b.foreign[24].source_delivered_m, 0.);
    assert!((b.months[36].imports_m - 7714.3093120034155).abs() < 1e-5);
}

#[test]
fn the_first_freight_invoice_pays_one_collection_and_one_import_bill() {
    let (_, b) = historical().replay(REFERENCE).unwrap();
    let invoice = |book: &Ledger| {
        let line = book
            .trade
            .iter()
            .find(|r| r.year == 2030 && r.product == "Logistics & distribution")
            .unwrap();
        (
            line.delivered_bn,
            line.sold_bn,
            line.inputs_bn,
            line.fees_bn,
        )
    };
    let (shipped, paid, parts, fees) = invoice(&b);
    assert!((paid - 0.11010171202488157).abs() < 1e-9);
    assert!((shipped - paid).abs() < 1e-9);
    assert!((fees - 0.011846944213877254).abs() < 1e-9);
    assert!((parts - shipped * (245. / 1250. + 0.08)).abs() < 1e-9);
    let changed = historical_edit(|e| {
        e.collections = 0.8;
        e.export_indirect_inputs = 0.;
    });
    let (_, alternate) = changed.replay(REFERENCE).unwrap();
    let (shipped, paid, parts, _) = invoice(&alternate);
    assert!(shipped > 0.);
    assert!((paid - shipped * 0.8).abs() < 1e-9);
    assert!((parts - shipped * 245. / 1250.).abs() < 1e-9);
}

#[test]
fn trade_closes_space_staffing_input_and_ownership_accounts() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    for row in b.trade.iter().filter(|r| r.year > 2026) {
        let booked = row.demand_bn - row.unbooked_bn - row.blocked_by_space_bn;
        let staffed = booked - row.skills_gap_bn - row.network_gap_bn;
        assert_eq!(
            row.work_coverage,
            Some(b.years[(row.year - 2027) as usize].private_work_share)
        );
        assert!((staffed - row.delivered_bn - row.blocked_by_inputs_bn.unwrap()).abs() < 1e-7);
        assert!(row.input_permission.unwrap());
        assert_eq!(row.restricted_sale_bn, Some(0.));
        let i = (row.year - 2027) as usize;
        assert_eq!(
            row.common_cost_bn,
            Some(row.active_cost_bn * b.programme_annual[i].ownership)
        );
        assert_eq!(row.net_fx_per_capital.is_some(), row.requested_bn > 0.);
        if let Some(pool) = row.buyer_pool_bn {
            assert!(
                (row.unreached_bn.unwrap() + row.generic_repeat_bn.unwrap() + row.reached_bn
                    - pool)
                    .abs()
                    < 1e-7
            );
        }
        if let Some(trips) = row.visitor_trips_m {
            let bookings = b
                .visitor_routes
                .iter()
                .filter(|r| r.year == row.year)
                .map(|r| r.trips)
                .sum::<f64>();
            assert!((trips * 1e6 - bookings).abs() < 1e-5);
        }
    }
    // A supplier cannot claim the same import substitution twice.
    let line = b
        .lines
        .iter_mut()
        .find(|r| r.processor_saving_bn > 0.)
        .unwrap();
    line.processor_saving_bn += 1.;
    b.trade.clear();
    assert!(crate::trade::post(&c.inputs, &c.grid.economy, &mut b).is_err());
}

#[test]
fn product_collections_reuse_the_sold_quantity_and_the_commissioning_queue() {
    let (_, mut b) = country().replay(REFERENCE).unwrap();
    assert_eq!(b.trade.len(), 25 * 72);
    assert!(
        b.trade[..72]
            .iter()
            .all(|r| r.year == 2026 && r.capacity_bn == 0. && r.sold_bn == 0.)
    );
    let published = crate::trade::statements(&b.trade);
    for row in &published[..72] {
        assert!(row["relative_cost"].as_f64().unwrap() > 0.);
        assert!(row.get("operator").is_none());
        assert_eq!(
            row.get("net_fx_per_capital"),
            Some(&serde_json::Value::Null)
        );
    }
    for row in &published[72..] {
        assert!(row.get("operator").is_some() && row.get("commissioning_ratio").is_some());
        assert_eq!(
            row.get("unit_price").is_some(),
            row.get("paid_units").is_some()
        );
    }
    let mut priced = false;
    for a in &b.trade {
        assert!(a.repeat_bn <= a.sold_bn + 1e-7);
        assert!(a.sold_bn <= a.delivered_bn + 1e-7);
        if let Some(qty) = a.paid_units {
            priced |= qty > 0.;
            assert!((qty - a.new_units.unwrap() - a.repeat_units.unwrap()).abs() < 1e-5);
        }
    }
    assert!(priced);
    let c = country();
    b.trade.clear();
    b.lines[0].capacity_bn += 1.;
    assert!(crate::trade::post(&c.inputs, &c.grid.economy, &mut b).is_err());
}

#[test]
fn household_issue_and_optional_orders_are_distinct_postings() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let month = b.months.iter().find(|m| m.family_issue_m > 0.01).unwrap();
    let entry = |item: &str| {
        b.transactions
            .iter()
            .find(|r| r.year == month.year && r.month == month.month && r.item == item)
            .unwrap()
            .usd_m
    };
    assert_eq!(
        entry("additional family issue"),
        entry("additional family purchases")
    );
    assert_eq!(entry("additional family purchases"), month.family_issue_m);
    assert!(
        (entry("digital IQD issue") + entry("additional family issue") - month.issued_m).abs()
            < 1e-7
    );
}

#[test]
fn programme_flows_and_closing_stocks_reconcile_separately() {
    let (_, book) = historical().replay(REFERENCE).unwrap();
    assert_eq!(book.programme_annual.len(), 24);
    for (i, y) in book.programme_annual.iter().enumerate() {
        let ms = &book.months[i * 12..(i + 1) * 12];
        let end = &ms[11];
        assert_eq!(y.reserves, end.reserves_m);
        assert_eq!(y.issue_stock_m, end.issue_stock_m);
        let net = ms.iter().map(|m| m.issued_m - m.retired_m).sum::<f64>();
        assert!((y.issue_stock_m - ms[0].issue_open_m - net).abs() < 1e-5);
        assert!((y.covered - y.direct - y.cash).abs() < 1e-9);
        assert!((y.guarantee_due_m - y.guarantee_paid_m - y.guarantee_gap_m).abs() < 1e-5);
        assert!((y.cash_failed_people + y.access_unknown_people - y.population).abs() < 1e-5);
        assert_eq!(y.first_gap_month.is_none(), y.worst_cash_group.is_none());
    }
    assert!((book.programme_annual[0].water - 48750.03433164834).abs() < 1e-6);
    assert!((book.programme_annual[0].guarantee_iqd - 226248.64870759076).abs() < 1e-6);
}

#[test]
fn modernisation_changes_work_through_paid_plant_and_not_the_dividend_rule() {
    let c = historical();
    let (_, b) = c.replay(REFERENCE).unwrap();
    // Independently recorded reference amounts in 2024 USD bn and USD m.
    assert!((b.years[2].retrofit_bn - 10.138390596123914).abs() < 1e-8);
    assert!((b.benefits[36].paid_m - 1672.715740929356).abs() < 1e-6);
    assert!((b.work[36].released_fte - 1035347.5921423826).abs() < 1e-3);
    assert!(b.months[0].care_requested_gwh > b.months[0].care_grid_gwh);
    assert!((b.power_stations[2].requested_mw - 30630.868249730585).abs() < 1e-4);
    assert!((b.years[2].tooling_bn - 6.403673262420337).abs() < 1e-7);
    assert!((b.years[2].programmes_bn - 25.6676).abs() < 0.0001);
}

#[test]
fn processing_equipment_retires_and_only_accepted_food_orders_earn_a_rebate() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    assert!(b.years.iter().any(|y| y.food_rebate_bn > 0.));
    for (i, y) in b.years.iter().enumerate() {
        let stock = b.years[i.saturating_sub(10)..i]
            .iter()
            .map(|r| r.food_tools_bn)
            .sum::<f64>();
        let mut saving = 0.;
        for m in &b.months[i * 12..(i + 1) * 12] {
            assert!((m.food_capacity_m - 2. * stock * 1000. / 12.).abs() < 1e-7);
            assert!(m.automated_m <= m.food_orders_m + 1e-8);
            assert!((m.food_rebate_m - 0.075 * m.automated_m).abs() < 1e-8);
            assert!(
                (m.ordinary_filled_m - m.food_rebate_m - m.wallet_imported_m - m.wallet_local_m)
                    .abs()
                    < 1e-7
            );
            saving += m.food_rebate_m;
        }
        let relief = b
            .households
            .iter()
            .filter(|h| h.year == y.year)
            .map(|h| h.rebate_m)
            .sum::<f64>();
        assert!((saving - relief).abs() < 1e-6);
        assert!((saving - b.programme_annual[i].food_rebate_m).abs() < 1e-6);
    }
    assert_eq!(b.years.last().unwrap().food_tools_bn, 0.);
}

#[test]
fn foreign_order_funnel_distinguishes_sales_from_competitive_commissioning_bids() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let rows = b
        .trade
        .iter()
        .filter(|r| r.year == 2029)
        .collect::<Vec<_>>();
    assert!(rows.iter().any(|r|r.prospective_bn>0. && r.commissioning_ratio.is_some_and(|ratio|ratio>1.)));
    let funded = rows
        .iter()
        .filter(|r| r.investment_bn > 1e-8)
        .collect::<Vec<_>>();
    assert_eq!(funded.len(), 1);
    assert_eq!(funded[0].product, "Logistics & distribution");
    assert!((funded[0].investment_bn - 0.330007913168021).abs() < 1e-8);
    for r in &b.trade {
        assert!(
            r.won_bn <= r.bids_bn + 1e-8
                && r.bids_bn <= r.reached_bn + 1e-8
                && r.reached_bn <= r.contested_bn + 1e-8
        );
        if r.commissioning_ratio.is_some_and(|ratio| ratio > 1.) {
            assert_eq!(r.investment_bn, 0.);
        }
    }
}

#[test]
fn grid_awards_draw_once_service_each_vintage_and_run_off() {
    let c = edited(|e| {
        e.grid_finance.request_m = 15.;
        e.grid_finance.grant_share = 0.4;
        e.grid_finance.grant_line_m = 200.;
        e.grid_finance.loan_line_m = 300.;
        e.grid_finance.depreciation = 0.04;
    });
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    assert!(b.project_funding[0].infra_capital_m > 0.);
    assert_eq!(b.project_funding[0].infra_paid_m, 0.);
    assert!(b.project_funding[1].infra_interest_m > 0.);
    assert_eq!(b.grid_runoff.last().unwrap().infra_closing_m, 0.);
    assert!(
        b.grid_runoff
            .iter()
            .all(|p| p.infra_new_m == 0. && p.infra_paid_m > 0.)
    );
    b.grid_runoff[0].infra_interest_m += 1.;
    assert!(crate::grid_finance::audit(&b, c.grid.economy.grid_finance).is_err());
}

#[test]
fn no_loans_shock_refuses_cofinanced_grid_awards_but_preserves_grants() {
    let c = edited(|e| {
        e.grid_finance.request_m = 15.;
        e.grid_finance.grant_share = 0.4;
        e.grid_finance.grant_line_m = 200.;
        e.grid_finance.loan_line_m = 300.;
        e.grid_finance.depreciation = 0.04;
    });
    let mut grid = crate::stress::change(&c.grid, 8);
    for grants_only in [false, true] {
        if grants_only {
            grid.economy.grid_finance.grant_share = 1.;
        }
        let q = Country::open(&c.root, grid.clone()).unwrap();
        let (_, b) = q.replay(REFERENCE).unwrap();
        assert_eq!(
            b.project_funding.iter().any(|r| r.infra_grant_m > 0.),
            grants_only
        );
        assert!(
            b.months
                .iter()
                .all(|m| m.grid_loan_m == 0. && m.bridge_draw_m == 0. && m.reserves_m >= -1e-6)
        );
        assert!(b.grid_runoff.is_empty());
    }
    assert!(c.grid.economy.grid_finance.loan_line_m > 0.);
}

#[test]
fn no_grid_draw_beyond_committed_split_or_paid_work() {
    use crate::grid_finance::{Facility, Terms};
    let mut f = Facility::new(Terms {
        request_m: 200.,
        grant_share: 0.25,
        grant_line_m: 50.,
        loan_line_m: 75.,
        years: 2,
        ..Default::default()
    });
    assert_eq!(f.quote(), 100.);
    let r = f.settle(2027, 20.);
    assert_eq!(r.infra_new_m, 15.);
    assert_eq!(r.infra_grant_m, 5.);
    assert_eq!(f.quote(), 80.);
    let r = f.settle(2028, 0.);
    assert_eq!(r.infra_paid_m, 7.5);
    assert_eq!(f.quote(), 80.);
    let r = f.settle(2029, 80.);
    assert_eq!(r.infra_closing_m, 60.);
    assert_eq!(f.quote(), 0.);
    assert_eq!(f.runoff(2029).len(), 2);
}

#[test]
fn national_household_input_ledger_clears_only_open_qualified_orders() {
    use crate::input_orders::{Plant, Tender};
    let p = Plant {
        commissioned: 2030,
        life: 8,
        annual_lots: 1e6,
        available_lots: 500000.,
        yield_fraction: 0.8,
        return_fraction: 0.1,
        local_usd: 12.,
        repair_usd: 2.,
        imported_usd: 0.,
        foreign_share: 0.,
        accepted_usd: 100.,
    };
    let c = edited(|e| {
        e.input_plants.insert("Dates".into(), p.clone());
    });
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(b.input_orders.len(), 288 * 18);
    let tender = |year, imported_bn| Tender {
        year,
        month: 1,
        requested_bn: 3.,
        imported_bn,
        spare_bn: 0.005,
    };
    let mut rows = Ledger::default();
    let amount = |t: Tender, rows: &mut Ledger| t.award::<true>(&c, rows).iter().sum::<f64>();
    assert_eq!(amount(tender(2029, 0.), &mut rows), 0.);
    assert_eq!(amount(tender(2030, 3.), &mut rows), 0.);
    assert!((amount(tender(2030, 0.), &mut rows) - 0.003).abs() < 1e-12);
    assert_eq!(amount(tender(2038, 0.), &mut rows), 0.);
    assert!((rows.input_orders.iter().map(|r| r.delivered_m).sum::<f64>() - 3.).abs() < 1e-9);
    let mut offers = c.grid.economy.input_plants.clone();
    offers.insert("Cement".into(), p);
    assert!(crate::input_orders::Book::new(&c.inputs.materials, &offers).is_err());
}

#[test]
fn wallet_and_owner_returns_are_paid_once_and_do_not_inflate_the_common_dividend() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    assert!(b.months.iter().any(|m| m.wallet_due_m > 0.));
    assert!(b.months.iter().any(|m| m.technology_return_m > 0.));
    for w in b.months.windows(2) {
        let (r, s) = (&w[0], &w[1]);
        assert_eq!(r.wallet_due_m, s.wallet_paid_m);
        assert_eq!(r.owner_due_m, s.common_dividend_m);
        assert_eq!(r.dividend_reserved_m, s.dividend_paid_m);
        assert_eq!(r.retained_release_m, s.retained_paid_m);
        assert!(
            (s.resident_distribution_m - s.wallet_paid_m - s.dividend_paid_m - s.retained_paid_m)
                .abs()
                < 1e-7
        );
    }
    let c = edited(|e| {
        e.export_common_share = 0.;
        e.wallet_choice = crate::inputs::WalletChoice::Decline;
    });
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert!(b.months.iter().any(|m| m.wallet_declined_m > 0.));
    assert!(
        b.months
            .iter()
            .all(|m| m.common_dividend_m == 0. && m.wallet_import_paid_m == 0.)
    );
}

#[test]
fn wages_use_inherited_sales_and_only_uncommitted_cash() {
    let (_, b) = historical().replay(REFERENCE).unwrap();
    let jan = &b.months[0];
    assert!((jan.payroll_open_cash_m - 1908.408612).abs() < 1e-5);
    assert!((jan.payroll_topup_m - 1258.01516).abs() < 1e-5);
    assert!((jan.wage_short_m - 460.7847).abs() < 1e-5);
    for m in &b.months {
        assert!(m.payroll_netted_m <= m.payroll_topup_m + 1e-6);
        assert!(m.payroll_netted_m <= m.current_issue_m + 1e-6);
        assert!(
            (m.payroll_netted_m - (m.private_earnings_m - m.payroll_open_cash_m).max(0.)).abs()
                < 1e-7
        );
    }
}

#[test]
fn national_gain_attribution_follows_one_dividend_payment_and_checks_dates() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let mut prior = 0.;
    for (i, m) in b.months.iter().enumerate() {
        assert_eq!(prior, m.gain_dividend_paid_m);
        assert_eq!(prior, b.provision[i].gain_dividend_m);
        assert!(m.gain_workers_m <= m.worker_contribution_m + 1e-7);
        assert!(m.gain_common_m <= m.dividend_reserved_m + 1e-7);
        assert!(m.gain_public_m <= m.partnership_local_m + 1e-7);
        assert!(m.gain_replacement_m <= m.renewal_reserve_m + 1e-7);
        prior = m.gain_common_m;
        for residual in [
            m.bank_residual,
            m.credit_residual,
            m.debt_residual,
            m.fx_residual,
        ] {
            assert!(residual.abs() < 1e-5, "{}-{}: {residual}", m.year, m.month);
        }
    }
    b.foreign.swap(0, 1);
    assert!(crate::monthly::link(c, &mut b).is_err());
}

#[test]
fn annual_work_access_and_owner_returns_reconcile_with_months() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    for (i, y) in b.programme_annual.iter().enumerate() {
        let ms = &b.months[i * 12..i * 12 + 12];
        assert!((y.employment * 12. - ms.iter().map(|r| r.paid_jobs).sum::<f64>()).abs() < 1e-6);
        assert!(
            (y.technology_return_m - ms.iter().map(|m| m.technology_return_m).sum::<f64>()).abs()
                < 1e-7
        );
        assert!(
            (y.dividend
                - ms.iter()
                    .map(|m| m.programme_dividend_m
                        + m.common_dividend_m
                        + m.resident_distribution_m)
                    .sum::<f64>())
            .abs()
                < 1e-7
        );
        assert!(
            (y.service_target_m - ms.iter().map(|r| r.service_target_m).sum::<f64>()).abs() < 1e-6
        );
        assert!((0.0..=1.0).contains(&y.water_fulfilled));
        assert!(y.joint_access.is_none());
        assert_eq!(
            y.peak_water_short_mm3,
            ms[y.peak_month as usize - 1].water_short_mm3
        );
    }
}

#[test]
fn opening_is_a_balance_sheet_and_never_a_thirteenth_payment_month() {
    let (_, b) = historical().replay(REFERENCE).unwrap();
    assert_eq!(b.national_accounts.len(), 25);
    let o = &b.national_accounts[0];
    assert_eq!(o["year"], 2026);
    assert_eq!(o["annual_real_gdp_bn"], 274.6);
    assert_eq!(o["closing_fx_bn"], b.years[0].opening_fx_bn);
    assert!(o.get("issued_bn").is_none() && o.get("worker_payroll_bn").is_none());
    assert!(o["annual_building_works_bn"].is_null());
    assert!(o["net_migration"].is_null());
    for (i, n) in b.national_accounts.iter().skip(1).enumerate() {
        let y = &b.years[i];
        let ms = &b.months[i * 12..i * 12 + 12];
        let total = |get: fn(&crate::engine::Month) -> f64| ms.iter().map(get).sum::<f64>() / 1000.;
        let near = |name: &str, actual: f64| {
            assert!(
                (n[name].as_f64().unwrap() - actual).abs() < 1e-6,
                "{} {name}",
                y.year
            )
        };
        near("issue_stock_bn", ms[11].issue_stock_m / 1000.);
        near("issued_bn", total(|m| m.issued_m));
        let area = b
            .works
            .iter()
            .find(|r| r.year == y.year && r.id == "factories")
            .unwrap()
            .operational;
        near(
            "factory_limit_bn",
            area * historical().grid.economy.factory_output_usd_m2 / 1e9,
        );
        near("domestic_value_bn", total(|m| m.domestic_value_m));
        near("bridge_debt_bn", ms[11].bridge_debt_m / 1e3);
        near("bridge_principal_bn", total(|m| m.bridge_principal_m));
        near(
            "resident_distribution_bn",
            total(|m| m.resident_distribution_m),
        );
        near("equipment_fx_bn", y.ai_fx_bn + y.robotics_fx_bn);
        near("annual_real_consumption_bn", y.household_bn + y.public_bn);
        let housing = b
            .works
            .iter()
            .filter(|r| r.year == y.year && matches!(r.id.as_str(), "homes" | "repairs"))
            .map(|r| r.capital_fx_bn)
            .sum::<f64>();
        near("housing_fx_bn", housing);
        near(
            "housing_local_iqd_bn",
            (y.housing_paid_bn - housing) * ms[0].rate,
        );
    }
    let first = &b.national_accounts[1];
    assert!((first["housing_fx_bn"].as_f64().unwrap() - 0.2985299214).abs() < 1e-7);
    assert!((first["new_homes_completed_cumulative"].as_f64().unwrap() - 23678.20748).abs() < 1e-4);
}

#[test]
fn social_progress_observes_the_delivery_lag_and_separates_paid_time() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let rows = &b.national_accounts[1..];
    for (i, r) in rows.iter().enumerate() {
        let v = |k: &str| r[k].as_f64().unwrap();
        let p = &b.programme_annual[i];
        let adults = p.working_age + p.older;
        let hours = b
            .public_services
            .iter()
            .filter(|s| s.year == p.year)
            .map(|r| r.voluntary_h)
            .sum::<f64>();
        assert!((v("voluntary_h_per_adult") * adults - hours).abs() < 1e-4);
        assert!((v("paid_h_per_adult") * adults - p.employment * 1600.).abs() < 1e-4);
        assert_eq!(v("hdi_programme"), b.attainment[i].hdi);
        assert!(
            (v("hdi_conditional").powi(3)
                - v("income_index") * v("health_index") * v("education_index"))
            .abs()
                < 1e-9
        );
        let past = |name: &str, delay: usize| {
            rows[..i.saturating_sub(delay)]
                .iter()
                .map(|q| q[name].as_f64().unwrap())
                .sum::<f64>()
                / rows.len() as f64
        };
        assert!((v("health_progress") - past("health_delivery", 0)).abs() < 1e-9);
        assert!((v("school_progress") - past("education_delivery", 0)).abs() < 1e-9);
        assert!((v("adult_progress") - past("education_delivery", 2)).abs() < 1e-9);
    }
}

#[test]
fn affordability_and_employment_reconcile_across_the_full_population() {
    let c = country();
    for shock in [0, 8, 9] {
        let q = Country::open(&c.root, crate::stress::change(&c.grid, shock)).unwrap();
        let (_, b) = q.replay(REFERENCE).unwrap();
        let mut jobs = q
            .grid
            .economy
            .opening_fte_m
            .unwrap_or(q.inputs.fiscal.jobs_m)
            * 1e6;
        for (i, y) in b.programme_annual.iter().enumerate() {
            let ms = &b.months[i * 12..i * 12 + 12];
            let hs = b.households.iter().filter(|h| h.year == y.year);
            let regions = b.programme_regions.iter().filter(|r| r.year == y.year);
            assert_eq!(regions.clone().count(), 18);
            assert!(regions.clone().any(|r| r.area == y.worst_area));
            assert!(
                regions
                    .clone()
                    .all(|r| r.household_change_m * 1e6 / r.residents_2024
                        >= y.area_change_usd - 1e-8)
            );
            assert!((hs.clone().map(|h| h.people).sum::<f64>() - y.population).abs() < 1e-5);
            assert!(
                hs.clone()
                    .all(|h| h.income_usd_person - h.spending_usd_person
                        >= y.group_margin_usd - 1e-7)
            );
            assert!((y.low_cash - y.low_basket - y.low_margin).abs() < 1e-7);
            assert!(
                (y.price_index - hs.map(|h| h.price_index * h.people).sum::<f64>() / y.population)
                    .abs()
                    < 1e-8
            );
            assert!((y.living_gap_m - ms.iter().map(|m| m.living_gap_m).sum::<f64>()).abs() < 1e-6);
            assert!(
                (y.household_gap
                    - y.survey_gap
                    - ms.iter()
                        .map(|m| m.unfilled_orders_m * m.retail_price)
                        .sum::<f64>())
                .abs()
                    < 1e-6
            );
            for m in ms {
                assert!((m.current_issue_m + m.living_gap_m - m.required_m).abs() < 1e-6);
                assert!(m.savings_spent_m <= m.savings_orders_m + 1e-6);
                assert!((jobs + m.entrants - m.exits - m.employment).abs() < 1e-6);
                assert!(
                    m.workers_residual.abs() < 1e-6
                        && m.goods_residual.abs() < 1e-6
                        && m.government_residual.abs() < 1e-6
                        && m.cash_residual.abs() < 1e-6
                );
                jobs = m.employment;
            }
        }
    }
}

#[test]
fn wallet_compares_long_term_costs_and_respects_resident_choice() {
    use crate::inputs::WalletChoice::{Foreign, Local, Split};
    let c = country();
    let e = &c.grid.economy;
    assert_eq!(crate::wallets::choose(e, 12.), Foreign);
    assert_eq!(crate::wallets::choose(e, 2.), Split);
    assert_eq!(crate::wallets::choose(e, 1.), Local);
    let (_, book) = c.replay(REFERENCE).unwrap();
    let first = book
        .months
        .iter()
        .find(|m| m.wallet_choice == Local)
        .unwrap();
    assert_eq!(first.year, 2048);
    assert!(first.wallet_paired_m > 0.);
    assert_eq!(first.wallet_import_order_m, 0.);
    let (_, fixed) = edited(|e| e.service_pass_through = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(fixed.months.iter().all(|m| m.wallet_choice == Foreign));
    assert!(
        fixed
            .months
            .iter()
            .any(|m| m.year == first.year && m.wallet_import_paid_m > 0.)
    );
    assert!(
        edited(|e| e.wallet_choice = Local)
            .replay(REFERENCE)
            .unwrap()
            .1
            .months
            .iter()
            .all(|m| m.wallet_choice == Local)
    );
}

#[test]
fn supplier_releases_cannot_be_counted_twice() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let paid = b
        .months
        .iter_mut()
        .max_by(|a, b| a.retained_paid_m.total_cmp(&b.retained_paid_m))
        .unwrap();
    assert!(paid.retained_paid_m > 1.);
    paid.retained_paid_m *= 2.;
    assert!(crate::settlement::audit(&b).is_err());
    let (_, off) = edited(|e| e.release_retained_cash = false)
        .replay(REFERENCE)
        .unwrap();
    assert!(
        off.months
            .iter()
            .all(|m| m.retained_paid_m == 0. && m.retained_release_m == 0.)
    );
    assert!(
        off.months
            .iter()
            .any(|m| m.current_issue_m > 0. && m.dividend_paid_m > 0.)
    );
}

#[test]
fn physical_contracts_and_recovery_are_measured_at_settlement() {
    let c = country();
    let (_, mut b) = c.replay(REFERENCE).unwrap();
    let mut stock = 0.;
    for m in &b.months {
        assert!((stock + m.products_t - m.retired_t - m.stocks_t).abs() < 1e-6);
        assert!(
            (stock + m.inputs_t - m.residual_waste_t - m.recovered_t - m.stocks_t).abs() < 1e-6
        );
        assert!(m.budget_residual.abs() < 1e-6 && m.contract_material_t >= m.extra_care_material_t);
        stock = m.stocks_t;
    }
    assert!(stock > 0.);
    b.months[12].contract_mm3 += 1.;
    assert!(c.inputs.services.audit(&b).is_err());
}

#[test]
fn retiring_grid_assets_beyond_2050_are_visible_to_earlier_tenders() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let last = b.power_stations.last().unwrap();
    assert!(last.advance_replacement_mw > 0.);
    assert!(last.requested_mw >= last.started_mw);
    assert_eq!(b.months.last().unwrap().year, 2050);
}

#[test]
fn paid_receipts_and_optional_orders_reconcile_to_the_household_statements() {
    let (_, b) = country().replay(REFERENCE).unwrap();
    let equal = |a: f64, b: f64| (a - b).abs() < 1e-6;
    for (m, p) in b.months.iter().zip(&b.provision) {
        let household = b
            .statements
            .iter()
            .filter(|s| (s.year, s.month) == (m.year, m.month))
            .map(|s| s.people * s.technology_return_iqd)
            .sum::<f64>()
            / (m.rate * 1e6);
        assert!(equal(household, m.technology_return_m));
        assert!(equal(
            p.distribution_m,
            household + m.resident_distribution_m + m.programme_dividend_m + m.common_dividend_m
        ));
        assert!(equal(p.dividend_m, m.dividend_paid_m));
    }
    assert!(b.deliveries.iter().any(|q| q.optional_m > 0.));
    for y in &b.years {
        let placed = b
            .deliveries
            .iter()
            .filter(|q| q.year == y.year)
            .map(|q| (q.protected_due_m + q.optional_m) * q.price_index)
            .sum::<f64>()
            / 1000.;
        let accounted = b
            .uses
            .iter()
            .filter(|r| r.year == y.year)
            .map(|r| r.resident_order_bn)
            .sum();
        assert!(equal(placed, accounted));
    }
}

#[test]
fn unpaid_equipment_is_a_shortfall_and_never_a_second_import_bill() {
    let terms = &country().inputs.services.equipment;
    let mut order = terms.quote(2050, 1e6, 1e6, 1.);
    let (paid, gap) = order.settle(0., 0.);
    assert_eq!(paid, 0.);
    assert!(gap > 0.);
    let (paid, gap) = order.settle(order.local_bn, order.foreign_bn);
    assert_eq!(paid, order.foreign_bn);
    assert_eq!(gap, 0.);
}

#[test]
fn finished_foreign_systems_cannot_also_receive_a_local_equipment_invoice() {
    let c = country();
    let id = REFERENCE & !4;
    let (score, mut b) = c.replay(id).unwrap();
    assert_eq!(score, c.evaluate(id));
    assert!(b.years.iter().any(|y| y.system_import_lots_bn > 0.));
    assert!(b.automation.iter().any(|a| a.equipment_fx_m > 0.));
    for a in &b.automation {
        assert_eq!(a.system_fx_m, a.equipment_fx_m);
        assert_eq!(a.controlled_invoice_m, 0.);
    }
    for m in &b.months {
        let y = &b.years[(m.year - 2027) as usize];
        assert!((m.foreign_system_bid_m * 12. - 1e3 * y.system_open_bid_bn).abs() < 1e-6);
        assert!(m.foreign_system_lot_m + m.source_machines_m <= m.source_machines_orders_m + 1e-6);
    }
    let m = b
        .months
        .iter_mut()
        .find(|m| m.foreign_system_lot_m > 0.)
        .unwrap();
    m.foreign_system_lot_m = m.foreign_system_bid_m + 1.;
    assert!(crate::industry::audit(&b, &c.grid.economy).is_err());
    let (_, domestic) = c.replay(REFERENCE).unwrap();
    assert!(domestic.years.iter().all(|y| y.system_import_lots_bn == 0.));
    assert!(
        domestic
            .automation
            .iter()
            .any(|a| a.controlled_invoice_m > 0.)
    );
}

#[test]
fn unstaffed_shifts_limit_delivery_and_trigger_investment_without_issuing_income() {
    let c = country();
    let id = REFERENCE & !4;
    let (_, mut b) = c.replay(id).unwrap();
    let t = b.years.iter().position(|y| y.staffing_gap_bn > 0.).unwrap();
    let y = &b.years[t];
    assert!(y.private_work_share < 1. && y.private_needed_h > y.private_available_h);
    assert!(y.task_unserved_h > 0. && y.unstaffed_capacity_bn >= y.staff_home_gap_bn);
    assert!(y.staff_export_gap_bn > 0. && y.staff_home_gap_bn > 0.);
    let next = &b.years[t + 1];
    let order_signal = (y.real_gdp_bn + y.staffing_gap_bn) * 1e9 / next.output_usd_h;
    assert!((next.task_requested_h - order_signal).abs() < 1e-4);
    for m in &b.months[t * 12..(t + 1) * 12] {
        assert!(m.unstaffed_capacity_m > 0.);
        assert!((m.domestic_used_m + m.idle_m - m.domestic_capacity_m).abs() < 1e-6);
    }
    b.months[t * 12].unstaffed_capacity_m += 1.;
    assert!(audit(id % 32, &mut b.years, &b.months).is_err());
}

#[test]
fn voluntary_shifts_can_fill_unmet_orders_beyond_the_conventional_job_path() {
    let id = REFERENCE & !4;
    let (_, usual) = country().replay(id).unwrap();
    let c = edited(|e| e.flexible_shifts = true);
    let (score, flexible) = c.replay(id).unwrap();
    assert_eq!(score, c.evaluate(id));
    let t = usual
        .years
        .iter()
        .position(|r| r.task_unserved_h > 0.)
        .unwrap();
    let y = &flexible.years[t];
    let base = &usual.years[t];
    assert!(y.private_available_h > base.private_available_h);
    assert!(y.private_assigned_h <= y.private_available_h + 1e-5);
    assert!(y.task_unserved_h < base.task_unserved_h);
    assert!((y.task_requested_h - base.task_requested_h).abs() < 1e-4);
    assert_eq!(flexible.months[0].base_iqd, usual.months[0].base_iqd);
}

#[test]
fn documented_customers_share_capacity_and_never_post_a_second_sale() {
    let mut registry: crate::evidence::Register = serde_json::from_value(serde_json::json!({
        "buyers":[],
        "facilities":[{"id":"plant","product":"Robotics & automation","unit":"system",
            "funding":{"year":2045,"reference":"allocation"},
            "commissioning":{"year":2049,"reference":"inspection"},
            "annual_units":14.,"reservations":{"2050":{"reference":"inputs","units":10.}}}]
    }))
    .unwrap();
    for id in ["customer-a", "customer-b"] {
        registry.buyers.push(serde_json::from_value(serde_json::json!({
            "buyer_id":id,"destination":"market","product":"Robotics & automation","unit":"system",
            "contact":{"year":2045,"reference":"contact"},
            "comparison":{"year":2046,"route":"land","reference":"quote","competitor":"rival","landed_unit_usd":100.,"rival_unit_usd":110.},
            "payments":[
              {"year":2047,"invoice":format!("trial-{id}"),"delivery":format!("first-{id}"),"receipt":format!("collected-{id}"),"accepted_units":1,"collected_usd":100},
              {"year":2048,"invoice":format!("repeat-{id}"),"delivery":format!("again-{id}"),"receipt":format!("settled-{id}"),"accepted_units":2,"collected_usd":200}],
            "facility_id":"plant",
            "contracts":[{"year":2049,"order_id":format!("early-{id}"),"units":8,"unit_usd":100},
                         {"year":2050,"order_id":format!("forward-{id}"),"units":8,"unit_usd":100}]
        })).unwrap());
    }
    let c = edited(|e| e.evidence = registry.clone());
    let (_, b) = c.replay(REFERENCE).unwrap();
    let (_, base) = country().replay(REFERENCE).unwrap();
    assert_eq!(
        b.years.last().unwrap().exports_bn,
        base.years.last().unwrap().exports_bn
    );
    assert_eq!(
        b.months.last().unwrap().reserves_m,
        base.months.last().unwrap().reserves_m
    );
    assert_eq!(base.export_evidence.len(), base.lines.len());
    assert!(
        base.export_evidence
            .iter()
            .all(|x| x.stage == 0 && x.supported_usd == 0.)
    );
    let rows = |year| {
        b.export_evidence
            .iter()
            .filter(move |r| r.product == "Robotics & automation" && r.year == year)
    };
    for (year, stage) in (2044..=2049).zip(0..=5) {
        assert_eq!(rows(year).next().unwrap().stage, stage);
    }
    assert_eq!(rows(2047).map(|x| x.trial_usd).sum::<f64>(), 200.);
    assert_eq!(rows(2048).map(|x| x.repeat_usd).sum::<f64>(), 400.);
    assert_eq!(rows(2049).map(|x| x.supported_usd).sum::<f64>(), 0.);
    assert_eq!(rows(2050).map(|x| x.supported_usd).sum::<f64>(), 1000.);
    let mut without_inputs = registry.clone();
    without_inputs.facilities[0].reservations.clear();
    assert!(
        crate::evidence::pipeline(&without_inputs, &b)
            .iter()
            .all(|r| r.supported_usd == 0.)
    );
    let mut double = registry.clone();
    double.buyers[1].payments[0].receipt = " COLLECTED-customer-a ".to_owned();
    assert!(double.validate(&c.inputs.lines).is_err());
    let mut relabel = registry.clone();
    relabel.buyers[1].buyer_id = "Customer-A".to_string();
    relabel.buyers[1].destination = "new destination".into();
    assert!(relabel.validate(&c.inputs.lines).is_err());
    registry.buyers[0].payments.pop();
    assert!(registry.validate(&c.inputs.lines).is_err());
}

#[test]
fn power_needs_a_funded_and_connected_package_in_the_project_case() {
    let station = |crews| crate::power::Project {
        id: "package".into(),
        site: "site".into(),
        funding_ref: "funding".into(),
        connection_ref: "connection".into(),
        funded_year: 2027,
        connection_year: 2029,
        mw: 50.,
        local_m: 1000.,
        imports_m: 1000.,
        installation_h: crews,
        build_gwh: 5000.,
        build_mm3: 100.,
        annual_upkeep_m: 100.,
        annual_operating_h: 1e7,
        annual_cooling_mm3: 100.,
    };
    let run = |p| {
        let c = edited(|e| {
            e.evidence.require_grid_projects = true;
            e.evidence.grid_projects = vec![p];
        });
        c.replay(REFERENCE).unwrap().1
    };
    let b = run(station(1e7));
    assert_eq!(b.power_stations[0].project_eligible_mw, 50.);
    assert!(b.power_stations[0].started_mw > 0. && b.power_stations[0].started_mw <= 50.);
    assert_eq!(b.power_stations[1].running_mw, 0.);
    assert!(b.power_stations[2].running_mw > 0.);
    assert!(b.power_stations[1..].iter().all(|p| p.started_mw == 0.));
    let mut denied = station(1e7);
    denied.connection_ref.clear();
    for rejected in [denied, station(0.)] {
        let out = run(rejected);
        assert!(
            out.power_stations
                .iter()
                .all(|p| p.running_mw == 0. && p.capital_m == 0.)
        );
    }
}

#[test]
fn national_comparisons_recalculate_demography_and_project_access() {
    let c = country();
    let (_, base) = c.replay(REFERENCE).unwrap();
    let rows = crate::evidence::compare(c, REFERENCE, &base).unwrap();
    assert_eq!(rows.len(), 4 * YEARS);
    let final_year = |name| {
        rows.iter()
            .find(|r| r.year == 2050 && r.case == name)
            .unwrap()
    };
    let center = final_year("central");
    assert_eq!(center.exports_bn, base.years[23].exports_bn);
    assert!((final_year("lower").residents_m - 0.9 * center.residents_m).abs() < 1e-7);
    assert!((final_year("higher").residents_m - 1.1 * center.residents_m).abs() < 1e-7);
    assert_ne!(center.household_bn, final_year("higher").household_bn);
    let tested = final_year("project backed");
    assert_eq!(tested.residents_m, center.residents_m);
    assert_eq!(tested.running_mw, 0.);
    assert!(tested.exports_bn < center.exports_bn && tested.provision_gaps > center.provision_gaps);
}

#[test]
fn independent_national_choices_cross_and_replay_without_a_machine_policy_change() {
    use crate::explore::Experiment;
    let x: Experiment = serde_json::from_str(include_str!("../experiments/everyday.json")).unwrap();
    assert_eq!(x.count().unwrap(), 9);
    assert_eq!(x.select(0).unwrap().1, Grid::default());
    let mut seen = std::collections::HashSet::new();
    for i in 1..9 {
        let (plan, g, change) = x.select(i).unwrap();
        assert_eq!(plan, REFERENCE);
        assert_eq!(g.economy.machines, Grid::default().economy.machines);
        assert_eq!(change.len(), 3);
        assert!(seen.insert(serde_json::to_string(&g).unwrap()));
        let c = Country::open(Path::new("iraq"), g).unwrap();
        let score = c.evaluate(plan);
        let row = x.run(&c.root, i).unwrap();
        assert_eq!(row["case"], i);
        assert_eq!(row["wider_gap_months"], score.wider);
        assert_eq!(row["hdi"], score.hdi);
    }
    assert!(x.select(9).is_err());
    let mut invalid: Experiment =
        serde_json::from_value(serde_json::json!({"axes":{"/grid/not_an_input":[1]}})).unwrap();
    assert!(invalid.select(1).is_err());
    invalid.axes.insert(
        "/grid/economy/industry".into(),
        vec![serde_json::json!(null)],
    );
    invalid.axes.insert(
        "/grid/economy/industry/start".into(),
        vec![serde_json::json!(2032)],
    );
    assert!(invalid.count().is_err());
}

#[test]
fn new_household_offers_share_existing_spend_and_preserve_earlier_orders() {
    use crate::portfolio::HouseholdOffer;
    let category = "Clothing and footwear";
    let c = edited(|e| {
        for (name, weight) in [("Design", 1.), ("Tailoring", 2.)] {
            e.portfolio.household_offers.push(HouseholdOffer {
                name: name.into(),
                category: category.into(),
                unit: "item".into(),
                first_year: 2036,
                price_usd: 15.,
                weight,
            });
        }
    });
    let (s, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(s, c.evaluate(REFERENCE));
    let (_, old) = country().replay(REFERENCE).unwrap();
    assert_eq!(b.household_sales.len(), 2 * 15 * 12);
    assert_eq!(b.years[8].household_bn, old.years[8].household_bn);
    assert_ne!(b.years[23].household_bn, old.years[23].household_bn);
    for rows in b.household_sales.as_chunks::<2>().0 {
        let row = &rows[0];
        let parent = b
            .deliveries
            .iter()
            .find(|q| q.month == row.month && q.year == row.year && q.category == category)
            .unwrap();
        assert!(row.year >= 2036 && parent.protected_due_m > 0.);
        assert_eq!(row.share, 0.25);
        assert_eq!(rows[1].share, 0.5);
        assert!(
            (row.domestic_units * 15. / 1e6 - 0.25 * (parent.optional_m + parent.wallet_local_m))
                .abs()
                < 1e-7
        );
        assert!(
            row.domestic_issue_iqd_m + rows[1].domestic_issue_iqd_m <= parent.issue_iqd_m + 1e-6
        );
        assert_eq!(rows[1].import_wallet_m, parent.wallet_imported_m / 2.);
    }
    let mut g = c.grid.clone();
    g.economy.portfolio.household_offers[1].name = "  DESIGN ".into();
    assert!(Country::open(&c.root, g).is_err());
}

#[test]
fn additional_industries_need_buyers_finance_installation_and_skills() {
    let portfolio:crate::portfolio::Portfolio=serde_json::from_value(serde_json::json!({
        "sectors":[{"name":"Creative technology","task":"design","network":"digital","units_per_bn":5,"specialists_per_bn":1700,"opening_mentors":3000}],
        "offers":[{"name":"Museum licences","industry":"Creative technology","service":true,
        "first_market_year":2033,"build_years":2,"price_usd":60,"rival_usd":88,"capital_per_unit_usd":23,
        "imported_share":0.12,"market_bn":2,"reach":0.4,"renewal":0.6}],
        "services":[{"id":"outdoor_theatre","family":"culture","title":"Public performances","unit":"seat","paid_h":0.2,
        "volunteer_h":0.1,"power_kwh":1,"water_l":2,"material_kg":0.03,"capital_usd":3,"maintenance_usd":0.5,
        "life_y":8,"automation":0.2}],
        "service_weights":{"culture":2}
    })).unwrap();
    let c = edited(|e| e.portfolio = portfolio);
    let (s, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(s, c.evaluate(REFERENCE));
    assert!(
        b.public_services
            .iter()
            .any(|a| a.activity == "outdoor_theatre"
                && a.delivered > 0.
                && a.cost_m > 0.
                && a.water_mm3 > 0.)
    );
    let lines = b
        .lines
        .iter()
        .filter(|r| r.product == "Museum licences")
        .collect::<Vec<_>>();
    let first = lines.iter().find(|r| r.investment_bn > 0.).unwrap().year;
    let sale = lines.iter().find(|r| r.receipts_bn > 0.).unwrap().year;
    assert!(sale >= 2033 && sale >= first + 2);
    assert!(b.export_evidence.iter().all(|r| r.supported_usd == 0.));
    for factor in [0., 1.] {
        let mut grid = c.grid.clone();
        if factor == 0. {
            grid.economy
                .portfolio
                .market_factors
                .insert("Museum licences".into(), factor);
        } else {
            grid.economy.portfolio.sectors[0].opening_mentors = 0.;
        }
        let (_, book) = Country::open(&c.root, grid)
            .unwrap()
            .replay(REFERENCE)
            .unwrap();
        assert!(
            book.lines
                .iter()
                .filter(|r| r.product == "Museum licences")
                .all(|r| r.receipts_bn == 0.)
        );
    }
    let mut g = c.grid.clone();
    g.economy.portfolio.offers[0].name = " robotics  &  automation ".into();
    assert!(Country::open(&c.root, g).is_err());
}

#[test]
fn resident_share_is_paid_after_settlement_and_measured_at_retail_prices() {
    let e = |share| edited(|e| e.resident_dividend_share = Some(share));
    let mut opening = Vec::new();
    for share in [0., 0.5, 1.] {
        let c = e(share);
        let (score, b) = c.replay(REFERENCE).unwrap();
        assert_eq!(score, c.evaluate(REFERENCE));
        assert_eq!(b.months[0].dividend_paid_m, 0.);
        assert!(b.months.iter().all(|m| m.dividend_rate == share));
        for row in b.months.windows(2) {
            assert!((row[0].net_productive_m * share - row[1].dividend_paid_m).abs() < 1e-7);
        }
        let r = crate::progress::report(&b, &c.grid.economy).unwrap();
        assert_eq!(r.outcomes.len(), 12 * 24);
        assert_eq!(r.years[0].unchanged, 6);
        assert_eq!(r.years[23].joint_partners, 0);
        for (year, ms) in r.years.iter().zip(b.months.chunks_exact(12)) {
            assert_eq!(year.improved + year.unchanged + year.declined, 6);
            let expected = ms
                .iter()
                .map(|m| (m.base_iqd + m.dividend_iqd) / m.retail_price)
                .sum::<f64>()
                / 12.;
            assert!((year.real_common_iqd - expected).abs() < 1e-6);
            assert!((year.reserved_m - share * year.surplus_m).abs() < 1e-5);
            assert!(year.distributed_m == 0. || share > 0.);
        }
        opening.push((b.months[0].base_iqd, r.years.last().unwrap().distributed_m));
    }
    assert!(opening.iter().all(|x| x.0 == opening[0].0));
    assert_eq!(opening[0].1, 0.);
    assert!(opening[1].1 > 0.);
    let mut grid = Grid::default();
    grid.economy.resident_dividend_share = Some(1.01);
    assert!(grid.validate().is_err());
}

#[test]
fn reciprocal_programmes_share_actual_service_capacity_without_creating_exports() {
    use crate::progress::{Agreement, report};
    let cooperation = |partner: &str, offer| Agreement {
        partner: partner.into(),
        activity: "ecology_water".into(),
        start: 2032,
        end: 2034,
        annual_request: 1e12,
        partner_offer: offer,
    };
    let c = edited(|e| {
        e.cooperation = vec![
            cooperation("Türkiye", 1e12),
            cooperation("Syria", 1e12),
            cooperation("Jordan", 0.),
        ]
    });
    let (s, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(s, country().evaluate(REFERENCE));
    let r = report(&b, &c.grid.economy).unwrap();
    assert_eq!(r.years[4].joint_partners, 0);
    assert_eq!(r.years[5].joint_partners, 2);
    assert_eq!(r.years[8].joint_partners, 0);
    let water = b
        .public_services
        .iter()
        .find(|a| a.year == 2032 && a.activity == "ecology_water")
        .unwrap();
    let rows = r
        .partners
        .iter()
        .filter(|p| p.year == 2032 && p.kind == "joint service");
    assert_eq!(rows.clone().count(), 3);
    assert!((rows.clone().map(|p| p.matched).sum::<f64>() - water.delivered).abs() < 1e-6);
    assert!(
        (rows
            .clone()
            .map(|p| p.foreign_usd_m + p.local_iqd_m / c.grid.economy.iqd_per_usd)
            .sum::<f64>()
            - water.cost_m)
            .abs()
            < 1e-7
    );
    assert!(
        rows.clone()
            .all(|p| p.collected_m == 0. && p.matched <= p.offered)
    );
    let mut grid = c.grid.clone();
    grid.economy.cooperation.push(cooperation("SYRIA", 2.));
    assert!(Country::open(&c.root, grid).is_err());
}

#[test]
fn shortages_only_reserve_competing_products_and_real_plant() {
    use crate::residents::{N, Orders, Shortages};
    let mut o = Orders {
        wants: [0.; N],
        requested: [0.; N],
        available: [0.; N],
        local: [0.; N],
        due: 10.,
        local_total: 6.,
        optional_total: 0.,
    };
    o.wants[..2].copy_from_slice(&[0.5, 0.5]);
    o.requested[..2].copy_from_slice(&[8., 2.]);
    o.available[..2].copy_from_slice(&[4., 12.]);
    o.local[..2].copy_from_slice(&[4., 2.]);
    let mut wallet = [0.; N];
    wallet[1] = 3.;
    // The first line is short. The second has seven units free.
    let filled = o.additional(wallet, 40., 30.);
    assert_eq!(filled[0], 0.);
    assert_eq!(filled[1], 7.);
    assert_eq!(o.additional(wallet, 4., 30.)[1], 4.);
    assert_eq!(o.additional(wallet, 40., 6.)[1], 3.);
    assert_eq!(o.additional(wallet, 0., 30.), [0.; N]);
    assert_eq!(o.additional(wallet, 40., 0.), [0.; N]);
    let mut gaps = Shortages::default();
    gaps.settle(&o, 1., filled, 1., 30., 16., false);
    assert_eq!(gaps.basic[0], 4. / 12.);
    assert_eq!(gaps.family[1], 8. / 12.);
}

#[test]
fn current_orders_request_immediately_and_issue_only_on_matching_delivery() {
    let c = country();
    c.verify().unwrap();
    let (_, b) = c.replay(REFERENCE).unwrap();
    assert!(b.months[0].family_orders_m > 0.);
    let n = crate::residents::N;
    for (m, lines) in b.months.iter().zip(b.deliveries.chunks_exact(n)) {
        let mut issued = 0.;
        for row in lines {
            let paid = row.optional_m * m.retail_price;
            assert!(paid <= m.family_orders_m * row.optional_share + 1e-6);
            if row.domestic_m + 1e-6 < row.protected_due_m {
                assert!(row.optional_m < 1e-6);
            }
            issued += paid;
        }
        assert!((issued - m.family_issue_m).abs() < 1e-6);
    }
    let direct = edited(|e| {
        e.additional_request_iqd = Some(30000.);
        e.savings_rate = 1.;
    });
    let (_, b) = direct.replay(REFERENCE).unwrap();
    assert!(
        (b.months[0].family_orders_m * b.months[0].rate / b.years[0].residents_m - 30000.).abs()
            < 1e-6
    );
    let (_, no) = edited(|e| e.resident_orders_fraction = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(
        no.months
            .iter()
            .all(|m| m.family_issue_m == 0. && m.family_orders_m == 0.)
    );
    assert_eq!(no.months[0].base_iqd, b.months[0].base_iqd);
}

#[test]
fn railway_requires_commissioned_routes_and_iraqi_equipment_requires_an_award() {
    use crate::services::Network;
    let c = country();
    let (_, b) = c.replay(REFERENCE).unwrap();
    let e = &c.grid.economy;
    let modes = |r: &crate::services::Service| r.family == "public_transport";
    assert!(
        b.public_services
            .iter()
            .all(|q| q.activity != "mobility_dispatch")
    );
    assert_eq!(
        b.public_services.iter().filter(|s| modes(s)).count(),
        24 * 6
    );
    assert!(
        b.public_services
            .iter()
            .any(|q| q.activity == "transit_metro" && q.delivered > 0. && q.tool_local_m > 0.)
    );
    let report = crate::progress::report(&b, e).unwrap();
    for row in report.years {
        let lines = b
            .public_services
            .iter()
            .filter(|s| s.year == row.year && modes(s));
        let mut train_km = [0.; 2];
        for s in lines.clone() {
            let bid = e
                .transit
                .iter()
                .find(|q| s.activity == format!("transit_{}", q.id))
                .unwrap();
            assert_eq!(s.voluntary_h, 0.);
            assert!(
                (s.imports_m - s.lease_m
                    + s.tool_local_m * (1. - e.tool_raw_share - e.tool_advanced_share))
                    .abs()
                    < 1e-6
            );
            match bid.network {
                Network::Road => continue,
                Network::UrbanRail => train_km[0] += s.delivered / bid.places as f64,
                Network::IntercityRail => train_km[1] += s.delivered / bid.places as f64,
            }
        }
        for (km, id) in train_km.into_iter().zip(["transit", "rail"]) {
            let w = b
                .works
                .iter()
                .find(|w| w.id == id && w.year == row.year)
                .unwrap();
            assert!(km <= w.operational * e.annual_trains_per_route + 1e-6);
        }
        assert!(row.frequent_pct.is_none() && row.on_time_pct.is_none());
        assert!(
            (row.transit_fx_m + row.transit_local_iqd_m / e.iqd_per_usd
                - lines.map(|s| s.cost_m).sum::<f64>())
            .abs()
                < 1e-6
        );
    }
    let (_, imports) = edited(|e| e.local_transit_equipment = false)
        .replay(REFERENCE)
        .unwrap();
    assert!(
        imports
            .public_services
            .iter()
            .filter(|s| modes(s))
            .all(|s| s.tool_local_m == 0. && (s.imports_m - s.lease_m).abs() < 1e-6)
    );
    let (_, none) = edited(|e| e.annual_trains_per_route = 0.)
        .replay(REFERENCE)
        .unwrap();
    assert!(
        none.public_services
            .iter()
            .filter(|s| s.activity == "transit_metro")
            .all(|s| s.cost_m == 0. && s.delivered == 0.)
    );
}

#[test]
fn aggregate_access_needs_distinct_areas_and_never_infers_ridership() {
    use crate::progress::{Access, report, validate_access};
    let c = country();
    let (_, b) = c.replay(REFERENCE).unwrap();
    let mut e = c.grid.economy.clone();
    e.transit_access = c
        .areas
        .iter()
        .map(|a| Access {
            year: 2030,
            area: a.id.clone(),
            source: "test".into(),
            residents: a.residents as u32,
            frequent_stop: 0,
            essentials_30_min: 0,
            affordable_accessible: 0,
            scheduled: 12,
            on_time: 9,
        })
        .collect();
    e.transit_access[0].frequent_stop = e.transit_access[0].residents;
    let full = report(&b, &e).unwrap();
    assert_eq!(full.years[3].on_time_pct, Some(75.));
    assert_eq!(
        full.years[3].frequent_pct,
        Some(100. * c.areas[0].residents / 46118793.)
    );
    assert!(full.years[2].frequent_pct.is_none());
    e.transit_access.pop();
    assert!(report(&b, &e).unwrap().years[3].frequent_pct.is_none());
    e.transit_access.push(e.transit_access[0].clone());
    assert!(validate_access(&e.transit_access, &c.areas).is_err());
    e.transit_access.pop();
    e.transit_access[0].on_time = 13;
    assert!(validate_access(&e.transit_access, &c.areas).is_err());
}

#[test]
fn import_sources_keep_their_own_totals_and_use_each_family_once() {
    use crate::imports::*;
    let cbi = cbi();
    assert_eq!(cbi.len(), 10);
    assert_eq!(cbi.iter().map(|s| s.cif_2023_m).sum::<u32>(), 65826);
    assert_eq!(cbi.iter().map(|s| s.cif_2024_m).sum::<u32>(), 87410);
    let products: Vec<Product> = serde_json::from_str(include_str!("import_mix.json")).unwrap();
    let mut names = std::collections::BTreeSet::new();
    let mut ids = std::collections::BTreeSet::new();
    for p in &products {
        assert!(names.insert(&p.name) && ids.insert(&p.id));
        assert_eq!(
            p.total_usd,
            p.consumers_usd + p.equipment_usd + p.parts_usd + p.materials_usd + p.mixed_usd
        );
        if p.id == "cars" {
            assert_eq!(p.mixed_usd, 3121801955);
        }
    }
    assert_eq!(products.len(), 45);
    assert_eq!(products.iter().map(|p| p.lines).sum::<u32>(), 3348);
    assert_eq!(
        products.iter().map(|p| p.total_usd).sum::<u64>(),
        41886789493
    );
    assert_eq!(
        products
            .iter()
            .map(|p| p.consumers_usd + p.equipment_usd)
            .sum::<u64>(),
        11804001208
    );
}

#[test]
fn repeat_purchase_screen_excludes_inputs_and_cannot_mint_foreign_exchange() {
    use crate::imports::*;
    let offer = |delivered_share, foreign_per_dollar, fixed_fx_m| Offer {
        delivered_share,
        foreign_per_dollar,
        fixed_fx_m,
    };
    let (base, book) = country().replay(REFERENCE).unwrap();
    let c = edited(|e| {
        let scenario = &mut e.replacement_test;
        scenario.cars_per_million = 1.;
        scenario
            .products
            .insert("apparel".into(), offer(0.5, 0.25, 5.));
        scenario.products.insert("pumps".into(), offer(1., 1.2, 0.));
    });
    let (score, alternative) = c.replay(REFERENCE).unwrap();
    assert_eq!(base, score);
    assert_eq!(
        book.years.last().unwrap().closing_fx_bn,
        alternative.years.last().unwrap().closing_fx_bn
    );
    let mut e = c.grid.economy.clone();
    let results = report(&book, &e).unwrap();
    let expected = 384.298938 * 0.5 * 0.75 - 5. - 225.837878 * 0.2;
    let mut total = 0.;
    for r in results.balance {
        assert!((r.products_net_m - expected).abs() < 1e-8);
        assert_eq!(r.car_imports_avoided, r.rail_places_m_km.min(199805.));
        total += r.cars_avoided_m + expected - r.rail_build_fx_m - r.rail_equipment_fx_m;
        assert!((total - r.cumulative_net_m).abs() < 1e-7);
    }
    for (key, value) in [
        ("cars", offer(1., 0., 0.)),
        ("tyres", offer(1., 0., 0.)),
        ("unknown", offer(1., 0., 0.)),
        ("apparel", offer(1.1, 0., 0.)),
        ("food", offer(0., -0.01, 0.)),
    ] {
        e.replacement_test.products.clear();
        e.replacement_test.products.insert(key.into(), value);
        assert!(e.validate().is_err());
    }
}

#[test]
fn rail_displacement_needs_delivered_trains_and_a_purchase_response() {
    use crate::imports::report;
    let (_, b) = country().replay(REFERENCE).unwrap();
    let mut e = country().grid.economy.clone();
    let default = report(&b, &e).unwrap();
    assert!(default.balance.iter().all(|r| r.car_imports_avoided == 0.));
    assert!(
        default
            .balance
            .iter()
            .any(|r| r.rail_places_m_km == 0. && r.rail_net_m < 0.)
    );
    e.replacement_test.cars_per_million = 1e6;
    let full = report(&b, &e).unwrap();
    let last = full.balance.last().unwrap();
    assert_eq!(last.car_imports_avoided, 199805.);
    assert_eq!(last.years_with_trains, 16);
    assert_eq!(last.cumulative_car_break_even.ceil(), 2325641.);
    assert_eq!(last.car_break_even.ceil(), 24709.);
    assert!(
        (last.cumulative_rail_net_m + last.cumulative_rail_fx_m - 16. * last.car_reference_m).abs()
            < 1e-6
    );
    for r in full.balance {
        assert!(r.cars_avoided_m <= r.car_reference_m + 1e-8);
        assert!(
            (r.car_break_even * r.car_reference_m / r.car_reference_units
                - r.rail_build_fx_m
                - r.rail_equipment_fx_m)
                .abs()
                < 1e-7
        );
    }
    let roads = edited(|e| {
        e.replacement_test.cars_per_million = 10.;
        e.annual_trains_per_route = 0.;
    });
    let (_, b) = roads.replay(REFERENCE).unwrap();
    assert!(
        report(&b, &roads.grid.economy)
            .unwrap()
            .balance
            .iter()
            .all(|r| r.car_imports_avoided == 0. && r.rail_places_m_km == 0.)
    );
}

#[test]
fn closing_supplier_channels_reprices_the_whole_country() {
    use crate::{imports::report, industry::LocalBids};
    let off = LocalBids {
        machines: false,
        household: false,
        service: false,
        business: false,
        factory: false,
    };
    for bids in [
        off,
        LocalBids {
            household: false,
            ..Default::default()
        },
        LocalBids {
            machines: false,
            ..Default::default()
        },
        LocalBids::default(),
    ] {
        let c = edited(|e| e.local_bids = bids);
        let (score, b) = c.replay(REFERENCE).unwrap();
        assert_eq!(score, c.evaluate(REFERENCE));
        let r = report(&b, &c.grid.economy).unwrap();
        assert_eq!(r.channels.len(), 120);
        for line in &r.channels {
            if !line.invited {
                assert_eq!(line.local_awards_m, 0.);
            }
            assert!((line.invoice_m - line.after_fx_m - line.avoided_fx_m).abs() < 1e-6);
        }
        if bids == off {
            assert!(r.balance.iter().all(|s| s.avoided_fx_m == 0.));
            assert!(!score.feasible());
        } else if bids == LocalBids::default() {
            assert!(
                r.channels
                    .iter()
                    .filter(|s| s.year == 2050)
                    .all(|s| s.avoided_fx_m > 0.)
            );
        }
    }
}

#[test]
fn every_city_uses_only_completed_lines_and_its_share_of_urban_service() {
    let c = edited(|e| {
        e.networks.city_rail = true;
        e.networks.rail_weight = 5.;
    });
    let (_, b) = c.replay(REFERENCE).unwrap();
    let r = crate::networks::report(&b, &c).unwrap();
    assert_eq!(r.cities.len(), 139 * 24);
    for (y, cities) in r.years.iter().zip(r.cities.chunks_exact(139)) {
        assert_eq!(
            cities
                .iter()
                .map(|v| v.code)
                .collect::<std::collections::BTreeSet<_>>()
                .len(),
            139
        );
        assert_eq!(cities.iter().filter(|v| v.outline).count(), 18);
        assert!(y.active_km <= y.commissioned_km && y.commissioned_km <= y.funded_km + 1e-6);
        assert!((cities.iter().map(|x| x.open_km).sum::<f64>() - y.active_km).abs() < 1e-6);
        assert!((cities.iter().map(|x| x.offered_m_km).sum::<f64>() - y.urban_m_km).abs() < 1e-6);
        assert!(
            cities
                .iter()
                .all(|v| v.open_lines <= v.lines && (v.open_lines > 0 || v.offered_m_km == 0.))
        );
        assert!(y.net_travel_m.is_none() && y.injuries_avoided.is_none());
    }
    assert_eq!(r.years[0].cities, 0);
    assert_eq!(r.years.last().unwrap().cities, 139);
}

#[test]
fn a_station_is_no_evidence_of_passengers_or_safer_travel() {
    let c = edited(|e| {
        e.networks.city_rail = true;
        let t = &mut e.networks.travel;
        t.load = 0.5;
        t.road_share = 0.5;
        t.facility_share = 0.25;
        t.road_cost_usd = Some(0.25);
        t.road_minutes = Some(20.);
        t.rail_minutes = Some(35.);
        t.road_injuries_per_million = Some(1.);
        t.rail_injuries_per_million = Some(1.);
    });
    let (_, b) = c.replay(REFERENCE).unwrap();
    let r = crate::networks::report(&b, &c).unwrap();
    let y = r.years.last().unwrap();
    assert!(y.trips_m > 0.);
    assert_eq!(y.facility_trips_m, y.trips_m * 0.25);
    assert_eq!(y.injuries_avoided, Some(-y.trips_m * 0.5));
    assert!(y.net_travel_m.unwrap() < 0. && y.time_saved_m_h.unwrap() < 0.);
    assert_eq!(r.years[0].trips_m, 0.);
    let off = edited(|e| {
        e.networks.city_rail = true;
        e.annual_trains_per_route = 0.;
        e.networks.travel.load = 1.;
    });
    let (_, b) = off.replay(REFERENCE).unwrap();
    assert!(
        crate::networks::report(&b, &off)
            .unwrap()
            .years
            .iter()
            .all(|r| r.cities == 0 && r.trips_m == 0.)
    );
}

#[test]
fn digital_and_circular_contracts_keep_foreign_inputs_and_process_losses() {
    let c = edited(|e| {
        e.networks.resin_share = 0.03;
        e.networks.pue = 1.15;
        e.networks.local_service_tools = false;
    });
    let (_, b) = c.replay(REFERENCE).unwrap();
    let r = crate::networks::report(&b, &c).unwrap();
    let y = r.years.last().unwrap();
    assert!(y.qualified_t > 0. && y.rejected_t > 0. && y.processing_gwh > 0. && y.washing_mm3 > 0.);
    assert!((y.qualified_t + y.rejected_t - y.collected_t * 0.03).abs() < 1e-7);
    assert!(
        b.public_services
            .iter()
            .filter(|s| matches!(s.family.as_str(), "circular" | "digital"))
            .all(|s| s.tool_local_m == 0.)
    );
    let s = b
        .public_services
        .iter()
        .find(|s| s.year == 2050 && s.activity == "circular_collection")
        .unwrap();
    assert!(
        s.water_mm3 >= y.washing_mm3
            && s.power_gwh >= y.processing_gwh
            && s.cost_m >= y.processing_m
    );
    assert!(y.compute_gwh > 0. && y.drive_gwh > 0. && y.support_fx_m > 0.);
    assert!((y.compute_gwh / 1.15 * 1.3 / 1000. - y.cooling_mm3).abs() < 1e-6);
    assert!((y.ai_fx_m + y.robot_fx_m - y.system_finished_m - y.system_parts_m).abs() < 1e-6);
    assert!((y.machines_m - y.machines_fx_m - y.avoided_m).abs() < 1e-6);
}

#[test]
fn reject_impossible_network_inputs() {
    let mut p = crate::networks::Plan::default();
    p.pue = 0.7;
    assert!(p.validate().is_err());
    p.pue = 1.;
    p.resin_share = 1.1;
    assert!(p.validate().is_err());
    p.resin_share = 0.;
    p.travel.load = -1.;
    assert!(p.validate().is_err());
    p.travel.load = 0.;
    p.travel.road_injuries_per_million = Some(-1.);
    assert!(p.validate().is_err());
}

#[test]
fn visitor_packages_reconcile_and_flexible_dates_preserve_protected_routes() {
    let (_, base) = country().replay(REFERENCE).unwrap();
    let c = edited(|e| {
        e.portfolio.visitor_rescheduling = 0.25;
        e.portfolio.room_cost_change = 0.5;
    });
    let (score, run) = c.replay(REFERENCE).unwrap();
    assert_eq!(score, c.evaluate(REFERENCE));
    assert_eq!(run.visitor_routes.len(), YEARS * 9);
    assert!(
        run.visitor_routes
            .iter()
            .any(|r| r.build_fx_bn > 0. && r.build_local_iqd_m > 0.)
    );
    for (a, b) in base.visitor_routes.iter().zip(&run.visitor_routes) {
        assert_eq!(a.route, b.route);
        let movable = !matches!(b.route.as_str(), "Pilgrimage" | "Marsh ecology");
        assert_eq!(
            b.peak_demand_share,
            a.peak_demand_share * if movable { 0.75 } else { 1. }
        );
        assert!(
            b.peak_bookings <= b.peak_slots + 1e-6 && b.other_bookings <= b.off_peak_slots + 1e-6
        );
        assert_eq!(b.meals, b.guest_nights * 3.);
        assert_eq!(b.transfer_legs, b.trips * 2.);
        if a.room_starts > 1e-6 && b.room_starts > 1e-6 {
            assert!((b.rooms_bn / b.room_starts - 1.5 * a.rooms_bn / a.room_starts).abs() < 1e-12);
        }
        assert!(
            (b.sales_bn
                - b.lodging_bn
                - b.catering_bn
                - b.mobility_bn
                - b.experiences_bn
                - b.retail_bn)
                .abs()
                < 1e-9
        );
        assert!(
            (b.capital_bn - b.build_fx_bn - b.build_local_iqd_m / c.grid.economy.iqd_per_usd / 1e3)
                .abs()
                < 1e-9
        );
    }
    let mut g = c.grid.clone();
    g.economy.portfolio.visitor_rescheduling = 1.1;
    assert!(Country::open(&c.root, g.clone()).is_err());
    g.economy.portfolio.visitor_rescheduling = 0.;
    g.economy.portfolio.room_cost_change = -1.;
    assert!(Country::open(&c.root, g).is_err());
}

#[test]
fn diaspora_industries_face_the_same_national_accounts_and_learn_after_launch() {
    let study: crate::explore::Experiment =
        serde_json::from_str(include_str!("../experiments/horizons.json")).unwrap();
    assert_eq!(study.count().unwrap(), 65);
    let replay = |n| {
        let (id, g, _) = study.select(n).unwrap();
        let c = Country::open(Path::new("iraq"), g).unwrap();
        let (s, b) = c.replay(id).unwrap();
        assert_eq!(c.evaluate(id), s);
        b
    };
    let old = replay(6);
    let new = replay(22);
    let (id, mut g, _) = study.select(22).unwrap();
    assert_eq!(id, REFERENCE);
    for offer in &g.economy.portfolio.offers {
        let lookup = |b: &Ledger, year| {
            b.lines
                .iter()
                .find(|r| r.product == offer.name && r.year == year)
                .unwrap()
                .relative_cost
        };
        let y = offer.first_market_year;
        assert_eq!(lookup(&old, y), lookup(&new, y));
        assert!(lookup(&new, 2050) < lookup(&old, 2050));
        assert!(
            new.lines
                .iter()
                .filter(|r| r.product == offer.name && r.year < y)
                .all(|r| r.receipts_bn == 0.)
        );
    }
    g.economy.portfolio.offers[0].annual_cost_gain = 1.;
    assert!(Country::open(Path::new("iraq"), g).is_err());
}

#[test]
fn imported_goods_and_partner_reports_are_separate() {
    use crate::imports::*;
    let evidence: serde_json::Value =
        serde_json::from_str(include_str!("supply_evidence.json")).unwrap();
    let goods = evidence["goods"].as_array().unwrap();
    assert_eq!(goods.len(), 14);
    for (hs, usd) in ["8704", "8701", "8705", "8432", "8433"].iter().zip(FLEET) {
        let line = goods.iter().find(|v| v["hs"] == *hs).unwrap();
        assert_eq!(line["iraq"].as_f64().unwrap(), usd);
        assert_ne!(line["exports24"], line["iraq"]);
    }
    assert_eq!(cbi().iter().map(|s| s.cif_2025_m).sum::<u32>(), 84180);
    assert_eq!(
        evidence["cbi"][1]["fob"].as_f64().unwrap()
            + evidence["cbi"][1]["services"].as_f64().unwrap(),
        98439.
    );
    assert_eq!(goods[0]["units"], 199805);
    assert_eq!(goods[0]["iraq"], 3121801955u64);
}

#[test]
fn one_shop_cannot_satisfy_both_queues_with_the_same_capacity() {
    let order = crate::industry::Bids {
        machines: 8.,
        household: 6.,
        service: 3.,
        ..Default::default()
    };
    let (first, vehicles) = order.prioritise(20., 4., 0.5, true, 5.);
    assert_eq!(
        (first.household, first.machines, vehicles, first.total()),
        (6., 2., 2., 8.)
    );
    let (alternative, vehicles) = order.prioritise(8., 20., 0.5, false, 5.);
    assert_eq!(vehicles, 5.);
    assert!(alternative.household < 6. && alternative.total() <= 8.);
    let (off, vehicles) = order.prioritise(0., 20., 0.5, true, 5.);
    assert_eq!((off.total(), vehicles), (0., 0.));
    for bad in [-1., f64::NAN, f64::INFINITY] {
        let mut p = crate::imports::Preference {
            fleet_scale: bad,
            ..Default::default()
        };
        assert!(p.validate().is_err());
        p.fleet_scale = 1.;
        p.km_per_car = Some(bad);
        assert!(p.validate().is_err());
    }
}
#[test]
fn national_fleet_orders_are_paid_within_machinery_and_rail_requires_prior_service() {
    let study: crate::explore::Experiment =
        serde_json::from_str(include_str!("../experiments/local.json")).unwrap();
    let (id, g, _) = study.select(47).unwrap();
    let c = Country::open(Path::new("iraq"), g).unwrap();
    let (score, b) = c.replay(id).unwrap();
    assert_eq!(score, c.evaluate(id));
    let e = &c.grid.economy;
    assert!(e.make_local.resident_first);
    let r = crate::imports::report(&b, e).unwrap();
    let n = crate::networks::report(&b, &c).unwrap();
    assert_eq!(n.years.last().unwrap().cities, 139);
    assert!(r.balance[0].fleet_order_m > 0. && r.balance[0].fleet_local_m == 0.);
    assert!(r.balance[23].fleet_local_m > 0. && r.balance[23].car_orders_redirected > 0.);
    let mut prior = 0.;
    for (i, a) in r.balance.iter().enumerate() {
        let same = |x: f64, y: f64| (x - y).abs() < 1e-5;
        assert!(same(
            a.fleet_order_m,
            a.fleet_finished_fx_m
                + a.fleet_raw_fx_m
                + a.fleet_advanced_fx_m
                + a.fleet_domestic_iqd_bn * 1000. / e.iqd_per_usd
        ));
        assert!(same(
            a.fleet_local_m,
            a.trucks_m + a.tractors_m + a.special_m + a.implements_m + a.harvesting_m
        ));
        assert!(same(
            a.fleet_local_m,
            a.fleet_local_m.min(r.channels[i * 5 + 1].local_awards_m)
        ));
        assert!(a.car_orders_redirected <= prior / 150000. + 1e-6);
        prior = n.years[i].urban_m_km * 1e6 * e.networks.travel.load * e.networks.travel.road_share;
        assert!(same(
            a.trade_net_bn,
            b.years[i].oil_bn + b.years[i].exports_bn - b.years[i].imports_bn
        ));
    }
    let mut off = c.grid.clone();
    off.economy.networks.travel.load = 0.;
    off.economy.local_bids.machines = false;
    let rejected = Country::open(Path::new("iraq"), off).unwrap();
    let (_, b) = rejected.replay(id).unwrap();
    assert!(
        b.years
            .iter()
            .all(|y| y.car_redirect_bn == 0. && y.fleet_delivered_bn == 0.)
    );
    crate::imports::report(&b, &rejected.grid.economy).unwrap();
}

#[test]
fn international_trials_transfer_demand_instead_of_creating_it() {
    let original = country();
    let challenger = edited(|e| e.world.enabled = true);
    let budget = |c: &Country| {
        c.inputs
            .lines
            .iter()
            .map(|p| match p.source {
                crate::inputs::Source::Market { pool, .. } => pool,
                _ => 0.,
            })
            .sum::<f64>()
    };
    assert!((budget(original) - budget(&challenger)).abs() < 1e-9);
    let (_, book) = challenger.replay(REFERENCE).unwrap();
    let trial = crate::benchmarks::report(&challenger.grid.economy, &book).unwrap();
    assert_eq!(trial.len(), 144);
    assert!(trial.iter().all(|r| !r.eligible
        && r.receipts_usd == 0.
        && r.investment_usd == 0.
        && r.status == "Tests unverified"));
    for t in &trial {
        assert!(
            (t.direct_cents
                + t.operations_cents
                + t.capital_cents
                + t.shipping_cents
                + t.indirect_cents
                + t.markup_cents
                - t.bid_cents)
                .abs()
                < 1e-9
        );
    }
}

#[test]
fn automation_competes_against_moving_overseas_prices_and_blind_choice() {
    let run = |gain, run, blind| {
        let c = edited(|e| {
            e.world.enabled = true;
            e.world.assume_checks = true;
            e.world.rival_gain_pct = gain;
            e.world.run_pct = run;
            e.world
                .trials
                .iter_mut()
                .find(|v| v.hs == "330491")
                .unwrap()
                .automated
                .blind_pct = blind;
        });
        let (s, b) = c.replay(REFERENCE).unwrap();
        assert_eq!(s, c.evaluate(REFERENCE));
        let rows = crate::benchmarks::report(&c.grid.economy, &b).unwrap();
        for row in &rows {
            assert!(row.delivered_units <= row.installed_units + 1e-5);
            assert!(row.receipts_usd + 1e-4 >= row.repeat_usd);
            assert_eq!(row.documented_trial_usd + row.documented_repeat_usd, 0.);
            if row.receipts_usd > 0. {
                assert!(row.eligible && row.rival_cents > row.bid_cents);
                assert!(
                    rows.iter()
                        .any(|x| x.hs == row.hs && x.year + 2 <= row.year && x.investment_usd > 0.)
                );
            }
        }
        rows.into_iter()
            .filter(|r| r.year == 2050)
            .collect::<Vec<_>>()
    };
    let open = run(0., 80., 49.);
    let moving = run(1., 80., 49.);
    let idle = run(0., 45., 49.);
    let better = run(0., 80., 55.);
    let observations: Vec<serde_json::Value> =
        serde_json::from_str(include_str!("world_prices.json")).unwrap();
    for row in &open {
        let quantity: f64 = observations.iter().find(|r| r["hs"] == row.hs).unwrap()["leaders"]
            .as_array()
            .unwrap()
            .iter()
            .map(|v| v["quantity"].as_f64().unwrap())
            .sum();
        assert!(row.delivered_units <= quantity + 1e-5);
    }
    assert_eq!(open.iter().filter(|x| x.eligible).count(), 5);
    assert_eq!(moving.iter().filter(|x| x.eligible).count(), 1);
    assert!(
        open.iter()
            .zip(&idle)
            .all(|(a, b)| a.capital_cents < b.capital_cents)
    );
    let i = open.iter().position(|r| r.hs == "330491").unwrap();
    assert!(
        open[i].bid_cents < open[i].rival_cents && !open[i].preferred && open[i].receipts_usd == 0.
    );
    assert!(better[i].preferred && better[i].receipts_usd > 0.);
}

#[test]
fn reject_duplicate_or_incoherent_international_trials() {
    let mut grid = Grid::default();
    grid.economy.world.enabled = true;
    let invalid = |g: &Grid| Country::open(Path::new("iraq"), g.clone()).is_err();
    let mut bad = grid.clone();
    bad.economy
        .world
        .trials
        .push(grid.economy.world.trials[0].clone());
    assert!(invalid(&bad));
    grid.economy.world.trials[0].automated.yield_pct = 101.;
    assert!(invalid(&grid));
    grid.economy.world.trials[0].automated.yield_pct = 90.;
    grid.economy.world.rival_gain_pct = 100.;
    assert!(invalid(&grid));
    grid.economy.world.rival_gain_pct = 0.;
    grid.economy.world.trials[0].hs = "no record".into();
    assert!(invalid(&grid));
}

#[test]
fn resident_package_distinguishes_service_offsets_prices_and_physical_minima() {
    let c = country();
    let (_, b) = c.replay(REFERENCE).unwrap();
    let r = crate::progress::report(&b, &c.grid.economy).unwrap();
    for (i, row) in r.years.iter().enumerate() {
        assert!(
            (row.real_basket_iqd + row.real_choice_iqd + row.real_floor_topup_iqd
                - row.real_domestic_gap_iqd
                - row.real_basic_iqd)
                .abs()
                < 1e-5
        );
        assert!((row.real_basic_iqd + row.real_service_iqd - row.real_package_iqd).abs() < 1e-5);
        let y = &b.years[i];
        assert!(
            ((row.homes_required - y.adequate_homes_stock).max(0.) - y.housing_gap).abs() < 1e-5
        );
        let active = b
            .public_services
            .iter()
            .filter(|s| s.year == row.year && s.ordered > 0.)
            .count();
        assert_eq!(row.active_services, active);
        assert!(row.fulfilled_services <= active);
        if i > 0 {
            assert_eq!(
                row.active_services + row.paused_services,
                r.years[i - 1].active_services + row.new_services
            );
        }
    }
    let start = &r.years[0];
    let end = r.years.last().unwrap();
    assert!(end.real_choice_iqd < start.real_choice_iqd);
    assert!(end.real_service_iqd > start.real_service_iqd);
    assert!(end.real_floor_topup_iqd > 0.);
    assert!(end.real_package_iqd < start.real_package_iqd);
    assert!(r.years.iter().any(|r| r.new_services > 0));
}

#[test]
fn choice_index_moves_real_orders_through_the_national_settlement() {
    let c = edited(|e| e.index_choice = true);
    let (score, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(score, c.evaluate(REFERENCE));
    let e = &c.grid.economy;
    let report = crate::progress::report(&b, e).unwrap();
    for row in &report.years {
        assert!((row.real_choice_iqd - e.choice_iqd).abs() < 1e-6);
        assert!(
            (row.real_package_iqd + row.real_domestic_gap_iqd + 1e-6)
                >= b.basket_real_iqd + e.choice_iqd
        );
    }
    for s in &b.statements {
        let i = (s.year - 2027) * 12 + s.month - 1;
        assert_eq!(
            s.choice_iqd,
            e.nominal_choice(b.months[i as usize].retail_price)
        );
    }
    assert_ne!(
        b.months.last().unwrap().base_iqd,
        country()
            .replay(REFERENCE)
            .unwrap()
            .1
            .months
            .last()
            .unwrap()
            .base_iqd
    );
    assert!(
        b.months
            .iter()
            .all(|m| m.current_issue_m <= m.guarantee_due_m + 1e-6)
    );
}

#[test]
fn changed_household_size_reaches_current_housing_requirement() {
    let c = edited(|e| e.people_per_home = Some(4.5));
    let (_, b) = c.replay(REFERENCE).unwrap();
    let r = crate::progress::report(&b, &c.grid.economy).unwrap();
    for (i, y) in b.years.iter().enumerate() {
        let due =
            y.residents_m * 1e6 / crate::construction::size(&c.inputs, &c.grid.economy, i + 1);
        assert!((r.years[i].homes_required - due).abs() < 1e-5);
        assert!(((due - y.adequate_homes_stock).max(0.) - y.housing_gap).abs() < 1e-5);
    }
}

#[test]
fn decision_responses_replay_whole_country_and_keep_losing_outcomes_visible() {
    use crate::decisions::{Stress, Study, run};
    let c = country();
    for stress in [Stress::Selected, Stress::Combined] {
        let study = Study {
            stress,
            ..Default::default()
        };
        let result = run(&c.root, &c.grid, REFERENCE, &study).unwrap();
        let trials = result["trials"].as_array().unwrap();
        assert_eq!(trials.len(), 16);
        for (code, t) in trials.iter().enumerate() {
            assert_eq!(t["code"], code);
            let years = t["years"].as_array().unwrap();
            assert_eq!(years.len(), 24);
            let m = &t["measures"];
            assert_eq!(
                m["missed"],
                years
                    .iter()
                    .map(|y| y["basic_misses"].as_u64().unwrap())
                    .sum::<u64>()
            );
            assert_eq!(
                m["wider"],
                years
                    .iter()
                    .map(|y| y["wider_misses"].as_u64().unwrap())
                    .sum::<u64>()
            );
            assert!(!t["displaced_by"].as_array().unwrap().contains(&t["code"]));
            if stress == Stress::Combined {
                assert_eq!(m["emergency_m"], 0.);
                assert!(m["unfunded_inputs_m"].as_f64().unwrap() > 0.);
                assert!(t["first_miss"].is_string());
            }
        }
        let start = &trials[0]["measures"];
        if stress == Stress::Selected {
            assert_eq!(start["missed"], c.evaluate(REFERENCE).basic);
            let works = &trials[2]["measures"];
            assert!(
                works["homes_short_years"].as_f64().unwrap()
                    < start["homes_short_years"].as_f64().unwrap()
            );
            assert!(works["wider"].as_u64().unwrap() > start["wider"].as_u64().unwrap());
            assert_ne!(
                trials[0]["years"][23]["purchases_usd"],
                trials[8]["years"][23]["purchases_usd"]
            );
        } else {
            assert!(
                trials[1]["measures"]["missed"].as_u64().unwrap()
                    < start["missed"].as_u64().unwrap()
            );
        }
    }
}

#[test]
fn decision_dated_requirements_do_not_multiply_unrelated_orders() {
    use serde_json::json;
    let category = &country().inputs.basket.names[3];
    let rules=serde_json::from_value(json!({
        "standards":[{"category":category,"from":2028,"unit":"repair","monthly_units":1,"unit_usd":25,"source":"test threshold"}],
        "care_orders":{"2029":{"care_aids":{"unit":"aid returned","units":1000000,"source":"order reconciliation test"}}}
    })).unwrap();
    let c = edited(|e| e.response = Some(rules));
    let (score, b) = c.replay(REFERENCE).unwrap();
    assert_eq!(score, c.evaluate(REFERENCE));
    let d = &c.inputs.basket;
    assert_eq!(d.terms(&c.grid.economy, 2027, 3), (0., 0.));
    assert_eq!(d.terms(&c.grid.economy, 2028, 3), (1., 25.));
    let original = &country().inputs.basket;
    let request = |basket: &crate::residents::Basket, e| {
        basket.plan(
            1,
            e,
            crate::residents::Requirement {
                residents_m: b.years[1].residents_m,
                annual_usd: 1200.,
                direct_m: 0.,
                price: 1.,
            },
            basket.start,
            100.,
            0.,
        )
    };
    let a = request(original, &country().grid.economy);
    let z = request(d, &c.grid.economy);
    assert!(z.requested[3] > a.requested[3]);
    for i in 0..10 {
        if i != 3 {
            assert_eq!(z.requested[i], a.requested[i])
        }
    }
    assert!((z.due - a.due - (z.requested[3] - a.requested[3])).abs() < 1e-7);
    let order = b
        .public_services
        .iter()
        .find(|v| v.year == 2029 && v.activity == "care_aids")
        .unwrap();
    assert!((order.ordered - 1e6).abs() < 1e-6 && order.delivered <= 1e6 + 1e-6);
    for d in b.deliveries.iter().filter(|d| d.category == *category) {
        assert_eq!(d.required_units, (d.year >= 2028).then_some(1.));
    }
    let mut bad = c.grid.clone();
    bad.economy.response.as_mut().unwrap().standards[0].category = "new label".into();
    assert!(Country::open(&c.root, bad).is_err());
}
#[test]
fn decision_credit_is_dated_restricted_and_not_reused() {
    use crate::decisions::{Release, Rules};
    let line = Release {
        year: 2027,
        month: 1,
        equipment_m: 1.,
        essentials_m: 0.,
        reference: "one authorised draw".into(),
    };
    let r = Rules {
        releases: Some(vec![line.clone()]),
        ..Default::default()
    };
    assert_eq!(r.credit_for(2027, 1), Some((0.001, 0.)));
    assert_eq!(r.credit_for(2027, 2), Some((0., 0.)));
    for releases in [vec![], vec![line.clone()]] {
        let count = releases.len();
        let c = edited(|e| {
            e.response = Some(Rules {
                releases: Some(releases),
                ..Default::default()
            })
        });
        let (s, b) = c.replay(REFERENCE).unwrap();
        assert_eq!(c.evaluate(REFERENCE), s);
        assert!(b.months[0].equipment_draw_m <= count as f64 + 1e-6);
        assert!(b.months[1..].iter().all(|m| m.equipment_draw_m == 0.));
        assert!(b.months.iter().all(|m| m.essential_draw_m == 0.));
    }
    let mut bad = r;
    bad.releases.as_mut().unwrap().push(line);
    assert!(bad.validate(&country().inputs).is_err());
}
#[test]
fn decision_register_checks_delivery_time_shared_cash_and_area_completeness() {
    use crate::decisions::{Register, Stage};
    use serde_json::json;
    let c = country();
    let mut r:Register=serde_json::from_value(json!({
        "assets":[{"id":"x","area":c.areas[0].id,"year":2026,"month":1,"category":"housing","quantity":5,"unit":"homes","stage":"building","source":"stock check"}],
        "projects":[{"id":"p","asset_id":"x","owner":"Housing","purpose":"shelter","output":"connected","unit":"homes","required":5,"due":202801,"depends_on":[]}],
        "funding":[{"source_id":"f","reference":"receipt","purpose":"shelter","date":202712,"iqd_m":3,"usd_m":2}],
        "invoices":[{"id":"bill","project":"p","date":202712,"source_id":"f","local_capital_m":2,"local_running_m":1,"fx_capital_m":1,"fx_running_m":0,"principal_m":0.75,"interest_fees_m":0.25,"accepted":5,"receipt":"acceptance"}]
    })).unwrap();
    let mut open = r.assets[0].clone();
    open.year = 2028;
    open.stage = Stage::Operating;
    r.assets.insert(0, open);
    let status = |r: &Register| r.inspect(c).unwrap()["appraisal"]["projects"][0]["status"].clone();
    assert_eq!(status(&r), "Reported operating");
    r.assets[0].month = 2;
    assert_eq!(status(&r), "Check operation");
    r.assets[0].month = 1;
    r.funding[0].date = 202801;
    assert_eq!(status(&r), "Reconcile funding");
    r.funding[0].date = 202712;
    let mut duplicate = r.invoices[0].clone();
    duplicate.id = "second".into();
    r.invoices.push(duplicate);
    assert!(r.inspect(c).is_err());
    r.invoices[1].receipt = Some("another".into());
    assert_eq!(status(&r), "Reconcile funding");
    r.invoices.pop();
    r.projects[0].depends_on.push("p".into());
    assert!(r.inspect(c).is_err());
    r.projects[0].depends_on.clear();
    for a in &c.areas {
        r.outcomes.push(serde_json::from_value(json!({"year":2027,"area":a.id,"measure":"access","definition":"same day","eligible":10,"reached":9,"unknown":0,"source":"test"})).unwrap());
    }
    let checked = r.inspect(c).unwrap();
    assert_eq!(checked["stock"].as_array().unwrap().len(), 24);
    assert_eq!(checked["stock"][1]["quantity"], 5.);
    assert_eq!(checked["outcomes"][0]["national_pct"], 90.);
    r.outcomes[0].unknown = 1;
    assert!(r.inspect(c).unwrap()["outcomes"][0]["national_pct"].is_null());
    r.outcomes.remove(0);
    assert!(r.inspect(c).unwrap()["outcomes"][0]["national_pct"].is_null());
}

fn continuity_test() -> crate::decisions::Study {
    serde_json::from_value(serde_json::json!({
        "stress":"combined",
        "continuity":{"import_fallback":0.25,"works_from":2031,"works_share":0.5}
    }))
    .unwrap()
}

#[test]
fn continuity_keeps_the_counterfactual_and_the_household_right() {
    use crate::decisions::prepare;
    let c = country();
    let mut test = continuity_test();
    let base = prepare(&c.grid, &test, 0).unwrap();
    let before = &base.economy;
    for code in 0..16 {
        let plan = prepare(&c.grid, &test, code).unwrap();
        let e = &plan.economy;
        assert_eq!(e.oil_fraction, before.oil_fraction);
        assert_eq!(e.basic_monthly_usd, before.basic_monthly_usd);
        assert_eq!(e.equipment_financed, 0.);
        assert_eq!(e.essential_shortfall_financed, 0.);
        assert_eq!(
            e.import_fallback,
            if code & 1 == 0 {
                before.import_fallback
            } else {
                0.25
            }
        );
        assert_eq!(
            e.works_from,
            if code & 2 == 0 {
                before.works_from
            } else {
                2031
            }
        );
        assert_eq!(
            e.shortage_works_share,
            if code & 4 == 0 {
                before.shortage_works_share
            } else {
                0.5
            }
        );
        assert_eq!(
            e.fulfilled_works_share,
            if code & 4 == 0 {
                before.fulfilled_works_share
            } else {
                0.5
            }
        );
        assert_eq!(
            e.make_local.resident_first,
            before.make_local.resident_first ^ (code & 8 != 0)
        );
    }
    let model = Country::open(&c.root, prepare(&c.grid, &test, 15).unwrap()).unwrap();
    let (score, book) = model.replay(REFERENCE).unwrap();
    assert_eq!((score.basic, score.wider), (0, 279));
    assert_eq!(book.regions.len(), 18 * 288);
    assert!(book.months.iter().all(|m| m.bridge_draw_m == 0.));
    assert!(book.provision.iter().all(|p| p.missing_goods == 0));
    test.continuity.as_mut().unwrap().works_share = 1.01;
    assert!(prepare(&c.grid, &test, 0).is_err());
    test.continuity = None;
    assert_eq!(
        serde_json::to_value(base).unwrap(),
        serde_json::to_value(prepare(&c.grid, &test, 0).unwrap()).unwrap()
    );
}

#[test]
fn project_upkeep_cannot_spend_the_same_foreign_balance_twice() {
    let c = country();
    let mut test = continuity_test();
    test.continuity.as_mut().unwrap().domestic_inputs_share = Some(0.02);
    let g = crate::decisions::prepare(&c.grid, &test, 15).unwrap();
    let model = Country::open(&c.root, g).unwrap();
    let (score, book) = model.replay(REFERENCE).unwrap();
    assert_eq!(score.basic, 36);
    assert_eq!(score.basic, model.evaluate(REFERENCE).basic);
    assert!(book.months.iter().all(|m| m.reserves_m >= -1e-6));
    let firms = book.firms.iter().filter(|s| s.year == 2050);
    assert!(firms.clone().map(|s| s.deferred_upkeep).sum::<f64>() > 0.);
    let invoices = firms.map(|s| s.operating_fx).sum::<f64>();
    let paid = book
        .months
        .iter()
        .filter(|m| m.year == 2050)
        .map(|m| m.programme_operations_m)
        .sum::<f64>();
    assert!((paid - invoices).abs() < 1e-6);
}

#[test]
fn a_fully_local_basket_needs_no_residual_import_at_zero_fx() {
    let c = country();
    let mut test = continuity_test();
    test.continuity.as_mut().unwrap().no_new_buyers = true;
    let g = crate::decisions::prepare(&c.grid, &test, 15).unwrap();
    let (score, book) = Country::open(&c.root, g)
        .unwrap()
        .replay(REFERENCE)
        .unwrap();
    assert!(book.months.iter().any(|m| m.opening_fx_m.abs() < 1e-6));
    assert!(
        book.months
            .iter()
            .all(|m| m.basic == 1 && m.essential_gap_m == 0.)
    );
    assert_eq!((score.basic, score.wider), (0, 288));
}
