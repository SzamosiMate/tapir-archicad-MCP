# SQL examples

These examples show what `result_transform` can do with Archicad data. The rules for tables, column names, and nulls are in [Results and SQL](results-and-sql.md#transform-results-with-sql).

You do not have to write these queries yourself. Describe the task to your assistant, and use the examples to see what is possible or to check what it does.

Every example follows the same steps: read with one or more commands, transform the results, and pass the new handle to a command that writes. `<Fire rating>` stands for the GUID of a property, which `properties_search_properties` finds. The table names are free to choose. These are used below:

| Table | Read with |
| --- | --- |
| `details` | `elements_get_details_of_elements` |
| `props` | `properties_get_property_values_of_elements`, with a name for each property in `entryNames` |
| `boxes` | `elements_get3_d_bounding_boxes` |
| `hits` | `elements_get_collisions` |

Rows for `properties_set_property_values_of_elements` have the columns `elementId.guid`, `propertyId.guid`, and `propertyValue.value`. Pass them as `elementPropertyValues`.

## Which pattern for which job

| Job | Pattern |
| --- | --- |
| Combine two reads of the same elements | `join … on` the two `elementId.guid` |
| Copy between elements that share a value | `left join … on` that value |
| Choose a value by a rule | `case when … then … else … end` |
| Write only the differences | `where new is not old` |
| Get one row per group | `group by` with `count`, `sum`, `median`, or `group_concat` |
| Get a running total | `sum(…) over (order by …)` |
| Number elements within a group | `row_number() over (partition by … order by …)` |
| Give each distinct value a number | `dense_rank() over (order by …)` |
| Pick a part out of a code | `regexp_extract(name, '[0-9]+')`, with `num(…)` around it to sort or calculate |
| Find the zone an object is in | `join … on st_contains(outline(…), x, y)` |
| Connect elements that touch or overlap | The pairs of `elements_get_collisions`, or bounding boxes |
| Pass two matching lists to one command | `json_group_array(…) as "name[]"` |

## Property values

### Copy between properties of the same element

`props` holds one property, named `source`:

```sql
select `elementId.guid`, '<Target property>' as `propertyId.guid`, source as `propertyValue.value`
from props
```

To write two properties at once, add a second `select` with `union all`. The write then has one item per element and property.

### Copy between elements that share a value

`walls` and `zones` are property reads with the names `apartment` and `fire`. The last line keeps only the walls whose value changes:

```sql
select w.`elementId.guid`, '<Fire rating>' as `propertyId.guid`, z.fire as `propertyValue.value`
from walls w join zones z on z.apartment = w.apartment
where z.fire is not w.fire
```

`is not` also treats a value and null as different, which `<>` does not. Writing only the differences suits anything that runs repeatedly. In Teamwork it also avoids reserving elements for nothing.

### Set a value by a rule

This plans an installation date from the type and floor of each element:

```sql
select `elementId.guid`, '<Installation date>' as `propertyId.guid`,
       date('2027-03-01', '+' || (floorIndex * 28 + case
           when type = 'Column' then 0
           when type = 'Beam' then 7
           when type = 'Slab' then 10
           when id = 'EXT' then 17
       end) || ' days') as `propertyValue.value`
from details
```

Each floor starts 28 days after the one below, and `case` adds the days for the type. An element that matches no `when` gets null, so it is not written and is counted in the summary.

### List what failed

`written` is the result of a write:

```sql
select row, `elementId.guid`, error from written where error is not null
```

With `where error is null`, the same query gives the elements that were written, ready to be used in the next command.

## Text and numbers

### Number elements by position

This gives IDs such as `C0-03`: type, floor, and a number from left to right, row by row.

```sql
select d.`elementId.guid`, '<Element ID>' as `propertyId.guid`,
       printf('%s%d-%02d', substr(d.type, 1, 1), d.floorIndex,
              row_number() over (partition by d.type, d.floorIndex
                                 order by round(b.`boundingBox3D.yMin`, 1), round(b.`boundingBox3D.xMin`, 1))
       ) as `propertyValue.value`
from details d join boxes b on b.`elementId.guid` = d.`elementId.guid`
```

`partition by` restarts the numbering for each type and floor, and `order by` sets the direction. Rounding to 10 cm keeps slightly shifted elements in the same row.

### Read numbers out of messy text

`fire` holds texts such as `REI 60` and `ei-90`:

```sql
select num(regexp_extract(fire, '[0-9]+')) as minutes, count(*) as walls
from props
group by minutes order by minutes
```

### Total per week with a running total

`props` holds the installation date and the volume. Read it with `properties_get_typed_property_values_of_elements`, so that the volumes are exact numbers.

```sql
with dated as (
    select date(day, 'weekday 0', '-6 days') as week, volume from props where day is not null)
select week, count(*) as elements, round(sum(volume), 2) as volume,
       round(sum(sum(volume)) over (order by week), 2) as total
from dated
group by week order by week
```

The first `select` moves each date to the Monday of its week. Up to 20 rows of the answer are part of the response, so a small table like this needs no second call.

## Position and shape

### Copy zone IDs to the elements they collide with

`hits` comes from `elements_get_collisions`, with the zones as the first group and the elements as the second. `zones` is a property read of the zones with the name `id`:

```sql
select e.`elementId.guid`, '<Apartment>' as `propertyId.guid`,
       group_concat(z.id, ', ' order by z.id) as `propertyValue.value`
from details e
left join hits h  on h.`elementId2.guid` = e.`elementId.guid`
left join zones z on z.`elementId.guid`  = h.`elementId1.guid`
group by e.`elementId.guid`
```

A beam that crosses two apartments gets `A01, A02`. Elements without a collision get null, so they are not written and are counted. Use `min(z.id)` to take only the first zone, or add `having count(z.id) = 1` to write only clear cases.

A collision means overlapping volume. A wall that only borders a zone is not found. Use bounding boxes for these, as in the next example.

### Find walls between two apartments

This gives walls that touch more than one zone the rating `REI 90`, and others `REI 30`. `walls` and `zones` are bounding boxes:

```sql
select w.`elementId.guid`, '<Fire rating>' as `propertyId.guid`,
       case when count(z.`elementId.guid`) > 1 then 'REI 90' else 'REI 30' end as `propertyValue.value`
from walls w
left join zones z on z.`boundingBox3D.xMin` < w.`boundingBox3D.xMax` + 0.2
                 and z.`boundingBox3D.xMax` > w.`boundingBox3D.xMin` - 0.2
                 and z.`boundingBox3D.yMin` < w.`boundingBox3D.yMax` + 0.2
                 and z.`boundingBox3D.yMax` > w.`boundingBox3D.yMin` - 0.2
                 and z.`boundingBox3D.zMin` < w.`boundingBox3D.zMax` - 0.2
                 and z.`boundingBox3D.zMax` > w.`boundingBox3D.zMin` + 0.2
group by w.`elementId.guid`
```

Two boxes meet when they overlap in x, y, and z. Growing the wall by 20 cm sideways reaches the zones on both sides. Shrinking it vertically leaves out the floors above and below. Bounding boxes only suit elements that are parallel to the axes, because the box of a diagonal wall is much larger than the wall.

### Find the room of each object

`zones` and `objects` are element details:

```sql
select o.`elementId.guid`, z.`details.numberStr` as room
from objects o
left join zones z on z.floorIndex = o.floorIndex
    and st_contains(outline(z.`details.polygonOutline[]`, z.`details.polygonArcs[]`, z.`details.holes[]`),
                    o.`details.origin.x`, o.`details.origin.y`)
```

Comparing the floor first also makes large projects faster, because fewer pairs are calculated.

For the nearest room instead, join on the floor only, select `min(st_distance(…))`, and add ``group by o.`elementId.guid` ``. The other columns then come from the row with the smallest distance.

Element details also return the stamps of zones as objects. Leave them out with ``where o.`details.ownerElementType` is not 'Zone'``.

### Merge slabs

This returns the fields that `elements_create_slabs` needs, with one row for each separate piece:

```sql
with merged as (
    select st_union(outline(`details.polygonOutline[]`, `details.polygonArcs[]`, `details.holes[]`)) as shape
    from slabs)
select 0 as level,
       json_extract(piece.value, '$.polygonOutline') as `polygonCoordinates[]`,
       json_extract(piece.value, '$.polygonArcs') as `polygonArcs[]`,
       json_extract(piece.value, '$.holes') as `holes[]`
from merged, json_each(merged.shape) piece
```

`level` is the absolute height of the new slab. Corners in the middle of a straight edge are removed.

### Find duplicate walls

```sql
with ranked as (
    select `elementId.guid`, row_number() over (
        partition by floorIndex,
            round(min(`details.begCoordinate.x`, `details.endCoordinate.x`), 3),
            round(min(`details.begCoordinate.y`, `details.endCoordinate.y`), 3),
            round(max(`details.begCoordinate.x`, `details.endCoordinate.x`), 3),
            round(max(`details.begCoordinate.y`, `details.endCoordinate.y`), 3)
        order by row) as copy
    from details)
select `elementId.guid` from ranked where copy > 1
```

`min` and `max` of the two ends make the direction of a wall irrelevant. Walls with the same floor and ends are numbered, and everything after the first is a copy.

Highlight the result and look at it before you pass it to `elements_delete_elements`. The query cannot tell the two diagonals of a rectangle apart, so add the direction of the walls if the project has diagonal ones.

## Highlighting

### Color elements by a property

![Elements colored by apartment](images/sql-examples-color-by-apartment.png)

`elements_highlight_elements` needs a list of elements and a list of colors of the same length. One query builds both in a single row, so they always match. `props` holds the property `apartment`:

```sql
with palette(n, color) as (values (0, '[230,25,75,255]'), (1, '[60,180,75,255]'), (2, '[0,130,200,255]')),
     numbered as (select *, dense_rank() over (order by apartment) - 1 as n
                  from props where apartment is not null)
select json_group_array(json_object('elementId', json_object('guid', `elementId.guid`))) as `elements[]`,
       json_group_array(json(color)) as `colors[]`
from numbered join palette on palette.n = numbered.n % 3
```

- `palette` is a small table typed into the query.
- `dense_rank()` gives the elements of each apartment the same number.
- `json_group_array` collects all rows into one list.

The command takes each list from the one row:

```json
{
  "elements": {"$handle": "result:example", "path": ["rows", 0, "elements"]},
  "highlightedColors": {"$handle": "result:example", "path": ["rows", 0, "colors"]},
  "wireframe3D": true,
  "nonHighlightedColor": [150, 150, 150, 255]
}
```

### Show construction stages

Orange elements are new in the stage, and grey ones are already standing:

![Four construction stages](images/sql-examples-construction-stages.png)

This makes one row per stage. `props` holds the installation date as `day`:

```sql
with span as (select julianday(min(day)) as first, julianday(max(day)) as last from props),
     staged as (select props.*, 1 + cast(4 * (julianday(day) - first) / (last - first + 1) as int) as stage
                from props, span where day is not null),
     stages as (select distinct stage from staged)
select t.stage, max(s.day) as lastDay, sum(s.stage = t.stage) as newElements, count(*) as standing,
       json_group_array(json_object('elementId', json_object('guid', s.`elementId.guid`))) as `elements[]`,
       json_group_array(json(case when s.stage = t.stage then '[255,140,0,255]'
                                  else '[150,160,170,255]' end)) as `colors[]`
from stages t join staged s on s.stage <= t.stage
group by t.stage order by t.stage
```

- `span` finds the first and last date, and `staged` divides the time between them into four equal parts.
- `join … on s.stage <= t.stage` adds up the stages, so stage 3 has the elements of stages 1, 2, and 3.

To show a stage, highlight the elements and colors of its row. With `"nonHighlightedColor": [255, 255, 255, 0]`, elements still to come appear as white outlines.

## What SQL cannot do here

- **Geometry in 3D.** Shapes are flat outlines. Archicad has to calculate the pairs of elements that overlap in space.
- **Loops over Archicad commands.** Showing four stages takes four calls.
- **Guessing meaning.** Whether `Conc. C25` is the same as `Beton C25/30` is a decision for you or your assistant. It can be passed in as a small `values` table.
