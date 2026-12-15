"""Tests for render() in scripts/gen_lang_card.py.

Run from the repo root: python3 -m unittest discover -s tests
"""

import os
import sys
import unittest
import xml.etree.ElementTree as ET
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))

import gen_lang_card as card  # noqa: E402

card.FONT_FILE = os.path.join(ROOT, "assets", "karla.woff2")

SVG_NS = "{http://www.w3.org/2000/svg}"


def legend(svg):
    """Return [(label, percent text)] in legend order."""
    root = ET.fromstring(svg)
    labels = [t.text for t in root.iter(f"{SVG_NS}text") if t.get("class") == "lbl"]
    pcts = [t.text for t in root.iter(f"{SVG_NS}text") if t.get("class") == "pct"]
    return list(zip(labels, pcts))


class RenderTest(unittest.TestCase):
    def test_output_is_valid_svg_with_embedded_font(self):
        svg = card.render(Counter({"Python": 600, "TypeScript": 400}))
        root = ET.fromstring(svg)
        self.assertEqual(root.tag, f"{SVG_NS}svg")
        self.assertIn("data:font/woff2;base64,", svg)

    def test_percentages_and_order(self):
        svg = card.render(Counter({"Python": 600, "TypeScript": 300, "Go": 100}))
        self.assertEqual(
            legend(svg),
            [("Python", "60.0%"), ("TypeScript", "30.0%"), ("Go", "10.0%")],
        )

    def test_languages_beyond_top_n_fold_into_other(self):
        totals = Counter({f"L{i}": 100 - i for i in range(card.TOP_N + 3)})
        rows = legend(card.render(totals))
        self.assertEqual(len(rows), card.TOP_N + 1)
        self.assertEqual(rows[-1][0], "Other")
        expected = sum(100 - i for i in range(card.TOP_N, card.TOP_N + 3))
        self.assertEqual(rows[-1][1], f"{expected / sum(totals.values()) * 100:.1f}%")

    def test_no_other_row_when_everything_fits(self):
        rows = legend(card.render(Counter({"Python": 1, "Rust": 1})))
        self.assertNotIn("Other", [name for name, _ in rows])

    def test_bar_segments_fill_bar_width(self):
        svg = card.render(Counter({"A": 1, "B": 2, "C": 3, "D": 4, "E": 5, "F": 6, "G": 7}))
        root = ET.fromstring(svg)
        group = next(g for g in root.iter(f"{SVG_NS}g") if g.get("clip-path"))
        widths = [float(r.get("width")) for r in group.iter(f"{SVG_NS}rect")]
        self.assertAlmostEqual(sum(widths), card.W - card.PAD * 2, places=1)

    def test_height_grows_with_legend_rows(self):
        def height(n):
            svg = card.render(Counter({f"L{i}": 10 for i in range(n)}))
            return int(ET.fromstring(svg).get("height"))

        self.assertLess(height(2), height(6))

    def test_language_names_are_escaped(self):
        svg = card.render(Counter({"<script>&": 5, "Python": 5}))
        self.assertNotIn("<script>", svg)
        self.assertIn("&lt;script&gt;&amp;", svg)
        self.assertIn(("<script>&", "50.0%"), legend(svg))

    def test_top_n_larger_than_palette(self):
        old = card.TOP_N
        card.TOP_N = len(card.PALETTE) + 2
        try:
            rows = legend(card.render(Counter({f"L{i}": 10 for i in range(card.TOP_N)})))
        finally:
            card.TOP_N = old
        self.assertEqual(len(rows), len(card.PALETTE) + 2)

    def test_empty_totals_exit(self):
        with self.assertRaises(SystemExit) as ctx:
            card.render(Counter())
        self.assertEqual(str(ctx.exception), "no language data returned")


if __name__ == "__main__":
    unittest.main()
