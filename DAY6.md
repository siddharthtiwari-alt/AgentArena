# Day 6 · Can practice beat a language model?

Open AgentArena-Day6.html offline. Run Day6.cmd to train again or run `python day6.py` and `python -m unittest`. Everything runs on CPU with Python 3.10+ and the existing Day 2 traces. No downloads or API keys.

## 1. Start with the courier

On Switchback, choose seed 0 and Baseline. Click 0 under the first bar. The courier sees two possible first actions. Their values both start at zero. Replay the moves. When the numbers tie, the evaluation policy picks randomly among the best actions.

A state is the current cell on one fixed map. An action is a legal move. The environment moves the courier and returns a reward. An episode is one attempt, ending at delivery or after 18 moves. The policy is the rule for choosing a move. Reinforcement learning uses the consequences of actions to improve that rule. Nobody labels the correct direction.

## 2. Calculate one update by hand

Q(s,a) estimates how much discounted reward we can earn by doing a in state s and then acting optimally. Each cell owns a row of numbers, one per legal move. Find update() in day6.py.

    target = reward + gamma × max Q(next cell, next action)
    new Q = old Q + alpha × (target − old Q)

Alpha = 0.5 moves halfway toward the target. Gamma = 0.95 makes a reward one move later worth 95% as much. The difference between target and old estimate is the temporal difference error.

* Delivering pays +20. The goal has no future actions. Starting at 0, that last move becomes 10.
* Later, one cell earlier, a normal step pays −1. If the best next value is 10, the target is −1 + 0.95 × 10 = 8.5. Starting at 0, this move becomes 4.25.
* Reward information travels backwards over repeated visits. The code updates one move at a time. It never needs the answer path.

Why can a winning move have negative value? Switchback takes 16 moves. Its 15 step penalties and discounted delivery are worth −(1−0.95^15)/0.05 + 20 × 0.95^15 ≈ −1.47. Even that beats wandering forever at −20. The agent maximizes value, whatever its sign.

## 3. Separate practice from the exam

During training, epsilon is the probability of choosing a uniformly random legal action. It starts at 1 and declines to a floor of 0.05. Otherwise the agent exploits the highest value. Q-learning is off-policy because it learns from exploratory moves while its target assumes the best next action.

The 18-step cutoff truncates practice. We retain the estimated future value at the cutoff. This models a continuing route until delivery. To learn a strict deadline policy instead, include remaining moves in the state and end future reward at timeout.

At each checkpoint we freeze the table, disable exploration and use a separate random stream for ties. The referee in arena.py uses breadth-first search to score route length. Training never calls that planner. Evaluation does not update the table.

Try seed 0 on Switchback at 50, 100 and 500 episodes. At 100 there were zero practice deliveries, yet the frozen policy succeeds in 16 moves. Step penalties can discourage repeated moves even before delivery, and exploration can spoil a long route. One successful evaluation alone cannot establish reliability. At 500 the start value for DOWN is about −1.468. Compare it with your calculation.

## 4. Read the scoreboard

SPL is zero for failure, otherwise shortest length divided by actual length. We average those scores. Higher is better. The bars show delivery rates, independent of route length.

| Policy | Deliveries | Mean SPL |
|---|---:|---:|
| Day 2 Qwen3 baseline | 1/6 | 0.1667 |
| Qwen3 with memory | 2/6 | 0.3333 |
| Qwen3 with loop guard | 3/6 | 0.4259 |
| Qwen3 hybrid with planner | 6/6 | 0.7593 |
| Q-learning before training | 2/120 | 0.0078 |
| After 50 episodes | 65/120 | 0.4789 |
| After 100 | 104/120 | 0.8602 |
| After 500 | 120/120 | 1.0000 |

Six maps × 20 random seeds × 500 attempts = 60,000 practice episodes. The seeds vary randomness on the same layouts. Each cell table belongs to one map and one seed. Day 2 had one recorded run per map per mode, replayed here without new inference. These are unequal experience budgets. We measured specialization on familiar maps. We did not test unseen-map transfer, train Qwen3 or demonstrate a general advantage over LLMs. For a known static grid with uniform costs, BFS already finds a shortest path without practice.

## Interview exercise

Why might adding a wall break this agent? Its table stores values for specific cells and transitions. Blocking a route changes those transitions. A useful next experiment would compare retraining time after a wall moves against starting with an empty table. Keep the altered map out of training until that experiment begins.
