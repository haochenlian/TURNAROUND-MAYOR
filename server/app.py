"""Turnaround Mayor — API server.

Run locally:
    python app.py          # http://localhost:5001

The client dev server (Vite, :5173) proxies /api/* here.
"""
from flask import Flask, jsonify, request
from flask_cors import CORS
from flask_jwt_extended import JWTManager

from config import Config
from models import db
from engine import events as game_events
from engine import rules as game_rules
from engine.simulate import simulate, start_state, starting_coins
import admin
import auth
import backtests
import explain as explain_run
import runs


def create_app(test_config=None):
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)

    db.init_app(app)
    JWTManager(app)
    # Dev convenience; in production the client is served from the same origin.
    CORS(app, resources={r"/api/*": {"origins": "*"}})

    app.register_blueprint(auth.bp)
    app.register_blueprint(runs.bp)
    app.register_blueprint(backtests.bp)
    app.register_blueprint(admin.bp)

    @app.get("/api/health")
    def health():
        return jsonify(status="ok", service="turnaround-mayor-api")

    @app.post("/api/simulate")
    def run_simulation():
        """Future Scenario engine. No login required (guest play).

        Body: {"years": [{"condition": "baseline", "allocation": [6 ints],
                          "eventId": "flash_flood", "eventChoice": null}, ...]}

        Deterministic: the client resends the full history each year and
        animates the newest year from the response. The random draw happens in
        the browser; only the chosen card id reaches the engine.
        """
        body = request.get_json(silent=True) or {}
        # Guest play uses whichever bible version is live right now.
        with game_rules.using(admin.active_overrides()):
            result = simulate(body.get("years", []))
        if "error" in result:
            return jsonify(result), 400
        return jsonify(result)

    @app.get("/api/simulate/start")
    def simulation_start():
        """Everything the client needs before Year 1: the ledger, the deck, the wallet."""
        with game_rules.using(admin.active_overrides()):
            return _start_payload()

    def _start_payload():
        state = start_state()
        state["last_revenue"] = (state["population"] / 10_000) * game_rules.TAX_PER_10K
        return jsonify(
            startCoins=starting_coins(),
            years=game_rules.YEARS,
            coinValue=game_rules.COIN_VALUE,
            departments=game_rules.DEPARTMENTS,
            baselineCoins=game_rules.BASELINE_COINS_PER_DEPT,
            ledger={
                "budget": round(state["last_revenue"], 1),
                "fixedCosts": game_rules.START["fixed_costs"],
                "interest": round(game_rules.START["debt"] * game_rules.INTEREST_RATE, 1),
                "discretionary": starting_coins() * game_rules.COIN_VALUE,
                "debt": game_rules.START["debt"],
                "backlog": game_rules.START["backlog"],
                "population": game_rules.START["population"],
            },
            conditions=[{"id": key, "label": value["label"], "blurb": value["blurb"]}
                        for key, value in game_rules.CONDITIONS.items()],
            coinPreviews=game_rules.coin_previews(),
            backlogRule={
                "threshold": game_rules.BLOWOUT_THRESHOLD,
                "chunk": game_rules.BLOWOUT_CHUNK,
                "multiplier": game_rules.BLOWOUT_COST_MULT,
                "perCoin": game_rules.WORKS_BACKLOG_PER_COIN,
            },
            eligibleEvents=[event_id for event_id
                            in game_events.eligible_ids(state, game_rules.NULL_CONDITION)
                            if event_id not in admin.disabled_event_ids()],
            difficulty={
                "sample": game_rules.ODDS_SAMPLE,
                "odds": game_rules.OUTCOME_ODDS,
                "runs": game_rules.REFERENCE_RUNS,
                "recipe": game_rules.WINNING_RECIPE,
                "termPassMark": game_rules.TERM_GOOD,
                "legacyPassMark": game_rules.LEGACY_GOOD,
            },
        )

    @app.post("/api/explain")
    def explain_result():
        """Answer one plain-language question about a finished run.

        Body: {"years": [...], "questionId": "money", "question": "free text"}

        The run is re-simulated from the same history the client already sent,
        so the answer is grounded in engine output rather than anything the
        browser claims happened. Works with no API key configured — it falls
        back to written answers and the player sees no difference.
        """
        body = request.get_json(silent=True) or {}
        with game_rules.using(admin.active_overrides()):
            result = simulate(body.get("years", []))
        if "error" in result:
            return jsonify(result), 400
        answer = explain_run.explain(
            result,
            question_id=body.get("questionId"),
            question_text=body.get("question"),
            api_key=app.config.get("OPENAI_API_KEY"),
        )
        return jsonify(**answer, questions=explain_run.QUESTIONS)

    @app.get("/api/rules/active")
    def live_rules():
        """The bible version the game is currently played under, with citations.

        Public on purpose. The project's claim is that every coefficient has a
        stated basis; a player or a reviewer should be able to check that claim
        without an administrator account.
        """
        rule_set = admin.active_rule_set()
        if rule_set is None:
            return jsonify(error="No rule set has been published."), 404
        return jsonify(ruleSet=rule_set.to_dict(include_coefficients=True))

    @app.get("/api/events")
    def event_deck():
        """The fully disclosed deck, shown before a run starts.

        Reflects administrator settings: a card switched off in the admin portal
        does not appear here and cannot be drawn.
        """
        return jsonify(deck=admin.public_deck_with_settings())

    with app.app_context():
        db.create_all()
        # Version 1 of the bible is whatever rules.py says. Idempotent, so an
        # administrator's published versions are never touched by a restart.
        admin.ensure_seed_rule_set()

    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
