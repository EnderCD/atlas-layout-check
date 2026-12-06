#!/usr/bin/env python3
"""Check atlas metadata for overlapping sprites and invalid bounds."""

from __future__ import annotations

import argparse
from dataclasses import dataclass
import json
from pathlib import Path
import sys


@dataclass(frozen=True)
class Rect:
    name: str
    x: int
    y: int
    width: int
    height: int

    @property
    def right(self) -> int:
        return self.x + self.width

    @property
    def bottom(self) -> int:
        return self.y + self.height


def _unique_object(rows: list[tuple[str, object]]) -> dict[str, object]:
    result: dict[str, object] = {}
    for key, value in rows:
        if key in result:
            raise ValueError(f"duplicate JSON key {key!r}")
        result[key] = value
    return result


def _invalid_constant(value: str) -> None:
    raise ValueError(f"invalid JSON number {value!r}")


def parse(source: str) -> tuple[int, int, list[Rect]]:
    data = json.loads(source, object_pairs_hook=_unique_object,
                      parse_constant=_invalid_constant)
    if not isinstance(data, dict):
        raise ValueError("atlas must be a JSON object")
    width, height = data.get("width"), data.get("height")
    if any(type(n) is not int or n <= 0 for n in (width, height)):
        raise ValueError("atlas width and height must be positive integers")
    raw = data.get("sprites")
    if not isinstance(raw, list):
        raise ValueError("sprites must be a JSON array")
    sprites, names = [], set()
    for index, item in enumerate(raw):
        where = f"sprites[{index}]"
        if not isinstance(item, dict):
            raise ValueError(f"{where} must be a JSON object")
        name = item.get("name")
        if not isinstance(name, str) or not name.strip():
            raise ValueError(f"{where}.name must be a nonblank string")
        if name in names:
            raise ValueError(f"{where}.name duplicates {name!r}")
        values = [item.get(key) for key in ("x", "y", "width", "height")]
        for field, value in zip(("x", "y", "width", "height"), values):
            if type(value) is not int:
                raise ValueError(f"{where}.{field} must be an integer")
        if values[2] <= 0 or values[3] <= 0:
            raise ValueError(f"{where} width and height must be positive")
        sprites.append(Rect(name, *values))
        names.add(name)
    return width, height, sprites


def check(width: int, height: int, sprites: list[Rect]) -> list[str]:
    issues = []
    for sprite in sprites:
        if (sprite.x < 0 or sprite.y < 0 or sprite.right > width
                or sprite.bottom > height):
            issues.append(
                f"out of bounds: {sprite.name!r} at ({sprite.x}, {sprite.y}), "
                f"{sprite.width}x{sprite.height} in a {width}x{height} atlas"
            )

    # Sweep by left edge, dropping sprites that can no longer intersect.
    active: list[Rect] = []
    for sprite in sorted(sprites, key=lambda rect: (rect.x, rect.name)):
        active = [other for other in active if other.right > sprite.x]
        for other in active:
            if other.y < sprite.bottom and sprite.y < other.bottom:
                issues.append(f"overlap: {other.name!r} and {sprite.name!r}")
        active.append(sprite)
    return issues


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("atlas", help="UTF-8 atlas JSON file (or - for stdin)")
    args = parser.parse_args(argv)
    try:
        source = (sys.stdin.read() if args.atlas == "-"
                  else Path(args.atlas).read_text(encoding="utf-8-sig"))
        width, height, sprites = parse(source.removeprefix("\ufeff"))
    except (OSError, ValueError, RecursionError) as exc:
        print(f"atlas-layout-check: {exc}", file=sys.stderr)
        return 2

    issues = check(width, height, sprites)
    if issues:
        print("\n".join(issues))
        return 1
    print(f"OK: {len(sprites)} sprites in {width}x{height} atlas")
    return 0


if __name__ == "__main__":
    sys.exit(main())
