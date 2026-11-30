# Status — paused 2026-11-30

**P0 build complete (PRs #1, #4, #6, #8, #10, #12 merged; 117 tests).** P0 sign-off and P1 start are pending Sunny.

## Resume here
1. Sunny answers the 9 decisions in [gates.md](gates.md#sunny-decisions) (Claude recommends: approve all as recommended).
2. Sunny provides the SEC contact email (goes only into a GitHub Actions secret, never committed).
3. Laptop checks (WSL2, 1 TB free, no sleep on AC) now, or defer and run P1 cloud-first.
4. Claude records the decisions and P0 sign-off in `gates.md`, then posts P1 step 1 (see [p0.md](p0.md#first-three-proposed-p1-issues)).

## How work flows
- Claude writes each step as a GitHub issue, plus a small task PR on a `claude/` branch.
- Sunny sends Codex one line: `Implement issue #N on branch <branch> (PR #M)`. Automatic `@codex` pickup is blocked: the Codex GitHub bot replies "create an environment" even though the environment is published.
- Claude reviews (runs the tests and probes the code), then merges when approved and CI passes. Sunny approved this for reviewed PRs.
- **Stop list (always back to Sunny):** phase gates, spending money, anything scheduled or running jobs, the paper broker, changes to PLAN.md or AGENTS.md.

## Repo settings in place
Public repo, auto-merge allowed, head branches auto-deleted, `main` ruleset (PR required, `tests` check required), secret scanning and push protection on.

## Nothing is scheduled
No capture jobs, no scheduled workflows and no cloud tasks exist for this repo. The old systems (golden-cross cloud task, golden-egg bio scanner Actions workflow, Codex daily audit and Sunday retro) were to be stopped by Sunny on 2026-11-27; that is not confirmed here.
