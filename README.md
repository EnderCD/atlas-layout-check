# Atlas Layout Check

Check rectangle metadata **before** shipping a sprite atlas. The tool reports
sprites outside the target image dimensions and any rectangles that share pixels.
It reads JSON only and never opens or modifies texture assets.

Requires Python 3.10+ and no packages. Run from this directory:

```sh
python atlas_layout_check.py example.json
```

Use `-` in place of a filename to read JSON from standard input. Run tests with
`python -m unittest -v`.

## Input format

The root contains positive integer `width` and `height` in pixels, plus a
`sprites` array. Each sprite has a unique nonblank `name`, integer pixel
coordinates `x` and `y`, and positive integer `width` and `height`.
Extra object fields are ignored, but duplicate JSON keys are rejected.

```json
{
  "width": 64,
  "height": 32,
  "sprites": [
    {"name": "icon-a", "x": 0, "y": 0, "width": 16, "height": 16},
    {"name": "icon-b", "x": 16, "y": 0, "width": 16, "height": 16}
  ]
}
```

The origin is the top-left corner. A sprite covers `[x, x + width)` and
`[y, y + height)`: sharing an edge or corner is fine. Negative coordinates are
valid input but result in an out-of-bounds finding. Out-of-bounds sprites still
participate in overlap checking. Rectangle sizes represent their **packed**
dimensions; the tool does not decode rotation or trimming metadata from packers.
For those formats, first transform the packed rectangles into the schema above.

The sweep skips pairs that cannot overlap horizontally; in very dense layouts the
number of checked pairs can still be quadratic. All findings are reported.

## Exit status

- **0**: no layout problems.
- **1**: at least one rectangle is out of bounds or overlaps another, with findings on stdout.
- **2**: invalid command, unreadable file, or malformed JSON/schema, with the error on stderr.

MIT licensed.
