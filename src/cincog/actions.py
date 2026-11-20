"""Strict, versioned action contracts. No provider or numerical dependencies."""
from __future__ import annotations

from dataclasses import dataclass
from abc import ABC, abstractmethod
import math


class ActionValidationError(ValueError):
    def __init__(self, code, path, message):
        self.code, self.path = code, path
        super().__init__(f"{path}: {message}")


def _fail(code, path, message):
    raise ActionValidationError(code, path, message)


def _name(value):
    if type(value) is not str or not value.strip():
        raise ValueError("Contract names and versions must be nonempty strings")


def _keys(value, keys, path="contract"):
    if type(value) is not dict or set(value) != set(keys) or any(type(k) is not str for k in value):
        _fail("fields", path, f"Expected exactly these fields: {', '.join(keys)}")


def check_json(value, path="value"):
    """Check before serialization can coerce mapping keys or custom values."""
    if value is None or type(value) in (str, int, bool):
        return
    if type(value) is float and math.isfinite(value):
        return
    if type(value) in (list, tuple):
        for i, child in enumerate(value):
            check_json(child, f"{path}[{i}]")
        return
    if type(value) is dict and all(type(k) is str for k in value):
        for k, child in value.items():
            check_json(child, f"{path}.{k}")
        return
    _fail("json_type", path, "Expected finite JSON data with string object keys")


class Constraint(ABC):
    """An executable predicate with a separately versioned text rendering."""

    @abstractmethod
    def validate(self, value, path="value"):
        """Raise on rejection; return None on success."""

    def to_prompt(self, *, path="value", language="en", version="1"):
        from .prompts import render_constraint
        return render_constraint(self, path=path, language=language, version=version)


@dataclass(frozen=True)
class ScalarSpec(Constraint):
    dtype: str
    minimum: int | float | None = None
    maximum: int | float | None = None
    choices: tuple | None = None

    def __post_init__(self):
        if self.dtype not in ("int", "float", "bool", "str"):
            raise ValueError("Scalar dtype must be int, float, bool or str")
        if self.choices is not None:
            if type(self.choices) not in (list, tuple) or not self.choices:
                raise ValueError("choices must be a nonempty sequence")
            object.__setattr__(self, "choices", tuple(self.choices))
        for bound in (self.minimum, self.maximum):
            if bound is not None and (self.dtype not in ("int", "float") or type(bound) not in (int, float) or (type(bound) is float and not math.isfinite(bound))):
                raise ValueError("Bounds must be finite numbers on a numeric scalar")
        if self.minimum is not None and self.maximum is not None and self.minimum > self.maximum:
            raise ValueError("minimum exceeds maximum")
        for choice in self.choices or ():
            self.validate(choice, "choices")

    def validate(self, value, path="value"):
        expected = {"int": int, "float": float, "bool": bool, "str": str}[self.dtype]
        if type(value) is not expected or (expected is float and not math.isfinite(value)):
            _fail("type", path, f"Expected a strict {self.dtype}; no coercion")
        if self.minimum is not None and value < self.minimum or self.maximum is not None and value > self.maximum:
            _fail("bounds", path, "Value outside declared bounds")
        if self.choices is not None and not any(type(value) is type(c) and value == c for c in self.choices):
            _fail("enum", path, "Value is not a declared choice")

    def json_schema(self):
        result = {"type": {"int": "integer", "float": "number", "bool": "boolean", "str": "string"}[self.dtype]}
        if self.minimum is not None:
            result["minimum"] = self.minimum
        if self.maximum is not None:
            result["maximum"] = self.maximum
        if self.choices is not None:
            result["enum"] = list(self.choices)
        return result

    def to_dict(self):
        return {"kind": "scalar", "dtype": self.dtype, "minimum": self.minimum,
                "maximum": self.maximum, "choices": None if self.choices is None else list(self.choices)}


@dataclass(frozen=True)
class ArraySpec(Constraint):
    item: object
    shape: tuple[int, ...]

    def __post_init__(self):
        if not isinstance(self.item, (ScalarSpec, ObjectSpec)):
            raise TypeError("Array items require ScalarSpec or ObjectSpec; dimensions belong in shape")
        if type(self.shape) not in (list, tuple) or not 1 <= len(self.shape) <= 4 or any(type(n) is not int or not 0 <= n <= 10000 for n in self.shape):
            raise ValueError("shape requires one to four bounded nonnegative integer dimensions")
        if math.prod(self.shape) > 100000:
            raise ValueError("Array exceeds the supported 100000 elements")
        object.__setattr__(self, "shape", tuple(self.shape))

    def validate(self, value, path="value"):
        def visit(values, dimensions, location):
            if type(values) not in (list, tuple) or len(values) != dimensions[0]:
                _fail("shape", location, f"Expected an array of length {dimensions[0]}")
            for i, v in enumerate(values):
                if len(dimensions) == 1:
                    self.item.validate(v, f"{location}[{i}]")
                else:
                    visit(v, dimensions[1:], f"{location}[{i}]")
        visit(value, self.shape, path)

    def json_schema(self):
        result = self.item.json_schema()
        for n in reversed(self.shape):
            result = {"type": "array", "items": result, "minItems": n, "maxItems": n}
        return result

    def to_dict(self):
        return {"kind": "array", "item": self.item.to_dict(), "shape": list(self.shape)}


@dataclass(frozen=True)
class ObjectSpec(Constraint):
    fields: object

    def __post_init__(self):
        pairs = tuple(self.fields.items()) if type(self.fields) is dict else tuple(self.fields)
        for key, spec in pairs:
            _name(key)
            if not isinstance(spec, (ScalarSpec, ArraySpec, ObjectSpec)):
                raise TypeError("Object fields require value specifications")
        if len({k for k, _ in pairs}) != len(pairs):
            raise ValueError("Duplicate object fields")
        object.__setattr__(self, "fields", tuple(sorted(pairs)))

    def validate(self, value, path="payload"):
        _keys(value, [k for k, _ in self.fields], path)
        for key, spec in self.fields:
            spec.validate(value[key], f"{path}.{key}")

    def json_schema(self):
        return {"type": "object", "properties": {k: v.json_schema() for k, v in self.fields},
                "required": [k for k, _ in self.fields], "additionalProperties": False}

    def to_dict(self):
        return {"kind": "object", "fields": {k: v.to_dict() for k, v in self.fields}}


def value_spec_from_dict(data):
    if type(data) is not dict:
        raise ValueError("Value specification must be an object")
    kind = data.get("kind")
    if kind == "scalar":
        _keys(data, ("kind", "dtype", "minimum", "maximum", "choices"))
        return ScalarSpec(**{k: v for k, v in data.items() if k != "kind"})
    if kind == "array":
        _keys(data, ("kind", "item", "shape"))
        return ArraySpec(value_spec_from_dict(data["item"]), data["shape"])
    if kind == "object":
        _keys(data, ("kind", "fields"))
        if type(data["fields"]) is not dict:
            raise ValueError("fields must be an object")
        return ObjectSpec({k: value_spec_from_dict(v) for k, v in data["fields"].items()})
    raise ValueError("Unsupported value specification")


@dataclass(frozen=True)
class SumEquals(Constraint):
    field: str
    total: int

    def __post_init__(self):
        _name(self.field)
        if type(self.total) is not int:
            raise ValueError("SumEquals total must be a strict integer")

    def validate(self, payload, path="payload"):
        def total(values):
            return sum(total(v) if type(v) in (list, tuple) else v for v in values)
        if total(payload[self.field]) != self.total:
            _fail("sum", f"{path}.{self.field}", f"Counts must sum to {self.total}")

    def to_dict(self):
        return {"kind": "sum_equals", "field": self.field, "total": self.total}


@dataclass(frozen=True)
class RuleRef:
    id: str
    version: str

    def __post_init__(self):
        _name(self.id)
        _name(self.version)

    def to_dict(self):
        return {"id": self.id, "version": self.version}


@dataclass(frozen=True)
class ActionSpec:
    kind: str
    version: str
    actors: tuple[str, ...]
    phases: tuple[str, ...]
    payload: ObjectSpec
    constraints: tuple[SumEquals, ...] = ()
    legality_rules: tuple[RuleRef, ...] = ()

    def __post_init__(self):
        _name(self.kind)
        _name(self.version)
        if not isinstance(self.payload, ObjectSpec):
            raise TypeError("Action payload requires ObjectSpec")
        for key in ("actors", "phases", "constraints", "legality_rules"):
            value = getattr(self, key)
            if type(value) not in (tuple, list):
                raise ValueError(f"{key} must be a sequence")
            object.__setattr__(self, key, tuple(value))
        for key in ("actors", "phases"):
            values = getattr(self, key)
            if not values or len(set(values)) != len(values):
                raise ValueError(f"Specify nonempty unique {key}")
            for v in values:
                _name(v)
        fields = dict(self.payload.fields)
        for c in self.constraints:
            if not isinstance(c, SumEquals):
                raise TypeError("Unsupported action constraint")
            field = fields.get(c.field)
            if not isinstance(field, ArraySpec) or not isinstance(field.item, ScalarSpec) or field.item.dtype != "int":
                raise ValueError("SumEquals must reference an integer array field")
            count = math.prod(field.shape)
            if ((field.item.minimum is not None and c.total < count*field.item.minimum)
                    or (field.item.maximum is not None and c.total > count*field.item.maximum)):
                raise ValueError("SumEquals total is outside array bounds")
        if any(not isinstance(r, RuleRef) for r in self.legality_rules) or len(set(self.legality_rules)) != len(self.legality_rules):
            raise ValueError("State rules must be unique RuleRef values")

    def validate(self, action, *, actor, phase):
        if type(actor) is not str or type(phase) is not str or action.kind != self.kind or actor not in self.actors or phase not in self.phases:
            _fail("authority", "action", "Action kind, actor or phase is not authorized by this contract")
        self.payload.validate(action.payload)
        for constraint in self.constraints:
            constraint.validate(action.payload)

    def json_schema(self):
        payload = self.payload.json_schema()
        for c in self.constraints:
            payload["properties"][c.field]["description"] = f"Exactly {c.total} personnel in total. Counts must sum to {c.total}; zero-total arrays are invalid when the total is positive."
        return {"type": "object", "properties": {"kind": {"const": self.kind}, "payload": payload},
                "required": ["kind", "payload"], "additionalProperties": False}

    def to_prompt(self, *, rule_prompts=(), language="en", version="1"):
        from .prompts import render_action
        return render_action(self, rule_prompts=rule_prompts, language=language, version=version)

    def generation_guarantees(self):
        return {"encoding": "direct-json-v1", "schema_checks": ["fields", "dimensions", "scalar_categories", "bounds", "enums"],
                "runtime_checks": ["strict_scalar_types", "authority", "semantic_constraints", "state_legality"],
                "note": "Schema descriptions do not enforce sums. JSON Schema integer also accepts 1.0; runtime int does not. Provider support must be checked separately."}

    def to_dict(self):
        return {"schema_version": "cincog.action-spec.v1", "kind": self.kind, "version": self.version,
                "actors": list(self.actors), "phases": list(self.phases), "payload": self.payload.to_dict(),
                "constraints": [c.to_dict() for c in self.constraints], "legality_rules": [r.to_dict() for r in self.legality_rules]}

    @classmethod
    def from_dict(cls, data):
        _keys(data, ("schema_version", "kind", "version", "actors", "phases", "payload", "constraints", "legality_rules"))
        if data["schema_version"] != "cincog.action-spec.v1":
            raise ValueError("Unsupported action contract version")
        if type(data["constraints"]) is not list or type(data["legality_rules"]) is not list:
            raise ValueError("Constraints and rules must be arrays")
        constraints, rules = [], []
        for c in data["constraints"]:
            _keys(c, ("kind", "field", "total"))
            if c["kind"] != "sum_equals":
                raise ValueError("Unsupported action constraint")
            constraints.append(SumEquals(c["field"], c["total"]))
        for r in data["legality_rules"]:
            _keys(r, ("id", "version"))
            rules.append(RuleRef(**r))
        return cls(data["kind"], data["version"], data["actors"], data["phases"], value_spec_from_dict(data["payload"]), tuple(constraints), tuple(rules))


def validate_actions(actions, specs, *, actor, phase):
    """Absent registry is legacy case validation; an empty registry permits none."""
    if specs is None:
        return
    registry = {spec.kind: spec for spec in specs}
    if len(registry) != len(specs):
        raise ValueError("Action kinds must be unique")
    for action in actions:
        spec = registry.get(action.kind)
        if spec is None:
            _fail("unknown_action", "action.kind", "Action is not registered")
        spec.validate(action, actor=actor, phase=phase)
