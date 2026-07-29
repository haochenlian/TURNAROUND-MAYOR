"""How hard is this actually? — regenerates the odds shown on the ending screen.

    python -m engine.sweep

Plays N random-but-legal budgets under a plain Baseline year with no events, so
the number describes the rules themselves and not a run of bad luck. The result
is pasted into rules.OUTCOME_ODDS. It is honest data about our own game, which
is the only kind worth showing a player.
"""
import random

from . import rules as R
from .simulate import simulate, starting_coins


def random_plan(coins, rng):
    plan = [0] * len(R.DEPARTMENTS)
    for _ in range(coins):
        choices = [i for i, v in enumerate(plan) if v < R.DEPT_COIN_MAX]
        plan[rng.choice(choices)] += 1
    return plan


def refit(plan, coins):
    n = list(plan)
    while sum(n) > coins:
        n[n.index(max(n))] -= 1
    while sum(n) < coins:
        n[min((v, i) for i, v in enumerate(n) if v < R.DEPT_COIN_MAX)[1]] += 1
    return n


def play(plan, seed=0):
    years, coins, out = [], starting_coins(), None
    for _ in range(R.YEARS):
        years.append({"condition": "baseline", "allocation": refit(plan, coins), "eventId": None})
        out = simulate(years, with_attribution=False)
        if out["final"]:
            break
        coins = out["next"]["coins"]
    return out["final"]


def sweep(n=400, seed=7):
    rng = random.Random(seed)
    tally = {}
    for _ in range(n):
        final = play(random_plan(starting_coins(), rng))
        tally[final["ending"]] = tally.get(final["ending"], 0) + 1
    return {k: round(100 * v / n, 1) for k, v in tally.items()}, n


if __name__ == "__main__":
    odds, n = sweep()
    print(f"sampled {n} random budgets, plain year, no events")
    for key, pct in sorted(odds.items(), key=lambda kv: -kv[1]):
        print(f"  {key:20s} {pct:5.1f}%")
