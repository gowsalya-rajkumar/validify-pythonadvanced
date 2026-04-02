"""
rules/built_in.py — Concrete validation rules and rule factory.

─────────────────────────────────────────────────────────
DAY 1 TASK
─────────────────────────────────────────────────────────
Implement two rules as subclasses of BaseValidator.
These mirror the functions in starter/validate_trips.py:

  NullCheckRule(field: str)
    — Fails when the field is absent, None, or an empty/whitespace string.
    — Mirror of: check_not_null()

  RangeRule(field: str, min_val: float, max_val: float)
    — Fails when the field is not a number or is outside [min_val, max_val].
    — Mirror of: check_range()

Each rule stores its last checked record's result in instance state
(so that self.message can report the exact problem after validate() runs).

─────────────────────────────────────────────────────────
DAY 3 TASK — add RuleFactory
─────────────────────────────────────────────────────────
Implement RuleFactory at the bottom of this file:

    class RuleFactory:
        @staticmethod
        def from_config(path: str) -> list[BaseValidator]:
            ...

Steps inside from_config:
  1. Open and parse config/rules.yaml with yaml.safe_load().
  2. For each entry in rules[]:
       a. Look up the class: ValidatorRegistry.get(entry["type"])
       b. Instantiate it with the remaining keys as kwargs
          (field, min, max, pattern — whatever the rule needs).
       c. Catch KeyError from the registry and raise ConfigError with a clear message.
  3. Return the populated list.

─────────────────────────────────────────────────────────
DAY 5 — Git exercise
─────────────────────────────────────────────────────────
On a feature branch, add:

  RegexRule(field: str, pattern: str)
    — Fails when the field value does not match re.fullmatch(pattern, value).
    — Needed for the payment_type rule in config/rules.yaml.
    — Hint: import re; use re.fullmatch(self.pattern, value)
"""

import yaml  # noqa: F401 — needed by RuleFactory

from validify.core.base import BaseValidator  # noqa: F401
from validify.core.exceptions import ConfigError  # noqa: F401
from validify.rules.registry import ValidatorRegistry  # noqa: F401
from datetime import datetime


# ---------------------------------------------------------------------------
class NullCheckRule(BaseValidator):
    def __init__(self, field: str) -> None:
        self.field = field
        self._message = ""

    def validate(self, record: dict) -> bool:
        """Fail if a field is absent, None, or whitespace-only."""
        value = record.get(self.field)
        if value is None or str(value).strip() == "":
            self._message = f"{self.field}: value is null or empty"
            return False
        return True

    @property
    def message(self) -> str:
        return self._message


class RangeRule(BaseValidator):
    def __init__(self, field: str, min_val: float, max_val: float) -> None:
        self.field = field
        self.min_val = min_val
        self.max_val = max_val
        self._message = ""

    def validate(self, record: dict) -> bool:
        """Fail if a numeric field is outside [min_val, max_val]."""
        raw = record.get(self.field)
        if raw is None or str(raw).strip() == "":
            self._message = f"{self.field}: value is missing"
        try:
            value = float(raw)
        except ValueError:
            self._message = f"{self.field}: '{raw}' is not a number"
            return False
        if not (self.min_val <= value <= self.max_val):
            self._message = f"{self.field}: {value} is outside [{self.min_val}, {self.max_val}]"
        return True

    @property
    def message(self) -> str:
        return self._message


class CoordinateRule(BaseValidator):
    """Fail when a geographic coordinate is outside a bounding box.

    Logically identical to RangeRule — a separate class is justified because:
      1. The config/rules.yaml type name 'coordinate_rule' is self-documenting.
      2. Any reader immediately understands what kind of data this checks.
      3. Coordinate-specific behaviour (e.g. validating lon/lat as a pair)
         can be added here without touching the general RangeRule.
    """

    def __init__(self, field: str, min_val: float, max_val: float) -> None:
        self.field = field
        self.min_val = min_val
        self.max_val = max_val
        self._message = ""

    def validate(self, record: dict) -> bool:
        raw = record.get(self.field)
        if raw is None or str(raw).strip() == "":
            self._message = f"{self.field!r} coordinate is missing"
            return False
        try:
            value = float(raw)
        except (ValueError, TypeError):
            self._message = f"{self.field!r} is not a number: {raw!r}"
            return False
        if not (self.min_val <= value <= self.max_val):
            self._message = (
                f"{self.field!r} = {value} out of bounds "
                f"[{self.min_val}, {self.max_val}]"
            )
            return False
        return True

    @property
    def message(self) -> str:
        return self._message


# ─────────────────────────────────────────────────────────────────────────────
# Day 1 (stretch) — DateFormatRule
# ─────────────────────────────────────────────────────────────────────────────


class DateFormatRule(BaseValidator):
    """Fail when a field cannot be parsed as a datetime in the given format.

    datetime.strptime raises ValueError for any string that does not match
    the format exactly. Catching it and returning False is idiomatic Python
    ("easier to ask forgiveness than permission").
    The default format matches the one used in starter/validate_trips.py,
    so the two implementations are directly comparable.
    """

    def __init__(self, field: str, fmt: str = "%Y-%m-%d %H:%M:%S") -> None:
        self.field = field
        self.fmt = fmt
        self._message = ""

    def validate(self, record: dict) -> bool:
        raw = record.get(self.field)
        if raw is None or str(raw).strip() == "":
            self._message = f"{self.field!r} is missing"
            return False
        try:
            datetime.strptime(str(raw), self.fmt)
            return True
        except ValueError:
            self._message = (
                f"{self.field!r} = {raw!r} does not match format {self.fmt!r}"
            )
            return False

    @property
    def message(self) -> str:
        return self._message


class RuleFactory:
    @staticmethod
    def from_config(path: str) -> list[BaseValidator]:
        validators = []
        # Load YAML
        with open(path, "r") as f:
            config = yaml.safe_load(f)

        rules = config.get("rules", [])

        # process each rule
        for entry in rules:
            try:
                rule_type = entry["type"]

                # Get class from registry

                validator_cls = ValidatorRegistry.get(rule_type)

                # Remove 'type' and pass rest as kwargs
                kwargs = {k: v for k, v in entry.items() if k != 'type'}
                validator = validator_cls(**kwargs)
                validators.append(validator)
            except KeyError as e:
                raise ConfigError(f"Invalid Rule Config:{entry}") from e
            return validators

# ---------------------------------------------------------------------------
