"""JSON Schema validation for the data files.

Uses the `jsonschema` package (Draft 2020-12) when it is installed. Otherwise
falls back to a small built-in validator that covers exactly the keywords our
schemas use (type, const, enum, required, properties, items, prefixItems,
min/maxItems, uniqueItems, minimum/maximum, min/maxLength, pattern, local
$ref, oneOf, anyOf). The fallback keeps CI dependency-free; `test_schema_check`
checks it agrees with the real thing on our fixtures when jsonschema exists.
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

_TYPES = {
    "object": lambda v: isinstance(v, dict),
    "array": lambda v: isinstance(v, list),
    "string": lambda v: isinstance(v, str),
    "boolean": lambda v: isinstance(v, bool),
    "null": lambda v: v is None,
    "integer": lambda v: isinstance(v, int) and not isinstance(v, bool),
    "number": lambda v: isinstance(v, (int, float)) and not isinstance(v, bool),
}


def load_schema(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def validate(instance: Any, schema: dict) -> list[str]:
    """Return a list of human-readable errors (empty when valid)."""
    try:
        import jsonschema  # type: ignore[import-untyped]
    except ImportError:
        return _Lite(schema).errors(instance)
    v = jsonschema.Draft202012Validator(schema)
    return [
        f"{'/'.join(str(p) for p in e.absolute_path) or '<root>'}: {e.message}"
        for e in sorted(v.iter_errors(instance), key=lambda e: list(e.absolute_path))
    ]


class _Lite:
    def __init__(self, root: dict) -> None:
        self.root = root

    def errors(self, instance: Any) -> list[str]:
        out: list[str] = []
        self._check(instance, self.root, "", out)
        return out

    def _resolve(self, ref: str) -> dict:
        if not ref.startswith("#/"):
            raise ValueError(f"only local $ref supported, got {ref}")
        node: Any = self.root
        for part in ref[2:].split("/"):
            node = node[part]
        return node

    def _check(self, v: Any, s: dict, path: str, out: list[str]) -> None:
        where = path or "<root>"
        if "$ref" in s:
            self._check(v, self._resolve(s["$ref"]), path, out)
        if "oneOf" in s:
            ok = sum(1 for sub in s["oneOf"] if not self._sub(v, sub, path))
            if ok != 1:
                out.append(f"{where}: must match exactly one of oneOf (matched {ok})")
        if "anyOf" in s and not any(not self._sub(v, sub, path) for sub in s["anyOf"]):
            out.append(f"{where}: must match at least one of anyOf")
        if "type" in s:
            types = s["type"] if isinstance(s["type"], list) else [s["type"]]
            if not any(_TYPES[t](v) for t in types):
                out.append(f"{where}: {v!r:.60} is not of type {types}")
                return
        if "const" in s and v != s["const"]:
            out.append(f"{where}: must be {s['const']!r}")
        if "enum" in s and v not in s["enum"]:
            out.append(f"{where}: {v!r} is not one of {s['enum']}")
        if isinstance(v, str):
            if "minLength" in s and len(v) < s["minLength"]:
                out.append(f"{where}: shorter than {s['minLength']}")
            if "maxLength" in s and len(v) > s["maxLength"]:
                out.append(f"{where}: longer than {s['maxLength']}")
            if "pattern" in s and not re.search(s["pattern"], v):
                out.append(f"{where}: {v!r} does not match {s['pattern']!r}")
        if _TYPES["number"](v):
            if "minimum" in s and v < s["minimum"]:
                out.append(f"{where}: {v} is less than {s['minimum']}")
            if "maximum" in s and v > s["maximum"]:
                out.append(f"{where}: {v} is greater than {s['maximum']}")
        if isinstance(v, list):
            if "minItems" in s and len(v) < s["minItems"]:
                out.append(f"{where}: fewer than {s['minItems']} items")
            if "maxItems" in s and len(v) > s["maxItems"]:
                out.append(f"{where}: more than {s['maxItems']} items")
            if s.get("uniqueItems"):
                seen = [json.dumps(x, sort_keys=True) for x in v]
                if len(seen) != len(set(seen)):
                    out.append(f"{where}: items are not unique")
            prefix = s.get("prefixItems", [])
            for i, item in enumerate(v):
                if i < len(prefix):
                    self._check(item, prefix[i], f"{path}/{i}" if path else str(i), out)
                elif "items" in s:
                    self._check(item, s["items"], f"{path}/{i}" if path else str(i), out)
        if isinstance(v, dict):
            for k in s.get("required", []):
                if k not in v:
                    out.append(f"{where}: {k!r} is a required property")
            for k, sub in s.get("properties", {}).items():
                if k in v:
                    self._check(v[k], sub, f"{path}/{k}" if path else k, out)

    def _sub(self, v: Any, s: dict, path: str) -> list[str]:
        out: list[str] = []
        self._check(v, s, path, out)
        return out
