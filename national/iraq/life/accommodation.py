"""Interim housing. Only additional occupied domestic services can earn IQD."""

from collections import defaultdict
from math import fsum

from inputs.transition import require
from .catalogue import OPEN, N, check, residents
from .fieldwork import record, unique
from .markets import identity


def period(row):
    year = check(row["year"], "housing year", OPEN.year + 1, OPEN.year + N, integer=True)
    month = check(row["month"], "housing month", 1, 12, integer=True)
    return year, month


def placements(register):
    """Reduce a private register to national totals. Never export its identifiers."""
    record(register, "excluded handovers stays")
    require(all(isinstance(x, list) for x in register.values()), "expected housing registers")
    excluded, references = set(), set()
    for unit in register["excluded"]:
        unique(excluded, unit)
    permanent, reserved = {}, {}
    for row in register["handovers"]:
        record(row, "year month unit household")
        unit, family = identity(row["unit"]), identity(row["household"])
        require(family not in permanent and unit not in reserved and unit not in excluded,
                "duplicate permanent allocation")
        permanent[family] = period(row)
        reserved[unit] = family

    by_month = defaultdict(lambda: dict(lease=0, temporary=0, repair=0, iqd=0))
    repairs = defaultdict(set)
    addresses, families, districts = set(), set(), {}
    for row in register["stays"]:
        record(row, "year month unit household district receipt kind iqd verified consent safe "
                    "utilities additional unmet")
        date = year, month = period(row)
        unit, family, district = (identity(row[k]) for k in ("unit", "household", "district"))
        require(districts.setdefault(unit, district) == district, "address changed district")
        require((date, unit) not in addresses and (date, family) not in families, "duplicate placement")
        addresses.add((date, unit))
        families.add((date, family))
        unique(references, row["receipt"])
        require(all(row[k] is True for k in ("verified", "consent", "safe", "utilities", "additional", "unmet")),
                "unconfirmed placement")
        require(unit not in excluded and (family not in permanent or date < permanent[family]),
                "already accommodated")
        kind = row["kind"]
        require(kind in ("lease", "temporary", "repair"), "unknown housing service")
        iqd = check(row["iqd"], "monthly domestic invoice", 0, integer=True)
        if kind == "repair":
            # One paid repair, potentially many months of earlier occupancy.
            require(reserved.get(unit) == family and permanent[family] == (year, 12) and iqd == 0,
                    "repair needs its own December handover and no second invoice")
            repairs[year].add(unit)
        else:
            require(unit not in reserved and iqd > 0, "unavailable address or missing service invoice")
        by_month[date][kind] += 1
        by_month[date]["iqd"] += iqd
    return dict(by_month), {y: len(units) for y, units in repairs.items()}


def mutual_room(row):
    """Available opening cash, limited to old uncommitted circulating IQD."""
    if row["senior_unpaid_m"] > 1e-7 or row.get("bridge_principal_arrears_m", 0) > 1e-7:
        return 0
    cash = (row["producer_available_m"] - row["producer_reserve_m"]
            - row["renewal_reserve_m"] - row.get("bridge_debt_m", 0))
    circulating = (row["issue_open_m"] - row["tracked_open_m"] - row["public_retired_m"]
                   - row["tracked_wages_m"] - row["family_retired_m"] - row.get("wallet_due_m", 0))
    return max(0, min(cash, circulating) - row["retained_release_m"])


class Accommodation:
    def __init__(self, rule):
        self.rule = rule
        self.documented = isinstance(rule, dict) and "register" in rule
        if self.documented:
            record(rule, "register")
            self.book, self.repairs = placements(rule["register"])
        else:
            record(rule, "places rent_iqd phased_repairs mutual")
            require(type(rule["mutual"]) is bool, "invalid funding choice")
            if rule["places"] is not None:
                check(rule["places"], "available places", 0, integer=True)
            require(check(rule["rent_iqd"], "real monthly rent", 0) > 0
                    and type(rule["phased_repairs"]) is bool, "invalid housing sensitivity")

    def match(self, date, gap, ready, price):
        """Private records and hypothetical availability never share a run."""
        year, month = date
        if self.documented:
            require(self.repairs.get(year, 0) <= ready, "early access exceeds funded repairs")
            r = self.book.get(date, {})
            leases, temporary, repairs = (r.get(k, 0) for k in ("lease", "temporary", "repair"))
            iqd = r.get("iqd", 0)
        else:
            early = round(ready * month / 12) if month < 12 and self.rule["phased_repairs"] else 0
            repairs = min(gap, early)
            places = self.rule["places"]
            leases = gap - repairs if places is None else min(gap - repairs, places)
            temporary = 0
            iqd = leases * self.rule["rent_iqd"] * price
        unmet = gap - repairs - temporary - leases
        require(unmet >= 0, "placements exceed housing gap")
        return dict(interim_gap=gap, early_repairs=repairs, interim_leases=leases,
                    temporary_stays=temporary, interim_unmet=unmet, interim_iqd=iqd,
                    interim_documented=self.documented)

    def settle(self, book, month, other, price, pay, row):
        """Pay after delivery. Existing annual handovers stay at their original date."""
        t, sites = book.t, book.sites
        gap = book.years[-1][0]["remaining_gap"]
        if month == 12:
            # December has all twelve paid expansion and renewal invoices.
            budget = fsum(m["other_investment_m"] for m, _ in book.months) + other
            coverage = min(1, budget / (12 * book.upkeep)) if book.upkeep else 1
            closing = sites.closing_stock(t, coverage)
            gap = max(0, residents(book.p, t)["households_m"] * 1e6 - closing)
        data = self.match((OPEN.year+t, month), round(gap), round(sites.queue["repairs", t]), price)
        paid = data["interim_iqd"] / (book.data.fx * 1e6)
        reused = min(paid, mutual_room(row)) if self.rule.get("mutual") else 0
        issued = paid - reused
        pay("interim housing contribution", "firms", "housing service", reused)
        pay("interim housing issue", "IQD issuer", "housing service", issued)
        pay("occupied housing", "housing service", "firms", paid)
        book.issuer.stock += issued
        row.update(data, interim_issue_m=issued, interim_reused_m=reused,
                   interim_paid_m=paid, interim_use_m=paid/price,
                   issue_stock_m=book.issuer.stock, total_issue_m=row["issued_m"] + issued)
        return paid / price
