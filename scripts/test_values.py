#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/lib/values.py (module 31).

Run: python3 scripts/test_values.py
"""
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "family" / "lib"))
import values  # noqa: E402

BRIEF = """# Brief
- AC1 The heading is 24px **Semi Bold**
- AC6 Compare with the design

| Element | Below |
|---|---|
| Heading | 12px |

- D1 (Q1): use 16px
"""


class ValuesTest(unittest.TestCase):
    def setUp(self):
        self.top = Path(tempfile.mkdtemp(prefix="family-values-")).resolve()
        (self.top / "a.css").write_text("h2 {\n  margin-bottom: 1.5rem;\n  gap: var(--space-4);\n}\n")

    def tearDown(self):
        shutil.rmtree(self.top)

    def faults(self, *rows):
        return values.source_faults([[f"V{n}", "heading", "size", "all", *row] for n, row in enumerate(rows, 1)],
                                    BRIEF, {"D1"}, self.top)

    def test_sources_that_prove_the_value(self):
        for value, source in (("24px", 'AC1: "The heading is 24px"'), ("Semi Bold", 'AC1: "heading is 24px Semi Bold"'),
                              ("12px", 'brief: "Heading | 12px"'.replace("|", " ")), ("16px", 'figma 12:34: "gap: 16px"'),
                              ("16px (--space-4)", 'figma I12:34;56:78: "gap: 16px"'), ("16px", 'figma node-id=12-34: "gap: 16px"'), ("16px", "figma 12-34 \u201cgap: 16px\u201d"),
                              ("#0D6EFD", 'figma 1:2: "color: #0d6efd"'), ("1.5rem", "`a.css:2`"), ("var(--space-4)", "`a.css`"),
                              ("16px", "D1"), ("none", 'figma 1:2: "gap: 16px"'), ("unchanged", "")):
            with self.subTest(value=value, source=source):
                self.assertEqual(self.faults((value, source)), [])

    def test_sources_that_do_not(self):
        for value, source, words in (("16px", "", "has no source"), ("16px", "Figma", "has no source"),
                                     ("16px", "proposal", "report needs-human"), ("16px", 'brief: "16px below"', "is not in brief.md"),
                                     ("16px", 'AC1: "The heading is 24px"', "its quote"), ("24px", 'AC9: "The heading is 24px"', "cites AC9"),
                                     ("16px", 'figma 1:2: "gap: 24px"', "its quote"), ("6px", 'figma 1:2: "gap: 16px"', "its quote"),
                                     ("24px", 'brief: "24px"', "quotes only the value"),
                                     ("Semi Bold", 'AC1: "24px Semi Bold"', "quotes only"), ("16px", 'figma 1:2: "16px"', "quotes only"),
                                     ("16px", "`a.css:2`", "does not contain"), ("16px", "`b.css:2`", "does not exist"),
                                     ("16px", "D7", "cites D7"), ("16px", "V9", "no row"), ("16px", "V1", "no row")):
            with self.subTest(value=value, source=source):
                self.assertIn(words, "".join(self.faults((value, source))))

    def test_a_row_may_name_another_row_with_the_same_value(self):
        first = ("16px", 'figma 1:2: "gap: 16px"')
        self.assertEqual(self.faults(first, ("16px", "V1")), [])
        self.assertIn("whose value is '16px'", self.faults(first, ("24px", "V1"))[0])

    def test_a_conflict_is_checked_and_named(self):
        row = ("12px", 'brief: "Heading 12px"; conflict: figma 1:2: "gap: 16px"')
        self.assertEqual(self.faults(row), [])
        self.assertIn("V1 (heading, size): 12px", values.conflicts([["V1", "heading", "size", "all", *row]])[0])
        self.assertIn("has no source", self.faults(("12px", 'brief: "Heading 12px"; conflict: figma says more'))[0])

    def test_the_forms_a_real_designer_wrote(self):
        # rows of a right table that was rejected with 73 faults in a trial
        global BRIEF
        before, BRIEF = BRIEF, BRIEF + ('- D1 (Q2): at rest as in Figma. On hover: border-accent, use the tokens\n\ntitle (100-201):\n'
                                        'align-self: stretch; color: var(--t, #000); font-size: 36px; gap: 160px;\n\nnote: color: red;\n\nthe "From" group (1-2):\ncolor: red; gap: 40px;\n')
        try:
            for value, source in (
                    ("border-accent", 'D1: "On hover: border-accent"'), ("80px", 'D1: "use the tokens"; figma 1:2: "gap: 80px"'),
                    ("1px solid #1188CC", 'D1: "at rest as in Figma"; figma 12:27 and 12:49: "border: var(--w, 1px) solid var(--c, #1188CC)"'),
                    ("#000", 'brief: "title (100-201): color: var(--t, #000)"; figma 12:30 the same'),
                    ("36px", 'brief: "title (100-201): font-size: 36px"'),
                    ("40px", 'brief: "the \\"From\\" group (1-2): gap: 40px"'),
                    ("none", "figma 12:32: first child, no padding"), ("none beyond the card's padding", 'AC1: "The heading"'),
                    ("stretches", 'figma 1:2: "align-self: stretch"'), ("align-self: stretch", 'figma 1:2: "align-self: stretch"'),
                    ("row, items centred vertically", 'figma 1:2: "display: flex; align-items: center"'),
                    ("outline, large", 'figma 1:2: "Variant Outline", "Size Large"'), ("unchanged; it adds to V2", "`a.css:2`")):
                with self.subTest(value=value, source=source):
                    self.assertEqual(self.faults((value, source)), [])
            for value, source, words in (
                    ("48px", 'figma 1:2: "padding: 48px"; figma 3:4: "padding: 64px"', "`; conflict: `"),
                    ("48px", 'D1; figma 3:4: "padding: 64px"', "`; conflict: `"),
                    ("16px", 'brief: "title (100-201): gap: 16px"', "is not in brief.md"),
                    ("36px", 'brief: "title (100-201): font-size: 36px; color: var(--t, #000)"', "is not in brief.md"),
                    ("36px", 'brief: "note: font-size: 36px"', "is not in brief.md"), ("36px", 'D1: "use 36px"', "is not in brief.md"),
                    ("36px", 'figma 1:2: "gap: 36px"; brief: "invented 36px"', "is not in brief.md"),
                    ("column", 'figma 1:2: "display: flex; align-items: center"', "its quote"),
                    ("border-accent", 'figma 1:2: "border: highlight"', "its quote"),
                    ("16px", "figma 1:2 the same as above", "has no source"), ("80px", "D7; `a.css`", "cites D7")):
                with self.subTest(value=value, source=source):
                    self.assertIn(words, "".join(self.faults((value, source))))
            first = ("16px", 'figma 1:2: "gap: 16px"')
            self.assertEqual(self.faults(first, ("16px to the button (V1, V3)", "V1")), [])
            for value in ("none", "16%", "16px 24px"):
                self.assertIn("whose value is", self.faults(first, (value, "V1"))[0])
        finally:
            BRIEF = before

    def test_a_row_of_the_wrong_shape(self):
        for row in (["V1", "heading", "size", "all", "16px"], ["1", "h", "size", "all", "16px", "D1"], ["V1", "", "size", "all", "16px", "D1"]):
            with self.subTest(row=row):
                self.assertIn("is not `| V1 |", values.source_faults([row], BRIEF, {"D1"}, self.top)[0])
        twice = ["V1", "h", "size", "all", "16px", "D1"]
        self.assertIn("V1 twice", values.source_faults([twice, twice], BRIEF, {"D1"}, self.top)[0])

    def cover(self, *rows):
        return " ".join(values.coverage_faults([["V1", *row, "1px", "D1"] for row in rows]))

    def test_every_element_says_its_spacing_at_every_width(self):
        self.assertIn("no space above and no space below for text", self.cover(("text", "size", "all")))
        self.assertIn("no space below for text", self.cover(("text", "Space Above", "all")))
        self.assertEqual(self.cover(("text", "space above", "all"), ("Text", "space below", "375, 1440px")), "")
        self.assertIn("no space below of text at 1440", self.cover(("text", "space above", "375, 1440"), ("text", "space below", "375")))
        self.assertEqual(self.cover(("text", "color", "all"), ("text", "spacing", "all")), "")

    def test_spacing_may_be_said_together(self):
        self.assertEqual(self.cover(("text", "space above and below", "all")), "")
        self.assertEqual(self.cover(("p", "direction and alignment", "375"), ("p", "direction, alignment and width", "1440"),
                                    ("p", "spacing", "all"), ("p", "width", "375")), "")
        self.assertIn("no width of p at 1440", self.cover(("p", "width", "375"), ("p", "size", "1440"), ("p", "spacing", "all"), ("p", "size", "375")))
        self.assertIn("no space below for text", self.cover(("text", "space above", "all"), ("text", "padding bottom", "all")))
        rows = [["V1", "logo", "presence", "all", "none", "D1"], ["V2", "intro", "own padding", "all", "unchanged; adds to V3", "`a`"],
                ["V3", "card", "presence", "all", "shown", "D1"]]
        self.assertEqual([("logo" in f, "intro" in f, "card" in f) for f in values.coverage_faults(rows)], [(False, False, True)])

    def proofs(self, line, value="24px"):
        return " ".join(values.proof_faults([["V1", "h", "space below", "all", value, "D1"]], values.results(line), self.top))

    def test_a_pass_shows_the_code_and_the_value(self):
        self.assertEqual(self.proofs("- V1 — pass — `a.css:2` — `margin-bottom: 1.5rem` = 24px"), "")
        self.assertEqual(self.proofs("- **V1** - PASS - `a.css` - `gap:  var(--space-4)` = 24px"), "")
        self.assertIn("without its proof", self.proofs("- V1 — pass — looks right, 24px"))
        self.assertIn("without its proof", self.proofs("- V1 — pass — `a.css:2` = 24px"))
        self.assertIn("is not in a.css", self.proofs("- V1 — pass — `a.css:2` — `h2` has `margin-bottom: 24px`"))
        self.assertIn("without its proof", self.proofs("- V1 — pass — `b.css:2` — `margin: 24px`"))
        self.assertIn("is not in a.css", self.proofs("- V1 — pass — `a.css:2` — `margin-bottom: 24px`"))
        self.assertIn("does not say 24px", self.proofs("- V1 — pass — `a.css:24` — `margin-bottom: 1.5rem`"))

    def test_a_rule_quoted_with_its_token(self):
        # lines a real tester wrote in a trial: a rule, its token in another file, and words between them
        (self.top / "tokens.css").write_text(":root {\n  --space-10: 40px;\n}\n")
        (self.top / "hero.css").write_text(".hero { padding: var(--space-10) 0; }\n.hero p { margin: 0; }\n")
        for line in ("- V1 — pass — `hero.css:1` — `.hero { padding: var(--space-10) 0 }`, `--space-10: 40px` (`tokens.css:2`); "
                     "`.hero h1` has `margin-top: 0` (`hero.css:2`) = 40px above the heading.",
                     "- V1 — pass — `hero.css:1` and `hero.css:2` — `.hero` bottom padding 40px (`--space-10`); the paragraph has `margin: 0`."):
            with self.subTest(line=line):
                self.assertEqual(self.proofs(line, "40px"), "")

    def test_a_shortened_quote_stands_when_its_pieces_do(self):
        (self.top / "h.css").write_text(".hero { color: red; lg: text-3xl; }\n.foot { margin: 24px; }\n--space-6: 24px;\n")
        (self.top / "t.css").write_text(":root { --gap: 24px; }\n")
        line = "- V1 — pass — `h.css:1` — `{}` = 24px"
        for quote in (".hero { … lg: text-3xl }", ".hero { ... lg: text-3xl; }"):
            self.assertEqual(self.proofs(line.format(quote)), "", quote)
        for quote in (".hero { … margin: 24px }", "lg: text-3xl … color: red", ".hero { … lg: text-4xl }", "…", ".none { … }"):
            self.assertNotEqual(self.proofs(line.format(quote)), "", quote)
        # a token of another file beside the code that uses it; alone it is no proof
        self.assertEqual(self.proofs("- V1 — pass — `h.css:1` — `text-3xl`, `--gap: 24px` = 24px"), "")
        self.assertIn("copy the code word for word", self.proofs("- V1 — pass — `h.css:1` — `--gap: 24px` = 24px"))
        self.assertIn("copy the code", self.proofs("- V1 — pass — `h.css:1` — `.hero`, `--gap: 24px` = 24px"))
        self.assertEqual(self.proofs("- V1 — pass — `t.css:1` — `--gap: 24px`, = 24px"), "")

    def test_other_results(self):
        self.assertEqual(self.proofs("- V1 — fail — `a.css:2` has 1.5rem"), "")
        self.assertEqual(self.proofs("- V1 — not checked — the CMS sets it"), "")
        self.assertIn("without a reason", self.proofs("- V1 — not checked"))
        self.assertEqual(values.results("- V1 — <result>\nV2 pass"), {})

    # lab-1: what a page answers and what a designer writes for the same thing (module 33)
    def test_the_page_and_the_table_say_one_value_in_two_forms(self):
        for value, got, what in (("1px solid #1188CC", "1px solid rgb(17, 136, 204)", "border"), ("#000", "#000000", "color"),
                                 ("right border of the text column, 1px solid #1188CC", "1px solid rgb(17, 136, 204)", "border-right"),
                                 ("align-self: stretch", "stretch", "align-self"), ("stretch", "stretch", "align-self"),
                                 ("none", "#00000000", "background-color"), ("none", "0px none rgb(0, 0, 0)", "border"),
                                 ("none beyond the card's padding", "0px", "margin-top"), ("16px (--space-4)", "16.3px", "gap")):
            with self.subTest(value=value):
                self.assertTrue(values.page_agrees(value, got, what))

    def test_a_distance_with_a_border_in_it_is_no_contradiction(self):
        self.assertIsNone(values.page_agrees("48px", "49px", "inset bottom"))
        self.assertIsNone(values.page_agrees("none", "56.2px", "inset top"))
        for value, got, what in (("48px", "49px", "padding-bottom"), ("48px", "64px", "inset bottom"), ("48px", "47px", "gap below"),
                                 ("none", "56px", "margin-top"), ("#fff", "#000000", "color"),
                                 ("1px solid #1188CC", "2px solid rgb(17, 136, 204)", "border"), ("1px solid #1188CC", "1px solid rgb(0, 0, 0)", "border"),
                                 ("none", "1px solid rgb(17, 136, 204)", "border"), ("#1188CC", "#00000000", "background-color"),
                                 ("16px 32px", "16px 24px", "padding")):
            with self.subTest(value=value, got=got, what=what):
                self.assertIs(values.page_agrees(value, got, what), False)
        for value, got, what in (("flex; align-items: center", "center", "align-items"), ("Georgia, 44px, weight 300", "44px", "font-size"),
                                 ("border-accent", "#ccddee", "border-color"), ("16px 32px, gap 8px", "16px 32px", "padding")):
            with self.subTest(value=value):
                self.assertIsNone(values.page_agrees(value, got, what))

    def test_one_cause_is_one_fault(self):
        rows = [[f"V{n}", "h", "font", "all", "Inter, 16px, weight 400", "D1"] for n in range(1, 4)]
        given = values.results("- V1 — pass — measured\n- V2 — pass — measured\n- V3 — pass — looks right, 16px")
        wrong, confirmed, claimed = values.page_faults(rows, given, {"V1": {1440: {"value": "16px", "of": ["h", "font-size"]}}})
        self.assertEqual((wrong, confirmed, claimed), ([], set(), {"V1", "V2"}))
        faults = values.proof_faults(rows, given, self.top, claimed)
        self.assertEqual([f.rsplit(" ", 2)[-2:] for f in faults], [["V1,", "V2"], ["value>:", "V3"]])

    def test_a_none_is_proved_by_the_code_without_the_word(self):
        self.assertEqual(self.proofs("- V1 — pass — `a.css:2` — `margin-bottom: 1.5rem` = no space of its own", "none"), "")
        self.assertIn("does not say none", self.proofs("- V1 — pass — `a.css:2` — `margin-bottom: 1.5rem` = 24px", "none"))


if __name__ == "__main__":
    unittest.main()
