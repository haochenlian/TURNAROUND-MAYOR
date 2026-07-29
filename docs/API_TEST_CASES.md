# Turnaround Mayor — API Test Cases

This document describes the API tests that are implemented in
`server/tests/test_api.py`. It is intentionally limited to tests that currently
run. Expected results are checked at both the HTTP layer and, for write
operations, directly against SQLAlchemy database objects.

## 1. Test environment and method

- Framework: Python `unittest` with the Flask test client
- Application: the real `create_app()` factory
- Test database: a new in-memory SQLite database for every test
- ORM integration: the same SQLAlchemy models and relationships used by the
  application
- Authentication: real JWT registration/login flow
- Isolation: `db.create_all()` before each test and `db.drop_all()` after it
- Result command: `server/venv/bin/python scripts/run_tests_and_report.py`

The in-memory database makes the tests repeatable, but the tests still execute
the complete route → validation → engine → SQLAlchemy → response path. The
Milestone 2 video should additionally run `scripts/demo_db_evidence.py`
against the configured development database so the table changes are visible
after each REST operation.

## 2. Public, authentication, saved-run, and backtest integration tests

| ID | Implemented test method | Request or operation | Expected API result | Database evidence checked |
|---|---|---|---|---|
| API-01 | `test_health_start_and_events_are_available` | `GET /api/health`, `GET /api/simulate/start`, and `GET /api/events` | All return `200`; health is `ok`; departments match the engine; the event deck is not empty | No direct database assertion in this test |
| API-02 | `test_register_login_and_me_update_and_read_database` | Register, log in, then call `GET /api/auth/me` | Register `201`; login and profile `200`; returned user ID matches the saved user | One `users` row exists and `password_hash` is not the raw password |
| API-03 | `test_run_crud_reflects_each_operation_in_database` | Create, list, rename, read, and delete one saved run | `POST` returns `201`; reads/patch return `200`; delete returns `204` with no response body | Inserted run exists; renamed value is stored; deleted run no longer exists |
| API-04 | `test_year_submission_persists_input_allocations_and_result` | Submit a valid balanced Year 1 to `POST /api/runs/{id}/years` | `201`; returned result and nested run data are complete | One `simulation_years`, six `year_allocations`, and one `year_results` row exist; run advances to Year 1 |
| API-05 | `test_invalid_year_does_not_write_partial_database_rows` | Submit an allocation that spends zero instead of the required wallet | `400` with `expectedCoins` | No year or result row is inserted |
| API-06 | `test_complete_future_run_and_cascade_delete` | Submit five sequential valid years, then delete the run | Each year returns `201`; final response exists; delete returns `204` | Run becomes `completed` at Year 5; deleting it removes its years, allocations, and results |
| API-07 | `test_users_cannot_read_each_others_runs` | A second authenticated user requests the owner's run | `404` so the run is not disclosed | No direct post-request database assertion in this test |
| API-08 | `test_admin_window_and_backtest_persist_full_validation` | Admin creates a five-year historical window, runs a backtest, and reads it | Window and backtest return `201`; read returns `200`; exact fixture produces 100% direction accuracy and 0% MAPE | Window exists; run mode is `backtest`; run has five related years; one backtest result stores the asserted metrics |
| API-09 | `test_non_admin_cannot_create_historical_window` | Player posts to `POST /api/backtests/windows` | `403` | No `backtest_windows` row is inserted |
| API-10 | `test_backtest_only_scores_metrics_with_published_values` | Create a window whose published outcomes omit backlog, then run it | `201`; validation metrics include population, revenue, and debt but not backlog | Created window is reused by the backtest; this test checks the returned metric set rather than a direct row count |
| API-11 | `test_verified_scranton_window_imports_runs_and_scores_only_published_metrics` | Load the checked-in Scranton 2020–2024 dataset, create its window, and run the backtest | Window and run return `201`; only population and General Fund revenue are scored; coverage is 100% | The five inputs and five published outcomes are stored; the backtest creates a five-year run and one `backtest_results` row |

## 3. Plain-language explanation endpoint tests

These tests call the public `POST /api/explain` route. They run with no
`OPENAI_API_KEY`, proving that the written explanation path is a complete
backend feature and that an external AI service is optional.

| ID | Implemented test method | Input | Expected API result | Database evidence checked |
|---|---|---|---|---|
| EXPLAIN-01 | `test_explain_answers_every_preset_question_without_a_key` | A completed five-year history and each preset `questionId` | `200`; `source` is `written`; answer is non-empty; four question choices are returned | `simulation_runs` count is unchanged |
| EXPLAIN-02 | `test_explain_accepts_a_free_text_question` | A completed history and a free-text question | `200` with a non-empty answer | No direct database assertion in this test |
| EXPLAIN-03 | `test_explain_rejects_an_invalid_run` | History containing an unknown economic condition | `400` with `error` | No direct database assertion in this test |
| EXPLAIN-04 | `test_explain_never_leaks_the_api_key` | A valid explanation request | Response contains neither `apiKey` nor `api_key` | No direct database assertion in this test |

## 4. Administrator rule-version tests

| ID | Implemented test method | Request or operation | Expected API result | Database evidence checked |
|---|---|---|---|---|
| RULE-01 | `test_version_one_is_seeded_from_code_with_a_citation_on_every_value` | Start the app with an empty database | Version 1 is available and active | One rule set exists; coefficient count equals `EDITABLE`; every value and citation is stored |
| RULE-02 | `test_active_rules_are_public_and_match_the_database` | `GET /api/rules/active` | `200`; public rule version and coefficient count | Response matches the active `rule_sets` row |
| RULE-03 | `test_a_player_token_cannot_reach_the_editor` | Player calls the three administrator read endpoints | Each request returns `403` | Rule-set count remains one |
| RULE-04 | `test_an_anonymous_request_cannot_reach_the_editor` | No token on `GET /api/admin/rules` | `401` | No write |
| RULE-05 | `test_publishing_a_version_writes_rows_and_changes_the_engine` | Admin publishes and activates a sourced `TAX_PER_10K` change | `201`; version 2 and `changedKeys` returned; the live starting wallet changes | Two rule sets, exactly one active; sourced coefficient saved; version 1 unchanged |
| RULE-06 | `test_a_coefficient_change_without_a_citation_is_refused` | Publish a coefficient without `sourceCitation` | `400` mentioning `sourceCitation` | No new rule set |
| RULE-07 | `test_a_key_that_is_not_editable_is_refused` | Attempt to edit `DEPARTMENTS` | `400` with `editableKeys` | No new rule set |
| RULE-08 | `test_activating_switches_exactly_one_version_on` | Create a draft, then `POST /api/admin/rules/{id}/activate` | `200` and the applied override is returned | Exactly one rule set is active and it is version 2 |
| RULE-09 | `test_the_active_version_cannot_be_deleted` | Delete the active rule version | `409` | Active row remains |
| RULE-10 | `test_a_version_used_by_a_run_cannot_be_deleted` | Delete an inactive version referenced by a saved run | `409` mentioning reproducibility | The run's `rule_set_id` is confirmed before deletion; no direct post-request row-count assertion |
| RULE-11 | `test_an_unused_inactive_version_can_be_deleted` | Delete an unused inactive draft | `200` | Rule set and its coefficient rows are removed |

## 5. Administrator event and analytics tests

| ID | Implemented test method | Request or operation | Expected API result | Database evidence checked |
|---|---|---|---|---|
| ADMIN-01 | `test_disabling_a_card_removes_it_from_the_public_deck` | `PATCH /api/admin/events/flash_flood` with `{"enabled": false}` | `200`; setting is disabled; card disappears from `/api/events` and `/api/simulate/start` | One `event_card_settings` row stores `enabled=false` and the administrator ID |
| ADMIN-02 | `test_an_unknown_card_is_rejected_and_writes_nothing` | Patch `not_a_card` | `404` | No setting row |
| ADMIN-03 | `test_an_empty_patch_is_rejected` | Patch a valid card with `{}` | `400` | No setting row |
| ADMIN-04 | `test_analytics_counts_match_the_database` | Create two player runs, then `GET /api/admin/analytics` | `200`; totals, mode, status, and active rule version are correct | Returned counts equal direct database counts |
| ADMIN-05 | `test_analytics_reports_where_unfinished_runs_stopped` | Save Year 1 of a draft, then read analytics | `200`; `abandonedAtYear` is `{"1": 1}` | `yearsSettled` equals the saved-year count |

## 6. API documentation coverage tests

| ID | Implemented test method | Check | Expected result |
|---|---|---|---|
| DOC-01 | `test_every_route_appears_in_the_api_specification` | Compare Flask's URL map with the endpoint-index rows in `API_SPECIFICATION.md` | No implemented method-and-path pair is missing |
| DOC-02 | `test_the_specification_does_not_document_routes_that_were_removed` | Compare specification rows back to Flask's URL map | No stale method-and-path pair is documented |

The current Flask application registers **29 unique method-and-path
endpoints**. One test method may exercise several endpoints, which is why there
are 33 API test methods rather than one test per endpoint.

## 7. Supporting engine and explanation tests

`scripts/run_tests_and_report.py` also runs:

- `server/test_explain.py`: 12 unit tests for question handling, fallback
  wording, and safe optional model behavior
- `server/tests/test_engine.py`: 48 unit tests for simulation rules,
  determinism, event eligibility/effects, yearly wallet changes, backtest
  metrics, and attribution

Their exact names and latest pass/fail status are recorded in
`API_TEST_RESULTS.md`. This document does not claim additional API cases that
are not implemented.

## 8. Reproduce the evidence

```bash
# Run all 93 tests and regenerate docs/API_TEST_RESULTS.md
server/venv/bin/python scripts/run_tests_and_report.py

# Capture 40 real request/response examples and regenerate the API document
server/venv/bin/python scripts/capture_api_samples.py
server/venv/bin/python scripts/build_api_spec.py

# With the development server and database configured, show table changes
# after each REST operation for the Milestone 2 video
server/venv/bin/python scripts/demo_db_evidence.py
```
