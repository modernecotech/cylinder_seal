use crate::{data, engine::*, graph::Network, places, search};
use parquet::arrow::arrow_reader::ParquetRecordBatchReaderBuilder;
use rayon::prelude::*;
use std::{fs, path::Path, sync::OnceLock};

fn country() -> &'static Country {
    static COUNTRY: OnceLock<Country> = OnceLock::new();
    COUNTRY.get_or_init(|| Country::open(Path::new("iraq"), Grid::default()).unwrap())
}
#[test]
fn all_areas_all_periods_no_sample() {
    let c = country();
    assert_eq!(c.areas.len(), 18);
    assert_eq!(c.areas.iter().map(|a| a.residents).sum::<f64>(), 46118793.);
    c.verify().unwrap();
    for i in 0..PATHS as u32 {
        let (s, p) = c.replay(REFERENCE - 31 + i).unwrap();
        assert_eq!(p.months.len(), 288);
        assert_eq!(p.years.len(), 24);
        assert_eq!(p.lines.len(), 24 * (60 + 9 + 6 + 6 + 39));
        assert!((p.years[23].residents_m - 71.928750).abs() < 1e-8);
        assert_eq!(s, c.evaluate(REFERENCE - 31 + i));
        for y in p.years {
            assert!((y.household_bn * 1000. / y.residents_m - y.purchases_per_person).abs() < 1e-6);
        }
    }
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
    // At the reference price both networks can serve everyone who applied.
    // Compare full uptake and the highest bid when the budget binds.
    let busy = (STRESSES - 1) * POLICIES + 511;
    assert!(c.evaluate(busy - 96).health_years_m < c.evaluate(busy).health_years_m);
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
    assert!(s.peak_arrears_bn > 0. && !s.feasible());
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
            e.basic_monthly_usd = 400.;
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
            && p.years[2].commissioned_mw > 0.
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
    assert_eq!(s.basic, 283);
    assert_eq!(b.months.iter().position(|m| m.basic == 0), Some(5));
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
        e.basic_monthly_usd = 500.;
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
        e.opening_fte_m = 0.;
        e.care_fte_m = 0.;
        e.optional_mix = Some([0., 0., 0., 0., 0., 1., 0., 0., 0., 0.]);
        e.basic_monthly_usd = 1.;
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
    assert_eq!(a.service_access, Some(0.));
    assert!(a.gap_iqd > 0.);
    assert!(
        b.regions
            .iter()
            .filter(|r| r.area != "Anbar")
            .all(|r| r.service_access.is_none())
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
    assert!(
        b.months[..24]
            .iter()
            .all(|m| m.family_orders_m == 0. && m.family_issue_m == 0.)
    );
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
