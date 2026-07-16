# Tknot — Research Prototype

## Problem

AI code generation has become fast enough that verification, not generation,
is the dominant bottleneck in modern development workflows. Teams have
responded by layering AI reviewers (CodeRabbit, Greptile, Graphite, Sonar,
etc.) on top of AI-generated code. But these tools don't remove the human
judgment call — they only change its volume. Developers still have to
triage which AI review comments are worth acting on, and this triage step
is itself a growing, largely unmeasured cost.

## Research Hypothesis

> Simple, deterministic engineering signals (e.g. whether a comment touches
> auth/payment/db code, recent churn in that file, how many call sites
> depend on it) can prioritize AI review comments in a way that better
> matches developer attention than the reviewer's default ordering.

This is deliberately **not** a claim that any single signal is "the"
correct ranking — see the warning below.

### What this is *not* testing

- Not testing whether AI reviewers are accurate (that's Greptile's/
  CodeRabbit's/Graphite's problem, and they're already competing on it).
- Not testing whether developer action == importance. Developers ignore
  correct comments for reasons unrelated to correctness (busy, disagreed,
  already knew, planned another fix). Outcome labels below are chosen to
  reduce — not eliminate — this confound.

## Experiment Protocol

**Phase 1 — Collect (no scoring yet)**
For a sample of merged PRs that already carry AI review comments:
- PR metadata, files changed
- Every AI review comment: file, line, comment text
- Deterministic signals per commented file/line:
  - touches auth / payment / db / migration (keyword + path heuristic)
  - churn (commit frequency on that file, e.g. last 90 days)
  - call-site count (how many places reference the changed function)

**Phase 2 — Do NOT pre-weight a combined score.**
Keep signals as separate columns. A hand-picked weighted formula is itself
an unfalsified hypothesis — see project notes. Combining signals comes
*after* Phase 3, if individual signals show anything.

**Phase 3 — Outcome labels (multi-signal, not a single "did they reply")**
For each comment, record what actually happened afterward:
- was the flagged code changed within N commits after the comment
- was the comment thread marked resolved
- did the discussion continue (replies)
- did a later commit touch the same file/function region

**Phase 4 — Analysis**
Univariate first: does each individual signal correlate with the outcome
composite? Only combine signals that individually carry information.

## Expected Outcomes (pre-committed interpretations)

1. **One signal clearly stands out** → beginning of a real ranking wedge.
   Worth prototyping as a layer on top of an existing reviewer (e.g. a
   GitHub Action that re-sorts existing comments).
2. **Several weak signals combine usefully** → same conclusion, more work
   needed on combination method (not upfront weighting).
3. **Nothing correlates** → still a meaningful result, but check
   instrument validity before concluding "no signal exists in the world":
   - sample size too small / not stratified across categories
   - outcome labels too noisy (ambiguous "changed afterward" rule)
   - repos not representative (security-heavy org vs. fast-moving startup)
   Only after ruling those out does a null result actually point toward
   "triage depends on context not captured by repo metadata" — a
   different product direction than a ranking layer.

## Today's Deliverable (Day 1 of the experiment)

Not a score. Not a ranking. Just proof the pipeline can observe a review:

```
Repository: expressjs/express
PR #xxxx
Files changed: 7
AI comments: 18

Comment #4
File: middleware/auth.js
Line: 126
```

If `src/main.py` can print that reliably for one real PR, Day 1 is done.
