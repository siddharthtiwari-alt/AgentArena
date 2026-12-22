# Day 1 | How does an agent make a decision?

## Start with a pencil

Draw this delivery map. Each character is one cell. S is the start, G the destination, # a wall and . a free cell. The top left is (0,0). Moving right increases x and moving down increases y.

```text
.......
...#...
S..#..G
...#...
...#...
```

You can move one square horizontally or vertically. Try moving toward G every time. After two steps to the right, the wall blocks you at (2,2). What should you do when moving closer is impossible?

## Six ideas in the code

| Idea | Meaning | Implementation |
|---|---|---|
| Environment | World with rules | Board, walls and legal() |
| State | Facts needed to continue | Board, current cell and remaining turns in run() |
| Observation | Information a policy receives | Observation holds the map, position, goal and positions visited |
| Policy | Rule for choosing an action | greedy(), bfs() or choose() |
| Transition | What happens after a choice | The referee validates the direction and updates the position |
| Episode | One attempt from start to finish | run() ends on delivery, invalid move or step limit |

An agent repeatedly **observes → chooses → acts → observes again**. Python owns the environment and the referee. A policy returns a direction. It cannot simply announce success. The evaluator checks the resulting location. This separation lets us compare policies behind the same interface. No model training or reinforcement learning happens today.

## Read the first four moves

From (2,2), distance to (6,2) is 4 using Manhattan distance, the sum of absolute horizontal and vertical differences. Right is blocked. Up, down and left all have distance 5. Greedy resolves ties using the direction order in MOVES and picks up.

| Move | Greedy | BFS | Recorded Qwen3 |
|---|---|---|---|
| 1 | Right | Right | Right |
| 2 | Right | Right | Right |
| 3 | Up | Up | Left |
| 4 | Down | Up | Right |

Greedy returns to (2,2) because that reduces its distance. Qwen3 is back there too. BFS goes up again to (2,0), temporarily increasing its distance to 6. The row above the wall lets it reach the other side.

## Why breadth-first search works

Imagine a queue of cells waiting to be examined. Append new cells at the back and remove the oldest from the front. A first-in, first-out queue explores every cell one move away before cells two moves away. Record a parent the first time you discover each cell. Trace the parents back from the goal and reverse the directions.

With unit-cost moves this produces a shortest path. For one search, each reachable vertex enters the queue once and each outgoing edge is checked once. Time is O(V + E) and extra space is O(V). This version recomputes a plan each turn for a simple policy interface. With a static map, caching the remaining plan would save work. Different movement costs would call for a cost-aware search such as Dijkstra's algorithm.

## What the LLM actually receives

Read request_data in local_llm.py. The local model sees the board, goal coordinates, legal destinations and up to six recent positions. The output grammar permits only letters corresponding to legal neighbors. The referee independently checks the resulting move. A grammar can constrain syntax while leaving the model free to make a poor choice. The recorded route is evidence of behavior. It does not reveal the model's internal reasoning.

All three policies can access the map. The adapter formats recent history for the model, and the classic policies ignore history. The same movement budget does not imply equal computational work. Model time includes local HTTP and inference while classic policies run in-process. Playback is synchronized by move count.

## How to compare results

Success rate counts deliveries divided by attempts. Success weighted by Path Length (SPL) also rewards efficiency. If a route of 10 moves takes 15 successful steps, SPL is 10/15 or about 0.67. A failed route earns zero even if the agent stops next to G. Average these scores across the three maps. BFS supplies the reference lengths, so tests also check them against hand-counted distances of 6, 10 and 16.

## Interview rehearsal

**What did you build?** A local Python evaluation harness for sequential decision-making. I compared a reactive heuristic, a search planner and a grammar-constrained language model on the same maps, logging every action for replay.

**Why keep simple baselines?** They give us a reference. On this fully visible, deterministic task, a small search algorithm already finds optimal routes. A language model must justify its cost on tasks where interpretation or uncertainty matters.

**What did the experiment establish?** The model obeyed the permitted action format but repeated moves on two maps. Three maps and one model are too little evidence to generalize to other tasks or prompts.

**What would you test next?** Add a visited-cell penalty to Greedy, keeping the other policies and move limit fixed. Predict its fourth move before running it. Then test on new maps including a dead end that requires backtracking. A hard ban on revisiting can itself prevent success.

## Practice

1. Open arena.py and find the one line that accepts a move. Explain why a policy cannot walk through a wall.
2. Trace the queue for a two-by-three board with a single blocked cell.
3. Run python -m unittest -v. Read test_long_successful_path and explain the expected 0.5.
4. Try a shorter budget without replacing the saved replay. Run the following from the project folder.

```powershell
python -c "from arena import *; print(run(MAPS['The detour'], bfs, 9)['status'])"
```

Predict the result, then replace 9 with 10. This is a boundary test.
