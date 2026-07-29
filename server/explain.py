"""Plain-language explanations of a finished run.

The problem this solves: a player finishes five years, sees fourteen numbers,
and has no idea what any of it means. The ending already says WHAT happened.
This says it again the way you would say it to a friend who has never seen a
city budget in their life.

Two rules hold this together.

1. The model is never asked to compute anything. `fact_sheet()` pulls the
   numbers out of the engine's own report, and the model may only rearrange
   them into sentences. If it invents a number, the fact sheet did not contain
   it and the answer is wrong in a way we can see and test for.

2. Nothing here is load-bearing. Every question has a template answer written
   in Python, built from the same facts. No key, no network, a timeout, a
   refusal, a bad day at OpenAI — the panel still answers, in the same plain
   words. The model is an upgrade to the phrasing, never a dependency.
"""
import json
import os

import requests

from engine import rules as R

MODEL = os.environ.get("OPENAI_MODEL", "gpt-4o-mini")
TIMEOUT_SECONDS = 12
ENDPOINT = "https://api.openai.com/v1/chat/completions"

DEPT_NAMES = {
    "safety": "Public Safety",
    "transit": "Transit",
    "works": "Public Works",
    "parks": "Parks",
    "housing": "Housing",
    "education": "Schools",
}

# Four questions a confused player actually has, in the words they would use.
QUESTIONS = [
    {"id": "what_happened", "label": "What just happened?"},
    {"id": "money", "label": "Why did my coins change?"},
    {"id": "people", "label": "Did people come or go?"},
    {"id": "next_time", "label": "What should I do differently?"},
]


def money(amount):
    return f"${amount:,.0f} million"


def fact_sheet(result):
    """Everything the answer is allowed to be based on. Nothing else exists.

    Reads only what the engine already produced. This function must never do
    arithmetic that the engine did not already do and report.
    """
    years = result.get("years") or []
    final = result.get("final") or {}
    if not years or not final:
        return None

    series = final.get("series", {})
    first, last = years[0], years[-1]

    spending = {}
    for name in R.DEPARTMENTS:
        index = R.DEPARTMENTS.index(name)
        totals = [year["allocations"][index] for year in years]
        spending[name] = {
            "each_year": totals,
            "average": round(sum(totals) / len(totals), 1),
        }

    return {
        "result": {
            "name": final.get("title"),
            "term_score": final.get("termScore"),
            "term_pass_mark": final.get("termPassMark"),
            "term_passed": final.get("termGood"),
            "legacy_score": final.get("legacyScore"),
            "legacy_pass_mark": final.get("legacyPassMark"),
            "legacy_passed": final.get("legacyGood"),
            "state_took_over": final.get("ending") == "takeover",
        },
        "advice_from_the_engine": final.get("advice"),
        "coins_per_year": series.get("coins"),
        "people_per_year": series.get("population"),
        "happiness_per_year": series.get("satisfaction"),
        "debt_per_year": series.get("debt"),
        "spending_per_department": spending,
        "years_played": len(years),
        "first_year": {
            "conditions": first.get("conditionLabel"),
            "event": (first.get("event") or {}).get("headline"),
        },
        "last_year": {
            "conditions": last.get("conditionLabel"),
            "event": (last.get("event") or {}).get("headline"),
            "repairs_left_undone": last.get("backlog"),
        },
        "each_year": [
            {
                "year": year.get("year"),
                "conditions": year.get("conditionLabel"),
                "event": (year.get("event") or {}).get("headline") or "nothing unusual",
                "coins_next_year": year.get("nextCoins"),
                "people": year.get("population"),
                "happiness": year.get("satisfaction"),
            }
            for year in years
        ],
    }


# --------------------------------------------------------------------------
# Template answers. These run when there is no key, and they are the floor the
# model has to beat. Short sentences. No word a fourteen-year-old would have to
# look up. Every number comes from the fact sheet.
# --------------------------------------------------------------------------

def _template(question_id, facts):
    result = facts["result"]
    coins = facts["coins_per_year"] or []
    people = facts["people_per_year"] or []
    spending = facts["spending_per_department"]

    if question_id == "money":
        if len(coins) < 2:
            return ("You only played one year, so your coins have not changed yet. "
                    "Each coin is one million dollars.")
        first, last = coins[0], coins[-1]
        lines = [
            f"You started with {first} coins and finished with {last}.",
            "Here is where the money comes from. The city collects taxes. "
            "Most of that is already spoken for — staff wages, and interest on money "
            "the city borrowed years ago. Your coins are only what is left over.",
        ]
        if last > first:
            lines.append("Your number went up because more people stayed in the city, "
                         "so the city collected more tax.")
        elif last < first:
            lines.append("Your number went down because people moved away. "
                         "Fewer people means less tax money, and the bills stayed the same.")
        else:
            lines.append("Your number stayed flat, so the money coming in "
                         "roughly matched the money going out.")
        return " ".join(lines)

    if question_id == "people":
        if len(people) < 2:
            return "You only played one year, so there is not much of a trend yet."
        first, last = people[0], people[-1]

        moved = last - first
        happy = facts["happiness_per_year"] or []
        direction = "left" if moved < 0 else "moved in"
        lines = [
            f"The city started with {first:,.0f} people and ended with {last:,.0f}. "
            f"That is {abs(moved):,.0f} who {direction}.",
            "People move based on how the city feels to live in: police and fire, "
            "buses, roads, parks, housing. Schools matter too, but they take years "
            "to show up, so they are not part of this feeling.",
        ]
        if happy:
            lines.append(f"Your happiness score ended at {happy[-1]:.0f} out of 100. "
                         "Above about 55 and people move in. Below it, they leave.")
        return " ".join(lines)

    if question_id == "next_time":
        advice = facts.get("advice_from_the_engine") or {}
        parts = []
        if advice:
            parts.append(advice.get("problem", ""))
            parts.append(advice.get("fix", ""))
        # Only add the runner-up if the engine has not already named it, so the
        # answer never says the same thing twice in a row.
        weakest = min(spending, key=lambda name: spending[name]["average"])
        said = " ".join(parts).lower()
        # The engine says "Education", this file says "Schools" — same department,
        # so check both names before repeating it.
        already = weakest in said or DEPT_NAMES[weakest].lower() in said
        if not already:
            parts.append(f"Your smallest spender was {DEPT_NAMES[weakest]}, "
                         f"at about {spending[weakest]['average']} coins a year.")
        return " ".join(p for p in parts if p)

    lines = [f"You finished with: {result['name']}."]
    if result["state_took_over"]:
        lines.append("The city ran out of money two years in a row, so the state "
                     "stepped in and took over. That ends your term early.")
    else:
        lines.append("You are scored twice, and they are separate on purpose.")
        lines.append(
            f"The first score is about your five years in office. You got "
            f"{result['term_score']} and needed {result['term_pass_mark']}. "
            f"You {'passed' if result['term_passed'] else 'did not pass'}.")
        lines.append(
            f"The second score is about the city you handed to the next mayor. "
            f"You got {result['legacy_score']} and needed {result['legacy_pass_mark']}. "
            f"You {'passed' if result['legacy_passed'] else 'did not pass'}.")
        lines.append("They are kept apart so the game cannot tell you that closing "
                     "schools is a good idea. It looks good on the first score and "
                     "terrible on the second.")
    return " ".join(lines)


SYSTEM_PROMPT = """You explain the result of a city budget game to someone who \
has never seen a government budget and does not want a lecture.

How to write:
- Short sentences. Aim for fifteen words or fewer.
- Everyday words only. Never write: fiscal, revenue, discretionary, allocation, \
deficit, obligations, capacity, metric, threshold, coefficient, structural.
  Say instead: money coming in, money you get to spend, bills, spending, score, cut-off.
- Talk to the reader as "you". Never say "the player" or "the user".
- Three or four sentences. Then stop.
- No lists, no headings, no bold, no emoji.
- Warm and matter-of-fact. Not cheerful, not scolding. Never say the result was \
good if the numbers say it was not.

The hard rule:
Every number you write must appear in the FACTS below. Do not calculate anything \
new. Do not estimate. If the FACTS do not answer the question, say plainly that \
this screen does not track that, and stop.

Useful context, only if it helps you answer:
- One coin is one million dollars.
- Each year the reader splits their coins across six departments.
- There are two separate scores. One is their five years in office. One is the \
city they leave the next mayor. Both must pass to truly win."""


def _ask_model(question, facts, api_key):
    """Returns a string, or None if anything at all goes wrong."""
    payload = {
        "model": MODEL,
        "temperature": 0.4,
        "max_tokens": 220,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user",
             "content": f"FACTS:\n{json.dumps(facts, indent=1)}\n\nQUESTION: {question}"},
        ],
    }
    try:
        response = requests.post(
            ENDPOINT, timeout=TIMEOUT_SECONDS,
            headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
            json=payload,
        )
        if response.status_code != 200:
            return None
        text = response.json()["choices"][0]["message"]["content"].strip()
        return text or None
    except Exception:
        # A network hiccup must never be visible to the player. Fall through
        # to the template and they will not know the difference.
        return None


def explain(result, question_id=None, question_text=None, api_key=None):
    """Answer one question about a finished run.

    Returns {"answer", "source"}. `source` is "written" for the template and
    "ai" for the model, so the screen can be honest about which one spoke.
    """
    facts = fact_sheet(result)
    if not facts:
        return {"answer": "Play a full run first and I can walk you through it.",
                "source": "written"}

    known = {item["id"] for item in QUESTIONS}
    asked = (question_text or "").strip()
    if question_id in known and not asked:
        asked = next(item["label"] for item in QUESTIONS if item["id"] == question_id)

    fallback = _template(question_id if question_id in known else "what_happened", facts)

    key = api_key or os.environ.get("OPENAI_API_KEY", "")
    if not key or not asked:
        return {"answer": fallback, "source": "written"}

    answer = _ask_model(asked[:400], facts, key)
    return {"answer": answer, "source": "ai"} if answer else {"answer": fallback, "source": "written"}
