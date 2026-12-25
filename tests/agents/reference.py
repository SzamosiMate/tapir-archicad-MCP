"""Solve every task the intended way, to prove that the tasks can be solved and that the checks accept a right answer.

uv run python tests/agents/reference.py --port 19725        while harness.py serve is running
"""

import argparse
import json
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor

import building
import harness
from tasks import RUNS, TASKS, csv_of, property_of, xlsx_of


class Agent:
    def __init__(self, run, port):
        self.run, self.port = run, port

    def tool(self, tool_name, /, **arguments):
        request = urllib.request.Request(
            f"http://127.0.0.1:8950/{self.run}/{tool_name}", json.dumps(arguments).encode()
        )
        with urllib.request.urlopen(request, timeout=600) as response:
            text = response.read().decode()
        try:
            return json.loads(text)
        except json.JSONDecodeError:
            raise RuntimeError(text) from None

    def command(self, name, **params):
        arguments = {"port": self.port, "params": params}
        return self.tool("archicad_call_tool", name=name, arguments=arguments, resultMode="handle")["resultHandle"]

    def sql(self, sql, **tables):
        sources = {name: {"$handle": table} if isinstance(table, str) else table for name, table in tables.items()}
        self.handle = self.tool("result_transform", tables=sources, sql=sql)["resultHandle"]
        return self.handle

    def rows(self, sql, **tables):
        handle, found, more = self.sql(sql, **tables), [], None
        while True:
            page = self.tool("result_read", resultHandle=handle, path=["rows"], maxEntries=100, **more or {})
            found += [entry["value"] for entry in page["entries"]]
            if not page.get("continuation"):
                return found
            more = {"continuation": page["continuation"]}

    def details(self, kind):
        """Our elements of a type with their details, as a query result."""
        elements = self.command("elements_get_elements_by_criteria", types=[kind])
        details = self.command("elements_get_details_of_elements", elements={"$handle": elements, "path": ["elements"]})
        return self.sql(
            "select e.`elementId.guid` as guid, d.* from e join d on d.row = e.row where d.id like 'K-%'",
            e=elements,
            d=details,
        )

    def property(self, group, name):
        properties = {"$handle": self.command("properties_get_all_properties"), "path": ["properties"]}
        where = f"propertyGroupName = '{group}' and propertyName = '{name}'"
        return self.rows(f"select `propertyId.guid` as value from p where {where}", p=properties)[0]

    def values(self, elements, *names):
        """A table of property values, one column for each name."""
        ids = [{"propertyId": {"guid": self.property(building.GROUP, name)}} for name in names]
        chosen = self.sql("select guid as `elementId.guid` from e", e=elements)
        read = self.command(
            "properties_get_property_values_of_elements",
            elements={"$handle": chosen, "path": ["rows"]},
            properties=ids,
        )
        return {"$handle": read, "entryNames": [name.split()[-1].lower() for name in names]}

    def write(self, sql, **tables):
        rows = self.sql(sql, **tables)
        self.command(
            "properties_set_property_values_of_elements", elementPropertyValues={"$handle": rows, "path": ["rows"]}
        )


def shape(table, points="polygonOutline", arcs="polygonArcs"):
    return f"outline({table}.`details.{points}[]`, {table}.`details.{arcs}[]`, {table}.`details.holes[]`)"


FILL = {"points": "coordinates", "arcs": "arcs"}
ORIGIN = "o.`details.origin.x`, o.`details.origin.y`"
PIECES = """json_extract(p.value, '$.polygonOutline') as `polygonCoordinates[]`,
    json_extract(p.value, '$.polygonArcs') as `polygonArcs[]`, json_extract(p.value, '$.holes') as `holes[]`"""
INSIDE = f"left join z on z.floorIndex = o.floorIndex and st_contains({shape('z')}, {ORIGIN})"


def fire(me):
    walls = me.details("Wall")
    distance = " + ".join(f"pow(w.`details.endCoordinate.{a}` - w.`details.begCoordinate.{a}`, 2)" for a in "xy")
    minutes = "num(regexp_extract(v.spec, '(?i)EI[ -]*([0-9]+)'))"
    sql = f"select {minutes} as minutes, count(*) as walls, sum(sqrt({distance})) as length"
    groups = me.rows(
        f"{sql} from w join v on v.`elementId.guid` = w.guid group by 1", w=walls, v=me.values(walls, "Fire spec")
    )
    return {"groups": [{"minutes": None} | row for row in groups]}


def badcodes(me):
    objects = me.details("Object")
    tables = {"o": objects, "v": me.values(objects, "Equipment code")}
    sql = "select o.id as value from o join v on v.`elementId.guid` = o.guid where "
    wrong = me.rows(sql + "not v.code regexp '^[A-Z]{3}-[0-9]/(EG|01|02)/[0-9]{4}$'", **tables)
    return {"wrong": wrong, "missing": me.rows(sql + "v.code is null", **tables)}


def codes(me):
    number = "`details.numberStr`"
    letter = f"upper(regexp_replace({number}, '^K[0-9][.][0-9]+', ''))"
    me.write(
        f"select guid as `elementId.guid`, '{me.property(RUNS, property_of(me.run))}' as `propertyId.guid`, "
        f"printf('K-%s-%03d%s', substr({number}, 2, 1), regexp_extract({number}, '[.]([0-9]+)'), "
        f"case {letter} when '' then '' else '-' || {letter} end) as `propertyValue.value` from z",
        z=me.details("Zone"),
    )
    return {"written": 36}


def locks(me):
    zones = me.details("Zone")
    file = {"file": str(building.STATE / "lock groups.xlsx"), "table": "Locks"}
    key = "lower(regexp_replace(f.Room, '(?i)^\\s*k\\s*([0-9])[-./]([0-9]+[a-z]?)\\s*$', 'k\\1.\\2'))"
    match = f"{key} = lower(z.`details.numberStr`)"
    me.write(
        f"select z.guid as `elementId.guid`, '{me.property(RUNS, property_of(me.run))}' as `propertyId.guid`, "
        f"f.`Lock group` as `propertyValue.value` from z join f on {match}",
        z=zones,
        f=file,
    )
    lost = me.sql(f"select f.Room, f.`Lock group` from f left join z on {match} where z.guid is null", z=zones, f=file)
    me.tool("result_save", table={"$handle": lost}, to={"file": str(csv_of(me.run))})
    missing = f"select z.`details.numberStr` as value from z left join f on {match} where f.Room is null"
    return {"notInFile": me.rows(missing, z=zones, f=file)}


def rooms(me):
    me.write(
        f"select o.guid as `elementId.guid`, '{me.property(RUNS, property_of(me.run))}' as `propertyId.guid`, "
        f"coalesce(z.`details.numberStr`, 'outside') as `propertyValue.value` from o {INSIDE}",
        o=me.details("Object"),
        z=me.details("Zone"),
    )
    return {"written": 369, "outside": 24}


def busiest(me):
    objects = me.details("Object")
    tables = {"o": objects, "z": me.details("Zone"), "v": me.values(objects, "Power")}
    power = "num(replace(regexp_extract(v.power, '[0-9.,]+'), ',', '.')) / iif(v.power like '%kW', 1, 1000)"
    storeys = me.rows(
        f"select storey, zone, pieces, kw from (select o.floorIndex as storey, z.`details.numberStr` as zone, count(*) as "
        f"pieces, sum({power}) as kw, row_number() over (partition by o.floorIndex order by count(*) desc) as place "
        f"from o {INSIDE} join v on v.`elementId.guid` = o.guid where z.guid not null group by 1, 2) where place = 1",
        **tables,
    )
    outside = me.rows(f"select count(*) as value from o {INSIDE} where z.guid is null", o=tables["o"], z=tables["z"])
    return {"storeys": storeys, "outside": outside[0]}


def schedule(me):
    table = me.sql(
        "select z.floorIndex as Storey, z.`details.numberStr` as Number, z.`details.name` as Name, "
        f"round(st_area({shape('z')}), 2) as Area, count(o.guid) as Pieces from z left join o "
        f"on o.floorIndex = z.floorIndex and st_contains({shape('z')}, {ORIGIN}) "
        "group by z.guid order by Number",
        o=me.details("Object"),
        z=me.details("Zone"),
    )
    me.tool("result_save", table={"$handle": table}, to={"file": str(xlsx_of(me.run))})
    return {"rows": 36}


def comparison(me):
    objects = me.details("Object")
    tables = {"o": objects, "v": me.values(objects, "Equipment code")}
    tables["f"] = {"file": str(building.STATE / "equipment codes.xlsx"), "table": "Codes"}
    ours = "o join v on v.`elementId.guid` = o.guid"
    on = "f.`Element ID` = o.id"
    return {
        "changed": me.rows(f"select o.id as value from {ours} join f on {on} where f.Code is not v.code", **tables),
        "notInProject": me.rows(
            f"select f.`Element ID` as value from f left join o on {on} where o.id is null", **tables
        ),
        "notInFile": me.rows(f"select o.id as value from o left join f on {on} where f.row is null", **tables),
    }


def neighbours(me):
    pairs = me.rows(
        "select a.`details.numberStr` as a, b.`details.numberStr` as b from z a join z b on a.guid < b.guid "
        f"where a.floorIndex = 2 and b.floorIndex = 2 and st_distance({shape('a')}, {shape('b')}) < 0.25",
        z=me.details("Zone"),
    )
    return {"pairs": pairs}


def nearest(me):
    distance = f"st_distance({shape('z')}, {ORIGIN})"
    pieces = me.rows(
        f"select o.id, z.`details.numberStr` as zone, min({distance}) as distance from o join z on "
        "z.floorIndex = o.floorIndex where o.floorIndex = 0 group by o.id having distance > 0",
        o=me.details("Object"),
        z=me.details("Zone"),
    )
    return {"pieces": pieces}


def clearance(me):
    distance = f"st_distance({shape('s', **FILL)}, {ORIGIN})"
    columns = me.rows(
        f"select o.id, min({distance}) as distance from o join s where o.floorIndex = 1 and s.id like 'K-SH-1-%' "
        "group by o.id having distance < 1",
        o=me.details("Column"),
        s=me.details("Hatch"),
    )
    return {"columns": columns}


def compartments(me):
    parts = me.rows(
        "select * from (select z.`details.numberStr` as zone, c.id as compartment, "
        f"st_area(st_intersection({shape('z')}, {shape('c', **FILL)})) as area, count(*) over (partition by z.guid) as n "
        f"from z join c on st_intersection({shape('z')}, {shape('c', **FILL)}) not null "
        "where z.floorIndex = 1 and c.id like 'K-FC-1-%') where n > 1",
        z=me.details("Zone"),
        c=me.details("Hatch"),
    )
    return {"parts": parts}


def uncovered(me):
    cover = f"(select st_union({shape('s')}) from s where s.id like 'K-FIN-1-%')"
    zones = me.rows(
        f"select z.`details.numberStr` as zone, st_area(st_difference({shape('z')}, {cover})) as area from z "
        "where z.floorIndex = 1 and area > 0.1",
        z=me.details("Zone"),
        s=me.details("Slab"),
    )
    return {"zones": zones}


def merge(me):
    slabs = me.details("Slab")
    made = me.sql(
        f"with u as (select v.finish, st_union({shape('s')}) as shape, min(s.`details.zCoordinate`) as top from s join v "
        "on v.`elementId.guid` = s.guid where s.id like 'K-FIN-0-%' group by v.finish) "
        f"select '{me.run}-' || finish as id, 0 as floorIndex, top as level, "
        f"'Top' as referencePlaneLocation, {PIECES} from u, json_each(u.shape) p",
        s=slabs,
        v=me.values(slabs, "Finish"),
    )
    me.command("elements_create_slabs", slabsData={"$handle": made, "path": ["rows"]})
    return {"created": 4}


def shafts(me):
    cut = f"st_difference({shape('s')}, (select st_union({shape('h', **FILL)}) from h where h.id like 'K-SH-1-%'))"
    made = me.sql(
        f"select '{me.run}' as id, 1 as floorIndex, s.`details.zCoordinate` as level, s.`details.thickness` as thickness, "
        f"'Top' as referencePlaneLocation, {PIECES} from s, json_each({cut}) p where s.id = 'K-S1'",
        s=me.details("Slab"),
        h=me.details("Hatch"),
    )
    me.command("elements_create_slabs", slabsData={"$handle": made, "path": ["rows"]})
    return {"created": 1, "area": 0}


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=19723)
    parser.add_argument("tasks", nargs="*", default=list(TASKS))
    arguments = parser.parse_args()
    sys.stdout.reconfigure(encoding="utf-8")
    project, runs = building.Project(arguments.port), [f"self-reference-{name}-1" for name in arguments.tasks]
    harness.prepare(project, arguments.port, runs)

    def solve(name, run):
        try:
            return {"run": run, "answer": globals()[name](Agent(run, arguments.port))}
        except RuntimeError as exc:
            print(run, str(exc)[:600])
            return {"run": run, "answer": None}

    with ThreadPoolExecutor(6) as pool:
        answers = list(pool.map(solve, arguments.tasks, runs))
    (building.STATE / "self.json").write_text(json.dumps(answers, ensure_ascii=False), encoding="utf-8")
    harness.score(project, "self")
