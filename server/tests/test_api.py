import os
import json
import re
import unittest

from app import create_app

DOCS = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(
    os.path.abspath(__file__)))), "docs")
from engine import rules as game_rules
from engine.simulate import (
    balanced_plan,
    simulate,
    starting_coins,
    state_from_overrides,
)
from models import (
    db,
    User,
    RuleSet,
    RuleCoefficient,
    EventCardSetting,
    SimulationRun,
    SimulationYear,
    YearAllocation,
    YearResult,
    BacktestWindow,
    BacktestResult,
)


class ApiTestBase:
    """Shared fixtures only — deliberately not a TestCase.

    If the helpers lived on a TestCase, every subclass would re-run the parent's
    tests as well as its own, so the suite would report the same assertions
    three times and take three times as long. Mixing in keeps each test counted
    exactly once.
    """

    def setUp(self):
        self.app = create_app({
            "TESTING": True,
            "SQLALCHEMY_DATABASE_URI": "sqlite://",
            "JWT_SECRET_KEY": "test-secret-key-with-at-least-32-bytes",
        })
        self.context = self.app.app_context()
        self.context.push()
        db.create_all()
        self.client = self.app.test_client()

    def tearDown(self):
        db.session.remove()
        db.drop_all()
        db.engine.dispose()
        self.context.pop()

    def register(self, email="player@example.com", name="Player"):
        response = self.client.post("/api/auth/register", json={
            "email": email,
            "displayName": name,
            "password": "password123",
        })
        self.assertEqual(response.status_code, 201)
        return response.get_json()["token"]

    @staticmethod
    def headers(token):
        return {"Authorization": f"Bearer {token}"}

    def create_run(self, token, name="My five-year plan"):
        return self.client.post(
            "/api/runs",
            headers=self.headers(token),
            json={"name": name, "mode": "future", "seed": 12345},
        )

    def make_admin(self, email="admin@example.com"):
        token = self.register(email=email, name="Administrator")
        user = db.session.query(User).filter_by(email=email).first()
        user.role = "admin"
        db.session.commit()
        return token

    def make_backtest_payload(self):
        default_state = state_from_overrides()
        initial = {
            "population": default_state["population"],
            "revenue": default_state["last_revenue"],
            "debt": default_state["debt"],
            "fixedCosts": default_state["fixed_costs"],
            "backlog": default_state["backlog"],
            "interestRate": default_state["interest_rate"],
            "scores": default_state["scores"],
        }
        decisions = []
        reports = []
        coins = starting_coins(default_state)
        for _ in range(game_rules.YEARS):
            decisions.append({
                "condition": "baseline",
                "allocation": balanced_plan(coins),
                "eventId": None,
                "eventChoice": None,
            })
            replay = simulate(
                decisions,
                with_attribution=False,
                initial_state=initial,
            )
            self.assertNotIn("error", replay)
            reports = replay["years"]
            if replay["next"]:
                coins = replay["next"]["coins"]

        actual = [
            {
                "population": report["population"],
                "revenue": report["revenue"],
                "debt": report["debt"],
                "backlog": report["backlog"],
            }
            for report in reports
        ]
        return {
            "name": "Automated five-year test fixture",
            "city": "Test City",
            "startYear": 2019,
            "endYear": 2023,
            "sourceUrl": "https://example.test/documented-source",
            "sourceNotes": (
                "Generated only for automated testing; not production city data."
            ),
            "initialState": initial,
            "historicalInputs": decisions,
            "actualOutcomes": actual,
        }

class ApiIntegrationTestCase(ApiTestBase, unittest.TestCase):
    def test_health_start_and_events_are_available(self):
        health = self.client.get("/api/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.get_json()["status"], "ok")

        start = self.client.get("/api/simulate/start")
        self.assertEqual(start.status_code, 200)
        self.assertEqual(
            start.get_json()["departments"],
            game_rules.DEPARTMENTS,
        )

        events = self.client.get("/api/events")
        self.assertEqual(events.status_code, 200)
        self.assertGreater(len(events.get_json()["deck"]), 0)

    def test_register_login_and_me_update_and_read_database(self):
        token = self.register()
        user = User.query.filter_by(email="player@example.com").one()
        self.assertNotEqual(user.password_hash, "password123")

        login = self.client.post("/api/auth/login", json={
            "email": "player@example.com",
            "password": "password123",
        })
        self.assertEqual(login.status_code, 200)

        me = self.client.get(
            "/api/auth/me",
            headers=self.headers(token),
        )
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.get_json()["user"]["id"], user.id)

    def test_run_crud_reflects_each_operation_in_database(self):
        token = self.register()

        created = self.create_run(token)
        self.assertEqual(created.status_code, 201)
        run_id = created.get_json()["run"]["id"]
        stored = db.session.get(SimulationRun, run_id)
        self.assertIsNotNone(stored)
        self.assertEqual(stored.name, "My five-year plan")

        listed = self.client.get(
            "/api/runs",
            headers=self.headers(token),
        )
        self.assertEqual(listed.status_code, 200)
        self.assertEqual(len(listed.get_json()["runs"]), 1)

        renamed = self.client.patch(
            f"/api/runs/{run_id}",
            headers=self.headers(token),
            json={"name": "Updated plan"},
        )
        self.assertEqual(renamed.status_code, 200)
        db.session.expire_all()
        self.assertEqual(
            db.session.get(SimulationRun, run_id).name,
            "Updated plan",
        )

        fetched = self.client.get(
            f"/api/runs/{run_id}",
            headers=self.headers(token),
        )
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(fetched.get_json()["run"]["name"], "Updated plan")

        deleted = self.client.delete(
            f"/api/runs/{run_id}",
            headers=self.headers(token),
        )
        self.assertEqual(deleted.status_code, 204)
        self.assertIsNone(db.session.get(SimulationRun, run_id))

    def test_year_submission_persists_input_allocations_and_result(self):
        token = self.register()
        created = self.create_run(token)
        run_id = created.get_json()["run"]["id"]
        coins = starting_coins()
        allocation = balanced_plan(coins)

        submitted = self.client.post(
            f"/api/runs/{run_id}/years",
            headers=self.headers(token),
            json={
                "yearNumber": 1,
                "condition": "baseline",
                "allocation": dict(zip(game_rules.DEPARTMENTS, allocation)),
                "eventId": None,
                "eventChoice": None,
            },
        )
        self.assertEqual(submitted.status_code, 201)

        year = SimulationYear.query.filter_by(
            run_id=run_id,
            year_number=1,
        ).one()
        self.assertEqual(year.condition, "baseline")
        self.assertEqual(
            YearAllocation.query.filter_by(
                simulation_year_id=year.id
            ).count(),
            len(game_rules.DEPARTMENTS),
        )
        result = YearResult.query.filter_by(
            simulation_year_id=year.id
        ).one()
        self.assertEqual(
            result.population,
            submitted.get_json()["year"]["result"]["population"],
        )
        self.assertEqual(
            db.session.get(SimulationRun, run_id).current_year,
            1,
        )

        fetched = self.client.get(
            f"/api/runs/{run_id}",
            headers=self.headers(token),
        ).get_json()["run"]
        self.assertEqual(len(fetched["years"]), 1)
        self.assertEqual(sum(fetched["years"][0]["allocation"].values()), coins)

    def test_invalid_year_does_not_write_partial_database_rows(self):
        token = self.register()
        run_id = self.create_run(token).get_json()["run"]["id"]
        bad = self.client.post(
            f"/api/runs/{run_id}/years",
            headers=self.headers(token),
            json={
                "condition": "baseline",
                "allocation": {
                    department: 0 for department in game_rules.DEPARTMENTS
                },
            },
        )
        self.assertEqual(bad.status_code, 400)
        self.assertIn("expectedCoins", bad.get_json())
        self.assertEqual(
            SimulationYear.query.filter_by(run_id=run_id).count(),
            0,
        )
        self.assertEqual(
            YearResult.query.join(SimulationYear).filter(
                SimulationYear.run_id == run_id
            ).count(),
            0,
        )

    def test_complete_future_run_and_cascade_delete(self):
        token = self.register()
        run_id = self.create_run(token).get_json()["run"]["id"]
        coins = starting_coins()
        last_response = None

        for year_number in range(1, game_rules.YEARS + 1):
            response = self.client.post(
                f"/api/runs/{run_id}/years",
                headers=self.headers(token),
                json={
                    "yearNumber": year_number,
                    "condition": "baseline",
                    "allocation": balanced_plan(coins),
                    "eventId": None,
                    "eventChoice": None,
                },
            )
            self.assertEqual(response.status_code, 201)
            last_response = response.get_json()
            if last_response["next"]:
                coins = last_response["next"]["coins"]

        run = db.session.get(SimulationRun, run_id)
        self.assertEqual(run.status, "completed")
        self.assertEqual(run.current_year, game_rules.YEARS)
        self.assertEqual(len(run.years), game_rules.YEARS)
        self.assertIsNotNone(last_response["final"])

        year_ids = [year.id for year in run.years]
        deleted = self.client.delete(
            f"/api/runs/{run_id}",
            headers=self.headers(token),
        )
        self.assertEqual(deleted.status_code, 204)
        self.assertIsNone(db.session.get(SimulationRun, run_id))
        self.assertEqual(
            SimulationYear.query.filter(
                SimulationYear.id.in_(year_ids)
            ).count(),
            0,
        )
        self.assertEqual(
            YearAllocation.query.filter(
                YearAllocation.simulation_year_id.in_(year_ids)
            ).count(),
            0,
        )
        self.assertEqual(
            YearResult.query.filter(
                YearResult.simulation_year_id.in_(year_ids)
            ).count(),
            0,
        )

    def test_users_cannot_read_each_others_runs(self):
        owner_token = self.register("owner@example.com", "Owner")
        other_token = self.register("other@example.com", "Other")
        run_id = self.create_run(owner_token).get_json()["run"]["id"]

        response = self.client.get(
            f"/api/runs/{run_id}",
            headers=self.headers(other_token),
        )
        self.assertEqual(response.status_code, 404)

    def test_admin_window_and_backtest_persist_full_validation(self):
        admin_token = self.register("admin@example.com", "Admin")
        admin = User.query.filter_by(email="admin@example.com").one()
        admin.role = "admin"
        db.session.commit()

        payload = self.make_backtest_payload()
        created_window = self.client.post(
            "/api/backtests/windows",
            headers=self.headers(admin_token),
            json=payload,
        )
        self.assertEqual(created_window.status_code, 201)
        window_id = created_window.get_json()["window"]["id"]
        self.assertIsNotNone(db.session.get(BacktestWindow, window_id))

        executed = self.client.post(
            "/api/backtests",
            headers=self.headers(admin_token),
            json={
                "windowId": window_id,
                "name": "Fixture validation run",
            },
        )
        self.assertEqual(executed.status_code, 201)
        body = executed.get_json()
        run_id = body["run"]["id"]

        run = db.session.get(SimulationRun, run_id)
        self.assertEqual(run.mode, "backtest")
        self.assertEqual(len(run.years), game_rules.YEARS)
        validation = BacktestResult.query.filter_by(run_id=run_id).one()
        self.assertEqual(validation.direction_accuracy, 100.0)
        self.assertEqual(validation.mean_absolute_percentage_error, 0.0)
        self.assertEqual(
            validation.comparison_json["coverage"],
            100.0,
        )

        fetched = self.client.get(
            f"/api/backtests/{run_id}",
            headers=self.headers(admin_token),
        )
        self.assertEqual(fetched.status_code, 200)
        self.assertEqual(
            fetched.get_json()["validation"]["runId"],
            run_id,
        )

    def test_non_admin_cannot_create_historical_window(self):
        token = self.register()
        response = self.client.post(
            "/api/backtests/windows",
            headers=self.headers(token),
            json=self.make_backtest_payload(),
        )
        self.assertEqual(response.status_code, 403)
        self.assertEqual(BacktestWindow.query.count(), 0)

    def test_backtest_only_scores_metrics_with_published_values(self):
        token = self.register("admin@example.com", "Admin")
        admin = User.query.filter_by(email="admin@example.com").one()
        admin.role = "admin"
        db.session.commit()

        payload = self.make_backtest_payload()
        payload["city"] = "Limited Data City"
        for outcome in payload["actualOutcomes"]:
            outcome.pop("backlog")

        created = self.client.post(
            "/api/backtests/windows",
            headers=self.headers(token),
            json=payload,
        )
        self.assertEqual(created.status_code, 201)
        window = created.get_json()["window"]
        self.assertEqual(
            window["validationMetrics"],
            ["debt", "population", "revenue"],
        )

        executed = self.client.post(
            "/api/backtests",
            headers=self.headers(token),
            json={"windowId": window["id"]},
        )
        self.assertEqual(executed.status_code, 201)
        validation = executed.get_json()["validation"]["comparison"]
        self.assertEqual(
            validation["validationMetrics"],
            ["population", "revenue", "debt"],
        )
        self.assertNotIn("backlog", validation["rows"][0]["metrics"])

    def test_verified_scranton_window_imports_runs_and_scores_only_published_metrics(self):
        token = self.make_admin()
        dataset_path = os.path.join(
            os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
            "data",
            "scranton_2020_2024.json",
        )
        with open(dataset_path, encoding="utf-8") as source:
            payload = json.load(source)["payload"]

        created = self.client.post(
            "/api/backtests/windows",
            headers=self.headers(token),
            json=payload,
        )
        self.assertEqual(created.status_code, 201)
        window = created.get_json()["window"]
        self.assertEqual(window["city"], "Scranton, Pennsylvania")
        self.assertEqual(window["validationMetrics"], ["population", "revenue"])
        stored_window = db.session.get(BacktestWindow, window["id"])
        self.assertEqual(len(stored_window.historical_inputs_json), 5)
        self.assertEqual(len(stored_window.actual_outcomes_json), 5)

        executed = self.client.post(
            "/api/backtests",
            headers=self.headers(token),
            json={
                "windowId": window["id"],
                "name": "Scranton 2020-2024 verified-data test",
            },
        )
        self.assertEqual(executed.status_code, 201)
        body = executed.get_json()
        comparison = body["validation"]["comparison"]
        self.assertEqual(
            comparison["validationMetrics"],
            ["population", "revenue"],
        )
        self.assertEqual(comparison["coverage"], 100.0)
        self.assertEqual(len(comparison["rows"]), 5)

        run_id = body["run"]["id"]
        persisted = db.session.get(SimulationRun, run_id)
        self.assertEqual(persisted.mode, "backtest")
        self.assertEqual(len(persisted.years), 5)
        self.assertIsNotNone(
            BacktestResult.query.filter_by(run_id=run_id).one()
        )


class ExplainApiTestCase(ApiTestBase, unittest.TestCase):
    """EXPLAIN-01..05 — the plain-language endpoint.

    It must answer with no OPENAI_API_KEY configured, which is how the test
    app is built. That is the point of the endpoint: the written answers are
    the product, and the model is optional polish on top of them.
    """

    def finished_run_history(self):
        history, coins = [], starting_coins()
        for _ in range(game_rules.YEARS):
            history.append({"condition": "baseline",
                            "allocation": balanced_plan(coins),
                            "eventId": None, "eventChoice": None})
            replay = simulate(history, with_attribution=False)
            if replay["final"]:
                break
            coins = replay["next"]["coins"]
        return history

    def test_explain_answers_every_preset_question_without_a_key(self):
        self.assertEqual(self.app.config.get("OPENAI_API_KEY", ""), "")
        history = self.finished_run_history()
        before = db.session.query(SimulationRun).count()
        for question in ("what_happened", "money", "people", "next_time"):
            response = self.client.post("/api/explain", json={
                "years": history, "questionId": question})
            self.assertEqual(response.status_code, 200, question)
            body = response.get_json()
            self.assertEqual(body["source"], "written")
            self.assertGreater(len(body["answer"]), 60)
            self.assertEqual(len(body["questions"]), 4)
        # A read-only explanation must not write anything.
        self.assertEqual(db.session.query(SimulationRun).count(), before)

    def test_explain_accepts_a_free_text_question(self):
        response = self.client.post("/api/explain", json={
            "years": self.finished_run_history(),
            "question": "why did my city run out of money"})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.get_json()["answer"].strip())

    def test_explain_rejects_an_invalid_run(self):
        response = self.client.post("/api/explain", json={
            "years": [{"condition": "not-a-condition",
                       "allocation": [3, 3, 3, 3, 3, 3]}]})
        self.assertEqual(response.status_code, 400)
        self.assertIn("error", response.get_json())

    def test_explain_never_leaks_the_api_key(self):
        body = self.client.post("/api/explain", json={
            "years": self.finished_run_history(),
            "questionId": "money"}).get_json()
        self.assertNotIn("apiKey", body)
        self.assertNotIn("api_key", str(body).lower())


class AdminRulesApiTestCase(ApiTestBase, unittest.TestCase):
    """ADMIN-RULE-01..09 — the bible editor."""

    def test_version_one_is_seeded_from_code_with_a_citation_on_every_value(self):
        rule_sets = db.session.query(RuleSet).all()
        self.assertEqual(len(rule_sets), 1)
        self.assertTrue(rule_sets[0].is_active)
        self.assertEqual(rule_sets[0].version, 1)
        coefficients = db.session.query(RuleCoefficient).all()
        self.assertEqual(len(coefficients), len(game_rules.EDITABLE))
        for item in coefficients:
            self.assertTrue(item.source_citation.strip(),
                            f"{item.key} was stored with no citation")
            self.assertEqual(item.value, float(game_rules.defaults()[item.key]))

    def test_active_rules_are_public_and_match_the_database(self):
        response = self.client.get("/api/rules/active")
        self.assertEqual(response.status_code, 200)
        payload = response.get_json()["ruleSet"]
        row = db.session.query(RuleSet).filter_by(is_active=True).first()
        self.assertEqual(payload["version"], row.version)
        self.assertEqual(payload["coefficientCount"], len(row.coefficients))

    def test_a_player_token_cannot_reach_the_editor(self):
        token = self.register(email="notadmin@example.com")
        for method, path in (("get", "/api/admin/rules"),
                             ("get", "/api/admin/events"),
                             ("get", "/api/admin/analytics")):
            response = getattr(self.client, method)(path, headers=self.headers(token))
            self.assertEqual(response.status_code, 403, path)
        self.assertEqual(db.session.query(RuleSet).count(), 1)

    def test_an_anonymous_request_cannot_reach_the_editor(self):
        self.assertEqual(self.client.get("/api/admin/rules").status_code, 401)

    def test_publishing_a_version_writes_rows_and_changes_the_engine(self):
        token = self.make_admin()
        before_coins = self.client.get("/api/simulate/start").get_json()["startCoins"]

        response = self.client.post("/api/admin/rules", headers=self.headers(token), json={
            "name": "v2 higher tax take",
            "notes": "Integration test.",
            "changes": [{
                "key": "TAX_PER_10K",
                "value": 16.5,
                "sourceCitation": "Scranton 2025 adopted budget total revenue "
                                  "divided by 2020 Census population.",
                "sourceUrl": "https://scrantonpa.gov/",
            }],
            "activate": True,
        })
        self.assertEqual(response.status_code, 201)
        payload = response.get_json()
        self.assertEqual(payload["ruleSet"]["version"], 2)
        self.assertEqual(payload["changedKeys"], ["TAX_PER_10K"])

        # Database: two versions, exactly one active, the edit stored with its source.
        self.assertEqual(db.session.query(RuleSet).count(), 2)
        self.assertEqual(db.session.query(RuleSet).filter_by(is_active=True).count(), 1)
        stored = (db.session.query(RuleCoefficient)
                  .filter_by(rule_set_id=payload["ruleSet"]["id"], key="TAX_PER_10K").one())
        self.assertEqual(stored.value, 16.5)
        self.assertIn("Scranton", stored.source_citation)

        # Version 1 is untouched, which is what makes old runs reproducible.
        first = db.session.query(RuleSet).filter_by(version=1).one()
        self.assertEqual({item.key: item.value for item in first.coefficients}["TAX_PER_10K"],
                         float(game_rules.defaults()["TAX_PER_10K"]))

        # And the live game actually changed.
        after_coins = self.client.get("/api/simulate/start").get_json()["startCoins"]
        self.assertNotEqual(before_coins, after_coins)

    def test_a_coefficient_change_without_a_citation_is_refused(self):
        token = self.make_admin()
        response = self.client.post("/api/admin/rules", headers=self.headers(token), json={
            "name": "no source", "changes": [{"key": "TAX_PER_10K", "value": 20}]})
        self.assertEqual(response.status_code, 400)
        self.assertIn("sourceCitation", response.get_json()["error"])
        self.assertEqual(db.session.query(RuleSet).count(), 1)

    def test_a_key_that_is_not_editable_is_refused(self):
        token = self.make_admin()
        response = self.client.post("/api/admin/rules", headers=self.headers(token), json={
            "name": "structure edit",
            "changes": [{"key": "DEPARTMENTS", "value": 3,
                         "sourceCitation": "a citation long enough to pass"}]})
        self.assertEqual(response.status_code, 400)
        self.assertIn("editableKeys", response.get_json())
        self.assertEqual(db.session.query(RuleSet).count(), 1)

    def test_activating_switches_exactly_one_version_on(self):
        token = self.make_admin()
        created = self.client.post("/api/admin/rules", headers=self.headers(token), json={
            "name": "draft version",
            "changes": [{"key": "TERM_GOOD", "value": 30.0,
                         "sourceCitation": "Lowered for a classroom demonstration."}],
        }).get_json()["ruleSet"]
        self.assertFalse(created["isActive"])

        response = self.client.post(f"/api/admin/rules/{created['id']}/activate",
                                    headers=self.headers(token))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(db.session.query(RuleSet).filter_by(is_active=True).count(), 1)
        self.assertEqual(db.session.query(RuleSet).filter_by(is_active=True).one().version, 2)
        self.assertEqual(response.get_json()["appliedOverrides"], {"TERM_GOOD": 30.0})

    def test_the_active_version_cannot_be_deleted(self):
        token = self.make_admin()
        active = db.session.query(RuleSet).filter_by(is_active=True).one()
        response = self.client.delete(f"/api/admin/rules/{active.id}",
                                      headers=self.headers(token))
        self.assertEqual(response.status_code, 409)
        self.assertEqual(db.session.query(RuleSet).count(), 1)

    def test_a_version_used_by_a_run_cannot_be_deleted(self):
        admin_token = self.make_admin()
        player_token = self.register(email="p2@example.com")
        run_id = self.create_run(player_token).get_json()["run"]["id"]
        used_version = db.session.get(SimulationRun, run_id).rule_set_id
        self.assertIsNotNone(used_version)

        self.client.post("/api/admin/rules", headers=self.headers(admin_token), json={
            "name": "v2", "activate": True,
            "changes": [{"key": "TERM_GOOD", "value": 30.0,
                         "sourceCitation": "Lowered for a classroom demonstration."}]})
        response = self.client.delete(f"/api/admin/rules/{used_version}",
                                      headers=self.headers(admin_token))
        self.assertEqual(response.status_code, 409)
        self.assertIn("reproducibility", response.get_json()["error"])

    def test_an_unused_inactive_version_can_be_deleted(self):
        token = self.make_admin()
        created = self.client.post("/api/admin/rules", headers=self.headers(token), json={
            "name": "throwaway",
            "changes": [{"key": "TERM_GOOD", "value": 31.0,
                         "sourceCitation": "A draft that will be withdrawn."}]}).get_json()
        rule_set_id = created["ruleSet"]["id"]
        response = self.client.delete(f"/api/admin/rules/{rule_set_id}",
                                      headers=self.headers(token))
        self.assertEqual(response.status_code, 200)
        self.assertIsNone(db.session.get(RuleSet, rule_set_id))
        self.assertEqual(db.session.query(RuleCoefficient)
                         .filter_by(rule_set_id=rule_set_id).count(), 0)


class AdminEventsAndAnalyticsTestCase(ApiTestBase, unittest.TestCase):
    """ADMIN-EVT-01..03 and ADMIN-AN-01..02."""

    def test_disabling_a_card_removes_it_from_the_public_deck(self):
        token = self.make_admin()
        before = len(self.client.get("/api/events").get_json()["deck"])

        response = self.client.patch("/api/admin/events/flash_flood",
                                     headers=self.headers(token), json={"enabled": False})
        self.assertEqual(response.status_code, 200)
        self.assertFalse(response.get_json()["setting"]["enabled"])

        row = db.session.query(EventCardSetting).filter_by(event_id="flash_flood").one()
        self.assertFalse(row.enabled)
        self.assertEqual(row.updated_by_id,
                         db.session.query(User).filter_by(role="admin").one().id)

        after = self.client.get("/api/events").get_json()["deck"]
        self.assertEqual(len(after), before - 1)
        self.assertNotIn("flash_flood", [card["id"] for card in after])
        self.assertNotIn("flash_flood",
                         self.client.get("/api/simulate/start").get_json()["eligibleEvents"])

    def test_an_unknown_card_is_rejected_and_writes_nothing(self):
        token = self.make_admin()
        response = self.client.patch("/api/admin/events/not_a_card",
                                     headers=self.headers(token), json={"enabled": False})
        self.assertEqual(response.status_code, 404)
        self.assertEqual(db.session.query(EventCardSetting).count(), 0)

    def test_an_empty_patch_is_rejected(self):
        token = self.make_admin()
        response = self.client.patch("/api/admin/events/flash_flood",
                                     headers=self.headers(token), json={})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(db.session.query(EventCardSetting).count(), 0)

    def test_analytics_counts_match_the_database(self):
        admin_token = self.make_admin()
        player_token = self.register(email="p3@example.com")
        self.create_run(player_token, name="run one")
        self.create_run(player_token, name="run two")

        body = self.client.get("/api/admin/analytics",
                               headers=self.headers(admin_token)).get_json()
        self.assertEqual(body["totals"]["runs"], db.session.query(SimulationRun).count())
        self.assertEqual(body["totals"]["players"], 1)
        self.assertEqual(body["runsByStatus"]["draft"], 2)
        self.assertEqual(body["runsByMode"]["future"], 2)
        self.assertEqual(body["activeRuleSet"]["version"], 1)

    def test_analytics_reports_where_unfinished_runs_stopped(self):
        admin_token = self.make_admin()
        player_token = self.register(email="p4@example.com")
        run_id = self.create_run(player_token).get_json()["run"]["id"]
        coins = self.client.get("/api/simulate/start").get_json()["startCoins"]
        self.client.post(f"/api/runs/{run_id}/years", headers=self.headers(player_token),
                         json={"yearNumber": 1, "condition": "baseline",
                               "allocation": balanced_plan(coins)})

        body = self.client.get("/api/admin/analytics",
                               headers=self.headers(admin_token)).get_json()
        self.assertEqual(body["abandonedAtYear"], {"1": 1})
        self.assertEqual(body["totals"]["yearsSettled"], 1)


class DocumentationCoverageTestCase(unittest.TestCase):
    """DOC-01..02 — the specification must describe every route that exists.

    An API document is only useful if it is complete, and the usual way it
    stops being complete is that somebody adds a route and forgets. This walks
    Flask's own URL map and compares it to the specification's index table, so
    forgetting fails the build instead of shipping quietly.
    """

    @staticmethod
    def coded_routes():
        from app import app as live_app
        routes = set()
        for rule in live_app.url_map.iter_rules():
            path = str(rule)
            if not path.startswith("/api"):
                continue
            path = re.sub(r"<[^>]+>", "<id>", path)
            for method in rule.methods:
                if method in {"GET", "POST", "PATCH", "PUT", "DELETE"}:
                    routes.add((method, path))
        return routes

    @staticmethod
    def documented_routes():
        spec = os.path.join(DOCS, "API_SPECIFICATION.md")
        if not os.path.exists(spec):
            return None
        with open(spec, encoding="utf-8") as handle:
            text = handle.read()
        return {(method, re.sub(r"<[^>]+>", "<id>", path)) for method, path
                in re.findall(r"\| `(GET|POST|PATCH|PUT|DELETE)` \| `([^`]+)`", text)}

    def test_every_route_appears_in_the_api_specification(self):
        documented = self.documented_routes()
        if documented is None:
            self.skipTest("docs/API_SPECIFICATION.md not generated yet — run "
                          "scripts/capture_api_samples.py then scripts/build_api_spec.py")
        missing = self.coded_routes() - documented
        self.assertFalse(missing, "Routes with no entry in API_SPECIFICATION.md: "
                                  + ", ".join(f"{m} {p}" for m, p in sorted(missing))
                                  + ". Regenerate the specification.")

    def test_the_specification_does_not_document_routes_that_were_removed(self):
        documented = self.documented_routes()
        if documented is None:
            self.skipTest("specification not generated yet")
        stale = documented - self.coded_routes()
        self.assertFalse(stale, "Documented but no longer implemented: "
                                + ", ".join(f"{m} {p}" for m, p in sorted(stale)))


if __name__ == "__main__":
    unittest.main()
