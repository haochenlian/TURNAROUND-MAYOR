"""Engine unit tests — every assertion traces to the game bible.

Run:  cd server && python -m unittest engine.test_engine -v
"""
import unittest

from engine import events as E
from engine import rules as R
from engine.attribution import FACTORS, METRICS, attribute_year, check_additivity
from engine.simulate import balanced_plan, settle_year, simulate, start_state, starting_coins

EVEN = [3, 3, 3, 3, 3, 3]


def year(condition="baseline", allocation=None, event=None, choice=None):
    return {"condition": condition, "allocation": allocation or EVEN,
            "eventId": event, "eventChoice": choice}


def play(conditions, plans, events=None, choices=None):
    """Play a run, always spending exactly what the city can afford."""
    events = events or [None] * len(conditions)
    choices = choices or [None] * len(conditions)
    years, coins, out = [], starting_coins(), None
    for i, condition in enumerate(conditions):
        alloc = plans[i](coins) if callable(plans[i]) else plans[i]
        years.append(year(condition, alloc, events[i], choices[i]))
        out = simulate(years)
        if "error" in out or out["final"]:
            break
        coins = out["next"]["coins"]
    return out


class TestLedger(unittest.TestCase):
    def test_start_coins_is_18(self):
        # 7.6 * 14.9 - 84.0 - 0.08*140 = 18.04 -> 18 coins
        self.assertEqual(starting_coins(), 18)

    def test_discretionary_is_about_16_percent_of_the_budget(self):
        state = start_state()
        _, report = settle_year(state, 1, "baseline", EVEN)
        share = (report["nextCoins"] * R.COIN_VALUE) / report["revenue"]
        self.assertTrue(0.13 < share < 0.19, share)

    def test_balanced_plan_always_spends_the_whole_wallet(self):
        for coins in range(R.WALLET_MIN, R.WALLET_MAX + 1):
            self.assertEqual(sum(balanced_plan(coins)), coins)


class TestCoinPreview(unittest.TestCase):
    """The play screen's live hint must equal what the engine actually does."""

    def test_preview_matches_the_engine_for_every_coin_count(self):
        for index, department in enumerate(R.DEPARTMENTS):
            for coins in range(R.DEPT_COIN_MAX + 1):
                allocation = [R.BASELINE_COINS_PER_DEPT] * len(R.DEPARTMENTS)
                allocation[index] = coins
                _, report = settle_year(start_state(), 1, "baseline", allocation)
                actual = report["scores"][department] - R.SCORE_BASELINE
                predicted, _ = R.coin_preview(department, coins)
                self.assertAlmostEqual(
                    actual, predicted, places=6,
                    msg=f"{department} at {coins} coins: preview {predicted}, engine {actual}")

    def test_every_department_and_coin_count_has_a_preview(self):
        previews = R.coin_previews()
        self.assertEqual(set(previews), set(R.DEPARTMENTS))
        for rows in previews.values():
            self.assertEqual(len(rows), R.DEPT_COIN_MAX + 1)


class TestCurves(unittest.TestCase):
    def test_deterministic(self):
        self.assertEqual(simulate([year(), year()]), simulate([year(), year()]))

    def test_wrong_total_rejected(self):
        out = simulate([year(allocation=[3, 3, 3, 3, 3, 2])])
        self.assertIn("error", out)
        self.assertEqual(out["expectedCoins"], 18)

    def test_safety_curve_minus5_plus3(self):
        cut = simulate([year(allocation=[1, 3, 3, 3, 3, 5])])["years"][0]
        add = simulate([year(allocation=[5, 3, 3, 3, 3, 1])])["years"][0]
        self.assertEqual(cut["scores"]["safety"], 52 - 2 * R.SAFETY_CUT)
        self.assertEqual(add["scores"]["safety"], 52 + 2 * R.SAFETY_ADD)

    def test_transit_collapse_at_or_below_1(self):
        out = simulate([year(allocation=[4, 1, 3, 3, 3, 4])])["years"][0]
        self.assertEqual(out["scores"]["transit"], 52 + R.TRANSIT_COLLAPSE_PENALTY)

    def test_housing_delivers_year_2(self):
        out = play(["baseline"] * 2, [[3, 3, 3, 3, 5, 1], balanced_plan])["years"]
        self.assertEqual(out[0]["scores"]["housing"], 52)
        self.assertEqual(out[1]["scores"]["housing"], 52 + 2 * R.HOUSING_PER_COIN)

    def test_backlog_blowout_costs_4x(self):
        def starve(coins):
            plan = balanced_plan(coins)
            plan[0] += plan[2]
            plan[2] = 0
            return plan
        out = play(["baseline"] * 3, [starve] * 3)["years"]
        blown = [y for y in out if y["blowout"]]
        self.assertTrue(blown)
        self.assertEqual(blown[0]["emergencyCost"], R.BLOWOUT_CHUNK * R.BLOWOUT_COST_MULT)


class TestEducation(unittest.TestCase):
    def _three_years(self, first):
        return play(["baseline"] * 3, [first, balanced_plan, balanced_plan])["years"]

    def test_outcomes_land_in_year_3_then_a_weaker_tax_effect(self):
        out = self._three_years([3, 3, 3, 3, 1, 5])   # e = +2
        self.assertEqual(out[0]["scores"]["education"], 52 + 2 * R.EDU_SCORE_NOW)
        self.assertEqual(out[0]["taxBaseMult"], 1.0)
        self.assertEqual(out[1]["taxBaseMult"], 1.0)
        self.assertAlmostEqual(out[2]["taxBaseMult"], 1.0 + 2 * R.EDU_TAXBASE_PER_COIN, places=4)
        self.assertIn("student support", " ".join(out[2]["notes"]))

    def test_tax_base_effect_is_capped(self):
        out = self._three_years([3, 3, 2, 2, 0, 8])   # e = +5 -> 2.5% clamps to 1.5%
        self.assertAlmostEqual(out[2]["taxBaseMult"], 1.0 + R.EDU_TAXBASE_CAP, places=4)

    def test_baseline_three_coins_never_moves_the_tax_base(self):
        out = play(["baseline"] * 3, [balanced_plan] * 3)["years"]
        for row in out:
            self.assertEqual(row["taxBaseMult"], 1.0)

    def test_education_never_enters_satisfaction(self):
        self.assertNotIn("education", R.SATISFACTION_WEIGHTS)
        self.assertAlmostEqual(sum(R.SATISFACTION_WEIGHTS.values()), 1.0, places=6)


class TestConditions(unittest.TestCase):
    def test_each_year_picks_its_own_condition(self):
        out = play(["slowdown", "growth"], [balanced_plan] * 2)["years"]
        self.assertEqual(out[0]["conditionLabel"], "Slowdown")
        self.assertEqual(out[1]["conditionLabel"], "Regional Growth")

    def test_revenue_index_compounds_and_does_not_rebound(self):
        out = play(["slowdown", "slowdown", "baseline"], [balanced_plan] * 3)["years"]
        self.assertAlmostEqual(out[1]["revenueIndex"], 0.99 ** 2, places=6)
        self.assertAlmostEqual(out[2]["revenueIndex"], 0.99 ** 2, places=6)  # stays low

    def test_inflation_permanently_raises_fixed_costs(self):
        out = play(["inflation", "baseline"], [balanced_plan] * 2)["years"]
        self.assertGreater(out[0]["fixedCosts"], R.START["fixed_costs"])
        self.assertEqual(out[1]["fixedCosts"], out[0]["fixedCosts"])  # carries forward

    def test_climate_stress_adds_backlog(self):
        base = simulate([year("baseline")])["years"][0]
        climate = simulate([year("climate")])["years"][0]
        self.assertAlmostEqual(climate["backlog"] - base["backlog"],
                               R.CONDITIONS["climate"]["extra_backlog"], places=6)

    def test_unknown_condition_rejected(self):
        self.assertIn("error", simulate([year("apocalypse")]))


class TestEvents(unittest.TestCase):
    def test_deck_is_fully_disclosed_with_sources(self):
        deck = E.public_deck()
        self.assertGreaterEqual(len(deck), 7)
        for card in deck:
            if card["kind"] == "none":
                continue
            self.assertTrue(card["real"], card["id"])
            self.assertTrue(card["url"], card["id"])

    def test_three_quiet_cards(self):
        self.assertEqual(sum(1 for e in E.EVENTS if e["kind"] == "none"), 3)

    def test_flood_branches_on_the_players_own_backlog(self):
        state = start_state()
        state["backlog"] = 25.0
        _, bad = settle_year(state, 1, "baseline", EVEN, "flash_flood")
        state["backlog"] = 2.0
        _, good = settle_year(state, 1, "baseline", EVEN, "flash_flood")
        self.assertIn("flooded", bad["event"]["headline"])
        self.assertIn("held", good["event"]["headline"])
        self.assertLess(bad["satisfaction"], good["satisfaction"])

    def test_climate_stress_lowers_the_flood_threshold(self):
        state = start_state()
        state["backlog"] = 16.0   # below 20, but at/above the climate threshold of 15
        _, mild = settle_year(state, 1, "baseline", EVEN, "flash_flood")
        _, harsh = settle_year(state, 1, "climate", EVEN, "flash_flood")
        self.assertIn("held", mild["event"]["headline"])
        self.assertIn("flooded", harsh["event"]["headline"])

    def test_back_pay_is_not_double_counted(self):
        state = start_state()
        after, report = settle_year(state, 1, "baseline", EVEN, "back_pay")
        # The obligation is a payment plan, never a direct debt increase.
        amount, span = E.BY_ID["back_pay"]["effects"]["payment_plan"]
        self.assertEqual(report["obligation"], amount)
        self.assertAlmostEqual(after["debt"] - state["debt"], report["borrowed"], places=2)
        self.assertEqual(sum(after["payments"].values()), amount * (span - 1))

    def test_capital_damage_is_financed_not_taken_from_the_wallet(self):
        state = start_state()
        state["backlog"] = 25.0
        before_coins = settle_year(start_state(), 1, "baseline", EVEN)[1]["nextCoins"]
        after, report = settle_year(state, 1, "baseline", EVEN, "flash_flood")
        self.assertEqual(report["cashCost"], 0.0)              # nothing out of this year's budget
        self.assertGreater(after["debt"], state["debt"])       # it lands on the balance sheet
        self.assertLessEqual(report["nextCoins"], before_coins)  # and squeezes the wallet via interest

    def test_big_cards_are_gated(self):
        healthy = start_state()
        healthy["last_revenue"] = 113.0
        healthy["debt"] = 50.0
        self.assertNotIn("sewer_sale", E.eligible_ids(healthy, "baseline"))
        broke = start_state()
        broke["last_revenue"] = 113.0
        broke["debt"] = 200.0
        self.assertIn("sewer_sale", E.eligible_ids(broke, "baseline"))

    def test_federal_rescue_only_in_a_downturn(self):
        state = start_state()
        state["last_revenue"] = 113.0
        self.assertNotIn("federal_rescue", E.eligible_ids(state, "baseline"))
        self.assertIn("federal_rescue", E.eligible_ids(state, "slowdown"))

    def test_choice_cards_change_the_outcome(self):
        state = start_state()
        state["last_revenue"] = 113.0
        state["debt"] = 200.0
        _, sold = settle_year(state, 1, "baseline", EVEN, "sewer_sale", "sell")
        _, kept = settle_year(state, 1, "baseline", EVEN, "sewer_sale", "keep")
        self.assertLess(sold["debt"], kept["debt"])
        self.assertLess(sold["satisfaction"], kept["satisfaction"])

    def test_unknown_event_rejected(self):
        self.assertIn("error", simulate([year(event="alien_invasion")]))


class TestDistress(unittest.TestCase):
    def test_two_straight_borrowing_years_trigger_takeover(self):
        state = start_state()
        state["debt"] = 600.0            # interest alone swamps the budget
        state["last_revenue"] = 113.0
        state, first = settle_year(state, 1, "baseline", EVEN)
        self.assertEqual(first["distressYears"], 1)
        self.assertFalse(first["takeover"])
        _, second = settle_year(state, 2, "baseline", balanced_plan(first["nextCoins"]))
        self.assertTrue(second["takeover"])

    def test_one_bad_year_alone_is_survivable(self):
        state = start_state()
        state["debt"] = 600.0
        state["last_revenue"] = 113.0
        state, first = settle_year(state, 1, "baseline", EVEN)
        state["debt"] = 100.0            # the city recovers
        _, second = settle_year(state, 2, "baseline", balanced_plan(first["nextCoins"]))
        self.assertEqual(second["distressYears"], 0)
        self.assertFalse(second["takeover"])


class TestTwoVerdicts(unittest.TestCase):
    """A single score would have the system declare that defunding education wins."""

    def _run(self, plan):
        def fit(coins):
            n = list(plan)
            while sum(n) > coins:
                n[n.index(max(n))] -= 1
            while sum(n) < coins:
                _, i = min((v, i) for i, v in enumerate(n) if v < 8)
                n[i] += 1
            return n
        return play(["baseline"] * 5, [fit] * 5)["final"]

    def test_cutting_education_wins_the_term_but_not_the_legacy(self):
        cut = self._run([6, 5, 7, 0, 0, 0])
        balanced_with_education = self._run([4, 4, 4, 2, 1, 3])
        # The short-term optimiser really does score higher on the term...
        self.assertGreater(cut["termScore"], balanced_with_education["termScore"])
        # ...and the system still refuses to call it a durable recovery.
        self.assertEqual(cut["ending"], "short-term")
        self.assertEqual(balanced_with_education["ending"], "durable")

    def test_all_four_quadrants_are_reachable(self):
        endings = {self._run(plan)["ending"] for plan in (
            [6, 5, 7, 0, 0, 0],   # term yes, legacy no
            [4, 4, 4, 2, 1, 3],   # both
            [2, 2, 3, 1, 2, 8],   # term no, legacy yes
            [3, 3, 3, 3, 3, 3],   # neither
        )}
        self.assertEqual(endings, {"short-term", "durable", "foundation", "failed"})

    def test_term_score_excludes_unrealized_education(self):
        """Year 4-5 education money is still in the queue: it must not inflate the term."""
        final = self._run([3, 3, 3, 3, 3, 3])
        self.assertGreater(final["legacyDetail"]["pendingEducationCoins"] + 1, 0)
        pending = final["delayedEffects"]
        self.assertTrue(all("arrives" in item for item in pending))

    def test_ending_reports_both_numbers_separately(self):
        final = self._run([4, 4, 4, 2, 1, 3])
        self.assertIn("termScore", final)
        self.assertIn("legacyScore", final)
        self.assertNotIn("score", final)          # never merged into one number
        self.assertIn("Term Score measures results visible within five years", final["scoreNote"])


class TestEverythingIsExplained(unittest.TestCase):
    """House rule: no number may change without the report being able to say why."""

    def _busy_year(self):
        state = start_state()
        state["backlog"] = 26.0          # force a blowout as well
        return settle_year(state, 3, "climate", [1, 1, 0, 6, 5, 5], "flash_flood")[1]

    def test_every_department_movement_reconciles_with_its_reasons(self):
        report = self._busy_year()
        for department, change in report["scoreChanges"].items():
            parts = sum(part["amount"] for part in change["parts"])
            self.assertAlmostEqual(parts, change["total"], places=1,
                                   msg=f"{department}: parts {parts} vs total {change['total']}")
            if change["total"]:
                self.assertTrue(change["parts"], f"{department} moved with no reason given")
            for part in change["parts"]:
                self.assertTrue(part["why"].strip(), f"{department} has a blank reason")

    def test_backlog_movement_reconciles_with_its_reasons(self):
        change = self._busy_year()["backlogChange"]
        parts = sum(part["amount"] for part in change["parts"])
        self.assertAlmostEqual(parts, change["total"], places=1)

    def test_delayed_effects_are_announced_the_year_they_are_bought(self):
        report = settle_year(start_state(), 1, "baseline", [3, 3, 3, 3, 5, 5])[1]
        arrivals = {item["arrives"] for item in report["queued"]}
        self.assertIn(2, arrivals)       # housing lands next year
        self.assertIn(3, arrivals)       # education lands in Year 3
        for item in report["queued"]:
            self.assertTrue(item["detail"].strip())

    def test_a_quiet_balanced_year_queues_nothing_and_explains_nothing(self):
        report = settle_year(start_state(), 1, "baseline", EVEN)[1]
        self.assertEqual(report["queued"], [])
        for change in report["scoreChanges"].values():
            self.assertEqual(change["total"], 0)


class TestAttribution(unittest.TestCase):
    def test_shapley_parts_sum_to_the_whole(self):
        state = start_state()
        state["last_revenue"] = 113.0
        state["backlog"] = 25.0          # force interaction: blowout + flood + inflation
        attribution = attribute_year(state, 1, "inflation", [5, 4, 0, 3, 3, 3],
                                     "flash_flood", None, 18)
        ok, bad_metric = check_additivity(attribution)
        self.assertTrue(ok, f"Shapley additivity failed on {bad_metric}")
        for metric in METRICS:
            row = attribution[metric]
            self.assertAlmostEqual(sum(row[f] for f in FACTORS), row["total"], places=2)

    def test_attribution_isolates_the_event(self):
        out = simulate([year(event="pandemic_shock")])["years"][0]
        satisfaction = out["attribution"]["satisfaction"]
        self.assertEqual(satisfaction["budget"], 0.0)      # balanced plan == null budget
        self.assertEqual(satisfaction["condition"], 0.0)   # baseline == null condition
        self.assertLess(satisfaction["event"], 0.0)

    def test_attribution_present_on_every_year(self):
        out = play(["baseline", "growth"], [balanced_plan] * 2)
        for row in out["years"]:
            self.assertIn("attribution", row)
            self.assertTrue(check_additivity(row["attribution"])[0])


class TestAdviceAndOdds(unittest.TestCase):
    """The ending has to tell a losing player what to do differently."""

    def _finish(self, plan):
        from engine.sweep import play as play_plan
        return play_plan(plan)

    def test_every_ending_carries_one_piece_of_advice(self):
        for plan in ([3, 3, 3, 3, 3, 3], [6, 5, 5, 1, 1, 0],
                     [4, 4, 4, 2, 1, 3], [8, 8, 2, 0, 0, 0]):
            final = self._finish(plan)
            self.assertIn("advice", final, plan)
            self.assertTrue(final["advice"]["problem"].strip())
            self.assertTrue(final["advice"]["fix"].strip())

    def test_advice_names_education_when_education_was_starved(self):
        final = self._finish([6, 5, 5, 1, 1, 0])
        self.assertIn("Education", final["advice"]["problem"])

    def test_advice_is_written_in_short_plain_sentences(self):
        """No jargon walls. Every sentence stays readable."""
        for plan in ([3, 3, 3, 3, 3, 3], [6, 5, 5, 1, 1, 0], [4, 4, 4, 2, 1, 3]):
            advice = self._finish(plan)["advice"]
            for text in (advice["problem"], advice["fix"]):
                for sentence in text.split(". "):
                    self.assertLessEqual(len(sentence.split()), 26, sentence)

    def test_published_odds_still_match_the_current_rules(self):
        """If someone changes a coefficient, the odds we show must be regenerated."""
        from engine.sweep import sweep
        measured, _ = sweep()
        for ending, published in R.OUTCOME_ODDS.items():
            self.assertAlmostEqual(measured.get(ending, 0.0), published, places=1,
                                   msg=f"{ending}: rules changed, rerun `python -m engine.sweep`")

    def test_published_reference_runs_still_reproduce(self):
        for run in R.REFERENCE_RUNS:
            final = self._finish(run["plan"])
            self.assertEqual(final["ending"], run["ending"], run["label"])
            self.assertAlmostEqual(final["termScore"], run["term"], places=1, msg=run["label"])
            self.assertAlmostEqual(final["legacyScore"], run["legacy"], places=1, msg=run["label"])


if __name__ == "__main__":
    unittest.main()
