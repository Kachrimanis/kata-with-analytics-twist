# Agent Rules

These rules apply to every agent (Claude, Copilot, or any other AI) working in this repo.

## Workflow

- **Plan first.** For every step, write the plan in `docs/plans/NN-name.md` and stop. No code before the plan is approved.
- **Small commits, one decision per commit.** All tests must pass before every commit. Changes to plans and docs go in their own commit, not mixed with code or tests.
- **Run tests with `gmake test`** (GNU make from Homebrew; the macOS default `make` does not activate the venv).
- **Never use git add or git commit.** Make the changes, run gmake test, propose a commit message and stop. I review, stage and commit myself.

## Hard Rules

- **Never touch the `Item` class.** Kata rule, non-negotiable.
- **Every number in docs, the memo, or the dashboard must come from code that ran**, never from a guess or manual calculation.
- **Every explanation of a number is checked with a query before it is written.** If it was not checked, say so.
- **Do not add dependencies without asking.**
- **No long dashes in any file.** Use a colon, a plain hyphen, or rewrite the sentence.
- **Never commit files in `docs/ai-conversation/`.** They contain personal email in the header. Remove the header before submission.

## Communication Style

- Keep explanations short and simple. The user will be asked about any line in the interview, so explain each change in a few sentences.
- When a new session starts, first read `AGENTS.md`, `docs/approach.md`, and the latest plan in `docs/plans/`.
