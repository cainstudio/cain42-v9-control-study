# V9-CTRL-1: what explains CAIN-42 V9's gain?

Status: AGI NOT ESTABLISHED · RSI EXPERIMENTAL · LEVEL E NOT ESTABLISHED · External verification of this repository: open.
This is an internal control study by the same project, not an external replication.

## Result (20 fresh seed batches, 1,920 synthetic tasks per arm)

| Arm | Solved | Ops vs G3 | Evaluation time vs G3 |
|---|---|---|---|
| G3 | 47.81% | 1.00 | 1.00 |
| Best-first, no clue | 52.14% | 0.97 | 1.03 |
| Six random clues (mean of 5 draws) | 54.18% | 0.92 | 2.29 |
| V8 human clues | 54.74% | 0.90 | 1.69 |
| **V9 selected clues** | **54.84%** | 0.89 | 2.54 |
| **G3 with 2.5x the op budget** | **69.11%** | 1.90 | 1.86 |

| Primary contrast | Difference (points) | Holm p |
|---|---|---|
| C1 selected - random clues | +0.67 | 0.453 |
| C2 selected - no clue | +2.71 | 0.012 |
| C3 selected - V8 human clues | +0.10 | 0.948 |
| C4 selected - G3 | +7.03 | 0.000008 |

1. V9's gain over G3 replicates on fresh seeds.
2. About 4.3 of the 7.0 points come from best-first search with no clue at all.
3. Clues help, but no benefit was detected from *selecting* them: random clues from the same
   grammar did about as well. No advantage over V8's human clues was detected either.
4. V9's op count omits clue scoring. Given more budget, plain G3 solves 14.3 points more than V9
   and takes less evaluation time.
5. Depth 3 adds nothing detectable: V9's clues at depth 2 score 55.05%.

On V9's own ten seeds, selected clues beat random ones by 3.52 points. That did not replicate.
On the textbook suite the selected-minus-random difference is +2.41 points (Holm p 0.063).

## Limits

- The G3 budget arm is a secondary, descriptive comparison. V9 was not run at the larger budget,
  so this does not show that clues are useless there.
- Non-significant means not detected, not proven equal.
- Timings are from Python on a shared 2-core machine with other jobs running.
- The textbook suite is the same 32 project-written tasks repeated across seeds.
- Controls were designed after seeing V9's results, and frozen before any control was run.

## Reproduce

    sha256sum -c FROZEN.sha256
    python3 -I -B analyze.py                          # recompute from raw data
    python3 -B run_controls.py 100 120 rerun.jsonl    # rerun (about 15 minutes)

## External verification of CAIN-42
[Amanda](https://github.com/cainstudio/cain-42-external-review-ledger) signed a paid offline review of 100 public repositories (165 checks, 8 December 2026). [Darla Brown](https://zenodo.org/records/25246277) signed a reproduction of the frozen KSR-81R engine (15 December 2026; raw output not public yet). Neither covered this repository.
