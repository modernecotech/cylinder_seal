# National comparison data

These files pin the national study at 2638cf1. They are inputs to verification only. The Rust model, WebAssembly and browser catalogue do not read these files during a simulation.

* `annual.csv` contains twelve measurements for each of 32 policy configurations and 24 years. All use the study’s original equipment terms and service allocation. The five switches in increasing bit order select workshop processing, local supplier support, managed AI and robotics, visitor expansion and the higher mature resident share. The underlying solver run was checked separately against both published workshop cases.
* `tables.json` describes all 51 original ledgers from the shared-terminal reference plan. An empty ledger still has a named place in the contract. The inventory is a minimum structural test. It cannot establish economic equivalence on its own.
* `columns.json` holds SHA-256 fingerprints for the 2,466 columns of the 51 reference tables. The [comparison code](../../web/ledger-contract.mjs) preserves row order and distinguishes null, missing and zero. It rounds finite values to nine significant digits and treats absolute values below 1e-7 as zero. A table must have the right records, fields and contents to clear the check.
* `personal-fx.csv` checks the full public personal FX ledger over 288 months. The public register is empty, so no individual histories are included.
* `domestic-inputs.csv` and `domestic-expected.csv` test the calculation of domestic balances and the next year's family orders from actual entries of the pinned model run. All 288 monthly calculations are checked independently of the integrated comparison.
* `monthly.csv` supplies the national cash-flow inputs and corresponding outputs for component tests. These tests isolate retail price adjustments, private FX, transition insurance and credit servicing. Agreement when given the same inputs can coexist with differences in the integrated run.

The national source fingerprint for the recorded run, including the extraction adapter, is `57fb85fdaaf84031d24adce4160a3d7150ee03cd7f3a440f4fd6e235e03e4289`. Full projected outputs stay outside the application. Compare against [the repository’s published annual cases](../../../docs/data/iraq-transit-work-annual.csv) before updating the contract.
