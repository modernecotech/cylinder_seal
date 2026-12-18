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
    assert_eq!(c.paths.iter().map(|p| p.years.len()).sum::<usize>(), 768);
    assert_eq!(
        c.paths
            .iter()
            .map(|p| p.funding[0].months.len())
            .sum::<usize>(),
        9216
    );
    assert_eq!(c.paths[31].basic, 0);
    assert_eq!(c.paths[31].gaps, 131);
    assert!((c.paths[31].purchases_bn - c.paths[30].purchases_bn - 0.05901).abs() < 1e-5);
    for y in &c.paths[31].years {
        assert!((y.household_bn * 1000. / y.residents_m - y.purchases_per_person).abs() < 1e-6);
    }
}
#[test]
fn cumulative_cash_currency_and_principal_balance() {
    for path in &country().paths {
        for loan in &path.funding {
            let mut cash = path.years[0].opening_fx_bn * 1e3;
            let mut debt = 0.;
            let mut issued = 0.;
            for m in &loan.months {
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
fn short_term_stress_fails_without_creating_extra_fx() {
    let c = country();
    let short = c.evaluate(REFERENCE + 2048, |_| {});
    assert!(!short.feasible() && short.min_fx_bn < 0.);
    let signed = c.evaluate(REFERENCE, |_| {});
    assert!(signed.feasible());
    assert_eq!(short.household_bn, signed.household_bn);
    assert_eq!(short.hdi, signed.hdi);
}
#[test]
fn service_assignment_stays_within_paid_places_and_every_month() {
    let c = country();
    for stress in [0, REF_STRESS, STRESSES - 1] {
        for policy in 0..POLICIES {
            let id = stress * POLICIES + policy;
            let choice = c.choice(id);
            c.evaluate(id, |r| {
                let y = &c.paths[choice.pathway as usize].years[(r.year - 2027) as usize];
                assert!(r.assigned_m <= y.budget_m + 1e-7 && r.logistics_m <= r.assigned_m + 1e-7);
                assert!(r.health_m <= y.health + 1e-7 && r.completed_m <= y.adults + 1e-7);
                assert!(r.adults_m + r.youth_m <= y.places * choice.shifts as f64 + 1e-7);
                assert!((r.paid_m - r.assigned_m - r.unassigned_m).abs() < 1e-7);
            });
        }
    }
}
#[test]
fn geographic_assignment_changes_cost_and_reach() {
    let c = country();
    assert!(c.plans.windows(2).all(|p| p[0].mean_km > p[1].mean_km));
    assert_eq!(c.plans[3].farthest_km, 0.);
    let one = c.evaluate(REFERENCE - 96, |_| {});
    let all = c.evaluate(REFERENCE, |_| {});
    assert_ne!(one.logistics_bn, all.logistics_bn);
    assert_ne!(one.health_years_m, all.health_years_m);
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
    fs::write(dir.path().join("annual.parquet"), b"broken").unwrap();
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
                    .map(|i| c.evaluate(i + REF_STRESS * POLICIES, |_| {}))
                    .collect::<Vec<_>>()
            })
    };
    assert_eq!(run(1), run(4));
}
#[test]
fn sql_reads_registered_tables_and_refuses_writes() {
    let root = &country().root;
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
