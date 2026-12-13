"""Integrate the order book with technical capacity, household choices and cash."""

import json
from math import fsum
from engine.technology.integration import simulate, take
from engine.contracts.living import LABOUR, _adjustment, _affordable
from inputs.transition import require
from engine.social.economy import GROUPS, WEIGHTS, distribute, mean
from transition import tasks
from transition.config import configuration, environment
from transition.pinned.settlement import allocation, rollforward


class Economy:
    def __init__(self, p, core, cfg):
        self.p, self.core, self.cfg = p, core, cfg
        self.stock = tasks.opening()
        self.outstanding = self.reserve = 0.0
        self.at_risk = []
        self.bridge = 0.0
        self.history = {"unrecovered_m": [], "bridge_balance_m": [], "reserve_m": []}

    def order(self, env, a, core, state, rows, limit, programme):
        """Existing debt, pilots and public orders first. Reserve scarce inputs once."""
        p = self.p

        def total(k):
            return fsum(r[k] for r in rows.values())

        base = a["base"]
        # The default uses only pre-programme firm energy. In the alternative,
        # extend the same allocation share to actual new deliveries available
        # every month after existing reservations. Earlier bids are settled.
        self.old_pool = a["general_gwh"] * core["power_share"]
        self.access_credit = programme.p["interruption"]
        firm_after = max(
            0.0, 12 * min(m["served_gwh"] - m["reserved_gwh"] for m in a["months"])
        )
        added = min(
            12 * min(m["delivered_gwh"] for m in a["months"]),
            max(0.0, firm_after - a["general_gwh"]),
        )
        a["general_gwh"] += added * p["new_supply_share"]
        self.extra_pool = added * p["new_supply_share"] * core["power_share"]
        self.paid = base["employment"] * p["year_hours"]
        demand = {k: total(k + "_h") for k in ("training", "operating", "build")}
        demand["service"] = total("service_m") * 0.55e6 / env.wage / a["cost"]
        demand["background"] = max(0, self.paid - a["workshop"])
        idle = (
            a["unemployment"] * 1200 * core["capacity"]
            + sum(state["previous_care"].values()) * 0.035
        )
        left = {
            "cash_m": min(
                p["automation_m"],
                max(
                    0.0,
                    limit
                    + min(0, state["treasury"])
                    - total("spend_m")
                    + total("draw_m"),
                ),
            ),
            "fx_m": max(
                0.0,
                a["fx_room"]
                + state["external"]
                + total("draw_m")
                - total("input_m")
                - total("loan_service_m"),
            ),
            "hours": max(
                0.0, idle - sum(demand[k] for k in demand if k != "background")
            ),
            "gwh": max(
                0.0, a["general_gwh"] * core["power_share"] - total("process_gwh")
            ),
            "mm3": max(
                0.0, a["nonfarm_mm3"] * core["water_share"] - total("process_mm3")
            ),
        }
        # Existing machines continue to operate during an order pause.
        # A ramp changes the eligible share before ordering, never the
        # performance of an attempted task or the availability of parts.
        self.ramp = min(1.0, (a["year"] - 2026) / p["phase_years"])
        self.paused = programme.w["parts"] < p["parts_min"]
        terms = self.cfg
        if self.paused or self.ramp < 1:
            terms = {
                k: spec
                | {
                    "potential": spec["potential"] * self.ramp,
                    "adoption": 0.0 if self.paused else spec["adoption"],
                }
                for k, spec in self.cfg.items()
            }
        work = self.work = tasks.step(
            self.stock,
            terms,
            programme.w | {"kwh": programme.bids[-1]["tariff"]},
            left,
            demand,
            env.wage,
        )
        take(left, work)
        # Deposit only from settled appropriation left after all orders.
        # The independent escrow is domestic saving, never a second investment.
        unused = (
            limit
            + min(0, state["treasury"])
            - total("spend_m")
            + total("draw_m")
            - work["upkeep_m"]
            - work["capital_m"]
        )
        self.deposit = (
            min(p["bridge_m"], max(0.0, unused)) if a["year"] == 2027 else 0.0
        )
        self.demand = demand
        self.extra = work["rates"]["service"] * p["output_share"]
        # Redeploy part of released service time to more visits. Additional visits
        # require utility dispatch, even where no extra cash wage is necessary.
        core["efficiency"] *= 1 + self.extra
        for place in env.locations:
            r = rows[place["id"]]
            w = place["share"]
            r["support_h"] = work["hours"] * w
            r["operating_h"] += r["support_h"]
            for field in (
                "capital_m",
                "upkeep_m",
                "input_m",
                "renewal_m",
                "next_upkeep_m",
                "deferred_m",
            ):
                r[field] += work[field] * w
            r["spend_m"] += (work["capital_m"] + work["upkeep_m"]) * w
            r["bridge_deposit_m"] = self.deposit * w
            r["spend_m"] += r["bridge_deposit_m"]
            r["process_gwh"] += work["gwh"] * w
            r["process_mm3"] += work["mm3"] * w
            r["digital_gwh"] += r["service_m"] * 0.06 / a["cost"] * self.extra
            r["extra_water"] = r["service_m"] * 0.012 / a["cost"] * self.extra

    def released(self, r):
        rates = self.work["rates"]
        return fsum(
            [
                r["service_h"] * (rates["service"] - self.extra),
                (r["operating_h"] - r["support_h"]) * rates["operating"],
                r["training_h"] * rates["training"],
                r["build_h"] * rates["build"],
            ]
        )

    def allocate(self, env, a, rows, cancelled, served):
        """Settle concession receipts before sharing. All balances are USD millions."""
        p = self.p
        work = self.work
        rate = work["rates"]["background"]
        diverted = fsum(r["diverted_gwh"] for r in rows.values())
        reused = max(0.0, diverted - self.old_pool) if self.extra_pool else 0.0
        require(reused <= self.extra_pool + 1e-6, "new supply overdraw")
        if reused:
            # Network reliability already deducts local diversions in settlement.
            # Also remove these units from the inherited access improvement.
            before = env.years[a["year"] - 2027]
            delivered = fsum(m["delivered_gwh"] for m in a["months"])
            a["inherited"] = min(
                1,
                before["inherited"]
                + self.access_credit
                * ((delivered - reused) / a["base"]["load"] + a["wet"] - before["wet"]),
            )
        # A cancelled job cannot also be automated. Keep the committed workshop out.
        losses = (
            cancelled * env.legacy_h
            + fsum(r["productive_loss_m"] for r in rows.values()) * 0.35e6 / env.wage
        )
        require(losses <= self.paid + 1e-5, "displaced hours exceed inherited work")
        self.background = max(0, self.demand["background"] - losses)
        self.cut = self.background * rate
        self.realised_rate = (
            self.cut / (self.paid - losses) if self.paid > losses else 0
        )
        prior = sum(m["salary_m"] + m["pensions_m"] for m in a["months"])
        # Protected public payroll is maintained even when duties shrink.
        vulnerable = (
            max(0, a["base_m"] - prior - losses * env.wage / 1e6) * p["earnings_share"]
        )
        income = vulnerable * self.cut / self.paid
        self.income = income
        self.keep = 1 - self.core["withholding"]
        payroll = (
            fsum(r["automation_h"] for r in rows.values()) * env.wage / 1e6 * self.keep
        )
        source = income + payroll
        self.at_risk.append(source)
        protected = min(self.at_risk[-(p["overlap"] + 1) :])
        request = (source - protected) * p["replacement"]
        # The public purse advances orders. Recover invoices once, oldest first.
        cost = work["capital_m"] + work["upkeep_m"]
        due = self.outstanding + cost
        opening = self.reserve
        released = min(opening, due)
        # Draw only from previously settled cash, up to the shortfall if
        # capital were recovered first. Unused money returns to the Treasury.
        opening_bridge = self.bridge
        capital_cash = max(0.0, source - (due - released)) * (1 - p["tax"])
        draw = min(opening_bridge, max(0.0, request - capital_cash))
        remaining = request - draw
        returned = (
            opening_bridge - draw if a["year"] == 2027 + p["bridge_years"] else 0.0
        )
        self.bridge = opening_bridge - draw - returned + self.deposit
        fee_ceiling = source
        if p["protect_first"] and remaining and p["tax"] < 1:
            # Operations always come first. The Treasury can postpone capital
            # recovery to cover earned compensation first, never borrow a dividend.
            current = max(0.0, work["upkeep_m"] - released)
            fee_ceiling = min(source, max(current, source - remaining / (1 - p["tax"])))
        fee = min(fee_ceiling, due - released)
        self.outstanding = max(0.0, due - released - fee)
        after = source - fee
        tax = after * p["tax"]
        cash = after - tax
        current_pay = min(remaining, cash)
        compensation = min(request, current_pay + draw)
        cash -= current_pay
        provision = min(
            cash * p["reinvest"], max(0.0, work["renewal_m"] - opening + released)
        )
        self.reserve = opening - released + provision
        cash -= provision
        # No new distributions out of unpaid maintenance. Retain any excess.
        distressed = (
            work["deferred_m"] > 1e-7
            or sum(r["overdue_m"] for r in rows.values()) > 1e-7
        )
        held = cash if (distressed and p["hold"]) or self.outstanding > 1e-7 else 0.0
        if not distressed and opening - released > work["renewal_m"]:
            # Excess precautionary balances leave only when operations have resumed.
            recovery = opening - released - work["renewal_m"]
            self.reserve -= recovery
            cash += recovery
        else:
            recovery = 0.0
        self.reserve += held
        cash -= held
        rebate = cash * p["price_share"]
        net = cash - rebate
        # Prepaid essential bills are limited by delivered services and basket costs.
        cover = min(
            net * p["universal"],
            served * self.demand["service"] * env.wage * a["cost"] / 1e6 / 0.55,
            a["adult_m"] * self.core["basket"] * 0.25,
        )
        unused = net * p["universal"] - cover
        self.balance = dict(
            compensation_m=compensation,
            rebate_m=rebate,
            profit_m=net * p["private"],
            cooperative_m=net * p["local"],
            benefit_m=cover,
            dividend_m=net * p["mutual"] + unused,
        )
        self.duty = tax + released + fee + returned
        allocation(
            {
                "reserve": opening,
                "freed_payroll": source,
                "opening_bridge": opening_bridge,
                "deposit": self.deposit,
            },
            self.balance
            | {"reserve": self.reserve, "treasury": self.duty, "bridge": self.bridge},
        )
        self.stats = dict(
            self.balance,
            price_pct=100 * rebate / (a["adult_m"] * self.core["basket"]),
            reserve_m=self.reserve,
            reserve_start_m=opening,
            reserve_used_m=released,
            reserve_return_m=recovery,
            reserve_add_m=held + provision,
            automation_tax_m=tax,
            fee_m=fee,
            unrecovered_m=self.outstanding,
            lost_income_m=source,
            private_lost_m=income,
            contract_saving_m=payroll,
            compensation_gap_m=request - compensation,
            held_m=held,
            task_deferred_m=work["deferred_m"],
            old_power_pool_gwh=self.old_pool,
            new_power_pool_gwh=self.extra_pool,
            new_power_used_gwh=reused,
            protection_target_m=request,
            orders_paused=int(self.paused),
            rollout_pct=100 * self.ramp,
            bridge_opening_m=opening_bridge,
            bridge_deposit_m=self.deposit,
            bridge_paid_m=draw,
            bridge_return_m=returned,
            bridge_balance_m=self.bridge,
            opening_advance_m=due - cost,
            automation_m=cost,
            automation_gwh=work["gwh"],
            automation_mm3=work["mm3"],
            automation_fx_m=work["input_m"],
            support_h=work["hours"],
            output_h=self.demand["service"] * self.extra * served,
            background_pct=100 * rate,
            background_h=self.background,
            background_saved_h=self.cut,
            gross_h=self.paid - losses + work["gross_h"] - self.demand["background"],
            ordinary_employment=env.years[a["year"] - 2027]["base"]["employment"],
            adult_m=a["adult_m"],
            dependents=a["dependents"],
            rail_workshop_h=a["workshop"],
            workforce_h=self.paid,
            incremental_tax_m=self.duty,
        )
        self.coop = distribute(1, (1.25, 1.1, 1, 0.65))
        self.entitlement = distribute(1, (2, 1.7, 0.72, 0.25))
        self.a = a
        self.wage = env.wage

    def region(self, place, r):
        self.place, self.r = place, r
        w = place["share"]
        self.saved = r["automation_h"] * self.wage / 1e6 * self.keep
        self.lost = self.income * w * place["earnings"]
        self.paid_here = {
            k: v * w * (place["earnings"] if k == "cooperative_m" else 1)
            for k, v in self.balance.items()
        }
        r["contribution_m"] += sum(self.paid_here.values()) - self.lost - self.saved
        r["tax_m"] += self.duty * w
        r["background_saved_h"] = self.realised_rate * (self.paid * w - r["lost_h"])
        r.update(self.paid_here)
        for key in (
            "bridge_paid_m",
            "bridge_balance_m",
            "bridge_return_m",
            "protection_target_m",
            "compensation_gap_m",
        ):
            r[key] = self.stats[key] * w

    def households(
        self,
        a,
        *,
        income_m,
        labour_h,
        care_h,
        service,
        adult_m,
        basket,
        ownership,
        travel_h,
        price,
        baseline_m,
        worker_cash_m,
        owner_cash_m,
        automation,
    ):
        p = self.p
        r = self.r
        low, other, owner = a["incomes"]
        factors = distribute(
            1, (low, 0.72 * other, other * (0.625 - 0.15 * 0.72) / 0.475, owner)
        )
        weeks = 52e6 * adult_m
        ref = self.paid / (a["adult_m"] * 52e6)
        demand = [x * (0.75 + 0.5 * a["dependents"]) for x in (6, 20, 5, 4)]
        relief = min(1, care_h / weeks / mean(demand))
        price_base = basket * price * _adjustment(a["dependents"])
        group = []
        continuing = (self.paid / (a["adult_m"] * 52e6) - r["lost_h"] / weeks) * (
            1 - self.realised_rate
        )
        # Any concentrated local cancellation first removes baseline work.
        require(continuing >= -1e-7, "local labour overdraw")
        for i, key in enumerate(GROUPS):
            factor = factors[i]
            private = 1 / WEIGHTS[i] if key == "owner" else 0
            owner_amount = max(0.0, owner_cash_m - self.saved) * (
                ownership + (1 - ownership) * private
            )
            ordinary = (
                baseline_m * factor
                + worker_cash_m * (LABOUR[i] if worker_cash_m >= 0 else factor)
                + owner_amount
            )
            paid = self.paid_here
            benefits = paid["benefit_m"] * self.entitlement[i] / adult_m
            rebate = paid["rebate_m"] * factor / adult_m
            received = (
                paid["compensation_m"]
                * (
                    (1 - p["priority_share"]) * factor
                    + p["priority_share"] * self.entitlement[i]
                )
                + paid["dividend_m"]
                + paid["profit_m"] * private
                + paid["cooperative_m"] * self.coop[i]
            ) / adult_m
            cash = (ordinary - self.lost * factor) / adult_m + received
            bill = max(0.0, price_base - benefits - rebate)
            # Bill credits beyond the basket are retained as household purchasing power.
            liquid = cash + max(0.0, benefits + rebate - price_base)
            affordable = _affordable(liquid, bill) if bill else 1.0
            hours = max(0.0, continuing) * factor + r["worker_h"] / weeks * LABOUR[i]
            need = demand[i]
            help_h = need * relief
            chosen = min((2, 5, 2, 1)[i], need - help_h)
            forced = min((6, 12, 6, 5)[i], need - help_h - chosen)
            gap = need - help_h - chosen - forced
            care = 1 - gap / need
            secure = service * affordable * care
            choice = min(
                1.0, p["choice"] + (1 - p["choice"]) * secure * p["security_response"]
            )
            released = max(0.0, ref * factor - hours)
            idle = released * (1 - choice)
            free = 168 - 77 - hours - travel_h - forced - idle
            require(free >= chosen - 1e-7, "time budget exhausted")
            optional = min(free - chosen, released * choice)
            study = optional * p["study"]
            creative = optional * p["creative"]
            unpaid = optional * p["volunteer"]
            full = cash + benefits + rebate
            group.append(
                dict(
                    id=key,
                    weight=WEIGHTS[i],
                    baseline=baseline_m * factor / adult_m,
                    disposable=full,
                    liquid_usd=liquid,
                    benefit_usd=benefits,
                    rebate_usd=rebate,
                    basket_usd=bill,
                    received_usd=received,
                    secure_h=free * secure,
                    essential_pct=100 * secure,
                    affordable_pct=100 * affordable,
                    health_pct=100 * care * service,
                    paid_h=hours,
                    care_need_h=need,
                    service_care_h=help_h,
                    care_gap_h=gap,
                    free_h=free,
                    forced_h=forced,
                    chosen_care_h=chosen,
                    idle_h=idle,
                    travel_h=travel_h,
                    learning_h=study,
                    creative_h=creative,
                    unpaid_h=unpaid,
                    other_free_h=free - chosen - study - creative - unpaid,
                )
            )
        out = {
            k: mean(g[k] for g in group) for k in group[0] if k not in ("id", "weight")
        }
        require(
            abs(out["disposable"] * adult_m - income_m) < 1e-6,
            "area income reconciliation",
        )
        r.update({k: out[k] for k in EXTRA})
        for g in group:
            label = "carer" if g["id"] == "care" else g["id"]
            r[label + "_disposable"] = g["disposable"]
        return out | {"groups": group}

    def aggregate(self, env, rows, n):
        n.update(self.stats)
        for k in (
            *EXTRA,
            "low_disposable",
            "carer_disposable",
            "middle_disposable",
            "owner_disposable",
        ):
            n[k] = fsum(rows[reg["id"]][k] * reg["share"] for reg in env.locations)
        actual = self.paid - n["lost_h"] - self.cut + n["worker_h"]
        n.update(
            work_mh=actual / 1e6,
            automated_pct=100 * (n["automation_h"] + self.cut) / n["gross_h"],
            paid_equivalents=actual / self.p["year_hours"],
            inequality_h=n["owner_secure_h"] - n["low_secure_h"],
        )
        require(
            abs(actual - n["paid_h"] * self.a["adult_m"] * 52e6) < 1e-3,
            "national paid time",
        )
        require(
            abs(
                n["gross_h"]
                + self.work["hours"]
                - actual
                - n["automation_h"]
                - self.cut
            )
            < 1e-3,
            "task uses",
        )
        require(0 <= n["automated_pct"] <= 100 + 1e-7, "hour overdraw")

    def finish(self, n, tech, bid, trace, months):
        for k in (
            "salt_score",
            "residue_score",
            "refinery_score",
            "cell_orders_mwh",
            "reject_t",
            "recovered_t",
            "residual_t",
            "shade_orders_t",
            "learning_gain",
            "transfer_m",
        ):
            n["partnership_m" if k == "transfer_m" else k] = tech[k]
        n["cell_ready"] = int(tech["cell_ready"])
        for k in (
            "review_h",
            "error_h",
            "interrupted_h",
            "orders_h",
            "retired_h",
            "installed_h",
            "offline_h",
        ):
            n[k] = self.work[k]
        n["escrow_change_m"] = n["bridge_balance_m"] - n["bridge_opening_m"]
        require(
            abs(
                n["change_va_m"]
                - n["contribution_m"]
                - n["tax_m"]
                - n["firm_change_m"]
                + n["bridge_paid_m"]
                + n["bridge_return_m"]
            )
            < 1e-6,
            "income and transfer reconciliation",
        )
        for key, start, added, paid in (
            (
                "unrecovered_m",
                n["opening_advance_m"],
                n["automation_m"],
                n["fee_m"] + n["reserve_used_m"],
            ),
            (
                "bridge_balance_m",
                n["bridge_opening_m"],
                n["bridge_deposit_m"],
                n["bridge_paid_m"] + n["bridge_return_m"],
            ),
            (
                "reserve_m",
                n["reserve_start_m"],
                n["reserve_add_m"],
                n["reserve_used_m"] + n["reserve_return_m"],
            ),
        ):
            self.history[key].append(
                dict(
                    period=n["year"],
                    opening=start,
                    additions=added,
                    reductions=paid,
                    closing=n[key],
                )
            )
        if trace:
            # Subledger only. These receipts are already in household and
            # Treasury cash. Use exactly the same payment calendar as the books.
            balance = n["reserve_start_m"]
            bridge = n["bridge_opening_m"]
            advance = n["opening_advance_m"]
            for month in months:
                fraction = (
                    month["collateral_m"] / n["budget_room_m"]
                    if n["budget_room_m"] > 1e-7
                    else 1 / 12
                )
                paid = {
                    k: n[k] * fraction
                    for k in (
                        *self.balance,
                        "incremental_tax_m",
                        "lost_income_m",
                        "automation_m",
                        "compensation_gap_m",
                        "protection_target_m",
                        "bridge_deposit_m",
                        "bridge_paid_m",
                        "bridge_return_m",
                        "reserve_used_m",
                        "fee_m",
                    )
                }
                previous = balance
                balance += (
                    n["reserve_add_m"] - n["reserve_used_m"] - n["reserve_return_m"]
                ) * fraction
                balance = max(0.0, balance)
                paid.update(bridge_opening_m=bridge, opening_advance_m=advance)
                bridge = max(
                    0,
                    bridge
                    + paid["bridge_deposit_m"]
                    - paid["bridge_paid_m"]
                    - paid["bridge_return_m"],
                )
                advance = max(
                    0,
                    advance
                    + paid["automation_m"]
                    - paid["fee_m"]
                    - paid["reserve_used_m"],
                )
                paid.update(bridge_balance_m=bridge, unrecovered_m=advance)
                allocation(
                    {
                        "opening": previous,
                        "income": paid["lost_income_m"],
                        "opening_bridge": paid["bridge_opening_m"],
                        "deposit": paid["bridge_deposit_m"],
                    },
                    {k: paid[k] for k in (*self.balance, "incremental_tax_m")}
                    | {"closing": balance, "bridge": bridge},
                )
                month["distribution"] = paid | {
                    "opening_m": previous,
                    "closing_m": balance,
                }
            require(abs(balance - self.reserve) < 1e-6, "reserve closing value")
            require(
                abs(bridge - self.bridge) < 1e-6
                and abs(advance - self.outstanding) < 1e-6,
                "escrow or advance closing value",
            )
            bid["automation"] = self.work
            bid["eligible_demand"] = self.demand


EXTRA = (
    "learning_h",
    "creative_h",
    "unpaid_h",
    "health_pct",
    "other_free_h",
    "liquid_usd",
)


def run(
    future="normal",
    level="near",
    owner="citizen",
    research="partner",
    changes=None,
    *,
    trace=False,
):
    p, core, tech, cfg = configuration(level, owner, research, changes)

    def key(k):
        return json.dumps(p[k], sort_keys=True)

    env = environment(future, key("events"), key("national"))
    economy = Economy(p, core, cfg)
    out = simulate(env, tech, trace=trace, transition=economy)
    for key, history in economy.history.items():
        require(
            abs(rollforward(history) - out["annual"][-1][key]) < 1e-6,
            "stock continuity",
        )
    out.update(level=level, policy=owner, research=research, settings=p)
    if trace:
        out.update(resolved_tasks=cfg, regional=core, contracts=tech)
        out["after"].update(
            task_stock=economy.stock,
            bridge_balance_m=economy.bridge,
            reserve_m=economy.reserve,
            unrecovered_m=economy.outstanding,
        )
    return out
