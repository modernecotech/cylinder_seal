"""Trace service equipment from delivered units to staffed Iraqi supplier awards."""

from math import fsum

from inputs.transition import require

# Map service contracts to installed capabilities. The family choice is a proxy
# for assembly know-how, not a second fleet or a claim about existing factories.
FAMILIES = {
    "care": ("care", "Assisted living equipment"),
    "learning": ("teaching", "Classroom and accessibility equipment"),
    "culture": ("design", "Recording and projection systems"),
    "ecology": ("farming", "Field monitors and nursery equipment"),
    "cooling": ("construction", "Shading and cooling systems"),
    "food": ("farming", "Handling, storage and sorting equipment"),
    "circular": ("manufacturing", "Repair benches and recovery equipment"),
    "energy": ("manufacturing", "Energy meters and motor controls"),
    "mobility": ("transport", "Accessible transport equipment"),
    "heritage": ("design", "Survey and digitisation systems"),
    "digital": ("administration", "Local servers and access terminals"),
    "civic": ("administration", "Public information systems"),
}
# Only these support activities can also automate routine work transferred to
# paid cover. Direct care, supervision and voluntary shifts keep their time.
ROUTINES = {
    "care_meals": ("transport", "Meal packing and route dispatch"),
    "care_aids": ("manufacturing", "Mobility aid fixtures and test benches"),
    "care_directory": ("administration", "Accessible booking and referral tools"),
    "learning_caption": ("teaching", "Captioning and transcription tools"),
    "food_grading": ("manufacturing", "Inspection and grading equipment"),
    "food_order": ("administration", "Order matching and routing tools"),
    "circular_collection": ("transport", "Collection routing equipment"),
    "energy_audit": ("accounting", "Meter readers and diagnostic tools"),
    "mobility_dispatch": ("transport", "Trip scheduling tools"),
    "heritage_archive": ("design", "Archive scanners and indexing tools"),
    "digital_translation": ("administration", "Translation and review tools"),
    "civic_notice": ("administration", "Multilingual publishing tools"),
}


def equipment(r):
    return ROUTINES.get(r["id"], FAMILIES[r["family"]])


class Tools:
    def __init__(self, book, lines):
        self.share = {}
        self.rates = {}
        tech = book.production
        for r, _ in lines:
            task, _ = equipment(r)
            offer = tech.service["by_task"][task]
            installed = offer["installed_h"]
            # Use the opening fleet only. A current-year order cannot qualify
            # its own supplier or demonstrate a successful service routine.
            local = tech.fleet.local[task] if book.policy.local_service_tools else 0
            self.share[r["id"]] = min(1, local / installed) if installed else 0
            if book.policy.routine_tools and r["id"] in ROUTINES and offer["gross_h"]:
                self.rates[r["id"]] = book.eligibility * offer["saved_h"] / offer["gross_h"]
        self.cost = tech.world["imports"]
        self.tariff = book.contracts.p["equipment_cost"]

    def order(self, row, lines, actual, totals):
        # Capital rentals already have a domestic share. Only their imported
        # portion and the metered automation charges can be substituted.
        self.bids = {}
        gross = []
        for line in lines:
            k = line["id"]
            extra = self.extra.get(k, {})

            def amount(field):
                return line.get(field, 0) * actual + extra.get(field, 0)

            material = amount("material_kg") * 0.30 * self.cost
            bill = max(0, amount("imports") - material)
            automation = self.tariff * amount("machine_h")
            require(
                abs(bill - automation - 0.6 * amount("lease")) < 1e-7,
                "service equipment invoice exceeds lease and metered work",
            )
            bid = bill * self.share[k]
            gross.append(bill)
            self.bids[k] = bid
            totals[k].update(
                dict(
                    tool_order=bill,
                    tool_bid=bid,
                    automation=automation,
                    machine_h=amount("machine_h"),
                    routine_h=amount("routine_h"),
                )
            )
        row["service_tools_m"] = fsum(gross)
        row["service_tool_bid_m"] = fsum(self.bids.values())
        row["service_routine_h"] = 1e6 * fsum(
            line.get("routine_h", 0) * actual for line in lines
        ) + 1e6 * fsum(line.get("routine_h", 0) for line in self.extra.values())
        self.extra_bid = fsum(
            max(0, v["imports"] - v["material_kg"] * 0.30 * self.cost) * self.share[k]
            for k, v in self.extra.items()
        )

    def settle(self, row, totals, terms):
        """Replace the FX slice once, leaving payroll and gross costs unchanged."""
        domestic = 1 - terms["raw_share"] - terms["advanced_share"]
        bid = row["service_tool_bid_m"]
        award = row["source_service_m"]
        require(0 <= award <= bid + 1e-6, "unqualified service equipment")
        fill = award / bid if bid else 0
        for k, requested in self.bids.items():
            made = requested * fill
            totals[k]["tool_local"] += made
            totals[k]["imports"] -= made * domestic
        saving = row["source_service_saving_m"]
        row["extra_care_fx_m"] -= self.extra_bid * fill * domestic
        # Keep the earlier gross bid in the opening FX timing test.
        row["contract_fx_m"] -= saving
