# Agent test of the SQL functions

Tested on 24 and 25 December 2026 with Archicad on port 19725.

## 1. Result

- **The new functions work.** 132 of 156 runs gave the right answer. The script scored 131 of them. I counted one more by hand in round 1 (`a-haiku-badcodes-1`): its codes were right, but written as a sentence instead of a list. No wrong answer came from a wrong result of our server.
- **Most mistakes have one cause outside our server.** In 16 of the 24 wrong runs the agent counted zone stamps as equipment. Tapir returns them when an agent asks for objects.
- **The first round found one serious weakness in our description.** Agents lost the curves of fills. This is fixed, and it did not happen again in the next two rounds.
- **I changed the server while you slept.** Section 5 lists the changes. The most visible one: the option `columns` is now called `entryNames`.

## 2. How it was tested

A script builds a test building in the open project, so nothing has to be saved in Archicad: 620 elements on three storeys, with zones, walls, slabs, columns, fills, equipment and properties. It also writes two Excel files. The building punishes shortcuts:

- It is turned by 17 degrees, so comparing plain coordinates gives wrong answers.
- Rooms have curved walls, a round atrium and a missing corner.
- Texts are messy: `REI 60`, `ei-30`, `0,75 kW`, `750 W`, and some are missing.

Each agent got one task, the tool descriptions, and a server of its own. It was not told which functions to use. A script compared the answers and the changes in Archicad with the right ones.

I ran three rounds and improved the server between them:

| Round | Runs | Haiku right | Sonnet right | All |
|---|---|---|---|---|
| 1: the committed version | 36 (12 tasks) | 18 of 24 | 12 of 12 | 30 of 36 |
| 2: after the first fixes | 60 (15 tasks) | 38 of 45 | 14 of 15 | 52 of 60 |
| 3: after the second fixes | 60 (15 tasks) | 36 of 45 | 14 of 15 | 50 of 60 |

The three tasks added in round 2 include the hardest one, so compare the rounds on the 12 shared tasks: 30 of 36, 44 of 48, 45 of 48.

## 3. Results per task

| Task | Functions needed | Round 1 | Round 2 | Round 3 |
|---|---|---|---|---|
| Wall length per fire rating, from messy text | `regexp_extract` | 3/3 | 4/4 | 4/4 |
| Equipment codes that break a rule | `regexp` | 2/3 | 2/4 | 4/4 |
| Write a code built from parts of another | `regexp_extract` | 3/3 | 4/4 | 4/4 |
| Copy lock groups from Excel to zones | `regexp_replace` | 3/3 | 4/4 | 4/4 |
| Write the room number to the equipment in it | `st_contains` | 3/3 | 4/4 | 4/4 |
| Busiest room per storey, with total power | `st_contains`, `num` | 1/3 | 3/4 | 3/4 |
| Nearest object to each point | `st_distance` | 3/3 | 4/4 | 4/4 |
| Columns too close to a shaft | `st_distance` | 3/3 | 4/4 | 4/4 |
| Room area in each fire compartment | `st_intersection` | 1/3 | 4/4 | 4/4 |
| Rooms not covered by a floor finish | `st_union`, `st_difference` | 3/3 | 4/4 | 4/4 |
| Merge finishes into new slabs | `st_union` | 3/3 | 4/4 | 4/4 |
| Slab with the shafts cut out | `st_difference` | 2/3 | 3/4 | 2/4 |
| Room schedule as an Excel file | `st_area`, `st_contains` | – | 1/4 | 0/4 |
| Compare an edited Excel file with the project | joins only | – | 3/4 | 2/4 |
| Neighbouring rooms | `st_distance` | – | 4/4 | 3/4 |

## 4. Why answers were wrong

| Cause | Runs | Where it belongs |
|---|---|---|
| Zone stamps counted as objects | 16 | Tapir, [item 8 of the bug list](Tapir%20bugs%20to%20fix.md). My tasks could also have been clearer: the room schedule asked for "equipment (objects)" |
| Curves of fills lost, because their lists have other names than those of slabs | 3, all in round 1 | Our description, fixed |
| New slab 3 m too low, because `level` means something else when creating than when reading | 3 | Tapir, noted in the bug list |
| Watts taken as kilowatts | 1 | The agent |
| Element ID given instead of the zone number, otherwise right | 1 | The agent |

The room schedule failed in 7 of 8 runs, always because of the zone stamps. Two of these files also had the areas as text.

## 5. What I changed

1. **`columns` is now `entryNames`.** In round 2, 9 of the 48 runs on the shared tasks used `columns` to choose columns. It is meant for naming the entries of a property read. With the new name this did not happen in round 3.
2. **One column for the value.** A named entry `fire` is now always the column `fire`, for plain and for typed reads. Before, a typed read put it in `fire.propertyValue.value`. Other fields stay as `fire.propertyValue.status`.
3. **The description names the outline lists** of slabs, zones and fills.
4. **Clearer errors.** A wrong path now shows what is there. SQLite cannot sort a subquery by a column of the outer query, and the error now says what to do instead.
5. **A shortened preview says how many rows it leaves out.**
6. **Functions accept a single piece of a shape**, not only the whole list.

The tool descriptions together are about as long as before. The other documents use the new names.

**Failed calls:** on the 12 shared tasks they went from 1.3 per run to 0.9 in round 2, and stayed there in round 3. The two problems targeted in round 3 almost disappeared, but others varied upwards. With 48 runs per round, small differences are chance.

**Tests:** all 524 pass. After round 3 I changed two sentences in the description: only typed reads have the status column, and lengths are in metres. No agent has used that wording yet.

## 6. What still costs calls

- **Extra columns in rows for a command.** In round 3, 10 of 60 runs passed rows with, for example, the `id` still in them, and the command refused them. **Built after the test:** commands that only read now leave such columns out and list them under `ignoredColumns`. This would have saved 7 of the 10 failed calls. The other three also had a missing or wrong field, and are still refused. Tried in Archicad, but not with agents.
- **Property lookup by name.** Several agents guessed the arguments of `properties_get_property_ids` wrong and then read its schema.
- **`elementId.elementId.guid`.** Many agents were surprised by this column. It is item 1 of the Tapir bug list.
- **Field names of element details.** The schema is too large to show (391 KB), so agents learn the names from the first read.

## 7. Decisions for you

1. **Keep the name `entryNames`?** I recommend it. It changes an option that you had already accepted.
2. **Leave out extra columns automatically?** Decided and built for commands that only read, see section 6.
3. **Fix the zone stamps first in the Tapir session?** They caused two thirds of all wrong answers.

## 8. Run it again

The building is still in the project on port 19725. What the agents made is removed. After closing Archicad, build it again in any open project:

```powershell
uv run python tests/agents/building.py build --port 19725
```

Remove it, without touching other elements:

```powershell
uv run python tests/agents/building.py clean --port 19725
```

| File in `tests/agents/` | What it does |
|---|---|
| `building.py` | Builds and removes the building, and calculates the right answers |
| `tasks.py` | The 15 tasks and their checks |
| `harness.py` | Starts a server per agent, writes the prompts and scores the answers |
| `call.py` | The command the agents use to call a tool |
| `reference.py` | Solves every task the intended way, to prove that the tasks and checks are right |

All calls and answers of the agents are in `.tmp/agent-tests/`.
