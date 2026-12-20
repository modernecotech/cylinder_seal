# Comparison catalogue

**Who this is for**

Researchers restoring earlier versions of the model. This catalogue preserves past assumptions, software and results.

**Start here**

[Restore the matching source and outputs](#restore-the-source-and-outputs) before running the historical checks. For current economic scenarios see the [public guide](../GUIDE.md).

[National research model](../national/) · [Research principles](../docs/economic-principles-and-development-plan.md) · [Evidence and limits](../STATUS.md)

| Identifier | Contents | Offline verification after restoration |
| --- | --- | --- |
| iraq-2050 | [Life and economy](2026-12-14/Iraq_2050_Life_and_Economy.html), [population](2026-12-14/Iraq_2050_Population.html) and [strategy](2026-12-14/Iraq_2050_National_Strategy.md). [CSV inputs and derived catalogues](../national/iraq/life/data/) | In `national/` run `python3 -B -m unittest test_life` for the [live comparison](../national/ECONOMY.md). The original interactive files are independent examples. |
| choices-154 | [Revised reader](2026-12-14/Cylinder_Seal_Iraq_National_Choices.html) and [economic design review](2026-12-14/Cylinder_Seal_National_Economic_Design_Review.md). Includes the original three allocations and four return rules. | `python3 -B scripts/check_review.py --choices` compares 85 fields in 3,850 rows and writes a mobile layout copy to `national/output/review/index.html`. |
| stress-78 | [First reader](2026-12-14/Cylinder_Seal_Iraq_National_Stress_Tests.html) | `python3 -B scripts/check_review.py` compares 25 fields in 1,950 rows. |
| development | Three-business and seven-business comparisons with a compulsory rail schedule | `python3 -B national development --check` |
| provision | Earlier service guarantees, the fixed-output firm and the Samawah workshop | In `national/` run `python3 -B -m provision --check`. |
| book | [Reviewed PDF](https://raw.githubusercontent.com/modernecotech/cylinder_seal/f4376925d6002bf2d4565d8aedbe00172aaae615/cylinder-seal-ebook.pdf), Markdown and illustrations in the pinned revision | Build the current edition with `python3 scripts/build_ebook.py` using Markdown, CairoSVG and WeasyPrint. Keep `national/output/book/` together with its revision file. |

[Earlier studies and commands](../national/STUDIES.md) use the restored revision. Historical checks confirm source or numeric agreement only. Both supplied HTML reports are preserved as review evidence. Their fixed price and trade credit assumptions differ from the live model.

## Iraq 2050

The supplied [open export experiment](2026-12-14/Cylinder_Seal_Iraq_2050.html) and [strategy](2026-12-14/Cylinder_Seal_Iraq_2050_Strategy.md) are independent of the historical release. The HTML contains the complete calculator and industry register. Run `node scripts/audit_2050.cjs` to exercise the embedded engine and [review the assumptions](../national/PURPOSE.md). No external model ZIP is needed.

## Restore the source and outputs

Once restored, use `python3 -B national archive MODULE [arguments]` from the root. For example, `python3 -B national archive provision --check` verifies the restored files before launching the original provision reader. Use `python3 -B national archive unittest` for historical snapshot tests. For a clean historical test environment install only the dependencies specified by that study. The full dependency list and translation checks are preserved in the reviewed CI workflow.

Generated reports live in the pinned revision. Old HTML addresses have small landing pages. For a direct reader, CSV, Parquet, JSON or PDF link replace the `main` component of the raw URL with the revision below. Existing downloaded readers continue to work. The original public path list is in the release manifest. Use the original checkout for historical publication commands and snapshot tests. Current development and provision builds write to `national/output/`. Their checks read verified release bytes, first from the restored directory, otherwise from local Git objects. The provision API also accepts in-memory settled rows.

The [decision paper](2026-12-14/Cylinder_Seal_National_Review_and_Cleanup.md), [inventory](2026-12-14/Cylinder_Seal_Cleanup_Inventory.csv) and [offline stress report](2026-12-14/Cylinder_Seal_Iraq_National_Stress_Tests.html) describe [f4376925](https://github.com/modernecotech/cylinder_seal/tree/f4376925d6002bf2d4565d8aedbe00172aaae615). They describe the original conditional economy, including the proposed railway. The CSV records recommendations. It is never executed as cleanup instructions.

This Git commit is the immutable source of all 992 paths, their modes, licences, translations, source receipts, scenarios, outputs and dependency pins. [The release list](2026-12-14/release.json) identifies 44 generated products with uncompressed sizes and SHA-256 checksums. The source bundle deliberately includes code and evidence together so archived runs never depend on the current engine. Obtain the commit first in a shallow clone with `git fetch origin f4376925d6002bf2d4565d8aedbe00172aaae615`.

From the repository root, use Python 3.13. These steps work offline once the Git objects are present.

```sh
python3 -B scripts/evidence.py bundle
python3 -B scripts/evidence.py restore
python3 -B scripts/evidence.py verify
python3 -B scripts/evidence.py release
python3 -B scripts/evidence.py map > .releases/dependencies.json
python3 -B scripts/check_review.py --jobs 2
cd .releases/f4376925d6002bf2d4565d8aedbe00172aaae615/national
python3 -B -m development --check
python3 -B -m provision --check
```

The tar and restored tree live under ignored `.releases/`. To transfer them, copy the tar, then use `restore --bundle PATH --target NEW_DIRECTORY` with this checkout. Restore requires a new directory and checks Git blob identities including the Android symlink. Open the restored HTML locally. Run earlier [study commands](../national/STUDIES.md) from the restored national directory with each study’s dependencies. The stress replay compares 25 fields for every year of every path within 0.000001 of the reported units.

The live map records Python imports, literal file references, templates, publication commands, CI and receipt inputs. Ambiguous names include all matches. Dynamic reads may be absent. Do not infer safe removal from zero links. The inventory distinguishes research controls from published tables, operational fixtures and candidate images. The [source register](../national/inputs/sources.json) distinguishes recorded and estimated evidence. Scenario choices and assumptions live with each study. Preserve comparison targets and fixtures separately from live calculation tests.

CI keeps the required Rust check and payment fixtures separate. Live contracts run on current source. Historical jobs use the reviewed revision. Documentation-only edits skip archive replay. Shared computation edits, manual runs, releases and weekly schedules select full replay. Edits to an individual study select its historical family and consumers. A historical success demonstrates reproducibility of that revision only.
