# Cincog project instructions

Cincog means Communication IN Coordinated Games. Build a headless Python framework for coordination experiments with configurable success criteria, portable records, and explicit information interventions.

## Read first

1. `HANDOFF.md` — current assignment and source of truth.
2. `docs/design.md` — shared goals and implementation boundary.
3. The assigned file in `docs/tasks/` — scope and exact acceptance evidence.
4. Case and example files referenced by that task, as needed.

Current project files supersede historical airlock specifications and earlier design-pack drafts. The user's latest instructions take precedence. Never silently weaken an acceptance criterion to fit the implementation.

## Current scope

- C4 Missing Letters closed on December 4. Use the [December 1 reproduction guide](examples/c4/2026-12-01/README.md) for the published panel and Kev worked example.
- Task 002 generalizes the completed fixture: `docs/runtime.md` documents the executable API, and C2-specific definitions live in `src/cincog/c2.py`. The latest user-authorized task supersedes the first fixture's original restriction on extracting shared phase machinery.
- C2 supplies the precise reference environment. Start with the deterministic single-play branching fixture.
- C3 is a deliberately open user-extension example. Do not finalize its incentives or build it as part of the first C2 task.
- C1 is deferred until after implementation.
- Keep physical outcomes, success measurements, agent feedback, and policy objectives/horizons separate. Scoring one trace differently is not the same as rerunning agents with different goals.
- Full-possession numerical settings are labeled proposals. They do not block the deterministic fixture.

## Working agreement

Use the existing checkout unless isolation is actually needed. Check the working tree before editing and preserve other work. One agent owns implementation at a time; another reviews the resulting changes. Do not run concurrent writers in the same checkout. Provider names describe the current handoff, not authority or assumed model quality.

The implementer owns ordinary internal design choices. Resolve routine details directly. Flag contradictions or changes to game rules, observations, reward semantics, replay promises, or the public contract before silently changing the specification.

Use a short-lived task branch such as `feat/001-c2-branching` when beginning implementation, if the checkout is suitable. Do not reset or discard existing edits to create it. Keep the task document and corresponding changes together. No automatic push, PR creation, merge, or paid external model calls are part of this assignment.

Record actual commands and results in the task's Implementation report, including unmet criteria and deviations. The reviewer records its own findings in the Review section. Identify the exact source tested: a commit if available, or the base commit plus the uncommitted diff identity. Never call the base commit the tested implementation when edits are uncommitted.

## Validation

`python scripts/check_c2_reference.py` validates the supplied example data and arithmetic. It does not execute a C2 environment, check PettingZoo API compliance, or prove strategic balance.

The assigned task defines the runtime checks. Run them before reporting completion and record genuine failures. Prefer a small implementation and behavior-based checks; do not add a general scheduler, expression language, provider SDK, dashboard, or universal serializer for the first fixture.

Keep secrets and local credentials out of repository files. Use existing tool authentication. Do not change global agent settings or install unrelated tooling as part of this repository task.
