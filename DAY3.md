# Day 3 | From directions to tool calls

Open AgentArena-Day3.html. Select Campus visit, Guided and call 5. Qwen3 has just received a cheaper quote. Predict what it should submit, then click Next call. All routes, fares, times and calendar windows are fictional, in one time zone and on one day. No money moves and nothing is booked.

## 1. What is a tool?

A tool is a named operation with a contract. A model can request that operation using data the application understands. Python decides whether to execute it, runs a function and returns the observation. A tool can be a local function. An API is a defined way for software components to interact, and HTTP is one way to carry requests. Here the only HTTP traffic is local inference. The travel tools live in the Python process.

On Day 2 the action was a single direction. Today each action contains a name and arguments. This is a structured JSON request, where the outer braces describe an object and the nested object holds the inputs.

~~~json
{"tool":"quote","args":{"id":"B"}}
~~~

In Python the request travels as text. json.loads converts it to a dictionary. parse checks names, field sets, types, duplicate keys and argument shape. Desk.execute checks the request against the current task and evidence.

| Operation | Required arguments | Effect |
|---|---|---|
| calendar | Empty object | Read earliest departure and latest arrival |
| search | route, a string | Look up the task's synthetic train list |
| quote | id, a train letter | Require calendar and timetable, calculate total and funds left, check feasibility |
| finish | id, a letter or NONE | Submit a previously verified feasible option or establish that none work |

The host binds the budget and extra costs to each task. A model cannot change the budget by adding a field, set its own price or execute arbitrary Python. The host constructs the result using the trusted listing. NONE requires every option to have been checked and rejected.

## 2. Follow one action end to end

Read [day3.py](day3.py) next to [travel.py](travel.py). Start with episode.

1. Start a fresh Desk per trip. The model initially receives a route, budget, extra cost and task name. The requested calendar window and timetable are hidden until queried.
2. Build a finite menu of JSON strings. request converts that list to a grammar for llama.cpp. The local model chooses among complete calls. It does not freely invent arbitrary argument values. This small experiment uses constrained text completion, without a provider-specific function-calling SDK.
3. Check that the call is allowed now. Independently parse and validate the command before dispatch. A syntactically valid JSON object can still describe a premature operation.
4. Record the response or error. The next prompt includes the history. This is short-lived working memory. No model weights change.
5. Stop on a submitted plan or after nine calls. reference computes a separate expected answer from the fixtures using integer minutes and the available fare budget. It never appears in the prompt. The checker compares the complete itinerary, including costs.

### A worked example

On Campus visit the calendar permits 07:00 through 12:00. The budget is ₹5,000 and extra costs are ₹600.

| Train | Time | Fare | Total | Left | Outcome |
|---|---|---:|---:|---:|---|
| A | 07:30–10:00 | ₹2,100 | ₹2,700 | ₹2,300 | Feasible |
| B | 08:00–11:00 | ₹1,450 | ₹2,050 | ₹2,950 | Cheapest feasible |
| C | 06:00–09:00 | ₹900 | ₹1,500 | ₹3,500 | Departs too early |

First filter by the two time boundaries and total cost. Then minimize total cost among the survivors. Break ties by ID. In mathematical terms, the feasible set contains trains with departure ≥ earliest, arrival ≤ latest and fare + extras ≤ budget. On an empty set, return NONE.

Guided Qwen3 quoted C, A and B, then submitted A. Its choice was feasible. The independent checker labelled it Suboptimal because ₹2,700 − ₹2,050 = ₹650. Valid JSON, allowed execution and correct task completion are three separate checks.

## 3. Why use three strategies?

**Schema only** has a static menu of nine well-formed calls. The host still checks preconditions. On Campus visit, Qwen3 tried finish NONE before reading any evidence. Later it repeated finish A without quoting A. Every rejected call consumed one of the nine turns. The budget prevents unbounded loops.

**Guided** uses action masking. Masking means removing actions from the available choices. It starts by offering calendar or search, removes completed prerequisites, requires all three quotes, then offers only feasible IDs or NONE. The model still selects among remaining choices. Every single-option step is counted as forced, even though we actually call the model. In a deployed system you could skip inference on these steps to save time.

**Rules** is a deterministic baseline. It uses the same guided tool interface, queries in a fixed order and chooses the lowest valid quote. It cannot access the independent reference answer. Deterministic comparison is a good fit for known numeric objectives.

## 4. Read the evidence

| Recorded run | Correct trips | Calls | Rejected | Forced model calls |
|---|---:|---:|---:|---:|
| Schema only | 0/4 | 36 | 28 | 0 |
| Guided | 3/4 | 25 | 1 | 11 |
| Rules | 4/4 | 25 | 1 | No model |

The three correct Guided submissions were each the only available final answer. The controller explicitly supplied much of the solution. All three strategies encountered a deliberately failed first search on Exact budget. Guided and Rules retried successfully. That trip also checks inclusion of exact time boundaries and a remaining balance of ₹0. No connection checks whether the system can report an empty result. An error reading a timetable does not establish that no trains exist.

This is a fixed, four-case demonstration on the existing local Qwen3-0.6B Q8_0 model with temperature 0, seed 42 and a 48-token call limit. Each condition was run once. Comparing the two prompt menus changes prompt text as well as the grammar. Timings include local decision requests, exclude model startup and tool execution, and may be affected by cache reuse and run order. The small sample cannot establish a general accuracy rate. The model only sees menu options and observations, never the expected result.

## 5. Your exercises

- Double-click Day3.cmd and choose 2. Choose Campus visit. Try submitting a train before obtaining its quote. Read the rejection and recover. For a fresh run the winning input sequence including the trip selection is 1, 1, 2, 3, 4, 5, 7.
- Switch the replay to Exact budget. Why can a search be retried safely here? It is read-only. A real booking would need explicit permission, duplicate protection and a way to resolve an uncertain result. Recall ONCE from NimbusDB.
- Open [test_day3.py](test_day3.py). Change a fare on paper to make A and B tie. Predict which ID wins. Locate the test that checks it.
- Design a fifth case where the cheapest train leaves one minute early. Write the answer before executing the model. This helps prevent changing the grading rule to suit what the model produced.

## 6. Interview practice

**How is the agent different from a chatbot?** The controller takes structured requests, executes permitted operations, captures observations and makes a new decision until a stop condition. An external evaluator grades outcomes.

**What did the grammar guarantee?** It constrained the shape and allowed strings. It did not prove that a call was useful or that the final train minimized cost.

**Why keep the rules baseline?** It shows how much work a deterministic algorithm can do. For this task I would use rules for arithmetic, constraints and selection. An LLM may add value in interpreting ambiguous requests, which is outside today's fixed-input test.

**What are the limitations?** No live travel API, calendar integration, bookings, persistent memory or free-form trip extraction. The synthetic environment makes failures repeatable and lets us inspect every decision safely.
