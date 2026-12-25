# Guide: working with results and SQL

This guide explains how an agent uses result handles and `result_transform`, through ten tasks. All of them were run on 24 December 2026 in open Archicad 29 projects, with real writes. The demo building has two floors, 8 apartments (zones) and 36 walls, slabs, columns and beams.

Handles are written as names here, such as `result:ELEMENTS`. Real ones look like `result:63a85ea7…`. Property GUIDs are written as `<Installation date>`.

## 1. The idea

Everything is the same three-step loop:

```text
READ                     TRANSFORM                   WRITE
Archicad command    →    result_transform      →     Archicad command
returns a handle         SQL over handles,           takes the handle
                         returns a new handle        in place of a list
```

- A **handle** is a name for a stored result. The data stays on the server, so the agent never copies long GUID lists.
- **`result_transform`** treats each stored list as a table and runs one `select` over them. It never contacts Archicad.
- A **reference** puts stored data into a command: `{"$handle": "result:…", "path": ["rows"]}`. Anywhere a command expects a list, a reference can stand in.

### What a table looks like

Each item of the stored list is one row. A property read of three walls, with the columns named `fire` and `area`:

| row | elementId.guid | fire | area | error |
|---|---|---|---|---|
| 0 | 57b8… | REI 90 | 25.03 | *null* |
| 1 | e806… | *null* | 25.03 | fire: no value |
| 2 | 3e9b… | *null* | *null* | Element not found |

`row` is the position in the list. `elementId.guid` comes from the input that was sent, so every result knows its element. `error` says what went wrong.

### What a query gives back

The column names of the `select` build the output. This:

```sql
select `elementId.guid`, '<Fire rating>' as `propertyId.guid`, 'REI 90' as `propertyValue.value` from walls
```

builds items of this shape, which is what the property write expects:

```json
{"elementId": {"guid": "57b8…"}, "propertyId": {"guid": "<Fire rating>"}, "propertyValue": {"value": "REI 90"}}
```

A dot means "inside". The backticks are needed because of the dot.

### Four rules to remember

1. **Null means "no value".** A row containing a null is not sent to a command. It is counted as `upstream_failed`.
2. **Do not pass `error` to a command.** It is null on good rows, so `select *` would skip all of them. A `Get` command leaves out other columns it does not take, such as an ID you kept for reading, and lists them under `ignoredColumns`. Any other command refuses them, because a misspelled field could change what it does. If a join can match several rows, check that no target appears twice.
3. **Property values are text.** To calculate, read them with `properties_get_typed_property_values_of_elements`, which gives exact numbers. Or read with `useSIUnits: true` and use `num(x)`.
4. **A handle is a snapshot.** After the model changes, read again.

## 2. The four tasks you asked for

### Task 1: a real write that plans installation dates

**Goal:** fill the Installation date property of every element, based on its type and floor.

| Step | Call | Result |
|---|---|---|
| 1 | `elements_get_elements_by_criteria`, types Wall, Slab, Column, Beam | `result:ELEMENTS`, 36 items |
| 2 | `elements_get_details_of_elements` with `elements` from `result:ELEMENTS` | `result:DETAILS`: type, floor, ID |
| 3 | `result_transform` (below) | `result:DATES`, 36 rows, 3 with null |
| 4 | `properties_set_property_values_of_elements` with `result:DATES` | 33 written, 3 not sent |

```sql
select `elementId.guid`, '<Installation date>' as `propertyId.guid`,
       date('2027-03-01', '+' || (floorIndex * 28 + case
           when type = 'Column' then 0
           when type = 'Beam' then 7
           when type = 'Slab' then 10
           when id = 'EXT' then 17
           when floorIndex = 0 then 21
       end) || ' days') as `propertyValue.value`
from e
```

**Reading it:** each floor starts 28 days after the one below. `case` picks the extra days by type. `date(…, '+35 days')` is SQLite's own date arithmetic. Upper-floor partitions match no `when`, so their date is null and they are skipped. That is how "not planned yet" is expressed.

**Checked** by reading the property back:

| Floor | Columns | Beams | Slab | Exterior walls | Partitions |
|---|---|---|---|---|---|
| 0 | 1 March | 8 March | 11 March | 18 March | 22 March |
| 1 | 29 March | 5 April | 8 April | 15 April | *empty* |

A copy between two properties, which was the original question, is the same loop with a simpler query:

```sql
select `elementId.guid`, '<Target property>' as `propertyId.guid`, source as `propertyValue.value` from p
```

### Task 2: color elements by a property

**Answer: yes, with handles only.** One color per apartment:

![Elements colored by apartment](images/transform-color-by-apartment.png)

`elements_highlight_elements` needs two lists of the same length: the elements and their colors. One query builds both in a single row, so they can never get out of step:

```sql
with palette(n, color) as (values (0, '[230,25,75,255]'), (1, '[60,180,75,255]'), …),
     numbered as (select *, dense_rank() over (order by apartment) - 1 as n
                  from p where apartment not like '%,%')
select json_group_array(json_object('elementId', json_object('guid', `elementId.guid`))) as `elements[]`,
       json_group_array(json(color)) as `colors[]`
from numbered join palette on palette.n = numbered.n % 8
```

**Reading it:**

- `with … as (…)` names a helper table inside the query. `palette` is a small table typed in by hand.
- `dense_rank()` numbers the different apartments 0, 1, 2 … Elements of the same apartment get the same number.
- `where apartment not like '%,%'` leaves out elements in several apartments. Null is left out too.
- `json_group_array` collects all rows into one list. A name ending in `[]` says that the column holds a list.

Then the command takes each list from the one result row:

```json
{"elements":          {"$handle": "result:COLORS", "path": ["rows", 0, "elements"]},
 "highlightedColors": {"$handle": "result:COLORS", "path": ["rows", 0, "colors"]},
 "wireframe3D": true, "nonHighlightedColor": [150, 150, 150, 255]}
```

It also works with two simple queries in the same order, one for the elements and one with a single column named `value[]` for the colors. That needed a small fix in our code, found by this test.

### Task 3: construction sequence in four stages

**Answer: yes.** Orange is new in the stage, grey is already standing:

![Four construction stages](images/transform-construction-stages.png)

One query makes one row per stage. Each row holds everything that stands by then, and the colors:

```sql
with span as (select julianday(min(date)) as first, julianday(max(date)) as last from els),
     s as (select els.*, 1 + cast(4 * (julianday(date) - first) / (last - first + 1) as int) as stage
           from els, span where date is not null),
     stages as (select distinct stage from s)
select st.stage, max(s.date) as endDate,
       sum(s.stage = st.stage) as newElements, count(*) as standing,
       json_group_array(json_object('elementId', json_object('guid', s.`elementId.guid`))) as `elements[]`,
       json_group_array(json(case when s.stage = st.stage then '[255,140,0,255]'
                                  else '[150,160,170,255]' end)) as `colors[]`
from stages st join s on s.stage <= st.stage
group by st.stage order by st.stage
```

**Reading it:**

- `span` finds the first and last date. `julianday` turns a date into a day number, so it can be calculated with.
- `s` cuts the whole period into 4 equal parts and gives each element its stage number, 1 to 4.
- `join s on s.stage <= st.stage` is the key line. It makes the stages cumulative: stage 3 gets the elements of 1, 2 and 3.

| Stage | New | Standing |
|---|---|---|
| 1 | 11 | 11 |
| 2 | 7 | 18 |
| 3 | 8 | 26 |
| 4 | 7 | 33 |

The three walls without a date never appear. For fixed milestones instead of equal parts, replace the calculation with `case when date < '2027-03-15' then 1 when …`.

**Showing a stage** takes five calls. Only the row number changes between stages:

1. `menu_1805` Show All in 3D
2. `elements_change_selection_of_elements`, add `["rows", 0, "elements"]`
3. `menu_1807` Show Selection in 3D
4. `elements_change_selection_of_elements`, remove `result:ELEMENTS`
5. `elements_highlight_elements` with the row's elements and colors

Step 1 matters. Archicad cannot select an element that is hidden in 3D, but the command still reports success. My first attempt left it out, and stages 2 to 4 showed nothing new.

**A shorter version:** only call the highlight command, with `"nonHighlightedColor": [255, 255, 255, 0]`. Elements still to come then show as white outlines.

### Task 4: copy zone IDs to the elements they collide with

**Answer: yes.**

| Step | Call | Result |
|---|---|---|
| 1 | Get the zones and the elements | `result:ZONES`, `result:ELEMENTS` |
| 2 | Read the zones' IDs | table `zones` |
| 3 | `elements_get_collisions` with the two handles as its two groups | `result:HITS`, 35 pairs |
| 4 | `result_transform` (below) | 36 rows, 11 with null |
| 5 | Write to the Apartment property | 25 written, 11 not sent |

All zones had the same template ID, so I first gave them real ones (`'Z-' || numberStr`), with the loop from Task 1.

A collision is a pair of GUIDs: `elementId1` is the zone, `elementId2` the element. The query walks from the element, through the pair, to the zone:

```sql
select e.`elementId.guid`, '<Apartment>' as `propertyId.guid`,
       group_concat(z.id, ', ' order by z.id) as `propertyValue.value`
from els e
left join hits h  on h.`elementId2.guid` = e.`elementId.guid`
left join zones z on z.`elementId.guid`  = h.`elementId1.guid`
group by e.`elementId.guid`
```

(In the test, `z.id` was the column `propertyValue.value` of the zone ID query.)

**Reading it:**

- `left join` keeps elements without a collision. They get null, are not written, and are counted.
- `group by` makes one row per element again, because a beam can hit several zones.
- `group_concat` joins those zone IDs into one text.

| Element | Written value |
|---|---|
| Column | `Z-A01` |
| Beam across two apartments | `Z-A01, Z-A02` |
| Slab | `Z-A01, Z-A02, Z-A03, Z-A04` |
| Exterior wall | not sent |

**Deciding what an element in two zones gets** is up to you. `min(z.id)` takes the first one. `having count(*) = 1` at the end writes only clear cases.

**Collision means overlapping volume.** A wall that only borders a zone is not found, and the option for surface contact made no difference here. Task 6 shows another way for walls.

## 3. Harder real-world tasks

### Task 5: update only what changed

After the upper walls were moved, the zone IDs had to be corrected. The query compares the new answer with the current value and keeps only the differences:

```sql
with wanted as (select h.`elementId2.guid` as guid, group_concat(z.id, ', ' order by z.id) as apartment
                from hits h join zones z on z.`elementId.guid` = h.`elementId1.guid` group by 1)
select n.`elementId.guid`, '<Apartment>' as `propertyId.guid`, w.apartment as `propertyValue.value`
from now n join wanted w on w.guid = n.`elementId.guid`
where w.apartment is not n.apartment
```

**Result:** 3 writes instead of 28. `is not` is used instead of `<>`, because it also treats "null and a value" as different.

Use this pattern for anything that runs repeatedly. In Teamwork it also avoids reserving elements for nothing.

### Task 6: fire rating for walls between two apartments

**Goal:** partitions that separate two apartments get `REI 90`, others `REI 30`.

Read the bounding boxes of the walls and zones, then count the zones within 20 cm of each wall:

```sql
select e.`elementId.guid`, '<Fire rating>' as `propertyId.guid`,
       case when count(z.`elementId.guid`) > 1 then 'REI 90' else 'REI 30' end as `propertyValue.value`
from els e
join box b on b.`elementId.guid` = e.`elementId.guid`
left join zbox z on z.xMin < b.xMax + 0.2 and z.xMax > b.xMin - 0.2
                and z.yMin < b.yMax + 0.2 and z.yMax > b.yMin - 0.2
                and z.zMin < b.zMax - 0.2 and z.zMax > b.zMin + 0.2
where e.id = 'PART'
group by e.`elementId.guid`
```

(The real column names are longer, such as `boundingBox3D.xMin`.)

**Reading it:** two boxes meet when they overlap in x, y and z. Growing the wall by 20 cm sideways catches zones on both sides. Shrinking it vertically leaves out the floors above and below.

**Result:** all 6 partitions separate two apartments and were written as `REI 90`.

**Limit:** bounding boxes only suit elements parallel to the axes. A diagonal wall has a box much larger than itself.

### Task 7: find and fix impossible dates

**Goal:** find elements installed before the thing they stand on.

I planted a mistake: an upper column dated 5 March, on a slab dated 11 March. The query pairs each element with whatever ends where it begins:

```sql
with x as (…guid, type, date and box of every element…)
select a.guid as `elementId.guid`, '<Installation date>' as `propertyId.guid`,
       date(max(s.date), '+18 days') as `propertyValue.value`
from x a join x s on abs(a.z1 - s.z2) < 0.05          -- s ends where a begins
                 and a.x1 < s.x2 and a.x2 > s.x1      -- and they overlap in plan
                 and a.y1 < s.y2 and a.y2 > s.y1
where s.type <> 'Wall' and a.date < s.date
group by a.guid
```

**Result:** exactly the planted column, with the new date 29 March, 18 days of curing after the slab. The same table is joined to itself, once as "the element" and once as "its support".

**What it taught:** the first version, without `s.type <> 'Wall'`, also reported both slabs, because the infill walls under them come later. The query was right, but the rule was missing. Look at the rows before writing them.

### Task 8: weekly volumes with a running total

```sql
select date(p.date, 'weekday 0', '-6 days') as week, count(*) as elements,
       round(sum(num(p.volume)), 2) as volume,
       round(sum(sum(num(p.volume))) over (order by date(p.date, 'weekday 0', '-6 days')), 2) as total,
       group_concat(distinct e.type) as types
from els e join p on p.`elementId.guid` = e.`elementId.guid`
where p.date is not null
group by 1 order by 1
```

**Result**, read directly from the preview. It was run before the date in Task 7 was corrected, so one upper column is counted in the first week:

| Week of | Elements | Volume (m³) | Total (m³) | Types |
|---|---|---|---|---|
| 1 March | 9 | 2.19 | 2.19 | Column |
| 8 March | 3 | 72.96 | 75.15 | Beam, Slab |
| 15 March | 4 | 56.05 | 131.20 | Wall |
| 22 March | 3 | 25.03 | 156.23 | Wall |
| 29 March | 7 | 1.70 | 157.93 | Column |
| 5 April | 3 | 72.96 | 230.89 | Beam, Slab |
| 12 April | 4 | 56.05 | 286.94 | Wall |

**Reading it:** the first part moves a date to the Monday of its week. `sum(…) over (order by …)` is a running total. Here the answer itself is the goal, so nothing is written.

### Task 9: number elements by position

**Goal:** IDs such as `C0-03`: type, floor, and a number from left to right, row by row.

```sql
select e.`elementId.guid`, '<Element ID>' as `propertyId.guid`,
       printf('%s%d-%02d', substr(e.type, 1, 1), e.floor,
              row_number() over (partition by e.type, e.floor
                                 order by round(b.yMin, 1), round(b.xMin, 1))) as `propertyValue.value`
from els e join box b on b.`elementId.guid` = e.`elementId.guid`
```

**Reading it:** `partition by` restarts the numbering for each type and floor. `order by` sets the direction. Rounding to 10 cm keeps slightly shifted elements in the same row. `printf` with `%02d` writes 3 as `03`.

**Result:** 36 new IDs written.

### Task 10: find and delete duplicate walls

The second project has 300 walls. The first search found no duplicates, so I added a copy of one wall, drawn in the opposite direction:

```sql
with ranked as (select `elementId.guid` as guid,
    row_number() over (partition by floorIndex,
        round(min(`details.begCoordinate.x`, `details.endCoordinate.x`), 3),
        round(min(`details.begCoordinate.y`, `details.endCoordinate.y`), 3),
        round(max(`details.begCoordinate.x`, `details.endCoordinate.x`), 3),
        round(max(`details.begCoordinate.y`, `details.endCoordinate.y`), 3)
        order by row) as copy
    from w)
select guid as `elementId.guid` from ranked where copy > 1
```

**Reading it:** `min` and `max` of the two ends make the direction irrelevant. Walls with the same floor and ends share a group and are numbered 1, 2 … Everything after the first is a copy.

**Result:** exactly the planted wall. It was deleted by passing the handle to `elements_delete_elements`. In the test, the `order by` also joined an earlier element list, so that the older wall was the one kept.

**Limit:** taking the smallest x and the smallest y separately cannot tell the two diagonals of a rectangle apart. Add the wall's direction for projects with diagonal walls. Before deleting on a real project, highlight the result first.

## 4. Which pattern for which job

| I want to… | Use |
|---|---|
| Combine two reads of the same elements | `join … on` the two `elementId.guid` |
| Copy between elements that share a value | `left join … on` that value |
| Pick a part out of a code | `regexp_extract(name, '[0-9]+')`, and `num(…)` around it to sort or calculate |
| Find the zone an object is in | `join … on st_contains(outline(…), x, y)` |
| Find the nearest zone of each object | join them, `min(st_distance(…))` and `group by o.id`: the zone's columns come from the row with the minimum |
| Merge or cut outlines | `st_union`, `st_difference`, then one row per piece with `json_each` |
| Connect elements that touch or overlap | the pairs from `elements_get_collisions`, or boxes |
| Choose a value by a rule | `case when … then … else … end` |
| Get one row per group | `group by` with `count`, `sum`, `median`, `group_concat` |
| Number things within a group | `row_number() over (partition by … order by …)` |
| Give each distinct value a number | `dense_rank() over (order by …)` |
| Get a running total | `sum(…) over (order by …)` |
| Write only the differences | `where new is not old` |
| Pass two matching lists to one command | `json_group_array(…) as "name[]"`, then `["rows", 0, "name"]` |
| Know the columns | A command's schema lists them under `returns`, and every read under `summary.tables` |
| Give the values of a property read their own columns | `"entryNames": ["fire", "area"]` next to the `$handle` |

### Shapes

`outline` makes a shape from the three lists that element details return. A list the element does not have is `null`. For slabs and zones:

```sql
outline(d.`details.polygonOutline[]`, d.`details.polygonArcs[]`, d.`details.holes[]`)
```

Fills call the same lists `details.coordinates[]`, `details.arcs[]` and `details.holes[]`.

This merges slabs and returns the fields that `elements_create_slabs` needs, one row for each separate piece:

```sql
with merged as (
    select st_union(outline(`details.polygonOutline[]`, `details.polygonArcs[]`, `details.holes[]`)) as shape
    from slabs)
select 0 as level,
    json_extract(p.value, '$.polygonOutline') as `polygonCoordinates[]`,
    json_extract(p.value, '$.polygonArcs') as `polygonArcs[]`,
    json_extract(p.value, '$.holes') as `holes[]`
from merged, json_each(merged.shape) p
```

Arcs stay arcs, also when a cut goes through them. Corners in the middle of a straight edge are removed.

## 5. What it cannot do

- **Geometry in 3D.** Shapes are flat outlines. For true overlap in space, Archicad has to calculate the pairs.
- **Loops over Archicad calls.** Showing four stages is four rounds of calls, made by the agent.
- **Guess meaning.** Matching `Conc. C25` with `Beton C25/30` is a decision for the agent, passed in as a small `values` table.

## 6. What the tests uncovered

**In our server**

| Finding | Status |
|---|---|
| A query returning only a list, such as colors, gave `{"value": […]}` instead of a plain list | Fixed, with a test |
| Every query response repeated all table columns. With element details that was about 3 KB of a 3.4 KB answer | Changed: columns are listed once, when the data is read |
| Long lists inside a row were printed in full in the preview | Changed: lists over 10 items show the first 3 |
| The summary of `elements_get_collisions` did not say how many pairs were found | Changed: every returned list shows its number of rows |
| The columns of a result were only visible after running the command | Changed: every command schema lists them under `returns` |
| The full output schema of element details is about 380 KB | Changed: output schemas over 20 KB are replaced by a short note |

**In Tapir or Archicad**

The details and proposed fixes are in [Tapir bugs to fix](Tapir%20bugs%20to%20fix.md).

| Finding | Workaround |
|---|---|
| `SetDetailsOfElements` accepts a wall's `bottomOffset` and reports success, but changes nothing | Use `ModifyWalls` |
| `GetDetailsOfElements` returns `elementId` one level deeper than its schema says: `{"elementId": {"elementId": {"guid": …}}}` | Read `elementId.elementId.guid`, or get the IDs from `GetElementsByCriteria` |
| A property created with an empty `availability` is read-only for every element | Copy the availability of a property that works |
| Creating a property whose name already exists only says "failed to create the property" | Look the name up first |
| `GetDetailsOfElements` with a filter for objects also returns the stamps of zones | Leave out rows where `details.ownerElementType` is `Zone` |
| Selecting elements that are hidden in 3D reports success, but selects nothing | Show All in 3D first |
| Creating a wall that shows on another story can open an "Information" dialog, which blocks all calls until someone closes it | Close it, and the waiting jobs finish by themselves. `SetDialogAutoClose` may prevent it, but was not tested |
| `SaveCurrentWindowAsImage` does not work in demo mode, because demo mode cannot save | Pictures here are window captures |
