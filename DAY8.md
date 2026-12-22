# Day 8 · Learning who should act

Open AgentArena-Day8.html offline. Day8.cmd or python day8.py refits the router and regenerates the dashboard from recorded decisions. Python 3.10+ and NumPy suffice. Run python -m unittest for the suite.

## 1. What are we learning?

On Day 7 the DQN learned to choose a movement. Today the router chooses a decision-maker. Each request is a fresh 7 × 5 grid. An expert supplies one action. A hit means that taking it reduces the shortest remaining distance by one. Two different actions can both be correct. A hit does not guarantee eventual delivery.

Read collect8.py. We exclude the previous splits and mirrored wall layouts, then generate 80 training and 40 test boards. Each expert sees the same start. We run all three to obtain full feedback for learning and offline comparisons. These are supervised outcomes. A contextual bandit would normally observe only the reward of the selected expert.

## 2. Build the router

Read context() in day8.py. Before any expert runs, measure distance, horizontal and vertical separation, walls, number of choices, moves toward the goal, exits beyond those moves, obstructions along the start row and column toward the goal, and alignment. No expert answer or optimal path enters these inputs. BFS computes the referee labels separately.

Turn the 80 examples into X with 10 columns. Y has three binary columns, one per expert. Standardize each feature with training mean and standard deviation. For example, a value of 6 with mean 4 and standard deviation 2 becomes 1. Constant features use divisor 1.

Fit one linear predictor per expert with a penalty on large weights. Ridge regression minimizes squared prediction errors plus 10 times the sum of squared weights. The penalty discourages fitting noise on this small dataset. With standardized inputs Z and centered labels, solve

    (Zᵀ Z + 10 I) W = Zᵀ (Y − mean(Y))

W has shape 10 × 3. np.linalg.solve finds all three columns together. At inference add the training means of Y to the weighted features and clip to [0,1]. These are ranking scores. A score of 1 can still be wrong. BFS was always correct in training so its fitted score is constant.

## 3. Spend a planner quota

Compare DQN and Qwen3 first. Break exact ties by lower training median latency. Estimate the gain from using BFS instead.

    gain = BFS score − max(DQN score, Qwen3 score)

If requests have gains 0.02 and 0.30 and only one planner call is available, allocate it to the second. Ranking is optimal for summed predicted hits when each call costs one slot and decisions are independent. The cap is simulated, with all 40 requests known together. The objective prioritizes correctness. It does not minimize milliseconds. Caps of 0, 10 and 40 are fixed comparisons.

## 4. Check the evidence

| Policy | Correct first moves | DQN / Qwen3 / BFS | Recorded expert time, total |
|---|---:|---:|---:|
| DQN | 37/40 | 40 / 0 / 0 | 10.81 ms |
| Qwen3 | 26/40 | 0 / 40 / 0 | 26,993.64 ms |
| BFS | 40/40 | 0 / 0 / 40 | 3.34 ms |
| Router cap 0 | 36/40 | 36 / 4 / 0 | 2,503.63 ms |
| Router cap 10 | 37/40 | 26 / 4 / 10 | 2,501.87 ms |
| Router cap 40 | 40/40 | 0 / 0 / 40 | 3.34 ms |
| First 10 BFS, then DQN | 37/40 | 30 / 0 / 10 | 9.24 ms |

Times sum single recorded expert calls, excluding startup, training and routing. The dashboard reports routing separately. Timings vary with hardware, call order and warm caches. The unrestricted router matches BFS and adds overhead. BFS is the practical choice on these small fully known grids. A larger study could test expensive planning scenarios on fresh held-out maps.

In the dashboard set cap 10. Map 23 shows BFS repairing a DQN miss. Map 24 gives DQN a perfect predicted score yet Qwen3 had the correct answer. On map 26 Qwen3 got the perfect predicted score and failed while DQN succeeded. The router spent four Qwen3 calls and missed all three opportunities where Qwen3 could improve over DQN. Try explaining why the quota and imperfect estimates matter.

## 5. Run live

With the existing local runtime described in README.md and Day 7 weights, python dispatch8.py refits on training records, then executes only the selected experts on the 40-map batch. python collect8.py replaces the raw observations with a fresh local run of all experts. Follow with python day8.py. No downloads, paid APIs or cloud inference are required.

Interview answer: I trained a full-feedback selector with ridge regression and allocated a fixed batch budget by predicted marginal benefit. Against always using DQN and a simple quota baseline, it tied on accuracy and lost on latency. The main lesson was to benchmark the routing layer against the strongest single expert and measure its overhead.
