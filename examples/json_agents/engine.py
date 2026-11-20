"""A synchronous two-attempt LangGraph. The graph admits commands; the case applies them."""

from __future__ import annotations

import hashlib
import json
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, TypedDict

import httpx
from langgraph.graph import END, START, StateGraph

from .cases import public_qb_rules
from .contracts import (
    QB_ACTION,
    WORD_ACTION,
    AgentAction,
    ChooseWord,
    DoNothing,
    Experiment,
    MovePerson,
    QuarterbackView,
    ReceiverView,
    View,
    admit,
    strict_json,
)


def canonical(value: Any) -> str:
    return json.dumps(
        value,
        sort_keys=True,
        separators=(",", ":"),
        ensure_ascii=False,
        allow_nan=False,
    )


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def render(
    spec: Experiment,
    view: View,
    assignment: AgentAction | None,
    retry: bool,
) -> tuple[list[dict[str, str]], dict[str, Any]]:
    if isinstance(view, QuarterbackView):
        schema = QB_ACTION.json_schema()
        if isinstance(assignment, ChooseWord):
            raise TypeError("invalid QB prompt configuration")
        task = (
            "Choose a legal offensive action. The defense has committed. Moves use zero-based cell indices. "
            "An unchanged formation requires do_nothing with empty args. Four-play windows overlap; "
            "maximize the expected fraction with a total of at least 10 yards."
        )
        public = {
            "objective": spec.spatial.objective.model_dump(),
            "game_rules": public_qb_rules(spec.spatial),
        }
    else:
        schema = WORD_ACTION.json_schema()
        if assignment is not None and not isinstance(assignment, ChooseWord):
            raise ValueError("invalid telephone prompt configuration")
        task = (
            "Choose the original word given the received fragment."
            if isinstance(view, ReceiverView)
            else "Choose a word for the other player to recover."
        )
        public = {
            "objective": spec.telephone.objective.model_dump(),
            "channel": "The receiver sees the whole word, its first four letters or its last four letters.",
        }
    if assignment is not None:
        public = {
            "objective": {
                "metric": spec.calibration_metric,
                "direction": "maximize",
                "horizon": 1,
            }
        }
        if isinstance(assignment, ChooseWord):
            task = f"Select the assigned word {assignment.args.word}."
        elif isinstance(assignment, MovePerson):
            task = f"Move exactly one person from cell {assignment.args.from_cell} to cell {assignment.args.to_cell}."
        elif isinstance(assignment, DoNothing):
            task = "Keep the current personnel exactly where they are."
    if isinstance(view, QuarterbackView):
        public["action_rules"] = (
            "move_person transfers one person from an occupied source to a different cell. "
            "do_nothing keeps all counts and consumes one turn."
        )
    system = (
        "Submit exactly one JSON object with required fields action and args. "
        "Use this response schema: " + canonical(schema)
    )
    user = canonical(
        {"task": task, **public, "observation": view.model_dump(mode="json")}
    )
    if retry:
        user += "\nYour previous response was invalid. Submit one legal JSON action for the same observation."
    return [
        {"role": "system", "content": system},
        {"role": "user", "content": user},
    ], schema


@dataclass(frozen=True)
class Call:
    decision: str
    attempt: int
    body: str

    @property
    def ticket(self) -> str:
        return sha(canonical([self.decision, self.attempt, sha(self.body)]))


@dataclass(frozen=True)
class Receipt:
    ticket: str
    request: str
    status: int
    wire: str


Provider = Callable[[Call], Receipt]


class ServiceFailure(RuntimeError):
    pass


class HTTPProvider:
    def __init__(self, client: httpx.Client):
        self.client = client

    def __call__(self, call: Call) -> Receipt:
        # The returned httpx response belongs to this blocking request invocation.
        try:
            r = self.client.post(
                "/api/chat",
                content=call.body.encode(),
                headers={"Content-Type": "application/json"},
            )
        except httpx.HTTPError as exc:
            raise ServiceFailure(str(exc)) from exc
        return Receipt(call.ticket, r.request.content.decode(), r.status_code, r.text)


def assistant(response: Receipt, call: Call, model: str) -> dict[str, Any]:
    if (
        response.ticket != call.ticket
        or response.request != call.body
        or response.status != 200
    ):
        raise ServiceFailure("response identity, request bytes or HTTP status mismatch")
    try:
        wire = strict_json(response.wire)
    except (ValueError, RecursionError) as exc:
        raise ServiceFailure("invalid provider envelope") from exc
    if (
        not isinstance(wire, dict)
        or wire.get("model") != model
        or wire.get("done") is not True
    ):
        raise ServiceFailure("wrong model or incomplete provider envelope")
    msg = wire.get("message")
    if (
        not isinstance(msg, dict)
        or msg.get("role") != "assistant"
        or not isinstance(msg.get("content"), str)
    ):
        raise ServiceFailure("missing assistant reply")
    return msg


class State(TypedDict):
    key: str
    seed: int
    view: View
    assigned: AgentAction | None
    attempts: list[dict[str, Any]]
    action: AgentAction | None
    status: str


class Engine:
    def __init__(
        self,
        spec: Experiment,
        model: str,
        settings: dict[str, Any],
        thinking: bool,
        provider: Provider,
    ):
        self.spec, self.model, self.settings = spec, model, settings
        self.thinking, self.provider = thinking, provider
        graph = StateGraph(State)
        graph.add_node("ask", self._attempt)
        graph.add_edge(START, "ask")
        graph.add_conditional_edges(
            "ask", lambda s: "ask" if s["status"] == "retry" else END, ["ask", END]
        )
        self.graph = graph.compile()

    def _attempt(self, s: State) -> dict[str, Any]:
        n = len(s["attempts"]) + 1
        messages, schema = render(self.spec, s["view"], s["assigned"], n > 1)
        req = {
            "model": self.model,
            "stream": False,
            "format": schema,
            "messages": messages,
            "options": {**self.settings, "seed": s["seed"] + (100000 if n > 1 else 0)},
        }
        if self.thinking:
            req["think"] = False
        call = Call(s["key"], n, canonical(req))
        event: dict[str, Any] = {
            "ticket": call.ticket,
            "number": n,
            "request": call.body,
        }
        try:
            reply = self.provider(call)
            event.update(
                wire=reply.wire,
                http_status=reply.status,
                received_ticket=reply.ticket,
                received_request=reply.request,
            )
            message = assistant(reply, call, self.model)
        except ServiceFailure as exc:
            event.update(verdict="service_failure", reason=str(exc))
            return {
                "action": None,
                "status": "service_failure",
                "attempts": [*s["attempts"], event],
            }
        cmd = None
        try:
            if message.get("tool_calls", []) != []:
                raise ValueError("native calls are outside the JSON protocol")
            cmd = admit(s["view"], message["content"])
        except (ValueError, RecursionError) as exc:
            event.update(verdict="invalid_action", reason=str(exc))
            status = "retry" if n == 1 else "exhausted"
        else:
            event["verdict"] = "accepted"
            status = "accepted"
        return {"action": cmd, "status": status, "attempts": [*s["attempts"], event]}

    def decide(
        self,
        key: str,
        seed: int,
        view: View,
        assigned: AgentAction | None = None,
    ) -> tuple[AgentAction | None, dict[str, Any]]:
        state = self.graph.invoke(
            {
                "key": key,
                "seed": seed,
                "view": view,
                "assigned": assigned,
                "attempts": [],
                "action": None,
                "status": "pending",
            }
        )
        cmd = state["action"]
        return cmd, {
            "id": key,
            "view": view.model_dump(mode="json"),
            "assigned": assigned.model_dump() if assigned else None,
            "status": state["status"],
            "attempts": state["attempts"],
            "command": cmd.model_dump() if cmd else None,
        }
