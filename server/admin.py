"""Administrator portal API — the bible editor, the deck, and the numbers.

Three capabilities the project checklist requires:

  1. Bible editor    coefficient CRUD, every value carrying a citation,
                     published as immutable versions
  2. Deck management enable/disable cards and reword them
  3. Analytics       how many runs, how they ended, where people quit

Every route here requires a logged-in user whose role is "admin". A player
token gets 403, and there is a test for it, because an editor that any account
can reach is not an admin portal.

Why versions instead of edits: a coefficient change alters what every past run
would have produced. Overwriting the numbers would silently invalidate results
already shown to players and already written into the report. Publishing a new
version leaves the old one intact, and each run records the version it played
under, so any result stays reproducible forever.
"""
from flask import Blueprint, jsonify, request
from flask_jwt_extended import jwt_required, get_jwt_identity
from sqlalchemy import func

from engine import events as game_events
from engine import rules as game_rules
from models import (
    db, User, RuleSet, RuleCoefficient, EventCardSetting,
    SimulationRun, SimulationYear,
)

bp = Blueprint("admin", __name__, url_prefix="/api/admin")


def require_admin():
    """Returns (user, None) or (None, error_response)."""
    user = db.session.get(User, int(get_jwt_identity()))
    if user is None:
        return None, (jsonify(error="Account no longer exists."), 401)
    if user.role != "admin":
        return None, (jsonify(error="Administrator access is required."), 403)
    return user, None


# ---------------------------------------------------------------------------
# Seeding: version 1 is whatever rules.py says, with the bible as its citation.
# ---------------------------------------------------------------------------

DEFAULT_CITATION = (
    "Initial value from engine/rules.py; basis documented in "
    "docs/系数依据表-v0.md and docs/Future-Scenario-设计方案-v1.md."
)


def ensure_seed_rule_set():
    """Create version 1 from the code defaults if the table is empty.

    Runs at boot. Idempotent: if any version exists, this does nothing, so it
    can never overwrite an administrator's published work.
    """
    if db.session.query(RuleSet.id).first() is not None:
        return db.session.query(RuleSet).filter_by(is_active=True).first()

    rule_set = RuleSet(
        version=1,
        name="Baseline bible (as coded)",
        notes="Seeded automatically from engine/rules.py on first start.",
        is_active=True,
    )
    for key, unit in game_rules.EDITABLE.items():
        rule_set.coefficients.append(RuleCoefficient(
            key=key,
            value=float(getattr(game_rules, key)),
            unit=unit,
            source_citation=DEFAULT_CITATION,
        ))
    db.session.add(rule_set)
    db.session.commit()
    return rule_set


def active_rule_set():
    return db.session.query(RuleSet).filter_by(is_active=True).first()


def active_overrides():
    """Coefficients to apply to the engine, or {} when version 1 is live.

    Version 1 equals the code defaults, so swapping nothing is both correct and
    faster. Any later version returns only the values that actually differ.
    """
    rule_set = active_rule_set()
    if rule_set is None:
        return {}
    defaults = game_rules.defaults()
    return {key: value for key, value in rule_set.as_overrides().items()
            if key in defaults and value != defaults[key]}


# ---------------------------------------------------------------------------
# Bible editor
# ---------------------------------------------------------------------------

@bp.get("/rules")
@jwt_required()
def list_rule_sets():
    _, error = require_admin()
    if error:
        return error
    versions = db.session.query(RuleSet).order_by(RuleSet.version.desc()).all()
    return jsonify(
        ruleSets=[item.to_dict() for item in versions],
        editableKeys=[{"key": key, "unit": unit, "default": game_rules.defaults()[key]}
                      for key, unit in game_rules.EDITABLE.items()],
    )


@bp.get("/rules/<int:rule_set_id>")
@jwt_required()
def get_rule_set(rule_set_id):
    _, error = require_admin()
    if error:
        return error
    rule_set = db.session.get(RuleSet, rule_set_id)
    if rule_set is None:
        return jsonify(error="Rule set not found."), 404
    return jsonify(ruleSet=rule_set.to_dict(include_coefficients=True))


@bp.post("/rules")
@jwt_required()
def create_rule_set():
    """Publish a new bible version.

    Body: {"name": str, "notes": str|null,
           "changes": [{"key": str, "value": number,
                        "sourceCitation": str, "sourceUrl": str|null}, ...],
           "activate": bool}

    Unchanged coefficients are copied forward from the active version together
    with their existing citations, so a small edit does not force the admin to
    retype thirty sources. A changed coefficient MUST carry a new citation.
    """
    user, error = require_admin()
    if error:
        return error
    body = request.get_json(silent=True) or {}

    name = (body.get("name") or "").strip()
    if not name:
        return jsonify(error="name is required."), 400

    changes = body.get("changes")
    if not isinstance(changes, list) or not changes:
        return jsonify(error="changes must be a non-empty list."), 400

    defaults = game_rules.defaults()
    cleaned = {}
    for index, change in enumerate(changes):
        if not isinstance(change, dict):
            return jsonify(error=f"changes[{index}] must be an object."), 400
        key = change.get("key")
        if key not in game_rules.EDITABLE:
            return jsonify(
                error=f"'{key}' is not an editable coefficient.",
                editableKeys=sorted(game_rules.EDITABLE),
            ), 400
        value = change.get("value")
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return jsonify(error=f"changes[{index}].value must be a number."), 400
        citation = (change.get("sourceCitation") or "").strip()
        if len(citation) < 10:
            return jsonify(
                error=f"changes[{index}] needs a sourceCitation of at least 10 "
                      "characters. Every coefficient must state its basis."), 400
        cleaned[key] = {
            "value": float(value),
            "citation": citation,
            "url": (change.get("sourceUrl") or "").strip() or None,
        }

    base = active_rule_set()
    inherited = {item.key: item for item in base.coefficients} if base else {}
    next_version = (db.session.query(func.max(RuleSet.version)).scalar() or 0) + 1

    rule_set = RuleSet(
        version=next_version,
        name=name,
        notes=(body.get("notes") or "").strip() or None,
        is_active=False,
        created_by_id=user.id,
    )
    for key, unit in game_rules.EDITABLE.items():
        if key in cleaned:
            edit = cleaned[key]
            rule_set.coefficients.append(RuleCoefficient(
                key=key, value=edit["value"], unit=unit,
                source_citation=edit["citation"], source_url=edit["url"]))
            continue
        carried = inherited.get(key)
        rule_set.coefficients.append(RuleCoefficient(
            key=key,
            value=carried.value if carried else float(defaults[key]),
            unit=unit,
            source_citation=carried.source_citation if carried else DEFAULT_CITATION,
            source_url=carried.source_url if carried else None,
        ))

    db.session.add(rule_set)
    if body.get("activate"):
        db.session.query(RuleSet).update({RuleSet.is_active: False})
        rule_set.is_active = True
    db.session.commit()

    return jsonify(
        ruleSet=rule_set.to_dict(include_coefficients=True),
        changedKeys=sorted(cleaned),
    ), 201


@bp.post("/rules/<int:rule_set_id>/activate")
@jwt_required()
def activate_rule_set(rule_set_id):
    """Make one version live. Exactly one version is active at any moment."""
    _, error = require_admin()
    if error:
        return error
    rule_set = db.session.get(RuleSet, rule_set_id)
    if rule_set is None:
        return jsonify(error="Rule set not found."), 404
    db.session.query(RuleSet).update({RuleSet.is_active: False})
    rule_set.is_active = True
    db.session.commit()
    return jsonify(ruleSet=rule_set.to_dict(include_coefficients=True),
                   appliedOverrides=active_overrides())


@bp.delete("/rules/<int:rule_set_id>")
@jwt_required()
def delete_rule_set(rule_set_id):
    """Withdraw an unpublished version.

    The active version cannot be deleted — the game would have no rules — and
    neither can a version that runs were played under, because deleting it
    would make those runs unreproducible.
    """
    _, error = require_admin()
    if error:
        return error
    rule_set = db.session.get(RuleSet, rule_set_id)
    if rule_set is None:
        return jsonify(error="Rule set not found."), 404
    if rule_set.is_active:
        return jsonify(error="The active rule set cannot be deleted. "
                             "Activate another version first."), 409
    used = db.session.query(SimulationRun.id).filter_by(rule_set_id=rule_set_id).first()
    if used:
        return jsonify(error="Runs were played under this version, so it is kept "
                             "for reproducibility."), 409
    db.session.delete(rule_set)
    db.session.commit()
    return jsonify(deleted=True, id=rule_set_id)


# ---------------------------------------------------------------------------
# Event deck management
# ---------------------------------------------------------------------------

@bp.get("/events")
@jwt_required()
def admin_event_deck():
    _, error = require_admin()
    if error:
        return error
    settings = {item.event_id: item for item in db.session.query(EventCardSetting).all()}
    cards = []
    for card in game_events.public_deck():
        setting = settings.get(card["id"])
        cards.append({
            **card,
            "enabled": setting.enabled if setting else True,
            "headlineOverride": setting.headline_override if setting else None,
            "summaryOverride": setting.summary_override if setting else None,
        })
    return jsonify(deck=cards, editableFields=["enabled", "headline", "summary"],
                   note="Card effects are code with tests behind them and are not "
                        "editable through the API.")


@bp.patch("/events/<event_id>")
@jwt_required()
def update_event_card(event_id):
    """Body: {"enabled": bool, "headline": str|null, "summary": str|null}"""
    user, error = require_admin()
    if error:
        return error
    if event_id not in {card["id"] for card in game_events.public_deck()}:
        return jsonify(error=f"Unknown event card '{event_id}'."), 404

    body = request.get_json(silent=True) or {}
    if not any(field in body for field in ("enabled", "headline", "summary")):
        return jsonify(error="Provide at least one of: enabled, headline, summary."), 400

    setting = db.session.query(EventCardSetting).filter_by(event_id=event_id).first()
    if setting is None:
        setting = EventCardSetting(event_id=event_id)
        db.session.add(setting)

    if "enabled" in body:
        if not isinstance(body["enabled"], bool):
            return jsonify(error="enabled must be true or false."), 400
        setting.enabled = body["enabled"]
    if "headline" in body:
        setting.headline_override = (body["headline"] or "").strip() or None
    if "summary" in body:
        setting.summary_override = (body["summary"] or "").strip() or None
    setting.updated_by_id = user.id
    db.session.commit()
    return jsonify(setting=setting.to_dict())


# ---------------------------------------------------------------------------
# Analytics
# ---------------------------------------------------------------------------

@bp.get("/analytics")
@jwt_required()
def analytics():
    """Runs played, how they ended, and which year people quit on.

    "Abandoned" means a run that was started and left unfinished. Knowing which
    year loses people is the difference between guessing at difficulty and
    seeing it, so it is reported per year rather than as a single rate.
    """
    _, error = require_admin()
    if error:
        return error

    total_runs = db.session.query(func.count(SimulationRun.id)).scalar()
    total_players = db.session.query(func.count(func.distinct(SimulationRun.user_id))).scalar()

    by_status = dict(
        db.session.query(SimulationRun.status, func.count(SimulationRun.id))
        .group_by(SimulationRun.status).all()
    )
    by_mode = dict(
        db.session.query(SimulationRun.mode, func.count(SimulationRun.id))
        .group_by(SimulationRun.mode).all()
    )

    # Where unfinished runs stopped. current_year is the last settled year.
    abandoned = dict(
        db.session.query(SimulationRun.current_year, func.count(SimulationRun.id))
        .filter(SimulationRun.status == "draft")
        .group_by(SimulationRun.current_year).all()
    )

    years_played = db.session.query(func.count(SimulationYear.id)).scalar()

    return jsonify(
        totals={
            "runs": total_runs,
            "players": total_players,
            "yearsSettled": years_played,
        },
        runsByStatus=by_status,
        runsByMode=by_mode,
        abandonedAtYear={str(year): count for year, count in sorted(abandoned.items())},
        activeRuleSet=(active_rule_set().to_dict() if active_rule_set() else None),
        publishedOdds={
            "sample": game_rules.ODDS_SAMPLE,
            "odds": game_rules.OUTCOME_ODDS,
            "note": "Measured by `python -m engine.sweep` against the coded defaults. "
                    "Regenerate after changing coefficients.",
        },
    )


def disabled_event_ids():
    """Cards an administrator has switched off. Excluded from every draw."""
    rows = db.session.query(EventCardSetting.event_id).filter_by(enabled=False).all()
    return {row[0] for row in rows}


def card_overrides():
    """{event_id: {headline, summary}} for cards an admin has reworded."""
    overrides = {}
    for item in db.session.query(EventCardSetting).all():
        if item.headline_override or item.summary_override:
            overrides[item.event_id] = {
                "headline": item.headline_override,
                "summary": item.summary_override,
            }
    return overrides


def public_deck_with_settings():
    """The disclosed deck as players see it, after administrator settings."""
    disabled = disabled_event_ids()
    overrides = card_overrides()
    deck = []
    for card in game_events.public_deck():
        if card["id"] in disabled:
            continue
        edit = overrides.get(card["id"])
        if edit:
            card = {**card,
                    "headline": edit["headline"] or card.get("headline"),
                    "summary": edit["summary"] or card.get("summary")}
        deck.append(card)
    return deck
