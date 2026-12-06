import json
from pathlib import Path
import random
import subprocess
import sys
import unittest

from atlas_layout_check import Rect, check, parse


HERE = Path(__file__).resolve().parent
CLI = [sys.executable, str(HERE / "atlas_layout_check.py")]


class AtlasTests(unittest.TestCase):
    def test_edge_and_corner_touch_are_not_overlap(self):
        sprites = [Rect("a", 0, 0, 2, 2), Rect("b", 2, 0, 2, 2),
                   Rect("c", 0, 2, 2, 2), Rect("d", 2, 2, 2, 2)]
        self.assertEqual(check(4, 4, sprites), [])

    def test_containment_finds_pair_once(self):
        sprites = [Rect("big", 0, 0, 4, 4), Rect("small", 1, 1, 1, 1)]
        self.assertEqual(check(4, 4, sprites), ["overlap: 'big' and 'small'"])

    def test_negative_and_past_edge(self):
        sprites = [Rect("negative", -1, 0, 2, 1), Rect("beyond", 4, 4, 1, 1)]
        self.assertEqual(len(check(4, 4, sprites)), 2)
        self.assertTrue(all("out of bounds" in line for line in check(4, 4, sprites)))

    def test_invalid_dimension_types_and_duplicate_json_keys(self):
        for source in [
            '{"width":true,"height":1,"sprites":[]}',
            '{"width":1,"width":2,"height":1,"sprites":[]}',
            '{"width":NaN,"height":1,"sprites":[]}',
            '{"width":1,"height":0,"sprites":[]}',
        ]:
            with self.subTest(source=source), self.assertRaises(ValueError):
                parse(source)

    def test_invalid_sprite_fields(self):
        good = {"name": "x", "x": 0, "y": 0, "width": 1, "height": 1}
        for change in [{"x": 0.5}, {"y": True}, {"width": -1}, {"name": " "}]:
            payload = {"width": 2, "height": 2, "sprites": [good | change]}
            with self.subTest(change=change), self.assertRaises(ValueError):
                parse(json.dumps(payload))

    def test_duplicate_sprite_name(self):
        sprite = {"name": "x", "x": 0, "y": 0, "width": 1, "height": 1}
        with self.assertRaisesRegex(ValueError, "duplicates"):
            parse(json.dumps({"width": 2, "height": 2, "sprites": [sprite, sprite]}))

    def test_sweep_matches_pixel_oracle(self):
        rng = random.Random(42)
        sprites = [Rect(str(i), rng.randrange(7), rng.randrange(7),
                        rng.randrange(1, 4), rng.randrange(1, 4)) for i in range(30)]
        def pixels(rect):
            return {(x, y) for x in range(rect.x, rect.right)
                    for y in range(rect.y, rect.bottom)}
        expected = sum(bool(pixels(a) & pixels(b)) for i, a in enumerate(sprites)
                       for b in sprites[i + 1:])
        self.assertEqual(len(check(10, 10, sprites)), expected)

    def test_cli_example(self):
        done = subprocess.run(CLI + [str(HERE / "example.json")],
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 0, done.stderr)
        self.assertIn("OK: 2 sprites", done.stdout)

    def test_cli_bad_schema(self):
        done = subprocess.run(CLI + ["-"], input="[]",
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 2)
        self.assertIn("must be a JSON object", done.stderr)

    def test_cli_overlap(self):
        base = {"x": 0, "y": 0, "width": 1, "height": 1}
        payload = {"width": 2, "height": 2, "sprites": [
            base | {"name": "first"}, base | {"name": "second"},
        ]}
        done = subprocess.run(CLI + ["-"], input=json.dumps(payload),
                              capture_output=True, text=True, check=False)
        self.assertEqual(done.returncode, 1)
        self.assertIn("overlap:", done.stdout)


if __name__ == "__main__":
    unittest.main()
