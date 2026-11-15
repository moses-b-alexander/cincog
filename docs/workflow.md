# Local agent collaboration

The repository and one task document are the durable interface. No model-specific dispatcher or automatic watcher is required.

## One story at a time

1. The designer maintains `docs/design.md` and a bounded task brief.
2. The implementer reads `HANDOFF.md`, inspects the working tree, and works on the assigned story. Ordinary implementation choices do not require another planning round.
3. The implementer updates the task status and Implementation report with the exact source identity, changed behavior, commands/results, unmet checks, and deviations. It does not rewrite the independent review.
4. The reviewer examines the actual diff and required evidence against the task contract, then records findings and disposition in the Review section.
5. Material code changes after review require the relevant checks and review again. The repository owner decides when to commit, publish, and merge.

The planned first branch is `feat/001-c2-branching`; it is not created by setup. A clean/suitable existing checkout can be used for this story. Parallel implementation requires isolated checkouts and separate task ownership; do not use two writers on the same files.

## Evidence without premature commits

Prefer a tested commit ID when a commit is available. For an uncommitted implementation, record the base HEAD and a digest or retained patch identifying the working diff, including newly added files. A diff against HEAD alone does not include untracked file contents. Do not label HEAD as containing code that is still uncommitted.

## Starting and returning work

Claude Code can start through its VS Code UI or an existing CLI opened in this repository. Read `CLAUDE.md`, `AGENTS.md`, and the current task in `HANDOFF.md`. The unused project-specific launcher was removed during task 010 cleanup.

Once implementation is finished, return to the design/review chat and identify the repository, task document, and tested source. The reviewer can inspect the local files; GitHub is optional for that loop. Remote authentication becomes relevant when fetching inaccessible private content, pushing, or creating PRs.

The normal startup prompt authorizes only the current implementation task. It does not dispatch agents in the background, alter subscriptions/authentication, publish changes, or advance to the next story automatically.
