"""Unpaid instalments retain the creditors and weights on the original bill."""

from collections import Counter, defaultdict, deque
from math import fsum

from inputs.transition import require


class Claims:
    def __init__(self):
        self.pending = defaultdict(deque)
        self.events = []
        self.balance = Counter()

    def settle(self, period, account, new, repaid, weights):
        """Pay old vintages first, pro rata only within the same due month.

        Each account has its own payment priority in the Treasury. A cohort
        identifier persists across changes to its population and wage share.
        """
        year, month = period
        queue = self.pending[account]
        credits = Counter()
        while repaid > 1e-9 and queue:
            due, principal, creditors = queue[0]
            amount = min(repaid, principal)
            for (group, kind), fraction in creditors.items():
                share = amount * fraction
                credits[group, kind] += share
                self.events.append(
                    dict(
                        year=year,
                        month=month,
                        due=due,
                        group=group,
                        kind=kind,
                        created_m=0,
                        paid_m=share,
                    )
                )
            repaid -= amount
            self.balance[account] -= amount
            if principal <= amount:
                queue.popleft()
            else:
                queue[0] = (due, principal - amount, creditors)
        require(abs(repaid) < 1e-6, "payment exceeds outstanding claims")
        if new > 1e-10:
            total = fsum(weights.values())
            require(total > 0, "no creditors for unpaid bill")
            due = f"{year}-{month:02}"
            creditors = {k: v / total for k, v in weights.items() if v > 0}
            for (group, kind), fraction in creditors.items():
                self.events.append(
                    dict(
                        year=year,
                        month=month,
                        due=due,
                        group=group,
                        kind=kind,
                        created_m=new * fraction,
                        paid_m=0,
                    )
                )
            queue.append((due, new, creditors))
            self.balance[account] += new
        return credits
