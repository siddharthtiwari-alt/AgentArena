# Day 5 | When does a team help?

Open **AgentArena-Day5.html**, select **Mixed answers**, choose **Late 1b** and expand **Inspect the messages**. For a blind challenge, click Reset score before choosing a new trip. Your first answer counts for the current page session.

## 1. From one model to a team

A model maps a prompt to an output. A role gives it a job, observations and a communication rule. Here five roles share one CPU-hosted Qwen3-0.6B Q8_0 model. Each decision is a separate request. Python passes only the specified messages. There are no five separately trained models or five concurrent servers.

Each trip has one goal. Select the cheapest eligible train. A Python host consults the same Day 3 calendar, timetable and quote tools once, then supplies identical prices, eligibility flags and times to all roles. This isolates the selection step. The agents do not need to discover train prices themselves.

| Role | Objective | Earlier choices visible |
|---|---|---|
| Planner | Nominate the cheapest eligible trip | None |
| Budget | Maximize remaining funds among valid trips | None |
| Schedule | Exclude conflicts and minimize eligible cost | None |
| Critic | Check the three nominations and offer a candidate | Planner, Budget, Schedule |
| Judge | Select a final train, with freedom to disagree | First three and Critic |

The first three roles compete. Each can win an individual score on the same 24 cases. Their votes also produce a team decision. The Critic and Judge collaborate using train IDs. This is a limited communication protocol. No role receives an answer key, private reasoning or free-form arguments from another role. Blind nominations prevent copying at the first stage, but shared weights can still create correlated errors.

## 2. Trace a single contest

In Mixed answers, Late 1b uses a fictional Pune to Mumbai trip. The latest permitted arrival is noon.

| ID | Arrival | Total | Eligibility |
|---|---|---:|---|
| A | 11:00 | ₹1,770 | Valid |
| B | 10:00 | ₹1,275 | Valid |
| C | 12:30 | ₹910 | Too late |

The Planner chose A. Budget and Schedule chose C. The voting result was C. The Critic also chose C. The Judge received A, C, C, C and chose B. The solo five-call sequence was A → C → C → C → C.

Now click **Swap labels**. In Late 1a, A was correct. The same panel ended at C. The example shows why we need to count losses as well as wins. Observed votes alone do not establish why a model picked an ID.

## 3. Read the implementation in this order

1. [team.py](team.py), tasks and evidence. Twelve timetables appear twice each. Each pair swaps the IDs of the two cheapest eligible trains. A, B and C each win eight times. Six trips have an early train and six have a late train. The rest have three feasible choices.
2. prompt and amount_prompt. The first study uses letters only. The exploratory second study keeps Planner on letters, then requests remaining funds, total, remaining funds and total at steps 2–5 in both branches. Python maps the unique amount back to an ID. All three choices remain legal, including ineligible trains. Duplicate amounts cause the experiment to stop instead of silently choosing an ID.
3. play. A nested ask function assembles exactly the messages each role may read. It times the request, records the ID and logs the received messages. The solo branch reuses the Planner role and sees its own earlier choices. The panel branch uses distinct roles. The order of executing the branches alternates across cases to reduce systematic timing bias.
4. vote. Count each nomination. Two or three matching votes win. In a three-way tie the Planner wins by convention. The Judge can choose any train, even one that received no vote.
5. The independent Day 3 reference function scores the task after inference. It computes eligibility from the timetable and budget. The Python pricing control in [scorecard.py](scorecard.py) instead sorts eligible quotes. This control got 24/24 on each arm.
6. [day5.py](day5.py) coordinates inference and renders the offline replay. [test_day5.py](test_day5.py) checks information boundaries and reconstructs both recordings from the saved decisions.

### Count the cost correctly

One trip uses one shared Planner call, four additional solo calls and four additional team calls. That is nine actual inference requests per trip. Across 24 trips and two experiments, 9 × 24 × 2 = 432. Vote and Solo 3 reuse prefixes. Summing the call counts of all seven displayed strategies would double-count requests.

The dashboard adds up the calls each strategy would use. Elapsed time covers CPU inference and local HTTP, excluding model startup and common tool preparation. Prompt lengths, prefix caching, scheduling and output token counts can differ. Matched call counts are not identical compute budgets. Each study ran once with temperature zero and seed 42.

## 4. What did the team achieve?

| Strategy | Calls per trip | IDs only | Mixed answers | Mixed mean decision time |
|---|---:|---:|---:|---:|
| Planner | 1 | 8/24 | 8/24 | 0.71 s |
| Budget | 1 | 8/24 | 14/24 | 0.67 s |
| Schedule | 1 | 8/24 | 4/24 | 0.46 s |
| Vote | 3 | 8/24 | 8/24 | 1.83 s |
| Solo 3 | 3 | 8/24 | 5/24 | 1.89 s |
| Panel | 5 | 8/24 | 5/24 | 2.99 s |
| Solo 5 | 5 | 8/24 | 5/24 | 2.75 s |

In the letter-only run, every one of 216 responses was A. Unanimity occurred on every trip and was wrong 16 times. The rule “always A” scored 8/24 by design. The data establish an output pattern. They do not identify its cause.

In Mixed answers the three nominators agreed unanimously twice, once incorrectly. Vote gained four cases over Solo 3 and lost one. Both were correct or both wrong on the other 19. Panel gained one case over Solo 5 and lost one. Compared with the vote, the panel repaired one error and spoiled four correct decisions. Budget solved both label assignments on five of the twelve pairs. Panel solved both on zero pairs.

The second experiment was designed after inspecting the first. It changes both wording and output format. The Budget role's advantage may depend on that presentation. We cannot attribute it to role specialization alone. The benchmark is small and paired, and it uses one model on synthetic data. These measurements do not establish a universal advantage for either method.

## 5. Why majority voting can fail

For three independent voters on a binary task, each with the same probability p of being correct, at least two must be right for a majority.

- Exactly two correct has probability 3p²(1 − p).
- All three correct has probability p³.
- The total is 3p² − 2p³. At p = 0.7 that gives 0.784.

If all three always make the same decision, voting reproduces one voter. The independence formula does not predict the results of this lab. We have three answer choices, unequal actors, a tie policy and a shared model.

NimbusDB also used a majority. Raft relies on overlapping quorums, persisted votes and log consistency to agree on a history. Here a majority is just a way to aggregate predictions. Three agents can agree on an impossible journey.

## 6. Interview rehearsal

**Did multiple agents win?** In one exploratory format, a three-call vote beat a three-call solo reviewer by three cases. The five-call panel tied its matched baseline and lost to the strongest one-call specialist. I would choose the deterministic pricing rule for these structured inputs.

**What makes this multi-agent?** Separate role policies make nominations. The Critic reads their IDs and the Judge receives both the original proposals and the critique. A central Python controller enforces those messaging boundaries. This is a role-based simulation on one shared model.

**How did you prevent a misleading comparison?** I matched the call budget and evidence, held out the reference until grading, balanced answer IDs, tracked paired gains and losses, recorded runtime and kept the failed initial run visible.

**What would you change next?** Freeze the prompts, generate unseen timetables, randomize presentation order independently of labels and compare every role in each output format. That separates role effects from representation effects. A future experiment could test evidence-bearing critiques rather than ID-only messages.

## Practice

1. Explain why a five-person team might produce only one distinct answer.
2. Change the comparison dropdown to Panel vs Vote and find one disagreement.
3. Predict the result of A, B, C under the tie rule. Then inspect vote in team.py.
4. Use the CSV to count correct answers by trip family. Compare the Budget role with the pricing control before deciding whether another agent is worth its cost.
