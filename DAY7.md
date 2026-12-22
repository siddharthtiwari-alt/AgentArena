# AgentArena Day 7 · Learning a move scorer

Open AgentArena-Day7.html offline. To reproduce the experiment use Python 3.10+ with NumPy (tested with 2.3.5). Run Day7.cmd or python day7.py, then python -m unittest. Retraining rewrites the weights, scores and dashboard. No model download, server or paid API is needed. Floating point differences can affect training.

## 1. From a table to a function

Day 6 stored one number per map, cell and direction. A new map has no trained row. Here Q is a function with shared parameters. We ask it once per legal move, in a single batch. The biggest predicted value wins. A Q-value predicts discounted return, so it need not lie between 0 and 1.

Read features() in dqn.py. From the candidate destination we measure Manhattan distance, improvement in distance, goal arrival, horizontal and vertical separation, previous visit, visit count, immediate reversal, onward exits, fresh exits, availability of a fresh exit closer to the goal, and time used. Counts and distances are scaled. The model gets local features and memory. It never receives a shortest path. Two globally different situations can look identical to these features.

## 2. Forward pass

Each candidate is a row of 12 numbers. Multiply by a 12 × 32 weight matrix, add 32 biases and replace negatives with zero (ReLU). Multiply the resulting 32 activations by 32 output weights and add one bias. Total = 449 learned parameters. One hidden layer is enough for this small DQN experiment. There is no softmax because we want values.

## 3. Learn from transitions

A transition records the chosen features, reward and the legal successor features. At delivery (+20) or the 18th move the episode ends. Every other move costs 1. Unlike Day 6, timeout is terminal and elapsed time is an input.

    target = reward                         if terminal
    target = reward + 0.95 × max Q_target   otherwise

If the best next estimate is 8 and the step costs 1, the target is 6.6. A current prediction of 4 gives error −2.6. Huber loss is half the squared error up to absolute error 1, then absolute error minus 0.5. Here loss is 2.1 and its slope is −1. A gradient descent update tends to raise that prediction.

In gradients(), divide the clipped errors by batch size. For output weights multiply by the transposed hidden activations. Pass the error back through the output weights and zero it wherever ReLU was off. Multiply by transposed inputs for the first layer. Adam uses running averages of gradients and squared gradients to scale each update. test_day7.py checks the derivatives against tiny numerical perturbations of all 449 parameters.

## 4. Why replay and a target network?

Consecutive moves share most of their surroundings. Sample 64 transitions from the most recent 8,000 to mix different experiences. Start after 256 steps and update every second step. The online network learns. A separate copy supplies stable targets for 200 updates before being refreshed. Mask unused successor slots before taking a maximum or a fake zero might beat real negative values. Exploration probability falls from 1 to a floor of 0.05. Evaluation is greedy and frozen.

## 5. Protocol and interpretation

Generate 400 training and 100 test grids with seeds 701 and 702. Boards have 5–13 walls and shortest paths of 5–18 moves. BFS checks eligibility and scores paths. Split by wall layout, ignoring start and goal and grouping horizontal and vertical reflections. Exclude all six Day 2 layouts. Training seeds 7, 17 and 27 each sample 2,400 episodes with replacement. Use the final checkpoint for each seed. Earlier checkpoints show progress. No checkpoint selection on test scores.

| Seed | Generated deliveries | SPL | Day 2 deliveries | SPL |
|---|---:|---:|---:|---:|
| 7 | 94/100 | .9233 | 4/6 | .5926 |
| 17 | 96/100 | .9395 | 5/6 | .7593 |
| 27 | 95/100 | .9303 | 4/6 | .6667 |

SPL averages optimal length divided by actual length, with zero for failure. The visit rule minimizes previous visits, then distance. It gets 96/100 and .877 SPL. BFS gets 100/100 and 1.0. The archived Qwen3 baseline gets 1/6 and the hybrid gets 6/6. Day 2 actions are rechecked against the referee. Qwen3 has no generated-set scores. Day 6's practised tables are not a zero-shot baseline.

The three seeds reuse the same test maps. There are 100 distinct generated tests, not 300 independent layouts. The small historic set was already familiar to the developer. These results support transfer within this generator, with weaker results on hand-designed challenges. They cannot establish general superiority over an LLM or performance on larger grids.

## 6. Lab

Choose Generated → Map 18 → seed 7 → 2400 → BFS. Replay and pause at move 7. The courier revisits (2, 2) and (2, 3). It eventually finds the opening but ends one cell short. Compare Day 2 → Switchback across seeds. Why might local features struggle when the correct opening is far away?

Try loading the saved network without retraining from the AgentArena folder.

    import numpy as np
    from dqn import policy
    from arena import MAPS, run
    with np.load('day7-weights.npz') as saved:
        net = [saved[f's7_2400_{j}'] for j in range(4)]
    print(run(MAPS['Switchback'], policy(net)))

Interview question: How do you know learning helped? Compare fresh weights with trained weights under the same features, then compare to the visit rule. Training improved the initial policy dramatically, while hand-crafted memory alone was already strong. A follow-up should ablate visit features and use a new locked test split.
