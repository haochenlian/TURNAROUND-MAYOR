# Milestone 2 Video Script (6–10 minutes)

The words under **Script** are the English words to say. The notes under
**画面提示** are Chinese reminders for what to show on screen.

## Before recording

Run these commands once from the project root:

```bash
./server/venv/bin/python scripts/run_tests_and_report.py
./server/venv/bin/python scripts/capture_api_samples.py
./server/venv/bin/python scripts/build_api_spec.py
./server/venv/bin/python scripts/build_postman_collection.py
```

Start a clean temporary database in Terminal 1:

```bash
cd server
export DEMO_DB="/tmp/turnaround-milestone2-video-$(date +%s).db"
echo "$DEMO_DB" > /tmp/turnaround-milestone2-db-path
export DATABASE_URL="sqlite:///$DEMO_DB"
./venv/bin/python app.py
```

Keep Terminal 2 ready for the live API/database demonstration:

```bash
DEMO_DB=$(< /tmp/turnaround-milestone2-db-path)
./server/venv/bin/python scripts/demo_db_evidence.py --db "$DEMO_DB" --pause 0.4
```

Open these files before recording:

1. GitHub repository or Draft PR
2. `server/app.py`
3. `server/models.py`
4. `docs/DATABASE_DESIGN.md`
5. `docs/API_SPECIFICATION.md`
6. `docs/API_TEST_RESULTS.md`

---

## 0:00–0:35 — Introduction

### Script

> Hello, my name is Haochen Lian. This is the backend demonstration for
> Milestone 2 of my capstone project, Turnaround Mayor.
>
> Turnaround Mayor is a city budget simulator. A user manages five yearly
> budgets, and the system saves the budget, economic condition, outside event,
> and city result for each year. The system can also test the model against
> Scranton public data from 2020 through 2024.
>
> I will show the backend code, 29 REST API endpoints, 10 database tables, 93
> automated tests, and direct database evidence after the REST operations.

### 画面提示

- 打开 GitHub 仓库首页。
- 让老师看到 repository 名称和主要目录：`client`、`server`、`docs`、`scripts`。

---

## 0:35–1:20 — Backend code

### Script

> The backend uses Flask and SQLAlchemy. The application factory in `app.py`
> connects the database and registers each group of routes.
>
> The routes are separated by purpose. `runs.py` saves Future Scenario runs.
> `backtests.py` stores historical windows and validates the model.
> `admin.py` manages rule versions, event settings, and analytics.
> `explain.py` gives plain-language explanations.
>
> The calculations are separated into `server/engine`. An API validates the
> input, calls the engine, and saves the result. With the same rule version
> and the same inputs, the result can be reproduced.

### 画面提示

- 打开 `server/app.py`，指出 `create_app()` 和 blueprint 注册。
- 打开 `server/backtests.py`，指出 `validate_window_payload()`。
- 快速打开 `server/engine/simulate.py`，指出 `simulate()`，不用逐行讲。

---

## 1:20–2:05 — Database design

### Script

> The database has 10 tables.
>
> `users` stores accounts. `simulation_runs` stores one complete simulation,
> and `simulation_years` stores each year inside it. Every year has six
> `year_allocations` rows and one `year_results` row.
>
> `backtest_windows` stores five years of historical inputs and published
> outcomes. `backtest_results` stores the accuracy comparison.
>
> The administrator tables are `rule_sets`, `rule_coefficients`, and
> `event_card_settings`. Every run records its rule version, so publishing a
> new rule does not change an old result.
>
> Foreign keys and cascade deletion keep related rows consistent.

### 画面提示

- 打开 `docs/DATABASE_DESIGN.md`。
- 先展示 ER diagram，再展示 10 张表的列表。
- 指一下 `source_citation` 是 required，说明系数必须有来源。

---

## 2:05–2:50 — API list and sample JSON

### Script

> The backend has 29 unique method-and-path endpoints. They cover
> authentication, simulation, saved runs, explanations, historical backtests,
> and administrator functions.
>
> `API_SPECIFICATION.md` gives the method, URL, permission, database effect,
> and complete sample JSON input and output for every endpoint.
>
> The examples are not typed by hand. `capture_api_samples.py` calls a real
> Flask application and records the responses. A documentation test compares
> the Flask route map with this document, so a missing or outdated endpoint
> causes the test to fail.

### 画面提示

- 打开 `docs/API_SPECIFICATION.md` 顶部，展示 29 个 endpoints。
- 滚到 `POST /api/runs/<id>/years`，展示完整 JSON input 和 output。
- 快速展示 Postman collection 的 9 个 folders 和 39 个 requests。

---

## 2:50–3:15 — Test results

### Script

> The project has 93 automated tests, and all of them pass. Thirty-three tests
> cover the APIs and database, 12 cover the explanation layer, and 48 cover the
> simulation engine.
>
> A write test checks the HTTP status, the JSON, and the database rows. A
> rejected request also checks that no partial data was written.

### 画面提示

- 打开 `docs/API_TEST_RESULTS.md` 顶部。
- 停在 `93 tests`, `0 failures`, `ALL PASSED` 的汇总表。

---

## 3:15–6:35 — Live REST API and database evidence

### 画面提示

在 Terminal 2 运行：

```bash
DEMO_DB=$(< /tmp/turnaround-milestone2-db-path)
./server/venv/bin/python scripts/demo_db_evidence.py --db "$DEMO_DB" --pause 0.4
```

### Script

> This script sends HTTP requests to the running server and then queries the
> same SQLite database. Every step shows the request, response, and affected
> rows.

#### Registration

> Registration returns HTTP 201, and the `users` table changes from zero rows
> to one. The request contains a normal password, but the database contains
> only a password hash.
>
> Registering the same email again returns 409. The table still has one row, so
> the rejected write did not create bad data.

#### Saved run and Year 1

> Creating a saved run adds one `simulation_runs` row.
>
> Submitting Year 1 is the most important write. One REST operation adds one
> `simulation_years` row, six `year_allocations` rows, and one
> `year_results` row. It also updates `current_year` from zero to one.
>
> If I skip ahead and submit Year 5, the API returns 409. The database still
> contains only Year 1, with no partial Year 5 data.

#### Scranton backtest

> The administrator imports the verified Scranton 2020 through 2024 window.
> One `backtest_windows` row stores five historical inputs and five published
> outcomes.
>
> I score only two consistently published metrics: Census population and
> audited General Fund revenue. Debt, maintenance backlog, and service scores
> are clearly labeled model inputs. They are not presented as real Scranton
> measurements.
>
> Running the backtest adds one completed run, five years, 30 department
> allocations, five yearly results, and one backtest result. The current
> result is 70 percent direction accuracy, 7.21 percent mean absolute
> percentage error, and 100 percent five-year coverage. I report the error
> honestly instead of changing the model to force a perfect match.

#### Administrator rules

> Publishing a sourced rule version adds a new `rule_sets` row and its
> `rule_coefficients`. The old version is preserved.
>
> Publishing a coefficient without a citation returns 400, and no new version
> is saved. The system does not accept an unexplained coefficient.

#### Delete and cascade

> Finally, deleting the player's Future Scenario run also removes its related
> year, six allocations, and yearly result through cascade deletion. It does
> not remove the separate backtest run.

### 画面提示

重点停留在这些步骤：

- STEP 2：`users 0 -> 1`
- STEP 3：错误请求后 No table changed
- STEP 6：1 year + 6 allocations + 1 result
- STEP 7：乱序提交被拒绝，数据库不变
- STEP 11：Scranton window 存入数据库
- STEP 12：backtest 写入五年和 accuracy
- STEP 13/14：有 citation 成功、无 citation 失败
- STEP 17：cascade delete

其他步骤可以快速滚过。

---

## 6:35–7:35 — Problems and solutions

### Script

> I solved four important backend problems.
>
> First, the yearly wallet can change. Year 1 may have 18 coins, but Year 2 may
> have 17. The backend calculates the required wallet from the previous result.
> A wrong total is rejected with `expectedCoins`, and no year is saved.
>
> Second, changing a rule could make an old run impossible to reproduce. I
> solved this with rule versioning. A change creates a new version, each run
> stores its `rule_set_id`, and a version used by a run cannot be deleted.
>
> Third, Scranton does not publish data in the same six-department structure as
> fictional Ashford. I did not invent matching values. The backtest scores only
> population and General Fund revenue, and labels the other inputs as model
> assumptions or proxies.
>
> Fourth, API documentation can become outdated. I generate the examples from
> real requests and responses, and a test compares the documentation with the
> Flask route map.

### 画面提示

- 可以回到 `server/tests/test_api.py`，指一下 invalid year 和 Scranton test。
- 不需要详细讲每一行代码。

---

## 7:35–8:00 — Conclusion

### Script

> In summary, the backend is fully integrated with the database. All 29 APIs
> are implemented with sample JSON, the 10 tables store accounts, simulations,
> historical validation, and administrator settings, and all 93 tests pass.
>
> The live demonstration showed the database result after each REST operation.
> The code, database design, API specification, test cases, test results,
> Scranton sources, and Postman collection are available in my GitHub
> repository. Thank you.

### 画面提示

- 最后切回 GitHub Draft PR 或 repository 页面。
- 让 GitHub URL 在画面上停留几秒钟。

---

## Final checklist（录完后检查）

- [ ] 视频时长 6–10 分钟
- [ ] 有清楚的英文声音
- [ ] 显示 GitHub repository URL
- [ ] 显示 backend code
- [ ] 显示 10 张表和 ER diagram
- [ ] 显示 29 个 API 和至少一个完整 JSON example
- [ ] 显示 93 tests、0 failures
- [ ] 显示注册后的 `users` 更新
- [ ] 显示一年提交后的 1 + 6 + 1 数据库记录
- [ ] 显示错误请求没有写入数据库
- [ ] 显示 Scranton backtest 和 accuracy
- [ ] 显示 cascade delete
- [ ] 讲至少两个 problems and solutions
