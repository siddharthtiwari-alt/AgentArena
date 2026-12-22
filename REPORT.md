# AgentArena · Technical report

## Abstract

This local study asks when extra decision-making machinery improves outcomes. We compare exact algorithms, language-model agents and learned policies in synthetic settings. A small DQN transferred to unseen grids. Contextual expert selection improved on a single pooled bandit. Deterministic rules were strong baselines in both settings.

## Protocol

The experiments use bounded tasks with independently checkable outcomes. Search supplies shortest-path references. A simulated travel desk checks budgets, quotes and time windows. Qwen3-0.6B Q8_0 ran locally through llama.cpp with constrained outputs. DQN training uses NumPy and the selector uses binary feedback. See the numbered lessons for prompts, learning rates, feature definitions and action limits.

### Navigation and agent design

In the [six-map study](day2-results.json), baseline Qwen3 delivered once. Adding memory yielded two deliveries, a loop guard three and a hybrid planner six. This comparison changes several parts of the system. Planner intervention can finish a route without improving the language model.

Among [four travel tasks](day3-results.json), valid schema alone produced zero correct plans. Guided calls reached three and rules reached four. In [nine review cases](day4-results.json), draft accuracy was 7/9, review accuracy 6/9 and evidence-checked revision accuracy 9/9. A deterministic guard deserves separate credit. On the [24 ID-only selections](day5-results.json) every strategy scored 8/24. Shared model errors can survive majority voting. The [paired scores](day5-scores.csv) separate the alternative answer format.

### Memorization and transfer

Tabular Q-learning reached 120/120 shortest deliveries after 500 practice episodes for each map and seed. It maintained independent tables. For transfer we trained a 12-input, 32-hidden-unit ReLU network with scalar output. Replay, a periodically copied target network, Huber loss and Adam stabilized training. The 449 parameters are shared across maps. Training used 400 generated layouts. Splits exclude duplicate and reflected wall configurations.

| Frozen policy | Held-out deliveries | Mean SPL |
|---|---:|---:|
| Greedy | 56/100 | 0.5550 |
| Visit rule | 96/100 | 0.8770 |
| DQN seed 7 | 94/100 | 0.9233 |
| DQN seed 17 | 96/100 | 0.9395 |
| DQN seed 27 | 95/100 | 0.9303 |
| BFS | 100/100 | 1.0000 |

SPL assigns zero to failure and shortest length divided by actual length to success. The DQN had slightly lower delivery than the visit rule but higher average SPL. The seeds reuse the same test set. No Qwen3 comparison was collected on these 100 layouts. [Evidence](day7-results.json)

### Routing under two feedback regimes

With full feedback, three ridge regressions predicted optimal first moves using ten features on 80 maps. A cap of ten planner calls on a batch of 40 requests produced 37 correct moves, matching DQN alone and a simple first-ten rule. BFS alone achieved 40 correct in 3.34 ms of summed recorded expert time. The capped selector consumed about 2.50 seconds of expert time. The quota was simulated. [Evidence](day8-results.json)

With partial feedback, the contextual bandit maintained ten Beta distributions for two experts and five known domains. Each seed started with uniform priors. Every request was scored before its selected reward updated the posterior. The evaluator alone inspected both recorded outcomes for regret.

| Policy | Mean hits per 120 | Mean model calls |
|---|---:|---:|
| Random | 79.62 | 61.00 |
| Qwen3 | 69.00 | 120.00 |
| Program bundle | 90.00 | 0.00 |
| Global Thompson sampling | 85.54 | 21.98 |
| Contextual Thompson sampling | 102.40 | 47.47 |
| Hand rule | 111.00 | 48.00 |

The contextual policy saved 60.44% of calls relative to always invoking Qwen3. A call count is not a monetary saving. The hand rule chose the model for language and tool labels and the programmed solver otherwise. The outcome demonstrates the benefit of supplied context against a pooled learner and the cost of exploring. [Replay](day9-results.json) · [Live decisions](day9-live.json)

## Limitations and next experiment

The 100 permutations reuse 120 questions. Intent and tool labels are synthetic and their keyword competitor is simple. Domain labels and immediate grading are supplied. A live seed-0 run scored 104/120 versus 102/120 in replay. The first difference occurred at request 34 and its cause is unresolved. Single-machine latencies exclude startup and are sensitive to load. No claims about production workloads or general model capability follow.

A follow-up should freeze the design before collecting new prompts, compare stronger language baselines and add measured costs under specified quality constraints. Evaluate domain prediction separately from routing and report variability by distinct task family.
