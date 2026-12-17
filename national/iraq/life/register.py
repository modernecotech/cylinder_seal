"""Private, one-for-one reconciliation inside the national handover.

Only explicit entries may identify a resident. The uncovered remainder is
always national and never inferred from the distribution of linked records.
"""

from collections import Counter, defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import check


def fields(row, names):
    require(isinstance(row, dict) and row.keys() == set(names.split()), "expected " + names)


def reference(value):
    require(
        isinstance(value, str) and value.strip() == value and value and value.isprintable(),
        "missing private reference",
    )
    return value


CALENDAR = [f"{year}-{month:02d}" for year in range(2027, 2051) for month in range(1, 13)]


def decisions(rule):
    """Match signed review references to the actual filing and outcome in a private replay."""
    records = rule["appeal_decisions"]
    require(isinstance(records, list), "appeal decisions must be an array")
    resolved = {}
    for person in rule["register"]:
        filing = None
        for r in person["months"]:
            if r["appeal"] == "filed":
                filing = filing or r["source"]
            elif r["appeal"] in ("upheld", "denied"):
                require(filing, "unlinked appeal decision")
                resolved[r["source"]] = (filing, r["appeal"], person["resident_id"])
                filing = None
            else:
                require(filing is None, "missing appeal outcome")

    seen = {r["source"] for person in rule["register"] for r in person["months"]}
    for d in records:
        fields(
            d,
            "resident_id filing_source outcome_source outcome reviewer reason decision_ref correction_ref",
        )
        for k in ("reviewer", "reason", "decision_ref", "outcome_source"):
            reference(d[k])
        require(d["decision_ref"] not in seen, "duplicate decision evidence")
        seen.add(d["decision_ref"])
        require(
            resolved.pop(d["outcome_source"], None)
            == (d["filing_source"], d["outcome"], d["resident_id"]),
            "appeal trail mismatch",
        )
        if d["outcome"] == "upheld":
            require(
                reference(d["correction_ref"]) not in seen,
                "duplicate correction evidence",
            )
            seen.add(d["correction_ref"])
        else:
            require(d["correction_ref"] is None, "correction without upheld appeal")
    require(not resolved, "missing decision evidence")
    return records


class Register:
    """Ledger of linked receipts and payments within aggregate control totals."""

    def __init__(self, rule):
        self.rule = rule
        self.entries = defaultdict(list)
        self.history = []
        self.ends = {}
        self.last = {}
        self.providers = {}
        require(
            isinstance(rule["register"], list) and isinstance(rule["providers"], list),
            "resident and provider registers",
        )
        for contract in rule["providers"]:
            fields(contract, "provider month places cost_iqd")
            key = reference(contract["provider"]), reference(contract["month"])
            require(key[1] in CALENDAR and key not in self.providers, "provider month")
            check(contract["places"], "contracted places", 1, integer=True)
            check(contract["cost_iqd"], "contracted fee")
            self.providers[key] = contract
        ids, sources = set(), set()
        self.opening_m = 0
        for person in rule["register"]:
            fields(person, "resident_id area group opening_iqd opening_usd months")
            uid = reference(person["resident_id"])
            require(uid not in ids, "duplicate resident")
            ids.add(uid)
            reference(person["area"])
            reference(person["group"])
            check(person["opening_iqd"], "opening IQD")
            check(person["opening_usd"], "opening USD")
            months = person["months"]
            require(isinstance(months, list) and months, "missing monthly receipts")
            require(
                not person["opening_usd"]
                or (isinstance(months[0], dict) and months[0].get("month") == CALENDAR[0]),
                "unreconciled later opening USD",
            )
            self.opening_m += person["opening_usd"] / 1e6
            prior = None
            for r in months:
                fields(
                    r,
                    "month source employer task hours earnings_iqd choice notice appeal provider completed foreign_wage_usd remittance_usd spent_usd sale_usd spent_iqd",
                )
                require(
                    r["month"] in CALENDAR
                    and (prior is None or CALENDAR.index(r["month"]) == prior + 1),
                    "non-contiguous resident records",
                )
                prior = CALENDAR.index(r["month"])
                ref = reference(r["source"])
                require(ref not in sources, "duplicate payment source")
                sources.add(ref)
                for k in (
                    "hours",
                    "earnings_iqd",
                    "foreign_wage_usd",
                    "remittance_usd",
                    "spent_usd",
                    "sale_usd",
                    "spent_iqd",
                ):
                    check(r[k], k)
                for k in ("notice", "employer", "task", "provider"):
                    if r[k] is not None:
                        reference(r[k])
                if r["hours"] or r["earnings_iqd"] or r["notice"]:
                    require(r["employer"] and r["task"], "missing job")
                require(
                    r["choice"]
                    in ("unchanged", "voluntary", "reduced", "displaced", "transferred", "learning"),
                    "worker decision",
                )
                require(r["appeal"] in ("none", "filed", "upheld", "denied"), "appeal status")
                require(
                    type(r["completed"]) is bool and (not r["completed"] or r["provider"]),
                    "completion evidence",
                )
                require((r["choice"] == "learning") == bool(r["provider"]), "learning provider")
                self.entries[r["month"]].append((person, r))
            self.ends[uid] = months[-1]["month"]
        self.decisions = decisions(rule) if "appeal_decisions" in rule else []

    def prepare(self, date, work, p, areas, statements, rate):
        unit = rate * 1e6
        locations = {a["area"]: a for a in areas}
        groups = {s["group"]: s for s in statements}
        seats, totals, regions = Counter(), defaultdict(Counter), Counter()
        self.pending = []
        fees = 0
        for person, r in self.entries[date]:
            uid = person["resident_id"]
            group, area = person["group"], person["area"]
            require(group in groups and area in locations, "unknown household or governorate")
            prev = self.last.get(uid)
            loc = locations[area]
            opening = prev["closing_usd"] if prev else person["opening_usd"]
            balance = prev["closing_iqd"] if prev else person["opening_iqd"]
            usd = opening + r["foreign_wage_usd"] + r["remittance_usd"] - r["spent_usd"]
            require(usd >= r["sale_usd"], "sale or spending exceeds holder FX")
            # A claim requires an earlier paid job with a notice recorded
            # before the involuntary reduction. Preserve the original reference.
            protected = r["choice"] in ("reduced", "displaced", "learning", "transferred")
            base = baseline = lost_hours = 0
            notice = None
            if protected:
                require(prev and (prev["notice"] or prev["claim_ref"]), "no advance notice")
                if prev["claim_ref"]:
                    base, baseline, before, notice = (
                        prev[k]
                        for k in ("protected_real", "prior_provision", "prior_hours", "claim_ref")
                    )
                else:
                    require(prev["earnings_iqd"] > 0 and prev["hours"] > 0, "missing prior payroll")
                    base = prev["earnings_iqd"] / prev["price"]
                    before = prev["hours"]
                    baseline = prev["provision"]
                    notice = prev["notice"]
                require(
                    r["choice"] == "transferred" or r["employer"] == prev["employer"],
                    "unrecorded transfer",
                )
                require(
                    r["choice"] != "displaced" or (not r["hours"] and not r["earnings_iqd"]),
                    "displaced payroll",
                )
                lost_hours = max(0, before - r["hours"])
                require(r["choice"] != "reduced" or lost_hours > 0, "no hours reduction")
            else:
                before = 0
            pending = prev and prev["appeal"] == "filed"
            require(
                (not pending or r["appeal"] != "none")
                and (r["appeal"] not in ("upheld", "denied") or pending),
                "unlinked appeal decision",
            )
            require(r["appeal"] != "filed" or protected, "no disputed claim")
            loss = max(0, base * loc["local_price"] - r["earnings_iqd"])
            improvement = max(0, loc["delivered_real_iqd"] - baseline) * loc["local_price"]
            claim = min(
                loss,
                max(
                    loc["gap_iqd"],
                    loss * self.rule["replacement_rate"] - self.rule["taper"] * improvement,
                ),
            )
            # An appeal records a review of the assessed amount. No extra
            # payment follows from a status label without a corrected record.
            if r["provider"]:
                key = r["provider"], date
                seats[key] += 1
                require(
                    key in self.providers and seats[key] <= self.providers[key]["places"],
                    "unfunded learning place",
                )
                fees += self.providers[key]["cost_iqd"]
            regions[area] += 1
            totals[group].update(
                people=1,
                opening_iqd=balance,
                ordinary_spent_iqd=r["spent_iqd"],
                earnings=r["earnings_iqd"],
            )
            require(
                r["spent_iqd"] <= balance + r["earnings_iqd"] + p["dividend_iqd"],
                "IQD spending exceeds settled income",
            )
            self.pending.append(
                dict(
                    resident_id=uid,
                    group=group,
                    area=area,
                    **r,
                    claim_ref=notice,
                    prior_hours=before,
                    lost_hours=lost_hours,
                    protected_real=base,
                    prior_provision=baseline,
                    price=loc["local_price"],
                    provision=loc["delivered_real_iqd"],
                    loss_iqd=loss,
                    due_iqd=claim,
                    opening_claim_iqd=prev["outstanding_iqd"] if prev else 0,
                    opening_usd=opening,
                    opening_iqd=balance,
                    base_iqd=p["base_iqd"],
                    dividend_iqd=p["dividend_iqd"],
                )
            )
        for area, count in regions.items():
            require(count <= locations[area]["people"], "regional register exceeds population")
        for g, t in totals.items():
            s = groups[g]
            require(t["people"] <= s["people"], "register exceeds population")
            require(
                t["earnings"] <= s["private_pay_iqd"] * s["people"] + 0.01,
                "linked earnings exceed private household payroll",
            )
            for k in ("opening_iqd", "ordinary_spent_iqd"):
                require(t[k] <= s[k] * s["people"] + 0.01, "linked " + k + " exceeds household accounts")
            require(
                t["earnings"] <= s["other_income_iqd"] * s["people"] + 0.01, "payroll exceeds receipts"
            )

        def total(k):
            return fsum(r[k] for r in self.pending)

        require(
            total("hours") <= work["private_paid_fte"] * work["full_time_month_h"] + 1e-6
            and total("earnings_iqd") <= work["private_pay_m"] * unit,
            "private payroll control",
        )
        require(
            total("lost_hours") <= work["exposed_fte"] * work["full_time_month_h"] + 1e-6
            and total("loss_iqd") <= work["insured_real_m"] * p["national_price"] * unit,
            "loss exceeds national exposure",
        )
        return dict(
            count=len(self.pending),
            places=sum(seats.values()),
            completed=int(total("completed")),
            fees_m=fees / unit,
            loss_m=total("loss_iqd") / unit,
            due_m=total("due_iqd") / unit,
            **{k: total(k + "_usd") / 1e6 for k in ("spent", "sale", "foreign_wage", "remittance")},
        )

    def check_balances(self, statements):
        closing = Counter()
        for r in self.pending:
            closing[r["group"]] += r["closing_iqd"]
            if r["month"] == self.ends[r["resident_id"]] and r["month"] != CALENDAR[-1]:
                require(
                    r["outstanding_iqd"] < 0.01 and r["appeal"] != "filed",
                    "resident history ends with unresolved claim",
                )
        for s in statements:
            require(
                closing[s["group"]] <= s["closing_iqd"] * s["people"] + 0.01,
                "linked IQD exceeds closing wallet",
            )

    def close(self, fund, due, prior, fx, rate):
        fill = fx["sold_usd_m"] / fx["requested_usd_m"] if fx["requested_usd_m"] else 0
        old = fund["prior_paid_m"] / prior if prior else 0
        current = (fund["paid_m"] - fund["prior_paid_m"]) / due if due else 0
        credits = Counter()
        for r in self.pending:
            sold = r["sale_usd"] * fill
            paid = r["opening_claim_iqd"] * old + r["due_iqd"] * current
            r.update(
                sold_usd=sold,
                converted_iqd=sold * rate,
                bridge_iqd=paid,
                outstanding_iqd=r["opening_claim_iqd"] + r["due_iqd"] - paid,
                closing_usd=r["opening_usd"]
                + r["foreign_wage_usd"]
                + r["remittance_usd"]
                - r["spent_usd"]
                - sold,
                closing_iqd=r["opening_iqd"]
                + r["earnings_iqd"]
                + r["dividend_iqd"]
                - r["spent_iqd"]
                + paid
                + sold * rate,
            )
            self.last[r["resident_id"]] = r
            credits[r["group"]] += (paid + sold * rate) / (rate * 1e6)
            self.history.append(r)
        return credits, fsum(r["bridge_iqd"] for r in self.pending) / (rate * 1e6)
