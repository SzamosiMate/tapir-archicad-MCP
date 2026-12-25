"""Leaving out the fields that a command does not take from the items a reference inserted.

A query often keeps columns for the reader, such as the element ID next to the GUID. The command's own validation says
which fields it does not take, so no list of allowed fields is needed here.
"""

from collections import defaultdict
from typing import Any

from pydantic import ValidationError


def drop_extra_fields(arguments: dict, error: ValidationError, inserted: list[tuple]) -> dict[str, list[str]]:
    """Take the extra fields out of the inserted data and return their names by argument.

    An item can be allowed to have one of several forms, and then every form reports its own errors. A field is only
    extra if all of them say so. An item is never emptied, because then it is likely to be the wrong data.
    """
    places = set(inserted)
    extra: dict[tuple, dict[str, set]] = defaultdict(lambda: defaultdict(set))
    forms: dict[tuple, set] = defaultdict(set)
    for problem in error.errors(include_input=False, include_url=False, include_context=False):
        location = problem["loc"]
        names_a_field = problem["type"] in ("extra_forbidden", "missing")
        steps = list(_walk(arguments, location[:-1] if names_a_field else location))
        for path, form in steps:
            forms[path].add(form)
        if problem["type"] == "extra_forbidden":
            path, form = steps[-1]
            extra[path][location[-1]].add(form)

    dropped: dict[str, dict[str, None]] = {}
    for path, fields in extra.items():
        place = next((path[:end] for end in range(len(path) + 1) if path[:end] in places), None)
        names = [name for name, found in fields.items() if found == forms[path]]
        item = _at(arguments, path)
        if place is None or len(names) == len(item):
            continue
        for name in names:
            del item[name]
            column = ".".join(part for part in (*path[len(place) :], name) if isinstance(part, str))
            dropped.setdefault(".".join(map(str, place[1:])), {})[column] = None
    return {argument: list(columns) for argument, columns in dropped.items()}


def _walk(arguments: dict, location: tuple):
    """Every object and list on the way to an error, with the form that was tried there.

    Pydantic puts the name of a form between the keys, so whatever is not a key or an index is part of that name.
    """
    current, path, form = arguments, (), ()
    for part in location:
        if (isinstance(current, dict) and part in current) or (isinstance(current, list) and isinstance(part, int)):
            yield path, form
            current, path = current[part], (*path, part)
        else:
            form = (*form, part)
    yield path, form


def _at(arguments: dict, path: tuple) -> Any:
    current = arguments
    for part in path:
        current = current[part]
    return current
