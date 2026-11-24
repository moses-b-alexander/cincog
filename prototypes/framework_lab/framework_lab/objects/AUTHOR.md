# Author an experiment with decision objects

In your own Python file, import the public objects from `framework_lab.objects`.
Own the state, turns and scoring in an ordinary function. Create a `Session(provider)`
for a trial. For each turn, construct a `View(role, observation, objective, instruction)`
from information that participant can see. Declare a tuple of `Form` objects using
`Field(name, choices)` for arguments with finite string, integer or boolean choices.
The forms drive both the public schema and the exact wire checks. Use multiple
forms with the same action name for correlated argument choices.

```python
from framework_lab.objects import Decision, Form, Session, View

def lantern(provider, charged):
    session = Session(provider)
    view = View("keeper", {"role": "keeper"}, {"metric": "light"},
                "Choose light or wait.")
    turn = Decision(view, (Form("light"), Form("wait")),
                    legal=lambda command: charged or command.name == "wait")
    choice = session.ask("lantern/keeper", turn)
    lit = choice.name == "light" if choice is not None else None
    return session.trace({"lit": lit})
```

The provider accepts one request dictionary and returns JSON text. A private
legality predicate can check hidden state without changing the schema. Rejection
can itself reveal information on retry. Keep the predicate pure and stable for
the duration of a decision. `ask` returns an immutable admitted command or
`None` on exhaustion or service failure. Inspect the decision status to distinguish
these outcomes. Only the experiment applies effects and computes measurements.
`trace(result)` returns a detached snapshot with the raw attempts and actions.

The two comparison cases use `run("C2" or "C4", provider, config)`. Custom
experiments call their own functions directly and require no central registration.
This synchronous API supports named actions with a flat record of finite scalar
arguments. Branch cloning, agent memory, streaming and persistence are the
author's responsibility. JSON Schema treats integral decimal numbers as integers,
so admission additionally enforces strict JSON scalar representation.

For a physical effect, call `session.perform(turn_id, decision, effect)`.
This binds one actor's request to the supplied effect before the provider runs.
Only an admitted reply invokes the effect, and reusing a turn ID raises an error
in that session, including after a failed decision. An effect that raises may
have partially changed author state. Model effects as pure transformations when
you need all-or-nothing updates. This is a synchronous in-process API for trusted
experiment code. The provider receives copied request data. Python code with
independent access to the experiment can still mutate its state.
Each call supplies a fresh request. The host controls the provider's internal
memory and conversation history. For independent branches, use a stateless
adapter or initialize a fresh conversation per call. The baseline trace stores
the private resolved settings in `conditions`, even if the provider fails before
any play resolves. Restrict access to full traces when observations are private.

`lantern_study.py` is a portable author file. Run it directly with the package
installed. It records a battery event, scores the same event for lighting and
saving charge, then runs a new trial with saving charge as the participant goal.
The recorded call count distinguishes the offline analysis from the rerun.

## Use a native Ollama decision participant

Pass an installed decision model to `OllamaDecision` and give it to the same
`Session` or baseline `run` used for any participant. The model receives the
role, observation and objective in `state`. The question carries the instructions
and the ordered menu. Its response reports a probability for every offered choice.

```python
from framework_lab.ollama_decision import OllamaDecision
from framework_lab.objects import run

participant = OllamaDecision("kev:0.8b-q8_0", selection="argmax")
trace = run("C2", participant)
record = {"binding": participant.identity(), **trace, "wire": participant.wire}
```

The installed baseline CLI writes the full trace. Replay and study scripts run
from the source study directory, `prototypes/framework_lab`.

```console
cincog-lab objects C2 --ollama-s1 kev:0.8b-q8_0 --output football.json
python replay_live.py football.json
python -m studies.distribution plan --ollama-s1 kev:0.8b-q8_0
python -m studies.distribution run --ollama-s1 kev:0.8b-q8_0 --selection sample --output native-c4
python -m studies.distribution check --output native-c4
```

The four-arm study schedules eight decisions per clue. Its summaries report
the mean probability for every word, how many vectors contributed, counts of
sampled or highest-probability choices and the number of failed or missing assignments.

The adapter expands each finite action form separately to preserve its argument
constraints. For C4, the word itself names the full command. For C2, each
option describes a complete typed JSON command, including the explicit hold.
A decision with an open-ended field requires an experiment-defined finite
menu or a participant that can supply free text.

The default policy uses the model's reported highest-probability selection,
including its handling of ties. `--selection sample` draws locally from the
weights in catalogue order. The baseline CLI's `--model-seed` and the study's
assignment seeds control the local draws. The raw reply, returned model tag,
probabilities, confidence, reported winner and played selection are recorded
separately. The local server must return the requested tag.

The adapter checks for duplicate keys, non-finite or out-of-range weights,
missing or extra options, a total more than 0.000001 from one and an inconsistent
winner. A malformed reply gets one retry. HTTP and connection failures are
recorded as service failures. Unreadable or non-UTF-8 bodies retain the available
status and non-UTF-8 bytes are stored in `response_base64`. A public form the
participant cannot enumerate records `unsupported_form` before any request.
A valid choice still passes through host admission and the experiment's private
legality predicate before it can affect the game.

Interpret mean probabilities alongside the counts of planned assignments and
accepted vectors. Individual responses distinguish repeated uncertainty from
variation across decisive answers. A private host veto can leave valid native
vectors in the trace of a decision that produced no admitted action.
