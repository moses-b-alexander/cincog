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
