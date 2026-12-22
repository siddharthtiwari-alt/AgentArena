# AgentArena Day 4 | Can a model repair its own decision?

Open **AgentArena-Day4.html**. Start with Campus visit, then press **Swap A and B**. The amounts stay the same while the train identities change. Compare the orange card with the green card. The orange answer comes from the model. The green decision comes from a Python check.

All examples use invented train schedules and simulated calls. Nothing is booked. The results describe a single local run with Qwen3-0.6B Q8_0 and temperature 0. No training took place.

## 1. What ReAct means

ReAct stands for Reasoning and Acting. The central idea is to alternate deciding what evidence is needed with taking an action that supplies it. Our implementation uses a bounded, guided version. The model picks one permitted call at a time. Python supplies the checklist, restricts the menu, performs arithmetic, triggers review and checks outcomes. The trace shows observable actions and evidence. It does not tell us what the model thought internally.

| Objective | Action | Observation | What changes? |
|---|---|---|---|
| Establish timing | calendar | 07:00 through 12:00 | Earlier departures are infeasible |
| Find trains | search | Timetable and fares | We have IDs to price |
| Check each option | quote | Totals, remaining money and violations | A and B qualify, C leaves too early |
| Make a provisional choice | finish A | A costs ₹2,700 | The host holds this draft for review |
| Test the alternative | compare | Switching to B saves ₹650 | Compare the model's decisions under different prompts |
| Check a proposed revision | checked_revision | B is feasible and cheaper | The guard accepts B |

Try Exact budget. The first search fails on purpose. The agent receives an error, the timetable stays unavailable and search remains possible. The response changes the next menu. A blind sequence that assumed every operation succeeded would try to quote missing trains.

## 2. Walk through the code

1. Start in [review.py](review.py), function collect. A fresh Desk owns each trip. The host gives Qwen3 its brief, completed calls and currently permitted operations. Each response is validated. The loop checks for a draft and stops within nine calls, including rejected attempts.
2. A requested finish is held as a proposal. Day 3 would have immediately closed the episode. Keeping the draft reversible lets us examine it before submitting anything, even in simulation.
3. In run_case, reviewers see the feasible quotes. The totals branch shows the total prices. The comparison branch adds savings computed from the observed quotes. Both review the same initial draft independently. Two extra calls reverse the display order for sensitivity checks. The original-order comparison branch supplies the simulated finish. The reference answer is computed only after that submission.
4. Read challenge in [day4.py](day4.py). This exploratory branch was added after observing the original run. The model gets a signed number and two examples, then returns KEEP or SWITCH. It does not see the expected ID. Python maps SWITCH to the sole alternative. The challenge is separate from the other reviewers and never alters their scores.
5. The Python safeguard tests the proposed switch against the observed quotes. It rejects unknown or infeasible options and accepts a lower total, resolving equal prices by earlier ID. It cannot discover an alternative the reviewer never proposed. The separate verify function ranks all feasible quotes as a rules baseline. The independent reference in [travel.py](travel.py) derives its answer from the original task. None of these outputs are fed into the review prompts.

## 3. The arithmetic behind the failure

A train with a ₹2,100 fare and ₹600 extra costs ₹2,700. B costs ₹1,450 + ₹600 = ₹2,050. Under the ₹5,000 budget, B leaves ₹2,950.

Define savings as current total minus alternative total. Positive means switching costs less. Reversing the fares changes +650 to −650. A useful reviewer should respond differently to these two signs.

Qwen3 originally picked A. It kept A in both price-based reviews. It chose SWITCH in the binary branch, giving B. After swapping the fares, Qwen3 initially picked the now-cheapest A and again said SWITCH. This time the change cost ₹650. The guard retained A.

## 4. Measure corrections and regressions separately

A correction turns a wrong draft into a correct one. A regression spoils an initially correct draft. Final correct count = initial correct count + corrections − regressions.

| Decision branch | Correct | Fixed | Spoiled | Total avoidable cost |
|---|---:|---:|---:|---:|
| Original draft | 4/6 | 0 | 0 | ₹1,300 |
| Totals only | 3/6 | 1 | 2 | ₹1,950 |
| Signed comparison | 3/6 | 1 | 2 | ₹1,950 |
| KEEP or SWITCH | 2/6 | 2 | 4 | ₹2,600 |
| Checked binary revision | 6/6 | 2 | 0 | ₹0 |

The initial mistakes were Campus visit and BC lower C. The binary reviewer fixed 2/2 mistakes and broke 4/4 correct drafts. It said SWITCH in every case. This is why reporting only the fraction of mistakes fixed would mislead us.

These six rows permute the same three train records. There are just two distinct binary inputs, +650 and −650. The six outcomes are related. The original and reverse-order signed comparisons disagreed on two of the six cases. The three other trips had only one permitted submission, so we exclude them. The Python check achieved 6/6 because both alternatives were available and the reviewer always offered a switch. If a bad draft is followed by KEEP, the safeguard alone cannot rescue it.

## 5. Try your own request

Choose option 2 in Day4.cmd or run python day4.py --custom --open. Use this controlled English template.

~~~text
Travel from Pune to Mumbai after 08:30 and arrive by 12:30 with INR 2100 including INR 300 extra.
~~~

The parser is a regular expression. It accepts the four original simulated routes, increasing same-day 24-hour times and whole rupees without commas. Both boundaries are inclusive. It rejects missing details and unknown routes. Times, budget and extra charges replace the fixture values. The synthetic timetable is fixed. A custom run writes Custom-Day4.html separately. For a tie or a case without two feasible options, the binary comparison is skipped.

## 6. Interview practice

**Why hold a draft?** A correction before an irreversible action is much easier to manage than a cancellation after it. A real booking would need explicit approval and a retry-safe integration. Today's tools are local simulations.

**What is self-correction here?** The same model gets a chance to revise its own output using observed evidence. The arithmetic and menu are supplied externally. A successful guarded result cannot be credited solely to the model.

**What is your strongest result?** I counted both recovered mistakes and new errors. An apparently successful correction strategy degraded the total number of correct answers. Checking each proposed change against actual prices prevented the four regressions on this fixture set.

**What would you test next?** Freeze the prompts before testing. Generate fresh amounts, different-sized gaps, ties and more than two feasible trains. Keep the new test cases separate from prompt development. Measure accuracy, corrections, regressions, forced actions, decision time and avoidable cost against a direct sorting baseline.

## Exercise

A reviewer changes three wrong drafts to the right answer and changes five correct drafts to the wrong one. It started with 17 correct answers out of 20. What is its final accuracy? Compute (17 + 3 − 5) / 20 = 75%. Then explain why the correction rate alone is 100%.
