#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/lib/values.py (module 31).

Run: python3 scripts/test_values.py
"""
import shutil
import subprocess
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

    def test_a_file_with_a_quote_of_it(self):
        """Module 36: lab-9's V24 was refused for the stronger of two proofs."""
        (self.top / "Button.tsx").write_text("export const Button = ({ look = 'primary' }) => null\n")
        for source in ("`Button.tsx:1`: \"look = 'primary'\"", "`Button.tsx` — `look = 'primary'`", "`Button.tsx:1`"):
            with self.subTest(source=source):
                self.assertEqual(self.faults(("`primary`", source)), [])
        self.assertIn("which is not in Button.tsx", self.faults(("`primary`", "`Button.tsx:1`: \"look = 'quiet'\""))[0])
        self.assertIn("does not exist", self.faults(("`primary`", "`Gone.tsx:1`: \"look = 'primary'\""))[0])
        self.assertIn("does not contain", self.faults(("`outline`", "`Button.tsx:1`: \"look = 'primary'\""))[0])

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

    # lab-7: right lines that were refused for their form (module 34)
    def test_a_description_is_proved_by_its_words(self):
        (self.top / "b.ts").write_text("variant: CtaVariant.OUTLINE,\nsize: CtaSize.DEFAULT,\nconst A = 'body text-secondary';\n")
        both = "`b.ts:1` — `variant: CtaVariant.OUTLINE,` and `b.ts:2` — `size: CtaSize.DEFAULT,`"
        for value, line in (("`OUTLINE`, size `DEFAULT`", f"{both} = OUTLINE, DEFAULT"), ("`OUTLINE`, size `DEFAULT`, left", f"{both}; left by `items-start`"),
                            ("`body text-secondary`, left", "`b.ts:3` — `const A = 'body text-secondary';` = body text-secondary, left (the block)"),
                            ("focus ring kept", "`b.ts:3` — `const A = 'body text-secondary';` keeps the focus ring")):
            with self.subTest(value=value):
                self.assertEqual(self.proofs(f"- V1 — pass — {line}", value), "")
        self.assertIn("does not say PRIMARY:", self.proofs(f"- V1 — pass — {both} = OUTLINE, DEFAULT", "`PRIMARY`, size `DEFAULT`"))
        self.assertIn("does not say 24px:", self.proofs(f"- V1 — pass — {both} = OUTLINE", "OUTLINE, 24px"))
        # module 35: a word of the planner's own (`right`) is no name of the code; a line is not held to it
        self.assertEqual(self.proofs(f"- V1 — pass — {both} = OUTLINE, DEFAULT", "`OUTLINE`, size `DEFAULT`, right"), "")

    def test_what_the_wider_reading_does_not_let_through(self):
        (self.top / "c.css").write_text(".a { justify-content: center; }\n")
        self.assertIn("does not say vertically", self.proofs("- V1 — pass — `c.css:1` — `justify-content: center;` = centred horizontally", "centred vertically"))
        self.assertFalse(values.stays("unchanged, 24px on the phone"))
        self.assertTrue(values.stays("unchanged (24px, the section's)"))
        for element, name, value in (("the rest of the text", "letter-spacing", "none"), ("Rest state", "spacing", "none"),
                                     ("everything else", "spacing", "unchanged"), ("everything else", "spacing", "8px")):
            self.assertFalse(values.the_rest(["V1", element, name, "all", value, ""]), element)
        # module 35: the row for the rest may name elements before it
        for element in ("everything else", "Field error and everything else", "the calendar, the summary and the rest"):
            self.assertTrue(values.the_rest(["V1", element, "spacing", "all", "none beyond V1", ""]), element)
        for element in ("Rest state", "bland rest", "interest"):
            self.assertFalse(values.the_rest(["V1", element, "spacing", "all", "none", ""]), element)
        brief = '- AC1: The heading\n- something of 24px\n'
        fault = values.source_fault("24px", 'AC1: "The heading" and "24px"', {}, brief, set(), self.top)
        self.assertIn("quotes only the value ('24px')", fault)

    def test_unchanged_with_a_note_is_unchanged(self):
        self.assertTrue(values.stays("unchanged (section padding)") and values.stays("`unchanged`"))
        self.assertFalse(values.stays("none") or values.stays("changed"))

    def test_a_class_named_after_its_property(self):
        self.assertTrue(values.page_agrees("`cursor-pointer`", "pointer", "cursor"))
        self.assertFalse(values.page_agrees("`cursor-pointer`", "default", "cursor"))

    def test_one_row_answers_for_the_spacing_of_the_rest(self):
        rows = [["V1", "stepper", "gap", "all", "12px", "D1"], ["V2", "label", "colour", "all", "red", "D1"]]
        faults = values.coverage_faults(rows)
        self.assertEqual(len(faults), 1)
        self.assertIn("for stepper, label: add the row", faults[0])
        rest = ["V3", "Everything else", "spacing", "all", "none beyond the rows above", "D1"]
        self.assertEqual(values.coverage_faults([*rows, rest]), [])
        self.assertEqual(len(values.coverage_faults([*rows, [*rest[:4], "8px", "D1"]])), 1)  # a value is no such row
        for line, count in (("- V3 — pass — no other margin or padding in the diff", 0), ("- V3 — pass — ok", 1)):
            self.assertEqual(len(values.proof_faults([rest], values.results(line), self.top)), count)

    # lab-8: right lines that were refused twice, by two testers (module 35)
    def lab_8(self):
        (self.top / "src/booking").mkdir(parents=True)
        (self.top / "src/app").mkdir()
        (self.top / "src/booking/styles.ts").write_text(
            "export const CALENDAR_BLOCK = 'md:col-span-2';\nexport const CALENDAR_HEADER = 'mb-xs flex items-center justify-between';\n"
            "export const DAY = `body-sm size-10 rounded-base ${FOCUS_RING}`;\n  [DayState.OPEN]: 'text-primary hover:bg-subtle',\n"
            "  [DayState.BLOCKED]: 'text-disabled line-through',\n  [DayState.UNAVAILABLE]: 'text-disabled',\n"
            "export const FIELD_ERROR = 'body-sm mt-2xs text-error';\nexport const BREAKDOWN = 'mt-lg mb-md flex flex-col gap-xs';\n"
            "export const TITLE = 'headline-xl mb-xs text-primary';\n")
        (self.top / "src/booking/BookingForm.tsx").write_text("variant: CtaVariant.PRIMARY,\nsize: CtaSize.LARGE,\n{pending ? SENDING : SEND}\n")
        (self.top / "src/app/globals.css").write_text("--text-color-disabled: #c4c4c4;\n--text-color-error: #bf0d1f;\n")
        return "`src/booking/styles.ts"

    def test_a_row_in_words_is_not_held_to_its_words(self):
        styles = self.lab_8()
        for value, line in (
                ("`text-disabled`, struck through", f"{styles}:5` — `text-disabled line-through` = `--text-color-disabled` `#c4c4c4` "
                 "(`globals.css:1`); measured color #c4c4c4 and text-decoration-line line-through on `Friday, January 1, 2027`"),
                ("`text-disabled`, not struck", f"{styles}:6` — `text-disabled` (no line-through)"),
                ("left of the column, both grid columns, under the date fields", f"{styles}:1` — `md:col-span-2` on `CALENDAR_BLOCK`; "
                 "measured inset-left of the calendar inside the form grid 0px at all three widths"),
                ("`FOCUS_RING`; hover on an available one `bg-subtle`", f"{styles}:3` — `FOCUS_RING` and {styles}:4` — `text-primary "
                 "hover:bg-subtle`; hover and focus not measured, checked by code"),
                ('PRIMARY LARGE, left; pending: disabled look and "Sending…"', "`src/booking/BookingForm.tsx:1` — `variant: "
                 "CtaVariant.PRIMARY`, `size: CtaSize.LARGE`; measured padding-left 32px; disabled look not measured"),
                ("one; from md two (arrival and departure, name and email; guests one cell)", f"{styles}:1` — `md:col-span-2`; "
                 "measured 276px 276px at 1440, one column 312px at 375"),
                ('"Shortest stay: 2 nights", `body-sm text-error`, 4px', f"{styles}:7` — `body-sm mt-2xs text-error` = 13px, 4px above "
                 "(`globals.css:2`, `:1`)")):
            with self.subTest(value=value):
                self.assertEqual(self.proofs(f"- V1 — pass — {line}", value), "")
        # what a line really leaves out is still asked for, and nothing else is named
        error = f"- V1 — pass — {styles}:7` — `export const FIELD_ERROR = 'body-sm mt-2xs text-error';`"
        self.assertIn("does not say 4px:", self.proofs(error, "`body-sm text-error`, 4px"))
        self.assertIn("does not say text-primary:", self.proofs(f"- V1 — pass — {styles}:3` — `body-sm size-10 rounded-base`", "`rounded-base`, `body-sm text-primary`"))
        self.assertIn("does not say #C4C4C4:", self.proofs(f"- V1 — pass — {styles}:6` — `text-disabled` = grey", "#C4C4C4"))
        self.assertEqual(self.proofs(f"- V1 — pass — {styles}:6` — `text-disabled` = #c4c4c4", "#C4C4C4"), "")
        self.assertEqual(values.asked("`align-items: center; gap: 8px`, `600`"), ({"8": "8px", "600": "600"}, []))

    def test_a_row_named_in_a_value_is_that_row(self):
        styles = self.lab_8()
        rows = [["V1", "form error", "space above", "all", "V36", "D1"], ["V36", "breakdown", "space below", "all", "24px", "D1"],
                ["V6", "home name", "space above", "all", "none beyond V1", "D1"],
                ["V39", "button", "space above and below", "all", "above: V36, or V41 when there is a form error; below: V2", "D1"]]
        lines = (f"- V1 — pass — {styles}:8` — `mb-md` on the breakdown: 24px above the form error\n"
                 f"- V6 — pass — {styles}:9` — `headline-xl mb-xs text-primary`, no margin-top; measured margin-top 0px\n"
                 f"- V39 — pass — above: {styles}:8` — `mb-md`, the gap 24px; below the section's padding")
        self.assertEqual(values.proof_faults([rows[0], rows[2], rows[3]], values.results(lines), self.top, rows={r[0]: r for r in rows}), [])
        wrong = values.proof_faults(rows[:1], values.results(f"- V1 — pass — {styles}:8` — `mb-md` = 16px"), self.top, rows={r[0]: r for r in rows})
        self.assertIn("V1 passes, but its line does not say 24px", wrong[0])
        self.assertTrue(values.nothing("none beyond V1") and values.page_agrees("none beyond V1", "0px", "margin-top"))
        self.assertFalse(values.nothing("none beyond 4px"))

    def test_a_mark_is_a_file_code_or_what_was_measured(self):
        styles = self.lab_8()
        for line in (f"measured: `width` 304px on `[class*='w-76']`; {styles}:2` — `export const CALENDAR_HEADER = 'mb-xs flex items-center justify-between';` = 304px",
                     f"measured `height` 304px on `form > button[type='submit']` and `li:nth-child(2)`; {styles}:2` — `mb-xs flex items-center justify-between`",
                     "`mb-xs flex items-center justify-between` (`styles.ts:2`) = 304px, token at `src/app/globals.css:1, 2`",
                     "`BookingForm.tsx:1-2` — `variant: CtaVariant.PRIMARY` = 304px"):
            with self.subTest(line=line):
                self.assertEqual(self.proofs(f"- V1 — pass — {line}", "304px"), "")
        (self.top / "src/app/styles.ts").write_text("x\n")  # two files of that name now: the name alone says nothing
        self.assertIn("several files of the project are called that", self.proofs("- V1 — pass — `styles.ts:2` — `mb-xs flex items-center justify-between` = 304px", "304px"))
        self.assertIn("without its proof", self.proofs("- V1 — pass — `gone.ts:2` — `mb-xs` = 304px", "304px"))
        # a name with a dot is code, and code that is not in the file is still refused
        self.assertEqual(self.proofs("- V1 — pass — `src/booking/BookingForm.tsx:2` — `CtaSize.LARGE` = 304px", "304px"), "")
        self.assertIn("quotes `w-77`, which is not in src/booking/styles.ts", self.proofs(f"- V1 — pass — {styles}:2` — `w-77` on `[class*='w-76']` = 304px", "304px"))

    def test_what_a_fresh_review_of_the_new_check_found(self):
        self.lab_8()
        css = self.top / "src/app/globals.css"
        css.write_text(".form > button { margin-top: calc(12px + 4px) }\n.x:not(.y) { padding: 16px }\ninput[type='date'] { margin: 16px }\n.form { margin:1px }\n")
        # a rule with its body is code, whatever its selector looks like
        for quote in ("margin-top: calc(12px + 4px)", ".form > button { margin-top: calc(12px + 4px) }", ".x:not(.y) { padding: 16px }",
                      "input[type='date'] { margin: 16px }"):
            with self.subTest(quote=quote):
                self.assertEqual(self.proofs(f"- V1 — pass — `globals.css:1` — `{quote}` = 16px", "16px"), "")
        # a false quote beside a selector that is there is still refused, however it is spaced
        for quote in ("margin:2px", "margin: 2px"):
            self.assertIn("which is not in src/app/globals.css", self.proofs(f"- V1 — pass — `globals.css:4` — `.form` and `{quote}` = 16px", "16px"))
        # a file the task deleted is named, not read
        subprocess.run(["git", "init", "-q", str(self.top)], check=True)
        subprocess.run(["git", "-C", str(self.top), "add", "-A"], check=True)
        (self.top / "src/booking/BookingForm.tsx").unlink()
        self.assertIn("without its proof", self.proofs("- V1 — pass — `BookingForm.tsx:1` was removed = 16px", "16px"))
        # names in backticks, with the commas a person writes; a colour function is compared by its numbers
        self.assertEqual(values.asked("`body-sm, text-error`, 4px"), ({"4": "4px"}, ["body-sm", "text-error"]))
        self.assertEqual(values.asked("`rgba(0, 0, 0, 0.5)`")[1], [])
        # a row that names a row that names a row
        rows = {"V2": ["V2", "a", "gap", "all", "V3", "D1"], "V3": ["V3", "b", "gap", "all", "12px", "D1"]}
        self.assertEqual(values.unsaid("V2", "the gap is 99px", rows), ["12px"])
        self.assertEqual(values.unsaid("V2", "x", {"V2": ["V2", "a", "gap", "all", "V2", "D1"]}), [])  # a row that names itself

    def test_two_quotes_joined_by_a_word(self):
        self.assertEqual(self.faults(("24px", 'AC1: "The heading" and "is 24px"')), [])
        self.assertIn("is not in brief.md", self.faults(("24px", 'AC1: "The heading" and "is 25px"'))[0])

    def test_a_files_name_is_said_by_the_code(self):
        self.lab_8()
        (self.top / "src/app/Table.module.css").write_text(".scroll { overflow: auto }\n")
        (self.top / "src/app/Other.module.css").write_text(".scroll { overflow: auto }\n")
        (self.top / "src/app/Table.tsx").write_text("import styles from './Table.module.css';\n<div className={styles.scroll}>\n")
        value = "the class `scroll` of `Table.module.css`"
        for line in ("`src/app/Table.module.css:1` — `.scroll { overflow: auto }`",  # the file itself
                     "`src/app/Table.tsx:2` — `styles.scroll`"):  # or one that imports it
            with self.subTest(line=line):
                self.assertEqual(self.proofs(f"- V1 — pass — {line}", value), "")
        self.assertIn("does not say Other.module.css", self.proofs("- V1 — pass — `src/app/Table.tsx:2` — `styles.scroll`",
                                                                   "the class `scroll` of `Other.module.css`"))
        self.assertIn("does not say Gone.module.css", self.proofs("- V1 — pass — `src/app/Table.tsx:2` — `styles.scroll`",
                                                                  "the class `scroll` of `Gone.module.css`"))
        self.assertIn("does not say 12px", self.proofs("- V1 — pass — `src/app/Table.module.css:12` — `.scroll`", "12px"))

    def test_the_lines_of_a_rows_places_are_one(self):
        self.assertEqual(values.results("- V5a — pass — x\n- V5b — fail — y\n- V6 — pass — z"),
                         {"V5": ("fail", " — x;  — y"), "V6": ("pass", " — z")})
        self.assertEqual(values.results("- V5a — pass — x\n- V5b — not checked — y")["V5"][0], "not checked")

    # nothing open, nothing shared (module 38)
    def test_words_behind_a_valid_source_are_a_remark(self):
        for value, source in (("24px", 'AC1: "The heading is 24px" (the row above gives the rest)'),
                              ("24px", 'AC1: "The heading is 24px" (above; the rest is below)'),
                              ("24px", 'AC1: "The heading is 24px" — as the home page has it'),
                              ("var(--space-4)", '`a.css:3` "gap: var(--space-4)" (as the card)'), ("16px", "D1 (for both)")):
            with self.subTest(source=source):
                self.assertEqual(self.faults((value, source)), [])
        for value, source, why in (("24px", 'AC1: "The title is 24px" (a remark)', "is not in brief.md"),
                                   ("20px", 'AC1: "The heading is 24px" (20px here)', "says '20px'"),
                                   ("16px", "D9 (for both)", "does not list"), ("16px", "as usual (D1)", "has no source"),
                                   ("16px", "`gone.css:1` (as the card)", "does not exist")):
            with self.subTest(source=source):
                self.assertIn(why, " ".join(self.faults((value, source))))

    def test_a_name_on_the_cited_lines_is_said(self):
        (self.top / "t.css").write_text(".scroll { overflow: auto }\n.table,\n.list {\n  color: red;\n  padding: 12px;\n}\n.last {\n  margin: 0;\n}\n")
        for line, value in (("`t.css:1` — `overflow: auto`", "`.scroll` as today"),
                            ("`t.css:5` — `padding: 12px` = 12px", "12px, `.table`"),  # the selector it stands under
                            ("`t.css` — `overflow: auto`, `:1`", "`.scroll`")):
            with self.subTest(line=line):
                self.assertEqual(self.proofs(f"- V1 — pass — {line}", value), "")
        for line, value, gone in (("`t.css:8` — `margin: 0`", "`.table`", "table"), ("`t.css` — `overflow: auto`", "`.scroll`", "scroll"),
                                  ("`t.css:5` — `padding: 12px`", "`.scroll`", "scroll"), ("`t.css:90` — `padding: 12px`", "`.table`", "table"),
                                  ("`t.css:5` — `color: red`", "12px", "12px")):  # a number is said, never looked up
            with self.subTest(line=line, value=value):
                self.assertIn(f"does not say {gone}", self.proofs(f"- V1 — pass — {line}", value))

    def test_a_row_that_names_its_places_needs_each(self):
        row = ["V5", "refusal reason (card; order page; mechanic list)", "space above", "all", "8px", "D1"]
        self.assertEqual(values.places(row), {"V5a": "card", "V5b": "order page", "V5c": "mechanic list"})
        self.assertEqual(values.places(["V5", "button (primary, large)", "x", "all", "8px", "D1"]), {})
        for body, measured, left in (("- V5 — pass — the card and the order page", {}, ["V5c (mechanic list)"]),
                                     ("- V5 — pass — card, Order page, mechanic list", {}, []),
                                     ("- V5a — pass — x\n- V5b — pass — y\n- V5c — pass — z", {}, []),
                                     ("- V5 — pass — measured", {"V5a": {375: {"value": "8px"}}, "V5b": {375: {"error": "no visible"}}},
                                      ["V5b (order page)", "V5c (mechanic list)"])):
            with self.subTest(body=body):
                self.assertEqual(values.places_left(row, body, measured), left)
        rows = [row, ["V6", "refusal reason", "space below", "all", "none", "D1"]]
        self.assertEqual(values.coverage_faults(rows), [])  # one element, with its places or without

    # a value is compared, not its spelling (module 39)
    def test_a_source_in_the_projects_own_code_is_looked_up_by_its_names(self):
        (self.top / "t.css").write_text(".scroll { overflow-x: auto; }\n.table td { padding: var(--space-3) var(--space-4); }\n"
                                        ".button { min-height: 44px; border-radius: 8px; font: inherit; }\n")
        for value, source, fault in (
                ("`.table` of `t.css`", "`t.css:2`", ""),  # the class, and the file the row cites
                ("as `t.css` `.scroll`, `.table`", "`t.css`", ""),
                ("scrolls sideways", '`t.css:1` "overflow-x: auto"', ""),  # words of the planner's, beside a quote
                ("scrolls sideways", "`t.css:1`", "quote the code that says it"),
                ("`.grid` of `t.css`", "`t.css:1`", "does not contain (grid)"),
                ("44px, `inherit`", '`t.css:3` "min-height: 44px", "border-radius: 8px; font: inherit" (as the button)', ""),
                ("44px", '`t.css:3` "min-height: 44px", "border-radius: 9px"', "quotes 'border-radius: 9px', which is not in t.css"),
                ("44px", "`t.css:3` `min-height: 44px`, `font: inherit`", ""),
                ("45px", '`t.css:3` "min-height: 44px"', "does not contain (45px)"),
                ("none", 'brief (AC1: "The heading is 24px")', ""), ("none", 'brief (AC9: "The heading is 24px")', "AC9")):
            with self.subTest(value=value, source=source):
                faults = self.faults((value, source))
                self.assertEqual(faults, []) if not fault else self.assertIn(fault, " ".join(faults))

    def test_a_row_may_cite_one_that_has_its_value_among_others(self):
        two = ("`--space-3` `--space-4`", 'brief: "The heading is 24px"')
        self.assertFalse([f for f in self.faults(two, ("`--space-3`", "V1")) if f.startswith("V2")])
        self.assertIn("V2 cites V1, whose value is", " ".join(self.faults(two, ("`--space-6`", "V1"))))
        self.assertIn("V2 cites V1, whose value is", " ".join(self.faults(two, ("none", "V1"))))

    def test_the_sources_of_a_row_prove_it_together(self):
        # lab-13: `22px`, `600`, `tabular-nums` with a source for each was refused twice (module 40)
        (self.top / "p.css").write_text(".sum { font-size: 22px }\n")
        (self.top / "q.css").write_text(".name { font-weight: 600 }\n.facts { font-variant-numeric: tabular-nums }\n")
        value = "`22px`, `600`, `tabular-nums`"
        size, weight, digits = '`p.css:1` "font-size: 22px"', '`q.css:1` "font-weight: 600"', '`q.css:2` "font-variant-numeric: tabular-nums"'
        for source, fault in ((f"{size}; {weight}; {digits}", ""), (f"{size}; {weight}", "does not contain"),
                              (f'{size}; {weight}; `q.css:2` "font-variant-numeric: normal"', "which is not in q.css"),
                              (f"{size}; {weight}; {digits}; the plan", "does not contain")):
            with self.subTest(source=source):
                faults = self.faults((value, source))
                self.assertEqual(faults, []) if not fault else self.assertIn(fault, " ".join(faults))
        rows = ((value, f"V2; {weight}; {digits}"), ("`22px`", size))
        self.assertEqual(self.faults(*rows), [])

    def test_a_row_may_cite_a_row_that_cites_a_row(self):
        end = ("24px", 'brief: "The heading is 24px"')
        self.assertEqual(self.faults(("24px", "V2"), ("24px", "V3"), end), [])
        for loop in ((("24px", "V2"), ("24px", "V1")), (("24px", "V1"),), (("24px", "V2"), ("24px", "V3"))):
            with self.subTest(loop=loop):
                self.assertIn("which is no row with a source of its own", " ".join(self.faults(*loop)))

    def test_one_line_for_several_rows_counts_for_each(self):
        found = values.results("- V1, V2 and `V3` — pass — `a.css:1` — `x: 1px`\n- V4 — fail — 2px\n"
                               "- V5, V6, V7 — as in the last check: V5 pass (`a.css:2`); V6 fail (3px); V7 stays\n- V8, V9 are fine\n")
        self.assertEqual({v: result for v, (result, _) in found.items()},
                         {"V1": "pass", "V2": "pass", "V3": "pass", "V4": "fail", "V5": "pass", "V6": "fail"})
        self.assertIn("a.css:2", found["V5"][1])
        self.assertNotIn("3px", found["V5"][1])

    def test_a_place_is_named_by_its_file_or_by_the_component_it_uses(self):
        for name, text in (("src/app/orders/page.tsx", "import styles from './order.module.css'\nimport { Dialog } from '@/ui/Dialog'"),
                           ("src/app/orders/order.module.css", ".a { margin: 0 }"),
                           ("src/booking/CheckoutForm.tsx", "import { Field } from '../ui/Field'\nplaces an order, a ticket and its type"),
                           ("src/booking/Checkout.module.css", ".a { margin: 0 }"),
                           ("src/ui/Field.tsx", 'import styles from "./Field.module.css"'), ("src/ui/Field.module.css", ".f { margin: 0 }"),
                           ("src/ui/Dialog.tsx", "export const Dialog = 1")):
            (self.top / name).parent.mkdir(parents=True, exist_ok=True)
            (self.top / name).write_text(text)
        row = ["V1", "refusal (checkout; order page; ticket type)", "space above", "all", "none", "D1"]
        left = lambda proof: values.places_left(row, f"- V1 — pass — {proof}", {}, self.top, [])  # noqa: E731
        order, kind = "V1b (order page)", "V1c (ticket type)"
        for proof, gone in (("`src/ui/Field.module.css:1` — `margin: 0`", [order]),  # the checkout uses it, and names the ticket's type
                            ("`src/ui/Field.module.css:1`, `src/app/orders/order.module.css:1` — `margin: 0`", []),
                            ("`src/app/orders/order.module.css:1` — `margin: 0`", ["V1a (checkout)", kind]),
                            ("`src/ui/Dialog.tsx:1` — `1`", ["V1a (checkout)", kind]),
                            ("measured", ["V1a (checkout)", order, kind])):
            with self.subTest(proof=proof):
                self.assertEqual(left(proof), gone)

    def test_everything_else_needs_no_source_and_no_page(self):
        rest = ["V9", "everything else", "spacing", "all", "none beyond the rows above", "the plan"]
        self.assertEqual(values.source_faults([rest], BRIEF, set(), self.top), [])
        # nothing at one element needs a word why (module 40), a value of its own a source
        self.assertEqual(values.source_faults([["V9", "link", *rest[2:]]], BRIEF, set(), self.top), [])
        for value, source in (("none", "—"), ("none", "none"), ("8px", "the plan")):
            self.assertIn("has no source", values.source_faults([["V9", "link", "spacing", "all", value, source]], BRIEF, set(), self.top)[0])
        given = values.results("- V9 — pass — measured")
        for got, confirmed in (("8px", set()), ("0px", {"V9"})):
            measured = {"V9": {1440: {"of": ["a", "padding-top"], "value": got}}}
            self.assertEqual(values.page_faults([rest], given, measured)[:2], ([], confirmed))

    def test_a_token_is_its_value(self):
        (self.top / "tokens.css").write_text(":root { --space-6: 24px; --gap: var(--space-6); --ink: #111; /* --old: 1px; */ }\n.dark { --ink: #eee; }\n")
        known = values.tokens(self.top)
        self.assertEqual(known, {"--space-6": "24px", "--gap": "var(--space-6)"})
        for value, comes_to in (("`--space-6`", "`24px`"), ("var(--gap, 4px)", "24px"), ("`--ink`", "`--ink`"), ("--space-60", "--space-60")):
            self.assertEqual(values.resolved(value, known), comes_to)
        given = values.results("- V1 — pass — measured")
        for value, got, confirmed in (("`--space-6`", "24px", {"V1"}), ("`--space-6`", "16px", set()), ("`--ink`", "#111111", set())):
            with self.subTest(value=value, got=got):  # another number may be another element: the code has to show the token
                measured = {"V1": {1440: {"of": ["h1", "margin-bottom"], "value": got}}}
                row = ["V1", "title", "space below", "all", value, "D1"]
                self.assertEqual(values.page_faults([row], given, measured, known)[:2], ([], confirmed))

    def test_a_place_is_named_by_its_code_or_a_word_of_its_own(self):
        row = ["V5", "refusal (lesson window; send page left out list; card lines)", "colour", "all", "red", "D1"]
        for body, left in (("- V5 — pass — V5a 16px; V5b not checked — accepted (D2); V5c 16px", []),
                           ("- V5 — pass — `a.css:2` (send page); the window measured; none inside a card", []),
                           ("- V5 — pass — measured on the page, the left one in the list", ["V5a", "V5b", "V5c"]),
                           ("- V5 — pass — `src/send/window.css:2` — `.card { color: red }`", ["V5a", "V5b", "V5c"]),  # a file is no place
                           ("- V5 — pass — the refusal of the window and the card", ["V5b"])):
            with self.subTest(body=body):
                self.assertEqual([name.split()[0] for name in values.places_left(row, body, {})], left)

    def test_a_shortened_quote_stands_or_is_told_to_be_shortened(self):
        (self.top / "t.css").write_text(".table td { padding: 12px 16px; border: 0; }\n")
        for quote in (".table td { padding: 12px 16px; … }", ".table td { padding: 12px 16px; ... }"):
            self.assertEqual(self.proofs(f"- V1 — pass — `t.css:1` — `{quote}` = 12px 16px", "12px 16px"), "")
        self.assertIn("a quote shortened with `…`", self.proofs("- V1 — pass — `t.css:1` — `.table td { padding: 9px; … }` = 9px", "9px"))
        self.assertIn("a quote shortened with `…`", self.proofs("- V1 — pass — `t.css:1` — `.table td { … }` = 12px", "12px"))  # a bare selector

    def test_an_answer_older_than_the_fix_is_told_apart(self):
        rows, given = [["V1", "h", "size", "all", "24px 8px", "D1"]], values.results("- V1 — pass — measured")
        self.assertIn("did not answer since the coder's last change", values.proof_faults(rows, given, self.top, {"V1"}, measured={})[0])
        there = {"V1": {1440: {"value": "24px"}}}
        self.assertIn("only when it is one value", values.proof_faults(rows, given, self.top, {"V1"}, measured=there)[0])


if __name__ == "__main__":
    unittest.main()
