# Day 10 · Engineering a reproducible benchmark

## Read the project in four layers

1. An environment defines legal actions. Open arena.py and find legal(). The policy gets an observation and returns one move.
2. A referee checks what actually happened. In run(), BFS finds the optimal route for scoring. It is also a separate policy in baseline comparisons. A reference solver must never silently supply the learned policy's answer.
3. A recording preserves decisions and outcomes. In day9.py, run() passes the domain to choose(), grades the selected answer and updates only that arm. Read test_hide_counterfactuals in test_day9.py. Deleting every unchosen response leaves decisions unchanged.
4. A dashboard communicates what was measured. In day10.py, overview() computes each fraction from its own file. render() embeds these summaries into overview.html so index.html works locally. The replay uses a relative iframe. Moving the index alone breaks those links.

## Exercise

Calculate the contextual bandit accuracy by dividing 102.4 mean hits by 120. Compare it with 85.54 divided by 120 for the global policy. The absolute change is 14.05 percentage points. Then compute 1 − 47.47/120. That 60.44% is a relative reduction in calls compared with always choosing Qwen3. The two claims use different baselines.

## Review checklist

- Run python -m unittest discover -v. A regression test checks that saved traces still match the expected logic. A passing suite alone cannot demonstrate generalization.
- test_day10.py verifies links, score bounds, seed-0 feedback sequences and all 300 final DQN paths on the shared holdout. It compares the index with a fresh render.
- If you change a study, regenerate its own replay and dependent studies before rebuilding the index. The generated study HTML embeds a snapshot. The index only updates summary scores. Do not silently mix old and new runs.
- Keep Qwen3 files, custom trip inputs, environment files and runtime logs outside a public release. Review git status before committing.
- On push or pull request the workflow installs pinned NumPy and checks the suite and regenerated index. A local run cannot establish the status of remote CI.

## Three concepts to explain without slides

A baseline is the simplest credible alternative. An ablation removes a component to see what changes. A holdout consists of examples reserved from training. For AgentArena, BFS is a navigation baseline, removing domain context gives the pooled bandit comparison and the 100 generated maps are a DQN holdout. Reusing a holdout during repeated design changes can bias results, so reserve a fresh set for the next iteration.
