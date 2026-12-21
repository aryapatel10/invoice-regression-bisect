# invoice-regression-bisect

A Terminal-Bench-style task for evaluating coding agents, built for [Harbor](https://github.com/harbor-framework/harbor).

**The job:** since release `v2.3`, a small invoicing library is off by one cent on some invoices; `v2.0` was correct. The agent has to find the commit that caused it, write its hash to `/app/culprit.txt`, and fix it forward on `main` without rewriting history or breaking features added later.

## Why it's hard

- **The tests don't help.** The repo's own suite passes on every release; the bug only shows on exact half-cent amounts (banker's rounding vs. half-up).
- **A decoy commit.** "Fix rounding in tax display" sounds like the culprit but only changes formatting.
- **Blame points the wrong way.** The last commit to touch `money.py` adds type hints, not the bug.
- **Revert conflicts.** A later commit edits the same lines, so `git revert <culprit>` doesn't apply cleanly.
- **Features to preserve.** Fractional quantities, discount codes and shipping were all added after the regression and must keep working.

## How it's verified

- **Ground truth is rebuilt, not read.** A deterministic generator (`environment/gen_repo.py`) produces the repo, and the verifier rebuilds it from a shipped copy. The culprit is found by commit message in the rebuilt original, so the hash can't be faked.
- **Behavior, not implementation.** 400 seeded invoices (plus the exact 266.5-cent case) are compared against an independent implementation of the v2.0 rules. Any correct fix passes.
- **History preserved.** The original `main` must be an ancestor of the new `HEAD`.
- **Original tests, not the agent's.** The repo's original test files are run against the agent's code, so editing the tests doesn't help.

## Validation (Harbor 0.6.3, Docker)

| Solution | Reward | Caught by |
|---|---|---|
| Reference (`oracle`, uses `git bisect run`) | 1.0 | n/a |
| Do nothing (`nop`) | 0.0 | culprit, history, totals |
| Blame the last commit that touched `money.py` | 0.0 | culprit |
| Drop the culprit by rebasing `main` | 0.0 | history not rewritten, totals |
| Fix with `floor(x + 0.5)` on non-negative cents | 1.0 | correct half-up fix: should pass |

## Run it

```bash
harbor run -p . -a oracle    # expect 1.0
harbor run -p . -a nop       # expect 0.0
```

## Layout

```
instruction.md       what the agent sees
task.toml            metadata, timeouts, resources
environment/         Dockerfile + deterministic repo generator
solution/solve.sh    reference solution
tests/               test.sh (writes reward), test_outputs.py, generator copy
check_generator.sh   checks the two generator copies are identical
```

The solution and test files carry a canary GUID so this task can be filtered out of training corpora.
