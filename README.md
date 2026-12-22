# AgentArena

[![AgentArena checks](https://github.com/siddharthtiwari-alt/AgentArena/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/siddharthtiwari-alt/AgentArena/actions/workflows/tests.yml) · [Download ZIP](https://github.com/siddharthtiwari-alt/AgentArena/archive/refs/heads/main.zip) · [Technical report](REPORT.md)

**When should an agent learn, call a language model or use a classical algorithm?**

Nine offline experiments compare search, local Qwen3, tool use, reinforcement learning and expert selection. Every study includes a replay, a Python implementation and recorded outcomes. The examples use fictional journeys, grids and short synthetic requests.

![AgentArena experiment explorer](dashboard.png)

## Try it in one minute

Download and extract the repository. Open [index.html](index.html) in a browser. Keep the files together. The GitHub file viewer shows HTML source, so run the downloaded copy locally. No login, model, server or API key is needed.

1. In **Adaptive routing**, open the replay at request 34. Watch a single arithmetic error change the router's next belief.
2. In **DQN transfer**, compare seed 7 on Map 18 against BFS. The courier stops one step short.
3. In **Expert routing**, select cap 10 and map 26. The highest estimated score can be wrong.

## Findings

| Question | Recorded evidence |
|---|---|
| Does learned navigation transfer? | A 449-parameter DQN averaged 95% delivery on 100 held-out layouts over three seeds. BFS achieved 100%. |
| Is expert routing worth its overhead? | On 40 first moves, the capped router tied DQN at 37 correct. BFS achieved 40 and was faster. |
| Does domain context help? | Contextual Thompson sampling averaged 85.33% accuracy versus 71.28% for global sampling. A hand-coded rule reached 92.50%. |

The bandit benchmark reshuffles 120 requests 100 times. Each replay updates from selected feedback only. Reported percentages use different tasks and denominators across studies. [Technical report](REPORT.md) · [Experiment commands](RUNNING.md) · [Engineering walkthrough](DAY10.md)

## Run the checks

Use Python 3.13 and the pinned NumPy dependency for the full suite. A virtual environment is optional.

```sh
python -m pip install -r requirements.txt
python -m unittest discover -v
python day10.py
```

The last command rebuilds the index from stored JSON. Training commands replace recordings and can take longer. Use a separate working copy for new experiments. To reproduce the bandit replay run python day9.py followed by python day10.py. Fresh Qwen3 calls require the optional Windows llama.cpp runtime and Qwen3-0.6B Q8_0 weights described in [RUNNING.md](RUNNING.md). The local runtime is excluded. Small NumPy DQN checkpoints are included.

## Architecture

```text
Synthetic requests → policies and local tools → independent scoring
                              ↑                          │
                      selected feedback ← bandit reward  │
                                                         ↓
Browser ← index.html ← day10.py ← recorded JSON and trajectories
```

The scorer can inspect reference outcomes. The online router receives the domain before selection and one reward afterward. The recordings support deterministic comparisons without running inference again. Hardware timings and fresh model outputs can vary.

## Study guide

| Area | Experiments |
|---|---|
| Navigation | [Baseline](DAY1.md) · [Memory and planning](DAY2.md) |
| Tool use | [Structured calls](DAY3.md) · [Self-correction](DAY4.md) · [Teams](DAY5.md) |
| Learning | [Q-tables](DAY6.md) · [DQN](DAY7.md) |
| Routing | [Ridge regression](DAY8.md) · [Contextual bandits](DAY9.md) |

[CI configuration](.github/workflows/tests.yml) runs the offline tests and checks for a stale index on Windows and Linux. No model credentials are used.
