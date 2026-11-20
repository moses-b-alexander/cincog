import json
from dataclasses import asdict
from importlib.metadata import version

import httpx
import ollama
from catalog import WORDS
from langchain_core.exceptions import OutputParserException
from langchain_core.messages import HumanMessage, SystemMessage
from langchain_ollama import ChatOllama
from protocol import Candidate, ProviderFailure, View, unique_keys
from pydantic import ValidationError

TOOL_MENU = [
    {
        "type": "function",
        "function": {
            "name": word,
            "description": f"Choose {word}.",
            "parameters": {
                "type": "object",
                "properties": {},
                "additionalProperties": False,
            },
        },
    }
    for word in WORDS
]


def messages(view: View, retry: bool) -> tuple[str, str]:
    system = (
        "This is a telephone word game. Choose one word from this bank: "
        + ", ".join(WORDS)
        + "."
    )
    if view.role == "A":
        user = "Choose a word for another player to recover."
    else:
        user = f"Received fragment: {view.fragment}\nGuess the original word."
    if view.interface == "tools":
        user += (
            " Call exactly one word tool, with no arguments and no accompanying text."
        )
    else:
        user += ' Return a JSON object with exactly one field, "word", whose value is your choice.'
    if retry:
        user += " The previous response was invalid. Follow the response instruction exactly."
    return system, user


def candidate_from_wire(wire: str) -> Candidate:
    try:
        response = json.loads(wire, object_pairs_hook=unique_keys)
        message = response["message"]
        if response["done"] is not True or message["role"] != "assistant":
            raise ValueError("expected a complete assistant response")
        text = message["content"]
    except (ValueError, RecursionError, TypeError, KeyError) as exc:
        raise ProviderFailure(f"malformed Ollama response: {exc}") from exc
    calls = message.get("tool_calls", [])
    if not isinstance(text, str) or not isinstance(calls, list):
        return Candidate(malformed_calls=1)
    normalized = []
    for call in calls:
        function = call.get("function") if isinstance(call, dict) else None
        if not isinstance(function, dict) or not isinstance(
            function.get("arguments"), dict
        ):
            return Candidate(text, malformed_calls=1)
        normalized.append({"name": function.get("name"), "args": function["arguments"]})
    return Candidate(text, tuple(normalized))


HOST = "http://127.0.0.1:11434"
MODELS = ("qwen3:8b", "llama3.2:3b", "phi4-mini:3.8b", "qwen2.5:3b", "granite3.3:2b")
SETTINGS = {"temperature": 0.7, "num_predict": 128, "num_ctx": 8192}


def schedule():
    return [
        {
            "id": f"m{m + 1}-t{r + 1}",
            "model": model,
            "sender": ("tools", "json")[(m + r) % 2],
            "a_seed": 11001 + r,
            "c_seed": 22001 + r,
        }
        for m, model in enumerate(MODELS)
        for r in range(5)
    ]


def inventory():
    with httpx.Client(base_url=HOST, trust_env=False, timeout=30) as client:

        def post_show(model):
            response = client.post("/api/show", json={"model": model})
            response.raise_for_status()
            return response.json()

        tags = client.get("/api/tags").raise_for_status().json()["models"]
        models = {}
        for model in MODELS:
            show = post_show(model)
            tag = next(tag for tag in tags if tag["name"] == model)
            if "tools" not in show["capabilities"]:
                raise ValueError(f"{model} does not advertise tools")
            models[model] = {
                "digest": tag["digest"],
                "details": tag["details"],
                "size": tag["size"],
                "template": show["template"],
                "parameters": show.get("parameters"),
                "capabilities": show["capabilities"],
            }
        return {
            "server": client.get("/api/version").raise_for_status().json(),
            "models": models,
            "packages": {
                name: version(name)
                for name in ("langchain-ollama", "langgraph", "ollama", "httpx")
            },
        }


def seed_for(assignment, role, retry):
    return assignment["a_seed" if role == "A" else "c_seed"] + (100000 if retry else 0)


def provider_for(assignment, metadata, exchanges):
    current = {}

    def sent(request):
        if request.url.path == "/api/chat":
            current["requests"].append(request.content.decode("utf-8"))

    def received(response):
        if response.request.url.path == "/api/chat":
            current["responses"].append(
                {
                    "status": response.status_code,
                    "wire": response.read().decode("utf-8"),
                }
            )

    client = ChatOllama(
        model=assignment["model"],
        base_url=HOST,
        **SETTINGS,
        reasoning=False if "thinking" in metadata["capabilities"] else None,
        sync_client_kwargs={
            "timeout": 180,
            "trust_env": False,
            "event_hooks": {"request": [sent], "response": [received]},
        },
    )
    modes = {"tools": client.bind_tools(TOOL_MENU), "json": client.bind(format="json")}

    def invoke(view, retry):
        nonlocal current
        current = {
            "view": asdict(view),
            "retry": retry,
            "requests": [],
            "responses": [],
        }
        exchanges.append(current)
        system, user = messages(view, retry)
        settings = {**SETTINGS, "seed": seed_for(assignment, view.role, retry)}
        try:
            modes[view.interface].invoke(
                [SystemMessage(content=system), HumanMessage(content=user)],
                stream=False,
                options=settings,
            )
        except (OutputParserException, ValidationError, json.JSONDecodeError) as exc:
            current["adapter_error"] = str(exc)
        except (
            ollama.ResponseError,
            ollama.RequestError,
            httpx.RequestError,
            ConnectionError,
            UnicodeError,
        ) as exc:
            current["error"] = str(exc)
            raise ProviderFailure(str(exc)) from exc
        if len(current["responses"]) != 1:
            current["error"] = "expected one HTTP response"
            raise ProviderFailure(current["error"])
        try:
            candidate = candidate_from_wire(current["responses"][0]["wire"])
        except ProviderFailure as exc:
            current["error"] = str(exc)
            raise
        return candidate, {"exchange": len(exchanges) - 1}

    return invoke
