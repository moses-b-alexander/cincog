"""The closed agent action vocabulary, observations, and supported experiment specifications."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Annotated, Any, Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    TypeAdapter,
    field_validator,
    model_validator,
)

WORDS = tuple(
    (Path(__file__).resolve().parents[1] / "c4/words.txt")
    .read_text(encoding="ascii")
    .splitlines()
)


class Contract(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, frozen=True)


class WordArgs(Contract):
    word: str = Field(json_schema_extra={"enum": list(WORDS)})

    @field_validator("word")
    @classmethod
    def in_bank(cls, value: str) -> str:
        if value not in WORDS:
            raise ValueError("word must belong to the experiment catalog")
        return value


Cell = Annotated[int, Field(ge=0, le=8)]
Count = Annotated[int, Field(ge=0, le=6)]
Roster = Annotated[tuple[Count, ...], Field(min_length=9, max_length=9)]
Arm = Literal["whole", "elide_first", "elide_second"]


class MoveArgs(Contract):
    from_cell: Cell
    to_cell: Cell

    @model_validator(mode="after")
    def distinct(self) -> MoveArgs:
        if self.from_cell == self.to_cell:
            raise ValueError("move must change cells")
        return self


class EmptyArgs(Contract):
    pass


class ChooseWord(Contract):
    action: Literal["choose_word"]
    args: WordArgs


class MovePerson(Contract):
    action: Literal["move_person"]
    args: MoveArgs


class DoNothing(Contract):
    action: Literal["do_nothing"]
    args: EmptyArgs


QBAction = Annotated[MovePerson | DoNothing, Field(discriminator="action")]
AgentAction = ChooseWord | MovePerson | DoNothing
WORD_ACTION: TypeAdapter[ChooseWord] = TypeAdapter(ChooseWord)
QB_ACTION: TypeAdapter[QBAction] = TypeAdapter(QBAction)


class TelephoneObjective(Contract):
    metric: Literal["exact_recovery"]
    direction: Literal["maximize"]
    horizon: Literal[1]


class SpatialObjective(Contract):
    metric: Literal["fraction_of_four_play_windows_at_least_10_yards"]
    direction: Literal["maximize"]
    horizon: Annotated[int, Field(ge=4, le=10)]


class TelephoneSpec(Contract):
    case: Literal["C4"]
    version: Literal[1]
    objective: TelephoneObjective
    arms: tuple[Arm, Arm, Arm]

    @field_validator("arms")
    @classmethod
    def all_arms(cls, v: tuple[Arm, Arm, Arm]) -> tuple[Arm, Arm, Arm]:
        if len(set(v)) != 3:
            raise ValueError("each intervention must appear once")
        return v


class SpatialSpec(Contract):
    case: Literal["C2"]
    version: Literal[1]
    objective: SpatialObjective
    offense: Roster
    defense: Roster
    defensive_appearance: Roster
    profile: Literal["hybrid"]

    @model_validator(mode="after")
    def totals(self) -> SpatialSpec:
        if (sum(self.offense), sum(self.defense), sum(self.defensive_appearance)) != (
            5,
            6,
            6,
        ):
            raise ValueError(
                "fixed personnel must total five offensive and six defensive players"
            )
        return self


class Experiment(Contract):
    version: Literal[1]
    calibration_metric: Literal["exact_assigned_action"]
    telephone: TelephoneSpec
    spatial: SpatialSpec


class SenderView(Contract):
    role: Literal["A"]


class ReceiverView(Contract):
    role: Literal["C"]
    fragment: str = Field(pattern="^[a-z]{4}([a-z]{4})?$")


class QuarterbackView(Contract):
    role: Literal["QB"]
    offense: Roster
    defensive_appearance: Roster
    play: Annotated[int, Field(ge=1, le=10)]
    last_three_yards: Annotated[tuple[float, ...], Field(max_length=3)]


View = SenderView | ReceiverView | QuarterbackView


def qb_schema(view: QuarterbackView) -> dict[str, Any]:
    """Project the current legal endpoints into the provider's closed response vocabulary."""
    schema = QB_ACTION.json_schema()
    args = schema["$defs"]["MoveArgs"]
    source_type = args["properties"]["from_cell"]
    dest_type = args["properties"]["to_cell"]
    schema["$defs"]["MoveArgs"] = {
        "oneOf": [
            {
                **args,
                "properties": {
                    "from_cell": {**source_type, "const": source},
                    "to_cell": {
                        **dest_type,
                        "enum": [i for i in range(9) if i != source],
                    },
                },
            }
            for source, count in enumerate(view.offense)
            if count > 0
        ]
    }
    return schema


def no_duplicates(pairs: list[tuple[str, object]]) -> dict[str, object]:
    out: dict[str, object] = {}
    for k, v in pairs:
        if k in out:
            raise ValueError("duplicate JSON key")
        out[k] = v
    return out


def invalid_number(value: str) -> None:
    raise ValueError("non-finite JSON number")


def strict_json(text: str) -> object:
    value: object = json.loads(
        text, object_pairs_hook=no_duplicates, parse_constant=invalid_number
    )
    return value


def load_spec(path: Path) -> Experiment:
    data = path.read_text(encoding="utf8")
    strict_json(data)
    spec = Experiment.model_validate_json(data, strict=True)
    # JSON literal equality in some validators conflates True/1 and 1.0/1.
    if not json_types_match(strict_json(data), spec.model_dump(mode="json")):
        raise ValueError("experiment spec contains a coerced field")
    return spec


def json_types_match(a: object, b: object) -> bool:
    if type(a) is not type(b):
        return False
    if isinstance(a, dict) and isinstance(b, dict):
        return a.keys() == b.keys() and all(
            json_types_match(v, b[k]) for k, v in a.items()
        )
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(json_types_match(x, y) for x, y in zip(a, b))
    return a == b


def admit(view: View, text: str) -> AgentAction:
    data = strict_json(text)
    if isinstance(view, QuarterbackView):
        cmd = QB_ACTION.validate_python(data, strict=True)
        if isinstance(cmd, MovePerson) and view.offense[cmd.args.from_cell] == 0:
            raise ValueError("source cell is unoccupied")
        return cmd
    return WORD_ACTION.validate_python(data, strict=True)
