"""The explanation layer must work with the network unplugged.

The whole point of this layer is that a confused player gets a straight answer.
If that only happens when an API key is present and OpenAI is having a good day,
it is not a feature, it is a liability. These tests run with no key at all.
"""
import unittest

import explain
from engine.simulate import simulate, starting_coins
from engine.sweep import refit

# Words that would send a reader to a dictionary. If one appears in a written
# answer, the answer has failed at the only job it has.
JARGON = [
    "fiscal", "revenue", "discretionary", "allocation", "deficit",
    "obligation", "capacity", "metric", "threshold", "coefficient",
    "structural", "amortiz", "leverage", "aggregate", "per capita",
]


def run(plan, years_to_play=5):
    years, coins, out = [], starting_coins(), None
    for _ in range(years_to_play):
        years.append({"condition": "baseline", "allocation": refit(plan, coins), "eventId": None})
        out = simulate(years)
        if out["final"]:
            break
        coins = out["next"]["coins"]
    return out


PLANS = [
    [3, 3, 3, 3, 3, 3],
    [6, 5, 5, 1, 1, 0],
    [4, 4, 4, 2, 1, 3],
    [8, 8, 2, 0, 0, 0],
    [0, 8, 0, 8, 0, 2],
]


class TestWorksWithNoKey(unittest.TestCase):
    def test_every_question_answers_without_an_api_key(self):
        for plan in PLANS:
            result = run(plan)
            for question in explain.QUESTIONS:
                reply = explain.explain(result, question["id"], api_key="")
                self.assertEqual(reply["source"], "written")
                self.assertGreater(len(reply["answer"]), 60, (plan, question["id"]))

    def test_free_text_still_answers_without_a_key(self):
        reply = explain.explain(run(PLANS[0]), None, "why is my city broke", api_key="")
        self.assertEqual(reply["source"], "written")
        self.assertTrue(reply["answer"].strip())

    def test_a_half_finished_run_does_not_crash(self):
        reply = explain.explain(run(PLANS[0], years_to_play=2), "money", api_key="")
        self.assertTrue(reply["answer"].strip())

    def test_an_empty_run_says_so_instead_of_erroring(self):
        reply = explain.explain({"years": [], "final": None}, "money", api_key="")
        self.assertIn("full run", reply["answer"])


class TestPlainLanguage(unittest.TestCase):
    def test_written_answers_contain_no_jargon(self):
        for plan in PLANS:
            result = run(plan)
            for question in explain.QUESTIONS:
                text = explain.explain(result, question["id"], api_key="")["answer"].lower()
                for word in JARGON:
                    self.assertNotIn(word, text, f"{question['id']} used '{word}'")

    def test_written_answers_use_short_sentences(self):
        for plan in PLANS:
            result = run(plan)
            for question in explain.QUESTIONS:
                text = explain.explain(result, question["id"], api_key="")["answer"]
                for sentence in text.replace("\n", " ").split(". "):
                    self.assertLessEqual(len(sentence.split()), 30, sentence)

    def test_answers_speak_to_the_reader_not_about_them(self):
        for plan in PLANS:
            text = explain.explain(run(plan), "what_happened", api_key="")["answer"].lower()
            self.assertNotIn("the player", text)
            self.assertNotIn("the user", text)


class TestGrounding(unittest.TestCase):
    """The model may only rephrase. Everything factual comes from the engine."""

    def test_fact_sheet_numbers_come_from_the_engine_report(self):
        result = run([4, 4, 4, 2, 1, 3])
        facts = explain.fact_sheet(result)
        final = result["final"]
        self.assertEqual(facts["result"]["term_score"], final["termScore"])
        self.assertEqual(facts["result"]["legacy_score"], final["legacyScore"])
        self.assertEqual(facts["coins_per_year"], final["series"]["coins"])
        self.assertEqual(facts["people_per_year"], final["series"]["population"])
        self.assertEqual(facts["years_played"], len(result["years"]))

    def test_spending_summary_matches_what_was_actually_spent(self):
        result = run([6, 5, 5, 1, 1, 0])
        facts = explain.fact_sheet(result)
        for index, name in enumerate(["safety", "transit", "works", "parks", "housing", "education"]):
            spent = [year["allocations"][index] for year in result["years"]]
            self.assertEqual(facts["spending_per_department"][name]["each_year"], spent)

    def test_the_advice_shown_is_the_engines_advice_verbatim(self):
        result = run([6, 5, 5, 1, 1, 0])
        facts = explain.fact_sheet(result)
        self.assertEqual(facts["advice_from_the_engine"], result["final"]["advice"])

    def test_the_prompt_forbids_inventing_numbers(self):
        self.assertIn("must appear in the FACTS", explain.SYSTEM_PROMPT)

    def test_a_failed_model_call_falls_back_instead_of_raising(self):
        original = explain._ask_model
        explain._ask_model = lambda *args, **kwargs: None
        try:
            reply = explain.explain(run(PLANS[0]), "money", api_key="sk-pretend")
            self.assertEqual(reply["source"], "written")
            self.assertTrue(reply["answer"].strip())
        finally:
            explain._ask_model = original


if __name__ == "__main__":
    unittest.main()
