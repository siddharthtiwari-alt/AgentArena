# Experiment commands and optional runtime

## Day 9 · Contextual Thompson sampling

Open **AgentArena-Day9.html** offline. Day9.cmd regenerates the replay. [Lesson](DAY9.md) · [Router](day9.py) · [Live run](live9.py) · [Results](day9-results.json)

## Day 8 · Expert routing

Open **AgentArena-Day8.html** for the offline experiment. Day8.cmd refits the selector. [Lesson](DAY8.md) · [Router](day8.py) · [Live dispatch](dispatch8.py) · [Scores](day8-results.json)

## Day 7 · Deep Q-learning and transfer

Open **AgentArena-Day7.html** offline. Reproduce with Python and NumPy using Day7.cmd. [Lesson](DAY7.md) · [Network](dqn.py) · [Experiment](day7.py) · [Scores](day7-results.json)

## Day 6 · Reinforcement learning

Open **AgentArena-Day6.html** offline or run Day6.cmd to retrain. Compare 20 seeds on six familiar maps against archived Day 2 runs. [Lesson](DAY6.md) · [Implementation](day6.py) · [Results](day6-results.json)

## Day 5 · Collaboration and competition

Open **AgentArena-Day5.html** in a modern browser to compare the two recorded trials. Switch between IDs only and Mixed answers. Use Hide picks before moving to another trip to try the task yourself. [Walkthrough](DAY5.md) · [Per-trip scores](day5-scores.csv) · [Protocol](team.py)

Run Day5.cmd on Windows, or use Python 3.10+ in this folder.

- `python day5.py --replay --open` rebuilds the view from both JSON recordings without loading Qwen3.
- `python scorecard.py` writes day5-scores.csv and prints paired comparisons.
- `python -m unittest -v` checks all five days without model inference.
- `python -u day5.py --open` replaces both recordings with fresh CPU runs. Use `--study letters` or `--study amounts` to replace only that arm and reuse the other recording. Regenerate the CSV after rerunning.

The local Qwen3 adapter uses the optional Windows runtime described below. The dashboard and CSV need no API key. Install the root requirements for the full test suite. Keep the ZIP to preserve the supplied measurements.

## Day 4 · ReAct-style decisions and self-correction

Open **AgentArena-Day4.html** in a browser. Click **Swap A and B** to see how changing the fares affects review. Read [the Day 4 lesson](DAY4.md). The offline recording contains nine simulated cases and the comparison of six genuine choices.

Use **Day4.cmd** on Windows or run these commands from this directory.

- `python day4.py --replay --open` rebuilds the offline view using day4-results.json.
- `python day4.py --custom --open` accepts the supported English trip template and uses the local model.
- `python -u day4.py --open` replaces the Day 4 recording with a fresh benchmark. The lesson describes the supplied recording. Keep the ZIP to reproduce it.
- `python -m unittest -v` runs the regression suite for Days 1–4 without a model.

Fresh inference requires the Windows runtime described below. The ZIP excludes the model, runtime, logs and custom requests. No paid services are required.

## Day 3 · Tool calling and structured actions

Open **AgentArena-Day3.html** in a browser to inspect 12 recorded trip-planning episodes. No installation is needed for the replay. Every trip is fictional. Read [the Day 3 lesson](DAY3.md) for the worked example and interview questions.

On Windows, double-click **Day3.cmd**. From a terminal with Python 3.10+ you can also run the following from this folder.

| Command | Purpose |
|---|---|
| `python play_trip.py` | Play the agent with the same nine-call budget |
| `python day3.py --replay --open` | Rebuild the offline report from day3-results.json |
| `python day3.py --rules --open` | Run only deterministic Python tools and open Rules-Day3.html |
| `python -u day3.py --open` | Run the local Qwen3 comparison and replace the Day 3 trace and report |
| `python -m unittest -v` | Test all three days without loading the model |

Only the fresh Qwen3 run requires the optional local runtime described below. The ZIP excludes runtime binaries, logs, Qwen3 weights and any personal data. Keep the original ZIP to retain the recorded results. Use the generated AgentArena-Day3.html rather than the tools.html template.

## Day 2 · Memory and planning

Open **AgentArena-Day2.html** for an offline comparison of 24 recorded episodes. See [the Day 2 lesson](DAY2.md). No API key or installation is required to watch. Day2.cmd offers the recording, a fresh CPU experiment and a model-free control. The included Windows launcher uses the same optional Qwen3 runtime as Day 1. Run Python commands from this folder.

- Run `python day2.py --replay --open` to rebuild the offline view from day2-results.json.
- Run `python -u day2.py --open` to regenerate the 24 episodes. This replaces the Day 2 JSON and HTML after evaluation. Keep the ZIP to preserve the supplied results.
- Run `python control.py` to compare the planner with poor proposals and direct search.
- Run `python -m unittest -v` to check both days without loading Qwen3.

## Day 1 · Baselines

Can an agent deliver a parcel when the best move initially takes it farther away? Three policies get the same grid, goal, legal actions and 18-move budget. The referee records their choices and checks delivery. This is a small navigation benchmark with independent runs. Agents do not communicate or compete for the same physical space.

## Try it

1. Open **AgentArena.html** in a modern browser. This self-contained replay includes the recorded local Qwen3 run. No server or Python needed. Choose The detour and press Step four times.
2. To generate new results on the original Windows laptop, double-click **Day1.cmd**. Leave the terminal open until it prints the replay path. The optional model runs on CPU and shuts down after evaluation. Refresh any older browser tab.
3. Read [the lesson](DAY1.md) alongside [arena.py](arena.py).

Python 3.10+ and its standard library are enough for the two classic policies. Install the root requirements for the full suite.

```powershell
python -m unittest -v
python day1.py --classic
python day1.py --llm --open
```

Every completed tournament replaces results.json and AgentArena.html. Keep the original ZIP if you want the supplied three-agent recording after running classic mode. Open the generated file, not the replay.html template.

## Optional local model

The included recording used Qwen3-0.6B Q8_0 via llama.cpp. Day1.cmd detects a runtime in the runtime directory or the existing workspace's work/remindra-runtime directory. To use another Windows installation, set ARENA_RUNTIME to a trusted folder containing model.gguf and bin/llama-server.exe plus its required DLLs. With no runtime, the default is classic mode. The explicit --llm option requires the runtime. No automatic download, API key, cloud fallback or package installation. The archive excludes Qwen3 weights, executables and logs.

Model SHA-256 from the measured run is 9465e63a22add5354d9bb4b99e90117043c7124007664907259bd16d043bb031. Generation used temperature 0, seed 42, up to three tokens, four CPU threads and a grammar limited to legal direction letters. The adapter sends synthetic grid data to a short-lived server bound to 127.0.0.1. Startup diagnostics go into model.log. The browser reads the embedded trace only.

## Recorded experiment

| Policy | Straight shot | The detour | Switchback | Mean SPL |
|---|---:|---:|---:|---:|
| Greedy | 6 | Limit | Limit | 0.33 |
| BFS | 6 | 10 | 16 | 1.00 |
| Qwen3 | 6 | Limit | Limit | 0.33 |

Numbers are moves to delivery. Limit means no delivery within 18 moves. These are three hand-designed examples using one prompt. They illustrate specific failures and cannot rank language models generally. See [results.json](results.json) for individual action times and positions. [local_llm.py](local_llm.py) contains the prompt. [day1.py](day1.py) runs the tournament. The dashboard is generated entirely from the recorded observations and actions.
