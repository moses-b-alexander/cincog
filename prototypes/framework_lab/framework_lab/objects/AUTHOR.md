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

## Use a Jev System One participant

Import `JevChoice` from `framework_lab.jev` and pass it to the same `Session` or
baseline `run` that you use with a scripted or Ollama participant. Supply a
TypeSafe API key through `TYPESAFE_API_KEY` for hosted runs.

```python
from framework_lab.jev import JevChoice
from framework_lab.objects import run

participant = JevChoice("jev-1.14.0", selection="argmax")
trace = run("C2", participant)
record = {"binding": participant.identity(), **trace, "wire": participant.wire}
```

The installed CLI writes the full baseline record. In the source study
directory (`prototypes/framework_lab`), these commands preview a C4 study, run
it in a new directory and reconstruct its results offline.

```console
cincog-lab objects C2 --jev jev-1.14.0 --output football.json
python replay_live.py football.json
python -m studies.distribution plan --jev jev-1.14.0
python -m studies.distribution run --jev jev-1.14.0 --output jev-c4
python -m studies.distribution check --output jev-c4
```

The four-arm study plans 32 hosted decisions, eight per clue, with the same
target, bank, order and instructions as the Ollama receiver study. The unfiltered
64-word vector is available in each successful wire record. Summaries contain
the mean reported probability per word, the number of contributing vectors,
the actual selected-word counts, and failure and missing-assignment counts.
For a paid study, inspect the manifest with `plan` before running it.

Each Jev request contains the participant's role, observation and objective in
`state`. The question contains its instructions and the ordered choices. The
adapter expands each finite action form separately. For C4, option names are
the words themselves. For C2, each option describes a complete typed JSON
command, including the explicit hold. A decision with an open-ended text
field requires a different participant or an experiment-defined finite menu.

The default policy uses Jev's reported highest-probability choice, including
its tie decision. `--selection sample` instead draws locally in catalogue order
using the reported weights. The baseline CLI's `--model-seed` and the study's
assignment seeds control only that local draw. The adapter records the requested
and returned model IDs and sends no temperature or seed to Jev. Prefer a versioned
model ID for like-for-like comparisons.

For inspection, `wire[].response` is the original service reply. The B attempt's
`raw` contains the adapter's translated action text, or an empty string when
the service returned an invalid choice. Each accepted wire receipt separately
records the reported choice, locally selected option, confidence and full vector.

An incomplete probability map, an out-of-range value, a total differing from
one by more than 0.000001, or an inconsistent highest-probability choice makes
the reply invalid. B then applies its one-retry rule. HTTP and connection
failures are recorded as service failures. The four-arm sweep stops dispatching
on authentication, permission or rate-limit errors and reports remaining
assignments as missing. A valid choice still passes through B's own admission
and experiment-specific legality check before it can affect the game.
If this adapter cannot represent a form, the session records `unsupported_form`
and its public request before issuing a call. An HTTP receipt retains the status
even when the body cannot be read. Non-UTF-8 bytes are preserved in
`response_base64`. An invalid body with HTTP 200 goes through the response retry rule.

Interpret a mean probability alongside its accepted-vector and planned-assignment
counts. To distinguish repeated narrowly divided answers from inconsistent but
decisive answers, inspect the individual vectors. A study with private vetoes
can have valid provider vectors from attempts that never produced an admitted action.
[TypeSafe Choice API](https://docs.typesafe.ai/primitives/choice)
