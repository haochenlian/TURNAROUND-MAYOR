"""Authenticated CRUD and yearly persistence for Future Scenario runs."""

from flask import Blueprint, jsonify, request
from flask_jwt_extended import get_jwt_identity, jwt_required

from admin import active_overrides, active_rule_set
from engine import rules as game_rules
from engine.simulate import simulate
from models import db, SimulationRun
from services import normalize_decision, persist_year


bp = Blueprint("runs", __name__, url_prefix="/api/runs")


def current_user_id():
    return int(get_jwt_identity())


def _overrides_for(run):
    """Coefficients this run is played under. Falls back to the live version."""
    if run.rule_set_id is None:
        return active_overrides()
    from models import RuleSet
    rule_set = db.session.get(RuleSet, run.rule_set_id)
    if rule_set is None:
        return active_overrides()
    defaults = game_rules.defaults()
    return {key: value for key, value in rule_set.as_overrides().items()
            if key in defaults and value != defaults[key]}


def owned_run(run_id):
    return SimulationRun.query.filter_by(
        id=run_id,
        user_id=current_user_id(),
    ).first()


@bp.post("")
@jwt_required()
def create_run():
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "Untitled future scenario").strip()
    if not name:
        name = "Untitled future scenario"
    if len(name) > 120:
        return jsonify(error="name must be 120 characters or fewer."), 400

    mode = data.get("mode", "future")
    if mode != "future":
        return jsonify(
            error="Create Historical Backtests with POST /api/backtests."
        ), 400

    seed = data.get("seed")
    if seed is not None and (
        isinstance(seed, bool) or not isinstance(seed, int)
    ):
        return jsonify(error="seed must be a whole number."), 400

    # Stamp the bible version now, not at the end. A run must be settled under
    # one consistent set of coefficients even if an admin publishes a new
    # version halfway through it.
    published = active_rule_set()
    run = SimulationRun(
        user_id=current_user_id(),
        name=name,
        mode="future",
        seed=seed,
        rule_set_id=published.id if published else None,
    )
    db.session.add(run)
    db.session.commit()
    return jsonify(run=run.to_dict(include_years=True)), 201


@bp.get("")
@jwt_required()
def list_runs():
    query = SimulationRun.query.filter_by(user_id=current_user_id())
    mode = request.args.get("mode")
    status = request.args.get("status")
    if mode:
        if mode not in {"future", "backtest"}:
            return jsonify(error="mode must be future or backtest."), 400
        query = query.filter_by(mode=mode)
    if status:
        if status not in {"draft", "completed", "takeover"}:
            return jsonify(
                error="status must be draft, completed, or takeover."
            ), 400
        query = query.filter_by(status=status)
    runs = query.order_by(SimulationRun.updated_at.desc()).all()
    return jsonify(runs=[run.to_dict() for run in runs])


@bp.get("/<int:run_id>")
@jwt_required()
def get_run(run_id):
    run = owned_run(run_id)
    if not run:
        return jsonify(error="Run not found."), 404
    return jsonify(run=run.to_dict(include_years=True))


@bp.patch("/<int:run_id>")
@jwt_required()
def rename_run(run_id):
    run = owned_run(run_id)
    if not run:
        return jsonify(error="Run not found."), 404
    data = request.get_json(silent=True) or {}
    name = (data.get("name") or "").strip()
    if not name or len(name) > 120:
        return jsonify(
            error="name is required and must be 120 characters or fewer."
        ), 400
    run.name = name
    db.session.commit()
    return jsonify(run=run.to_dict())


@bp.delete("/<int:run_id>")
@jwt_required()
def delete_run(run_id):
    run = owned_run(run_id)
    if not run:
        return jsonify(error="Run not found."), 404
    db.session.delete(run)
    db.session.commit()
    return "", 204


@bp.post("/<int:run_id>/years")
@jwt_required()
def submit_year(run_id):
    run = owned_run(run_id)
    if not run:
        return jsonify(error="Run not found."), 404
    if run.mode != "future":
        return jsonify(error="This endpoint only accepts Future Scenario runs."), 400
    if run.status != "draft":
        return jsonify(error="This run is already finished."), 409

    expected_year = run.current_year + 1
    data = request.get_json(silent=True) or {}
    supplied_year = data.get("yearNumber", expected_year)
    if supplied_year != expected_year:
        return jsonify(
            error=f"The next submission must be Year {expected_year}."
        ), 409

    decision, error = normalize_decision(data, supplied_year)
    if error:
        return jsonify(error=error), 400

    history = [
        year.to_engine_input(game_rules.DEPARTMENTS)
        for year in run.years
    ]
    history.append({
        key: decision[key]
        for key in ("condition", "allocation", "eventId", "eventChoice")
    })
    # Settle under the version this run started on, so a mid-run rule change
    # cannot retroactively alter Year 1.
    with game_rules.using(_overrides_for(run)):
        simulation = simulate(history)
    if "error" in simulation:
        return jsonify(simulation), 400

    report = simulation["years"][-1]
    year = persist_year(run, decision, report)
    run.current_year = report["year"]
    if report["takeover"]:
        run.status = "takeover"
    elif report["year"] == game_rules.YEARS:
        run.status = "completed"

    db.session.commit()
    return jsonify(
        run=run.to_dict(),
        year=year.to_dict(),
        next=simulation["next"],
        final=simulation["final"],
    ), 201
