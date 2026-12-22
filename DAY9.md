# AgentArena Day 9 · Learning from selected feedback

Open AgentArena-Day9.html offline. Day9.cmd or python day9.py regenerates the results and dashboard from local records. Python 3.10+ and NumPy suffice for replay. Run python -m unittest. With the existing local llama.cpp runtime, python live9.py runs only selected experts and rewrites day9-live.json. python collect9.py refreshes the 72 math and language Qwen3 responses. Rerun day9.py afterward. No paid service or real tool action is involved.

## 1. What changed since Day 8?

Imagine two buttons. One runs an ordinary program, the other calls Qwen3. You see a request type, press one button and receive feedback about that response alone. Each button is an arm. The request type is context. Correct earns 1, incorrect earns 0. Our synthetic referee supplies immediate labels. In deployment feedback could be delayed or unavailable.

This is a contextual bandit because the choice produces immediate feedback on a request, and the next request comes from an independent queue. Day 7 movement affected future positions. Day 8 supplied every expert's outcome for each training example. Here learning happens after each decision. Neither Qwen3 nor the programs are retrained.

## 2. A two-number memory

Read Router in day9.py. Keep one pair of numbers for each domain and expert. With five domains and two experts there are ten pairs. A Bernoulli reward has success probability p. Start with a uniform Beta(1,1) belief over p. A correct answer multiplies its density by p. A wrong answer multiplies by (1-p). Because the Beta density is proportional to p^(a-1) times (1-p)^(b-1), the new parameters are

    a = 1 + observed successes
    b = 1 + observed failures
    posterior mean = a / (a + b)

Three hits and one miss produce Beta(4,2), mean 2/3. Beta(40,20) has that same mean but a narrower spread. A posterior describes uncertainty under the model. Our shuffled finite questions approximate a stationary stream, so don't interpret these beliefs as guaranteed real-world accuracy.

## 3. Thompson sampling by hand

At each request, sample a plausible success probability from each relevant Beta distribution. Choose the larger draw. Record only the resulting reward. Sampling lets uncertain arms win occasionally, while evidence gradually favors high-performing arms. Picking the largest mean every time could stop exploration after an unlucky start.

Open Context TS at round 34. For 89 × 12 − 19, Program has Beta(5,1), Qwen3 has Beta(1,2). Their sampled values are 0.455 and 0.746. The less proven Qwen3 wins. The recording answers 1050, but 1068 − 19 = 1049. Qwen3 becomes Beta(1,3) and Program stays Beta(5,1). The live call returned 1049, making its posterior Beta(2,2). This is the first recorded divergence. The reason for the different model output is unknown. Different posterior parameters can alter later draws and routes.

Switch to Global TS. It pools all five domains, so success on math influences language choices. Fixed policies show descriptive Beta counts only. Those policies never use draws.

## 4. Experiment design

Each replay starts from scratch and sees each request once. Across 100 seeds the order of 120 examples and sampling randomness change. Policies share the order within a seed. The domain is supplied, with no intent prediction step to infer it. Intent tasks classify travel requests. Tools tasks select a tool name without invoking anything.

| Domain | Program | Program hits | Qwen3 hits |
|---|---|---:|---:|
| Navigation | BFS first move, first 24 Day 8 boards | 24 | 16 |
| Travel | Cheapest eligible train, Day 5 ID Planner comparison | 24 | 8 |
| Math | Structured integer arithmetic | 24 | 6 |
| Intent | Five-character label prefix matching | 9 | 18 |
| Tools | Same keyword baseline | 9 | 21 |

Qwen3 selects one of four answers on the new tasks. A keyword tie picks the first label. These short, hand-written tasks and simple language baselines strongly shape the results. Program is a bundle of predefined solvers. This benchmark tests routing between two approaches within a known domain.

## 5. Reading the results

The 100 replay means out of 120 are Context TS 102.40, Global TS 85.54, random 79.62, Program 90, Qwen3 69 and hand rule 111. The rule sends Intent and Tools to Qwen3 and everything else to Program. On this dataset that rule matches the per-item oracle. The router must discover the preference and pays exploration costs. Logged expert milliseconds exclude startup and routing. Correctness alone drives learning. Speed is measured separately.

The gold curve is cumulative regret against a hindsight oracle on recorded outcomes. Add max(program reward, Qwen3 reward) minus chosen reward each round. Both wrong adds zero regret despite an incorrect answer. This is a stricter comparator than the best fixed arm. The evaluator can inspect both stored answers after routing. The learner cannot. See test_hide_counterfactuals in test_day9.py.

Across these records Context TS averaged 8.6 avoidable misses. Seed 0 replay scored 102 with 51 Qwen3 calls. The separate live run scored 104 with 47 calls. The dashboard displays replay data. Repeating a dataset measures sensitivity to ordering and exploration, not generalization to new users.

## Interview practice

Why use Thompson sampling? It converts uncertainty into a randomized exploration strategy with a cheap update for binary rewards. What if expert quality changes? Old observations accumulate indefinitely here. A future test could introduce changing quality and compare discounted counts with a sliding window. What if speed matters? Define the trade-off before evaluation. A continuous penalty would require rethinking the binary reward model.
