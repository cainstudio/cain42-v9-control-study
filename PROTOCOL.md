# V9-CTRL-1 protocol (frozen before any control arm was run)

Written after seeing V9's own results, before running any control. V9's 10 seed batches are
exploratory here; the confirmatory set is 20 fresh batches (indices 100-119), never used by V9.

Question: V9_CAIN_INVENTED_CLUES differs from G3 in three ways at once: best-first order, depth 3
instead of 2, and clue content. Does clue content, or the selection of clues, add anything?

Unit: seed batch (4 domains x 24 tasks). Test: exact two-sided sign-flip on integer solved counts, n=20.
Primary family, Holm-corrected, alpha 0.05:
- C1  V9_SELECTED - mean(RANDOM6_0..4)     does selection beat random clues from the same grammar?
- C2  V9_SELECTED - BF_D3_NO_CLUE          do clues beat the same search with a constant score?
- C3  V9_SELECTED - V8_HUMAN4              do selected clues beat V8's human features?
- C4  V9_SELECTED - G3                     does V9's H1 replicate on fresh seeds?
Secondary, descriptive: G3_BUDGET_x2.5 (approximate equal wall-clock), PLAIN_D3, V9_SELECTED_D2,
ONE_CLUE_multiset_id, textbook suite, clue-evaluation counts and wall time.
Validity check: on indices 0-9, G3, V8_HUMAN4 and V9_SELECTED must reproduce V9's raw solved counts exactly.
All outcomes are published, including any that overturn a V9 claim. No seed is dropped or added.
