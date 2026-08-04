"""Shapley attribution — which factor actually caused this year's change?

The year report tells the user how much of each change came from their budget,
from the external condition, and from the drawn event. Those three numbers are
COMPUTED, not labelled by hand.

Why Shapley and not three simple counterfactuals: the factors interact. High
inflation makes an emergency repair more painful; a collapsed transit line
changes how much a satisfaction shock matters. So running only "no event",
"baseline condition" and "budget only" and taking differences gives three
numbers that do NOT add up to the actual change.

Instead every year is replayed from an identical starting state under all
2^3 = 8 on/off combinations, and each factor gets its Shapley value:

    phi_i = sum over coalitions S not containing i of
              |S|! * (n-|S|-1)! / n!  *  ( v(S + i) - v(S) )

For n = 3 the weights are 1/3, 1/6, 1/6, 1/3. Shapley's efficiency property
guarantees exactly:

    phi_budget + phi_condition + phi_event  ==  v(all on) - v(all off)

"Off" has to be defined for each factor, otherwise the coalitions are not
runnable:

    budget    off -> the balanced reference plan (coins split evenly)
    condition off -> Baseline
    event     off -> Quiet Year

Eight settlements of a pure function per year is negligible work, and it gives
an honest defence line:

    "The contribution of each factor is calculated using counterfactual
     simulations, not manually assigned labels."
"""
from . import rules as R
from . import simulate as S

FACTORS = ("budget", "condition", "event")

# Outputs the year report attributes. Keep this short: each entry is 8 runs.
METRICS = ("satisfaction", "population", "debt", "nextCoins", "backlog")

# n = 3 Shapley weights by coalition size |S|
_WEIGHTS = {0: 1 / 3, 1: 1 / 6, 2: 1 / 3}


def _run(state, year_number, condition, allocation, event_id, choice_id, coins, active):
    """Settle one year with only the `active` factors switched on."""
    used_alloc = allocation if "budget" in active else S.balanced_plan(coins)
    used_condition = condition if "condition" in active else R.NULL_CONDITION
    used_event = event_id if "event" in active else None
    used_choice = choice_id if "event" in active else None
    _, report = S.settle_year(state, year_number, used_condition, used_alloc,
                              used_event, used_choice)
    return {metric: float(report[metric]) for metric in METRICS}


def attribute_year(state, year_number, condition, allocation, event_id, choice_id, coins):
    """Return per-metric Shapley contributions for budget / condition / event."""
    cache = {}
    for mask in range(8):
        active = frozenset(f for i, f in enumerate(FACTORS) if mask & (1 << i))
        cache[active] = _run(state, year_number, condition, allocation,
                             event_id, choice_id, coins, active)

    everything = cache[frozenset(FACTORS)]
    nothing = cache[frozenset()]

    result = {}
    for metric in METRICS:
        contributions = {}
        for factor in FACTORS:
            others = [f for f in FACTORS if f != factor]
            total = 0.0
            for mask in range(4):
                subset = frozenset(o for i, o in enumerate(others) if mask & (1 << i))
                gain = cache[subset | {factor}][metric] - cache[subset][metric]
                total += _WEIGHTS[len(subset)] * gain
            contributions[factor] = round(total, 3)
        result[metric] = {
            "baseline": round(nothing[metric], 2),
            "actual": round(everything[metric], 2),
            "total": round(everything[metric] - nothing[metric], 3),
            **contributions,
        }
    return result


def check_additivity(attribution, tolerance=1e-6):
    """Shapley efficiency: the three parts must reconstruct the whole."""
    for metric, row in attribution.items():
        parts = sum(row[factor] for factor in FACTORS)
        if abs(parts - row["total"]) > max(tolerance, abs(row["total"]) * 1e-6 + 2e-3):
            return False, metric
    return True, None
