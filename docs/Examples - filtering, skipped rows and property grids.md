# Examples: filtering, skipped rows and property grids

Three questions about the simplified design. The examples use made-up data. The outputs come from running the SQL prototype together with the project's own reference and batch code. `W1`, `NOTE` and so on stand for GUIDs, and `result_transform` itself is not built yet.

## The example data

`walls` is a read of two properties for five walls. W3 has no fire rating, and W5 no longer exists.

| row | elementId.guid | fire | material | error |
|---|---|---|---|---|
| 0 | W1 | REI 60 | Concrete | |
| 1 | W2 | REI 30 | Brick | |
| 2 | W3 | *null* | Concrete | fire: undefined |
| 3 | W4 | REI 90 | Concrete | |
| 4 | W5 | *null* | *null* | Element not found |

## 1. "Reuse the elements that were written successfully"

Say you write to 100 walls. 85 succeed and 15 are locked. Next, you want to do something with **only the 85**.

The write's answer cannot be used directly, because it holds no element IDs:

```json
{"executionResults": [{"success": true}, {"success": false, "error": {"message": "Element is locked"}}, …]}
```

| What the agent passes on | Which walls it means |
|---|---|
| The original element handle | All 100, **including the 15 that failed** |
| ``select `elementId.guid` from written where error is null`` | Only the 85 |

So the original handle is enough when you want the same elements again. It is not enough when you want only the successful ones. The removed `"view": "inputs"` did that; the query replaces it.

## 2. Where did the filtered state go?

Yes: rows that the query filters out are simply left out. There are two different cases, and SQL keeps them apart:

| | Meaning | What happens |
|---|---|---|
| **`where`** | I don't want this element | No row at all |
| **null** | I want it, but there is no value | The row stays, is not sent, and is reported as `upstream_failed` |

Copy `fire` to NOTE, but not for brick walls:

```sql
select `elementId.guid`, 'NOTE' as `propertyId.guid`, fire as `propertyValue.value`
from walls where material is not 'Brick'
```

W2 is gone. W3 and W5 stay as incomplete rows. W1 and W4 are sent, and W1 turns out to be locked:

`{"success": 1, "failed": 1, "upstream_failed": 2}`

### What was the filtered state for?

It keeps an empty place in the list. That matters when **position is the only link** between two lists: remove one item, and everything after it points to the wrong element. In Python code with parallel lists, as in multiconn, it is useful for exactly that reason.

In a table, every row carries its own `elementId`. Removing a row cannot shift the others, so there is no place to keep.

### What do we lose?

The write's summary no longer says "1 was filtered out on purpose". If someone needs that, the original table still has every wall:

```sql
select e.`elementId.guid` as element,
       case when e.material is 'Brick' then 'left out by the query'
            else coalesce(w.error, 'written') end as outcome
from walls e left join written w on w.`elementId.guid` = e.`elementId.guid`
```

| element | outcome |
|---|---|
| W1 | Element is locked |
| W2 | left out by the query |
| W3 | not sent |
| W4 | written |
| W5 | not sent |

I think that is a fair trade: one rule less for the agent, and the information can still be recovered.

### A problem I found while running this

With the design as planned, this query reported **W3 and W5 as "written"**. A row that is never sent loses its input, and with it the element ID, so the join does not find it.

The fix is small: keep the known input for positions that were not sent. The table above was made with that fix. It also makes the write result easier to read, because "not sent" then says which element it was. It is now part of the reference code and of the plan for `result_transform`.

## 3. What replaces the 2D result?

The special 2D result type is gone. The grid itself is not: **a property read becomes an ordinary table, with one row per element and one column per property.** `walls` above is that grid.

| With the 2D handle | With SQL |
|---|---|
| Select rows | `where` |
| Select columns | Name them in the `select` |
| Copy to another property (relabel columns) | Give the other property's GUID as `propertyId.guid` |
| Copy to other elements (relabel rows) | `join` |
| State per cell | null in the table, and an `error` text |
| Count, total, group | Was not possible; now `group by` |

### Example: write two properties at once

Copy `fire` to NOTE and `material` to CODE:

```sql
select `elementId.guid`, 'NOTE' as `propertyId.guid`, fire as `propertyValue.value` from walls
union all
select `elementId.guid`, 'CODE', material from walls
```

This is the step from a grid to a list. SetPropertyValuesOfElements takes one item per element and property, so five walls and two properties make ten rows. Seven are complete and are sent:

`{"success": 6, "failed": 1, "upstream_failed": 3}`

Every cell is handled on its own. W3 has no fire rating, but its material is still written.

### Back to a grid

The write result is a list, and a query can turn it into a grid again:

```sql
select `elementId.guid` as element,
       max(case when `propertyId.guid` = 'NOTE' then coalesce(error, 'written') end) as note,
       max(case when `propertyId.guid` = 'CODE' then coalesce(error, 'written') end) as code
from written group by `elementId.guid`
```

| element | note | code |
|---|---|---|
| W1 | written | written |
| W2 | written | Element is locked |
| W3 | not sent | written |
| W4 | written | written |
| W5 | not sent | not sent |

This is the same information the 2D result would have held.

### What gets worse

- **Many properties at once are wordier.** Each target property needs its own `select`. A plain copy of a whole grid was one short reference before.
- **Turning a list back into a grid needs the `max(case …)` pattern.** Agents know it, but it is not pretty. It is rarely needed, because the summary and a list of errors usually answer the question.

In return there is no second kind of result, no cell state to explain and no special reference syntax. Matching elements by a shared value, which the 2D design could only do with a list prepared by the agent, becomes a normal `join`.
