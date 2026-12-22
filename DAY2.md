# AgentArena Day 2 | How can a policy recover from a loop?

Open AgentArena-Day2.html and choose The detour. Press Next correction, then Back. Predict the next proposal. Step forward and compare the four cards. Each shows a proposed direction and the final move. Amber marks an intervention. You can replay all 24 episodes offline. Playback assigns one tick per move regardless of decision latency.

## 1. Change one component at a time

An agent combines a decision process, information it can use and a way to act. A language model can occupy the decision step. The system around it can remember information, detect problems or take control. We keep the Qwen3-0.6B Q8_0 weights unchanged.

| Condition | Information Qwen3 receives | Who may choose the final action? |
|---|---|---|
| Baseline | Day 1 map, legal moves, goal, last six positions | Qwen3 |
| Memory | Baseline plus labels, visit counts and an instruction to prefer new cells | Qwen3 |
| Guard | Memory prompt | Qwen3 or a cycle-breaking rule |
| Hybrid | Memory prompt | Qwen3, the guard or an A* planner |

This is an incremental comparison. Memory changes both the representation and wording of the prompt, so it cannot isolate the effect of the counts alone. Each arm makes fresh calls. Once trajectories diverge, subsequent prompts differ.

## 2. Give the agent memory

A model request sees only the text supplied with that request. The environment keeps the actual route. Day 1 passed six recent positions into the prompt. Day 2 also summarizes the entire current episode for each legal neighbor.

Suppose the route is A → B → A. The visit counts are A=2 and B=1. If the robot can choose B or a new cell C, the prompt labels B VISITED and C NEW. The grammar still allows both. The model can ignore that advice.

Read memory_prompt in strategies.py. Python's Counter maps each position to a frequency. An absent position has count zero. The history comes from the referee and resets for every episode. We rebuild the counts at each step for clarity, which costs O(t) time at turn t. A longer-running agent could update a dictionary incrementally. No database, embeddings, training or long-term personal memory are involved.

## 3. Distinguish a revisit from a cycle

Imagine walking down a corridor to a locked door. Going back to the junction is sensible. A blanket rule banning visited cells could strand you.

The guard tests the proposed route before committing a move. It looks for two equal consecutive blocks at the end.

- A → B → A is a revisit. There are not yet two copies of a two-position block.
- A → B → A → B ends in AB twice. The predicted period is 2.
- ABCDABCD has period 4. Comparing only the previous cell would miss it.

In cycle(), path[-k:] selects the last k positions. path[-2*k:-k] selects the preceding k. Try k from 2 up to half the route length. Simple tuple slicing can cost O(t²) overall per call. The 18-step cap keeps this small.

If a repeat is predicted, try legal alternatives that avoid another immediate repeat. Prefer fewer prior visits, then smaller Manhattan distance. Keep the original choice if no alternative exists. This is a heuristic. It can still choose the wrong corridor. A period flag on Baseline or Memory is diagnostic only.

## 4. Plan under a move budget

A* uses a priority queue. Its priority is f(n) = g(n) + h(n).

- g counts steps already spent on this candidate path from the search start.
- h estimates the remaining distance to the goal. Here h = |x - goal_x| + |y - goal_y|.
- f ranks cells by estimated total route length. Each move changes one coordinate by one. Ignoring walls gives a lower bound on the remaining moves.

The planner expands the lowest priority first, tracks the best cost for each cell and follows parent links back from the goal. It is implemented independently of the BFS reference used to score episodes. The tests compare both algorithms on all 128 ways to put walls in a 3×3 grid with fixed start and goal.

The hybrid applies the guard first. If R moves remain and the tentative neighbor is q, check whether 1 + shortest_distance(q,goal) ≤ R. If so, execute the tentative move. Otherwise take the first step on a shortest path from the current position.

**Worked example.** A robot has three moves left. Qwen3 proposes moving down. After going down it would need three more moves, for a total of four. The planner redirects it. If four moves remained, that same proposal would be allowed.

**Why success is guaranteed here.** Initially the goal is reachable in at most 18 moves. Every accepted step leaves a path within the reduced budget. Whenever a proposal would break that property, a shortest-path step preserves it. With zero moves left the only cell with distance zero is the goal. This assumes a static, fully visible, unit-cost map and legal proposals. It breaks down with hidden or moving obstacles. A* checks even the actions it accepts. The override count measures changed actions, not search calls.

## 5. Interpret the measurement

Success rate counts deliveries. SPL gives 0 for failure and shortest length divided by actual length for success. Average over maps equally. A 10-step shortest path completed in 18 steps earns 10/18 ≈ 0.56. Scores and times reflect the saved run. Times include local requests and strategy logic, with server startup excluded. One run per map, one model and a small hand-designed set give limited evidence about generalization. The three extra maps were created for this exercise. They are not an independent benchmark.

## 6. Measured results

| Route | Baseline | Memory | Guard | Hybrid |
|---|---:|---:|---:|---:|
| Straight shot | 6 | 6 | 6 | 6 |
| The detour | Fail | Fail | 18 | 18 |
| Switchback | Fail | Fail | Fail | 18 |
| South gate | Fail | Fail | Fail | 18 |
| Dead end | Fail | Fail | Fail | 18 |
| Corner | Fail | 10 | 10 | 10 |
| Mean SPL | 0.17 | 0.33 | 0.43 | 0.76 |

Numbers above are moves to delivery. Fail means 18 attempts without delivery. The three original baseline routes matched Day 1 move for move. The extra success from memory was Corner. It did not solve either original failure. On The detour, the guard redirected RIGHT to UP at moves 4 and 7. It also intervened at 15 and 18.

In Hybrid, 25 of 88 executed moves differed from the proposal. The final decision sources were 62 model acceptances, 9 guard choices and 17 A* choices. On one step A* reversed the guard and restored the original proposal. That counts as an A* decision but no net change.

Run python control.py without any weights. A deliberately poor policy maximizing distance failed 6/6 alone, then delivered 6/6 with the controller, always taking 18 moves (mean SPL 0.57). Direct A* achieved 1.00. This isolates why a success rate alone can be misleading. The hybrid used fewer moves than the poor proposer on two maps. Search alone remains the most efficient policy here by path length.

## 7. Interview practice

**Did you improve Qwen3?** I changed its input and the controller around it. Only the baseline and memory conditions execute unmodified model choices. I measured them separately from assisted actions.

**Why choose A* if BFS already works?** The heuristic can focus search toward the goal. On these tiny maps a priority queue can cost more than it saves. BFS remains a useful independent reference.

**How would you design a stronger test?** Freeze the controller, generate unseen solvable maps, vary budgets and compare with direct A*, a deliberately poor proposer and multiple prompt variants. Report success, SPL, latency and intervention rates separately.

**Pencil exercise.** On paper write ABCDABC. Predict the period if D is proposed. Then trace a dead end where the only exit is a previously visited cell. Explain why a hard ban would fail.
