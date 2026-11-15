"""Experiment-scoped, descriptive views of saved specifications."""
from .termination import UIOptions


def experiment_graph(configuration, *, fallback_actors=()):
    spec = configuration.get("experiment", {})
    layout = configuration.get("agent_layout", {})
    if not layout and spec.get("id") in ("c2-single-play-fixture-1", "c2-count-gap-normal"):
        # Historical C2 files predate explicit presentation metadata.
        from .c2 import AGENT_LAYOUT
        layout = AGENT_LAYOUT
    actors = spec.get("actors", fallback_actors)
    phases = spec.get("phases", [])
    nodes = [{"id": actor, "label": layout.get(actor, {}).get("label", actor),
              "group": layout.get(actor, {}).get("group", "Participants"),
              "level": layout.get(actor, {}).get("level", 0),
              "parent": layout.get(actor, {}).get("parent"),
              "actions": layout.get(actor, {}).get("actions"),
              "phases": [p["name"] for p in phases if actor in p.get("participants", [])]} for actor in actors]
    edges = []
    for channel in spec.get("channels", []):
        timing = [f'{r["at"].replace("_", " ")} {r["phase"]}'
                  for r in spec.get("communication_rules", []) if channel["name"] in r["channels"]]
        sender, recipient = layout.get(channel["sender"], {}), layout.get(channel["recipient"], {})
        relation = ("down hierarchy" if recipient.get("parent") == channel["sender"] else
                    "up hierarchy" if sender.get("parent") == channel["recipient"] else
                    "lateral" if sender and recipient and sender.get("level") == recipient.get("level") else "unspecified")
        edges.append({**channel, "boundaries": timing, "relation": relation})
    return {"nodes": nodes, "edges": edges, "phases": [p["name"] for p in phases],
            "hierarchy_declared": bool(layout),
            "note": "Arrows are addressed message channels. Hierarchy comes from case metadata; message direction alone does not establish authority."}


def display_options(configuration, default=3):
    return {"float_precision": UIOptions(**configuration.get("experiment", {}).get("ui", {"float_precision": default})).float_precision}


def terminal_spec(configuration):
    spec = configuration.get("experiment", {})
    if "terminal" in spec:
        return spec["terminal"]
    if spec.get("cycles") is not None:
        return {"kind": "cycle_count", "count": spec["cycles"], "legacy": True}
    return None


def terminal_evidence(events):
    return next((e["data"] for e in reversed(events) if e["kind"] == "TerminalConditionEvaluated"), None)
