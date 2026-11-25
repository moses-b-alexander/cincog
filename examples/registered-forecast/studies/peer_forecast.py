"""Compare a second forecaster's accuracy and agreement with and without peer advice."""
import json

from framework_lab.objects import Decision, Field, Form, View
from framework_lab.study import main


def resolve(parameters):
    settings = {"outcome": 0, "first_signal": "favorable", "second_signal": "unfavorable", **parameters}
    if settings.keys() != {"outcome", "first_signal", "second_signal"}:
        raise ValueError("unknown forecast setting")
    if type(settings["outcome"]) is not int or settings["outcome"] not in (0, 1):
        raise ValueError("outcome must be an observed binary event, 0 or 1")
    if any(settings[k] not in ("favorable", "unfavorable") for k in ("first_signal", "second_signal")):
        raise ValueError("expected a favorable or unfavorable scouting report")
    return settings


def question(role, signal, peer=None):
    observation = {"scouting_report": signal}
    if role == "second":
        observation["peer_forecast_pct"] = peer
    return Decision(View(role, observation, {"metric": "Brier loss", "direction": "minimize", "horizon": 1},
                         "Forecast whether the player will meet the performance target. Give a probability in percent."),
                    (Form("forecast", (Field("percent", (25, 50, 75)),)),))


def describe(settings):
    return {
        "state": {"private_event_outcome": settings["outcome"]},
        "roles": {"first": {"request": question("first", settings["first_signal"]).request()},
                  "second": {"blind_example": question("second", settings["second_signal"]).request(),
                             "advice_example": question("second", settings["second_signal"], 75).request()}},
        "streams": {"shared": ["first"], "blind": ["second"], "advice": ["second"]},
        "interventions": {"blind": "Withhold the first forecast.", "advice": "Deliver the first forecast."},
        "outcome": {"unit": "a fixed player-event vignette",
                    "comparison": "advice minus blind, among events with both forecasts",
                    "brier": "(probability minus observed outcome) squared, lower is better",
                    "distance": "absolute difference between forecasts in probability units, lower is closer"},
    }


def run(session, settings):
    def ask(turn, role, signal, peer=None):
        answer = session.ask(turn, question(role, signal, peer))
        return dict(answer.arguments)["percent"] if answer else None
    first = ask("first", "first", settings["first_signal"])
    second = {}
    for condition in ("blind", "advice"):
        with session.stream(condition):
            second[condition] = (ask("second/" + condition, "second", settings["second_signal"],
                                     first if condition == "advice" else None) if first is not None else None)
    return {"outcome": settings["outcome"], "first_pct": first, "second_pct": second}


def measure(result, settings):
    scores = {}
    for condition, percent in result["second_pct"].items():
        scores[condition] = {}
        if percent is not None:
            scores[condition]["brier"] = (percent / 100 - result["outcome"]) ** 2
            scores[condition]["distance"] = abs(percent - result["first_pct"]) / 100
    metrics = {}
    for metric in ("brier", "distance"):
        for condition, values in scores.items():
            metrics[condition + "_" + metric] = {
                "numerator": values.get(metric, 0), "observed": int(metric in values), "planned": 1}
        paired = all(metric in values for values in scores.values())
        metrics["paired_" + metric] = {
            "numerator": scores["advice"][metric] - scores["blind"][metric] if paired else 0,
            "observed": int(paired), "planned": 1}
    return metrics


def forecaster(seed):
    """A deterministic demonstration. A visible peer is copied; otherwise use the report."""
    def respond(request):
        seen = request["observation"]
        percent = seen.get("peer_forecast_pct")
        if percent is None:
            percent = 75 if seen["scouting_report"] == "favorable" else 25
        return json.dumps({"action": "forecast", "args": {"percent": percent}})
    return respond


if __name__ == "__main__":
    raise SystemExit(main("peer_forecast"))
