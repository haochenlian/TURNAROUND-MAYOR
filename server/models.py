from datetime import datetime, timezone
from flask_sqlalchemy import SQLAlchemy
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def utc_now():
    return datetime.now(timezone.utc)


def iso(value):
    return value.isoformat() if value else None


class User(db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False, index=True)
    display_name = db.Column(db.String(80), nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="player")  # player | admin
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    runs = db.relationship(
        "SimulationRun",
        back_populates="user",
        cascade="all, delete-orphan",
    )

    def set_password(self, raw):
        self.password_hash = generate_password_hash(raw)

    def check_password(self, raw):
        return check_password_hash(self.password_hash, raw)

    def to_dict(self):
        return {
            "id": self.id,
            "email": self.email,
            "displayName": self.display_name,
            "role": self.role,
        }


class SimulationRun(db.Model):
    """A saved Future Scenario or Historical Backtest."""

    __tablename__ = "simulation_runs"
    __table_args__ = (
        db.CheckConstraint("mode IN ('future', 'backtest')", name="ck_run_mode"),
        db.CheckConstraint(
            "status IN ('draft', 'completed', 'takeover')",
            name="ck_run_status",
        ),
    )

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name = db.Column(db.String(120), nullable=False, default="Untitled run")
    mode = db.Column(db.String(20), nullable=False, default="future")
    status = db.Column(db.String(20), nullable=False, default="draft")
    start_year = db.Column(db.Integer, nullable=True)
    seed = db.Column(db.Integer, nullable=True)
    current_year = db.Column(db.Integer, nullable=False, default=0)
    # Which version of the bible this run was played under. Without it, a result
    # from before a coefficient change cannot be reproduced or fairly compared.
    rule_set_id = db.Column(
        db.Integer,
        db.ForeignKey("rule_sets.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    user = db.relationship("User", back_populates="runs")
    years = db.relationship(
        "SimulationYear",
        back_populates="run",
        cascade="all, delete-orphan",
        order_by="SimulationYear.year_number",
    )
    backtest_result = db.relationship(
        "BacktestResult",
        back_populates="run",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def to_dict(self, include_years=False):
        data = {
            "id": self.id,
            "userId": self.user_id,
            "name": self.name,
            "mode": self.mode,
            "status": self.status,
            "startYear": self.start_year,
            "seed": self.seed,
            "currentYear": self.current_year,
            "ruleSetId": self.rule_set_id,
            "createdAt": iso(self.created_at),
            "updatedAt": iso(self.updated_at),
        }
        if include_years:
            data["years"] = [year.to_dict() for year in self.years]
            data["backtestResult"] = (
                self.backtest_result.to_dict() if self.backtest_result else None
            )
        return data


class SimulationYear(db.Model):
    """The persisted user inputs for one fiscal year."""

    __tablename__ = "simulation_years"
    __table_args__ = (
        db.UniqueConstraint("run_id", "year_number", name="uq_run_year"),
        db.CheckConstraint("year_number BETWEEN 1 AND 5", name="ck_year_number"),
    )

    id = db.Column(db.Integer, primary_key=True)
    run_id = db.Column(
        db.Integer,
        db.ForeignKey("simulation_runs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    year_number = db.Column(db.Integer, nullable=False)
    condition = db.Column(db.String(40), nullable=False)
    event_id = db.Column(db.String(80), nullable=True)
    event_choice = db.Column(db.String(80), nullable=True)
    submitted_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    run = db.relationship("SimulationRun", back_populates="years")
    allocations = db.relationship(
        "YearAllocation",
        back_populates="simulation_year",
        cascade="all, delete-orphan",
        order_by="YearAllocation.id",
    )
    result = db.relationship(
        "YearResult",
        back_populates="simulation_year",
        cascade="all, delete-orphan",
        uselist=False,
    )

    def to_engine_input(self, departments):
        coins_by_department = {
            item.department: item.coins for item in self.allocations
        }
        return {
            "condition": self.condition,
            "allocation": [coins_by_department[name] for name in departments],
            "eventId": self.event_id,
            "eventChoice": self.event_choice,
        }

    def to_dict(self):
        return {
            "id": self.id,
            "yearNumber": self.year_number,
            "condition": self.condition,
            "eventId": self.event_id,
            "eventChoice": self.event_choice,
            "allocation": {
                item.department: item.coins for item in self.allocations
            },
            "result": self.result.to_dict() if self.result else None,
            "submittedAt": iso(self.submitted_at),
        }


class YearAllocation(db.Model):
    __tablename__ = "year_allocations"
    __table_args__ = (
        db.UniqueConstraint(
            "simulation_year_id",
            "department",
            name="uq_year_department",
        ),
        db.CheckConstraint("coins >= 0", name="ck_allocation_nonnegative"),
    )

    id = db.Column(db.Integer, primary_key=True)
    simulation_year_id = db.Column(
        db.Integer,
        db.ForeignKey("simulation_years.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    department = db.Column(db.String(40), nullable=False)
    coins = db.Column(db.Integer, nullable=False)

    simulation_year = db.relationship("SimulationYear", back_populates="allocations")


class YearResult(db.Model):
    """Queryable headline results plus the complete engine report."""

    __tablename__ = "year_results"

    id = db.Column(db.Integer, primary_key=True)
    simulation_year_id = db.Column(
        db.Integer,
        db.ForeignKey("simulation_years.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    population = db.Column(db.Integer, nullable=False)
    satisfaction = db.Column(db.Float, nullable=False)
    revenue = db.Column(db.Float, nullable=False)
    debt = db.Column(db.Float, nullable=False)
    backlog = db.Column(db.Float, nullable=False)
    next_wallet_coins = db.Column(db.Integer, nullable=False)
    takeover = db.Column(db.Boolean, nullable=False, default=False)
    report_json = db.Column(db.JSON, nullable=False)

    simulation_year = db.relationship("SimulationYear", back_populates="result")

    def to_dict(self):
        return {
            "population": self.population,
            "satisfaction": self.satisfaction,
            "revenue": self.revenue,
            "debt": self.debt,
            "backlog": self.backlog,
            "nextWalletCoins": self.next_wallet_coins,
            "takeover": self.takeover,
            "report": self.report_json,
        }


class BacktestWindow(db.Model):
    """A documented five-year historical input/output dataset.

    Windows are uploaded by an administrator after the public source values
    have been checked. Tests use clearly labelled fixture windows; the
    application does not silently invent Scranton history.
    """

    __tablename__ = "backtest_windows"
    __table_args__ = (
        db.UniqueConstraint("city", "start_year", "end_year", name="uq_backtest_window"),
        db.CheckConstraint("end_year > start_year", name="ck_window_order"),
    )

    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(160), nullable=False)
    city = db.Column(db.String(100), nullable=False)
    start_year = db.Column(db.Integer, nullable=False)
    end_year = db.Column(db.Integer, nullable=False)
    source_url = db.Column(db.String(1000), nullable=False)
    source_notes = db.Column(db.Text, nullable=True)
    initial_state_json = db.Column(db.JSON, nullable=False)
    historical_inputs_json = db.Column(db.JSON, nullable=False)
    actual_outcomes_json = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    results = db.relationship(
        "BacktestResult",
        back_populates="window",
        cascade="all, delete-orphan",
    )

    def to_dict(self, include_data=False):
        data = {
            "id": self.id,
            "name": self.name,
            "city": self.city,
            "startYear": self.start_year,
            "endYear": self.end_year,
            "sourceUrl": self.source_url,
            "sourceNotes": self.source_notes,
            "createdAt": iso(self.created_at),
        }
        if include_data:
            data.update({
                "initialState": self.initial_state_json,
                "historicalInputs": self.historical_inputs_json,
                "actualOutcomes": self.actual_outcomes_json,
                "validationMetrics": (
                    sorted(
                        key
                        for key in self.actual_outcomes_json[0]
                        if key != "yearNumber"
                    )
                    if self.actual_outcomes_json
                    else []
                ),
            })
        return data


class RuleSet(db.Model):
    """One published version of the game bible.

    The bible is the set of coefficients that decide what a coin buys. Editing
    it is an administrator power, and the checklist requires that every change
    carry a citation — so a coefficient cannot exist here without a source
    recorded next to it (see RuleCoefficient.source_citation, NOT NULL).

    Versions are immutable once published. Changing a number creates a new
    version rather than overwriting the old one, which is what lets any past
    run be reproduced exactly: a run records the version it was played under.
    """

    __tablename__ = "rule_sets"
    __table_args__ = (
        db.UniqueConstraint("version", name="uq_rule_set_version"),
        db.CheckConstraint("version >= 1", name="ck_rule_set_version"),
    )

    id = db.Column(db.Integer, primary_key=True)
    version = db.Column(db.Integer, nullable=False)
    name = db.Column(db.String(160), nullable=False)
    notes = db.Column(db.Text, nullable=True)
    is_active = db.Column(db.Boolean, nullable=False, default=False, index=True)
    created_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    created_by = db.relationship("User")
    coefficients = db.relationship(
        "RuleCoefficient",
        back_populates="rule_set",
        cascade="all, delete-orphan",
        order_by="RuleCoefficient.key",
    )

    def as_overrides(self):
        """{key: value} ready to hand to engine.rules.using()."""
        return {item.key: item.value for item in self.coefficients}

    def to_dict(self, include_coefficients=False):
        data = {
            "id": self.id,
            "version": self.version,
            "name": self.name,
            "notes": self.notes,
            "isActive": self.is_active,
            "createdById": self.created_by_id,
            "createdAt": iso(self.created_at),
            "coefficientCount": len(self.coefficients),
        }
        if include_coefficients:
            data["coefficients"] = [item.to_dict() for item in self.coefficients]
        return data


class RuleCoefficient(db.Model):
    """One number in the bible, and the reason it holds that value.

    `source_citation` is NOT NULL on purpose. The project's defence is that
    every coefficient has a stated basis; a schema that permits an unexplained
    number would quietly undo that.
    """

    __tablename__ = "rule_coefficients"
    __table_args__ = (
        db.UniqueConstraint("rule_set_id", "key", name="uq_rule_set_key"),
    )

    id = db.Column(db.Integer, primary_key=True)
    rule_set_id = db.Column(
        db.Integer,
        db.ForeignKey("rule_sets.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    key = db.Column(db.String(60), nullable=False)
    value = db.Column(db.Float, nullable=False)
    unit = db.Column(db.String(200), nullable=True)
    source_citation = db.Column(db.Text, nullable=False)
    source_url = db.Column(db.String(1000), nullable=True)

    rule_set = db.relationship("RuleSet", back_populates="coefficients")

    def to_dict(self):
        return {
            "key": self.key,
            "value": self.value,
            "unit": self.unit,
            "sourceCitation": self.source_citation,
            "sourceUrl": self.source_url,
        }


class EventCardSetting(db.Model):
    """Administrator control over the disclosed event deck.

    What an admin may change is availability and wording. What an admin may not
    change is what a card DOES — those effects are code with tests behind them,
    and letting them be typed in through a form would mean shipping untested
    game mechanics. That line is deliberate and is stated in the API docs.
    """

    __tablename__ = "event_card_settings"

    id = db.Column(db.Integer, primary_key=True)
    event_id = db.Column(db.String(80), unique=True, nullable=False, index=True)
    enabled = db.Column(db.Boolean, nullable=False, default=True)
    headline_override = db.Column(db.String(200), nullable=True)
    summary_override = db.Column(db.Text, nullable=True)
    updated_by_id = db.Column(
        db.Integer,
        db.ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
    )
    updated_at = db.Column(db.DateTime, default=utc_now, onupdate=utc_now, nullable=False)

    def to_dict(self):
        return {
            "eventId": self.event_id,
            "enabled": self.enabled,
            "headlineOverride": self.headline_override,
            "summaryOverride": self.summary_override,
            "updatedById": self.updated_by_id,
            "updatedAt": iso(self.updated_at),
        }


class BacktestResult(db.Model):
    __tablename__ = "backtest_results"

    id = db.Column(db.Integer, primary_key=True)
    run_id = db.Column(
        db.Integer,
        db.ForeignKey("simulation_runs.id", ondelete="CASCADE"),
        unique=True,
        nullable=False,
        index=True,
    )
    window_id = db.Column(
        db.Integer,
        db.ForeignKey("backtest_windows.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    direction_accuracy = db.Column(db.Float, nullable=False)
    mean_absolute_percentage_error = db.Column(db.Float, nullable=False)
    comparison_json = db.Column(db.JSON, nullable=False)
    created_at = db.Column(db.DateTime, default=utc_now, nullable=False)

    run = db.relationship("SimulationRun", back_populates="backtest_result")
    window = db.relationship("BacktestWindow", back_populates="results")

    def to_dict(self):
        return {
            "id": self.id,
            "runId": self.run_id,
            "windowId": self.window_id,
            "directionAccuracy": self.direction_accuracy,
            "meanAbsolutePercentageError": self.mean_absolute_percentage_error,
            "comparison": self.comparison_json,
            "createdAt": iso(self.created_at),
        }
