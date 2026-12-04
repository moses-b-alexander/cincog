from __future__ import annotations

import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from typing import Any, TypedDict

from catalog import ARMS

Backend = Callable[[list[str]], str]


@dataclass(frozen=True)
class View:
    role: str
    interface: str
    fragment: str | None


@dataclass(frozen=True)
class Request:
    decision: str
    attempt: int
    view: View


@dataclass(frozen=True)
class Candidate:
    text: str = ""
    calls: tuple[dict[str, Any], ...] = ()
    malformed_calls: int = 0


@dataclass(frozen=True)
class Reply:
    decision: str
    attempt: int
    candidate: Candidate


def unique_keys(entries: list[tuple[str, Any]]) -> dict[str, Any]:
    result: dict[str, Any] = {}
    for key, value in entries:
        if key in result:
            raise ValueError("duplicate JSON key")
        result[key] = value
    return result


def admit(backend: Backend, request: Request, reply: Reply) -> tuple[str, str | None]:
    if (request.decision, request.attempt) != (reply.decision, reply.attempt):
        return "stale", None
    candidate = reply.candidate
    if candidate.malformed_calls:
        return "malformed_tool_call", None
    if request.view.interface == "tools":
        if candidate.text.strip() or len(candidate.calls) != 1:
            return "expected_one_tool_call", None
        tool = candidate.calls[0]
        if not isinstance(tool.get("name"), str) or tool.get("args") != {}:
            return "expected_nullary_tool", None
        token = tool["name"]
    else:
        if candidate.calls:
            return "unexpected_tool_call", None
        try:
            value = json.loads(candidate.text, object_pairs_hook=unique_keys)
        except (ValueError, RecursionError):
            return "invalid_json", None
        if (
            not isinstance(value, dict)
            or value.keys() != {"word"}
            or not isinstance(value["word"], str)
        ):
            return "invalid_json_shape", None
        token = value["word"]
    if (
        not token.isascii()
        or not token.islower()
        or len(token) > 13
        or not all(letter.isalpha() or letter == "_" for letter in token)
    ):
        return "unknown_word", None
    word = backend(["admit", request.view.role, request.view.interface, token])
    return ("unknown_word", None) if word == "-" else ("accepted", word)


class ProviderFailure(Exception):
    pass


Provider = Callable[[View, bool], tuple[Candidate, dict[str, Any]]]


class Decision(TypedDict):
    attempt: int
    word: str | None
    status: str
    attempts: list[dict[str, Any]]


def decision_graph(
    backend: Backend, provider: Provider, view: View, identity: str
) -> Any:
    from langgraph.graph import END, START, StateGraph

    def attempt(state: Decision) -> Decision:
        request = Request(identity, state["attempt"], view)
        try:
            candidate, metadata = provider(request.view, request.attempt > 1)
        except ProviderFailure as exc:
            event = {
                "attempt": request.attempt,
                "verdict": "provider_failure",
                "error": str(exc),
            }
            return {
                "attempt": request.attempt,
                "word": None,
                "status": "provider_failure",
                "attempts": [*state["attempts"], event],
            }
        reply = Reply(request.decision, request.attempt, candidate)
        verdict, word = admit(backend, request, reply)
        event = {
            "attempt": request.attempt,
            "candidate": asdict(candidate),
            "verdict": verdict,
            "provider": metadata,
        }
        status = (
            "accepted"
            if word is not None
            else "retry"
            if request.attempt == 1
            else "exhausted"
        )
        return {
            "attempt": request.attempt + 1,
            "word": word,
            "status": status,
            "attempts": [*state["attempts"], event],
        }

    def route(state: Decision) -> str:
        return "attempt" if state["status"] == "retry" else END

    graph = StateGraph(Decision)
    graph.add_node("attempt", attempt)
    graph.add_edge(START, "attempt")
    graph.add_conditional_edges("attempt", route, ["attempt", END])
    return graph.compile()


def decide(
    backend: Backend, provider: Provider, view: View, identity: str
) -> dict[str, Any]:
    state = decision_graph(backend, provider, view, identity).invoke(
        {"attempt": 1, "word": None, "status": "pending", "attempts": []}
    )
    return {
        "decision": identity,
        "view": asdict(view),
        "status": state["status"],
        "attempts": state["attempts"],
        "word": state["word"],
    }


def block(
    backend: Backend, provider: Provider, identity: str, sender: str
) -> dict[str, Any]:
    target = decide(backend, provider, View("A", sender, None), f"{identity}/A")
    rows = []
    for arm in ARMS:
        for receiver in ("tools", "json"):
            if target["word"] is None:
                rows.append(
                    {"arm": arm, "interface": receiver, "C": None, "exact": None}
                )
                continue
            fragment = backend(["deliver", arm, target["word"]])
            guess = decide(
                backend,
                provider,
                View("C", receiver, fragment),
                f"{identity}/{arm}/{receiver}/C",
            )
            exact = (
                None
                if guess["word"] is None
                else backend(["score", target["word"], guess["word"]]) == "1"
            )
            rows.append({"arm": arm, "interface": receiver, "C": guess, "exact": exact})
    return {
        "assignment": identity,
        "sender_interface": sender,
        "A": target,
        "rows": rows,
    }


def replay(record: dict[str, Any], backend: Backend) -> None:
    for original in record["blocks"]:
        recorded = [
            original["A"],
            *(row["C"] for row in original["rows"] if row["C"] is not None),
        ]
        stream = iter(
            (decision["view"], item)
            for decision in recorded
            for item in decision["attempts"]
        )

        def provider(
            view: View, retry: bool, calls=stream
        ) -> tuple[Candidate, dict[str, Any]]:
            expected, event = next(calls)
            assert expected == asdict(view) and retry == (event["attempt"] > 1)
            if event["verdict"] == "provider_failure":
                raise ProviderFailure(event["error"])
            return Candidate(**event["candidate"]), event["provider"]

        reproduced = block(
            backend, provider, original["assignment"], original["sender_interface"]
        )
        assert reproduced == original and next(stream, None) is None
