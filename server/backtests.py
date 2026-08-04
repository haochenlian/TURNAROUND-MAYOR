"""Historical dataset administration and persisted backtest execution."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required
from sqlalchemy.exc import IntegrityError

from engine import rules as game_rules
from engine.simulate import simulate, state_from_overrides
from models import (
    db,
    User,
    SimulationRun,
    BacktestWindow,
    BacktestResult,
)
from services import normalize_decision, persist_year


bp = Blueprint("backtests", __name__, url_prefix="/api/backtests")
SUPPORTED_METRICS = ("population", "revenue", "debt", "backlog", "satisfaction")
ENGINE_START_FIELDS = (
    "population",
    "revenue",
    "debt",
    "fixedCosts",
    "backlog",
    "interestRate",
)


def current_user():
    return db.session.get(User, int(get_jwt_identity()))


def validate_window_payload(data):
    required_text = ("name", "city", "sourceUrl")
    for field in required_text:
        if not isinstance(data.get(field), str) or not data[field].strip():
            return None, f"{field} is required."

    start_year = data.get("startYear")
    end_year = data.get("endYear")
    if (
        isinstance(start_year, bool)
        or not isinstance(start_year, int)
        or isinstance(end_year, bool)
        or not isinstance(end_year, int)
        or end_year - start_year != 4
    ):
        return None, "A backtest window must contain five inclusive years."

    initial = data.get("initialState")
    if not isinstance(initial, dict):
        return None, "initialState must be an object."
    for field in ENGINE_START_FIELDS:
        value = initial.get(field)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, f"initialState.{field} must be a number."

    raw_inputs = data.get("historicalInputs")
    if not isinstance(raw_inputs, list) or len(raw_inputs) != game_rules.YEARS:
        return None, "historicalInputs must contain exactly five yearly decisions."
    inputs = []
    for index, item in enumerate(raw_inputs):
        if not isinstance(item, dict):
            return None, f"historicalInputs[{index}] must be an object."
        decision, error = normalize_decision(item, index + 1)
        if error:
            return None, f"historicalInputs[{index}]: {error}"
        inputs.append({
            key: decision[key]
            for key in ("condition", "allocation", "eventId", "eventChoice")
        })

    outcomes = data.get("actualOutcomes")
    if not isinstance(outcomes, list) or len(outcomes) != game_rules.YEARS:
        return None, "actualOutcomes must contain exactly five yearly outcomes."
    first_outcome = outcomes[0] if isinstance(outcomes[0], dict) else {}
    validation_metrics = [
        metric for metric in SUPPORTED_METRICS if metric in first_outcome
    ]
    unknown_metrics = (
        set(first_outcome) - set(SUPPORTED_METRICS) - {"yearNumber"}
    )
    if unknown_metrics:
        return None, (
            "actualOutcomes contains unsupported metric(s): "
            + ", ".join(sorted(unknown_metrics))
            + "."
        )
    if not validation_metrics:
        return None, (
            "actualOutcomes must include at least one supported metric: "
            + ", ".join(SUPPORTED_METRICS)
            + "."
        )
    for metric in validation_metrics:
        value = initial.get(metric)
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return None, (
                f"initialState.{metric} is required because that metric is "
                "used for validation."
            )

    cleaned_outcomes = []
    for index, item in enumerate(outcomes):
        if not isinstance(item, dict):
            return None, f"actualOutcomes[{index}] must be an object."
        item_metrics = {
            key for key in item if key != "yearNumber"
        }
        if item_metrics != set(validation_metrics):
            return None, (
                "Every actualOutcomes row must contain the same validation "
                "metrics."
            )
        cleaned = {"yearNumber": index + 1}
        for metric in validation_metrics:
            value = item.get(metric)
            if isinstance(value, bool) or not isinstance(value, (int, float)):
                return None, (
                    f"actualOutcomes[{index}].{metric} must be a number."
                )
            cleaned[metric] = value
        cleaned_outcomes.append(cleaned)

    validation_run = simulate(
        inputs,
        with_attribution=False,
        initial_state=initial,
    )
    if "error" in validation_run:
        return None, (
            "The historical inputs cannot be replayed by the engine: "
            + validation_run["error"]
        )

    return {
        "name": data["name"].strip(),
        "city": data["city"].strip(),
        "start_year": start_year,
        "end_year": end_year,
        "source_url": data["sourceUrl"].strip(),
        "source_notes": (data.get("sourceNotes") or "").strip() or None,
        "initial_state_json": initial,
        "historical_inputs_json": inputs,
        "actual_outcomes_json": cleaned_outcomes,
    }, None


def sign(value, tolerance=1e-9):
    if value > tolerance:
        return 1
    if value < -tolerance:
        return -1
    return 0


def compare_results(window, modeled_reports):
    actual_reports = window.actual_outcomes_json
    metrics = [
        metric
        for metric in SUPPORTED_METRICS
        if metric in actual_reports[0]
    ]
    model_initial_state = state_from_overrides(window.initial_state_json)
    initial_satisfaction = sum(
        model_initial_state["scores"][department] * weight
        for department, weight in game_rules.SATISFACTION_WEIGHTS.items()
    )
    modeled_previous = {
        "population": model_initial_state["population"],
        "revenue": model_initial_state["last_revenue"],
        "debt": model_initial_state["debt"],
        "backlog": model_initial_state["backlog"],
        "satisfaction": initial_satisfaction,
    }
    actual_previous = {
        metric: window.initial_state_json[metric] for metric in metrics
    }

    rows = []
    percentage_errors = []
    directions = []
    for index, actual in enumerate(actual_reports):
        modeled = modeled_reports[index] if index < len(modeled_reports) else None
        row = {
            "yearNumber": index + 1,
            "metrics": {},
            "modeled": modeled is not None,
        }
        for metric in metrics:
            actual_value = float(actual[metric])
            if modeled is None:
                row["metrics"][metric] = {
                    "modeled": None,
                    "actual": actual_value,
                    "absoluteError": None,
                    "percentageError": None,
                    "directionMatch": False,
                }
                directions.append(False)
                actual_previous[metric] = actual_value
                continue

            modeled_value = float(modeled[metric])
            absolute_error = abs(modeled_value - actual_value)
            percentage_error = (
                absolute_error / abs(actual_value) * 100
                if actual_value != 0
                else None
            )
            direction_match = (
                sign(modeled_value - modeled_previous[metric])
                == sign(actual_value - actual_previous[metric])
            )
            row["metrics"][metric] = {
                "modeled": round(modeled_value, 2),
                "actual": round(actual_value, 2),
                "absoluteError": round(absolute_error, 2),
                "percentageError": (
                    round(percentage_error, 2)
                    if percentage_error is not None
                    else None
                ),
                "directionMatch": direction_match,
            }
            if percentage_error is not None:
                percentage_errors.append(percentage_error)
            directions.append(direction_match)
            modeled_previous[metric] = modeled_value
            actual_previous[metric] = actual_value
        rows.append(row)

    mape = (
        sum(percentage_errors) / len(percentage_errors)
        if percentage_errors
        else 0.0
    )
    direction_accuracy = (
        sum(1 for match in directions if match) / len(directions) * 100
        if directions
        else 0.0
    )
    coverage = len(modeled_reports) / game_rules.YEARS * 100
    return {
        "metricDefinitions": {
            "directionAccuracy": (
                "Percent of annual metric movements whose direction matches "
                "the published result."
            ),
            "meanAbsolutePercentageError": (
                "Average absolute percentage difference between modeled and "
                "published values."
            ),
            "coverage": "Percent of the five-year window completed by the model.",
        },
        "validationMetrics": metrics,
        "directionAccuracy": round(direction_accuracy, 2),
        "meanAbsolutePercentageError": round(mape, 2),
        "coverage": round(coverage, 2),
        "rows": rows,
    }


@bp.get("/windows")
def list_windows():
    windows = BacktestWindow.query.order_by(
        BacktestWindow.start_year.desc()
    ).all()
    return jsonify(windows=[window.to_dict() for window in windows])


@bp.get("/windows/<int:window_id>")
def get_window(window_id):
    window = db.session.get(BacktestWindow, window_id)
    if not window:
        return jsonify(error="Backtest window not found."), 404
    return jsonify(window=window.to_dict(include_data=True))


@bp.post("/windows")
@jwt_required()
def create_window():
    user = current_user()
    if not user or user.role != "admin":
        return jsonify(error="Administrator access is required."), 403
    data = request.get_json(silent=True) or {}
    cleaned, error = validate_window_payload(data)
    if error:
        return jsonify(error=error), 400
    window = BacktestWindow(**cleaned)
    db.session.add(window)
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return jsonify(
            error="A window for this city and five-year period already exists."
        ), 409
    return jsonify(window=window.to_dict(include_data=True)), 201


@bp.delete("/windows/<int:window_id>")
@jwt_required()
def delete_window(window_id):
    user = current_user()
    if not user or user.role != "admin":
        return jsonify(error="Administrator access is required."), 403
    window = db.session.get(BacktestWindow, window_id)
    if not window:
        return jsonify(error="Backtest window not found."), 404
    if window.results:
        return jsonify(
            error=(
                "This window has saved validation runs and cannot be deleted. "
                "Delete those runs first."
            )
        ), 409
    db.session.delete(window)
    db.session.commit()
    return "", 204


@bp.post("")
@jwt_required()
def run_backtest():
    data = request.get_json(silent=True) or {}
    window_id = data.get("windowId")
    if isinstance(window_id, bool) or not isinstance(window_id, int):
        return jsonify(error="windowId must be a whole number."), 400
    window = db.session.get(BacktestWindow, window_id)
    if not window:
        return jsonify(error="Backtest window not found."), 404

    result = simulate(
        window.historical_inputs_json,
        with_attribution=False,
        initial_state=window.initial_state_json,
    )
    if "error" in result:
        return jsonify(result), 400

    name = (data.get("name") or f"{window.name} validation").strip()
    if not name or len(name) > 120:
        return jsonify(
            error="name must be between 1 and 120 characters."
        ), 400
    run = SimulationRun(
        user_id=int(get_jwt_identity()),
        name=name,
        mode="backtest",
        status=(
            "takeover"
            if result["years"][-1]["takeover"]
            else "completed"
        ),
        start_year=window.start_year,
        current_year=len(result["years"]),
    )
    db.session.add(run)
    db.session.flush()
    for decision, report in zip(
        window.historical_inputs_json,
        result["years"],
    ):
        persist_year(run, decision, report)

    comparison = compare_results(window, result["years"])
    saved_result = BacktestResult(
        run=run,
        window=window,
        direction_accuracy=comparison["directionAccuracy"],
        mean_absolute_percentage_error=(
            comparison["meanAbsolutePercentageError"]
        ),
        comparison_json=comparison,
    )
    db.session.add(saved_result)
    db.session.commit()

    return jsonify(
        run=run.to_dict(include_years=True),
        window=window.to_dict(),
        validation=saved_result.to_dict(),
    ), 201


@bp.get("/<int:run_id>")
@jwt_required()
def get_backtest(run_id):
    run = SimulationRun.query.filter_by(
        id=run_id,
        user_id=int(get_jwt_identity()),
        mode="backtest",
    ).first()
    if not run or not run.backtest_result:
        return jsonify(error="Backtest not found."), 404
    return jsonify(
        run=run.to_dict(include_years=True),
        window=run.backtest_result.window.to_dict(),
        validation=run.backtest_result.to_dict(),
    )
