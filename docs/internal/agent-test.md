# Agent test of the SQL functions

On 24 and 25 December 2026, agents solved 15 tasks with `result_transform` in a test building in Archicad 29. The test covers the text patterns, shapes, and files. It can be [run again](#run-it-again).

## Result

- **The functions work.** 132 of 156 runs gave the right answer. No wrong answer came from a wrong result of the server. The script scored 131. One more run (`a-haiku-badcodes-1`) was counted by hand, because its codes were right but written as a sentence.
- **Most mistakes have one cause outside the server.** In 16 of the 24 wrong runs, the agent counted zone stamps as equipment, because Tapir returns them as objects.
- **The first round found one serious weakness in the tool description.** Agents lost the curves of fills. This was fixed and did not happen again.

## Method

A script builds a building in the open project, so nothing has to be saved in Archicad: 620 elements on three stories, with zones, walls, slabs, columns, fills, equipment, and properties. It also writes two Excel files. The building punishes shortcuts:

- It is turned by 17 degrees, so comparing plain coordinates gives wrong answers.
- Rooms have curved walls, a round atrium, and a missing corner.
- Texts are messy: `REI 60`, `ei-30`, `0,75 kW`, `750 W`, and some are missing.

Each agent got one task, the tool descriptions, and a server of its own. It was not told which functions to use. A script compared the answers and the changes in Archicad with the right ones. The server was improved between the rounds.

| Round | Runs | Haiku right | Sonnet right | All |
| --- | --- | --- | --- | --- |
| 1: first version | 36 (12 tasks) | 18 of 24 | 12 of 12 | 30 of 36 |
| 2: after the first fixes | 60 (15 tasks) | 38 of 45 | 14 of 15 | 52 of 60 |
| 3: after the second fixes | 60 (15 tasks) | 36 of 45 | 14 of 15 | 50 of 60 |

The three tasks added in round 2 include the hardest one. On the 12 shared tasks, the rounds scored 30 of 36, 44 of 48, and 45 of 48.

## Results per task

| Task | Functions needed | Round 1 | Round 2 | Round 3 |
| --- | --- | --- | --- | --- |
| Wall length per fire rating, from messy text | `regexp_extract` | 3/3 | 4/4 | 4/4 |
| Equipment codes that break a rule | `regexp` | 2/3 | 2/4 | 4/4 |
| Write a code built from parts of another | `regexp_extract` | 3/3 | 4/4 | 4/4 |
| Copy lock groups from Excel to zones | `regexp_replace` | 3/3 | 4/4 | 4/4 |
| Write the room number to the equipment in it | `st_contains` | 3/3 | 4/4 | 4/4 |
| Busiest room per story, with total power | `st_contains`, `num` | 1/3 | 3/4 | 3/4 |
| Nearest object to each point | `st_distance` | 3/3 | 4/4 | 4/4 |
| Columns too close to a shaft | `st_distance` | 3/3 | 4/4 | 4/4 |
| Room area in each fire compartment | `st_intersection` | 1/3 | 4/4 | 4/4 |
| Rooms not covered by a floor finish | `st_union`, `st_difference` | 3/3 | 4/4 | 4/4 |
| Merge finishes into new slabs | `st_union` | 3/3 | 4/4 | 4/4 |
| Slab with the shafts cut out | `st_difference` | 2/3 | 3/4 | 2/4 |
| Room schedule as an Excel file | `st_area`, `st_contains` | – | 1/4 | 0/4 |
| Compare an edited Excel file with the project | joins only | – | 3/4 | 2/4 |
| Neighboring rooms | `st_distance` | – | 4/4 | 3/4 |

## Why answers were wrong

| Cause | Runs | Where it belongs |
| --- | --- | --- |
| Zone stamps counted as objects | 16 | Tapir, [number 8 of the bug list](tapir-bugs.md). The tasks could also be clearer: the room schedule asks for "equipment (objects)". |
| Curves of fills lost, because their lists have other names than those of slabs | 3, all in round 1 | Tool description, fixed |
| New slab 3 m too low, because `level` means something else when creating than when reading | 3 | Tapir, noted in the bug list |
| Watts taken as kilowatts | 1 | The agent |
| Element ID given instead of the zone number, otherwise right | 1 | The agent |

The room schedule failed in 7 of 8 runs, always because of the zone stamps. Two of these files also had the areas as text.

## What changed because of the test

- **`columns` became `entryNames`.** In round 2, 9 of the 48 runs on the shared tasks used `columns` to choose columns, but it names the entries of a property read. This did not happen in round 3.
- **One column for the value.** A named entry `fire` is always the column `fire`, for plain and typed reads.
- **The description names the outline lists** of slabs, zones, and fills.
- **Clearer errors.** A wrong path shows what is there. If a subquery sorts by a column of the outer query, which SQLite 3.50 and older cannot do, the error says what to do instead.
- **A shortened preview says how many rows it leaves out.**
- **Shape functions accept a single piece** of a shape, not only the whole list.
- **`Get` commands leave out extra columns** and list them under `ignoredColumns`. In round 3, 10 of 60 runs passed rows with extra columns, and the command refused them. This was built after the last round and tried in Archicad, but not with agents. It would have saved 7 of these 10 calls.

Failed calls on the shared tasks went from 1.3 per run to 0.9 in round 2 and stayed there. With 48 runs per round, small differences are chance.

## What still costs calls

- **Property lookup by name.** Several agents guessed the arguments of `properties_get_property_ids` wrong and then read its schema.
- **`elementId.elementId.guid`.** Many agents were surprised by this column. It is number 1 of the bug list.
- **Field names of element details.** The schema is too large to show, so agents learn the names from the first read.

## Run it again

Build the building in any open project. This adds elements and properties to it:

```sh
uv run python tests/agents/building.py build --port 19725
```

Remove it, without touching other elements:

```sh
uv run python tests/agents/building.py clean --port 19725
```

| File in `tests/agents/` | Job |
| --- | --- |
| `building.py` | Builds and removes the building, and calculates the right answers |
| `tasks.py` | The 15 tasks and their checks |
| `harness.py` | Starts a server per agent, writes the prompts, and scores the answers |
| `call.py` | The command the agents use to call a tool |
| `reference.py` | Solves every task the intended way, to prove that the tasks and checks are right |

The calls and answers of the agents are written to `.tmp/agent-tests/`, which is not part of the repository.
