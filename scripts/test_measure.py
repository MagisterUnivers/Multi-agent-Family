#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Unit tests for plugins/family/lib/measure.py and the page rules of lib/values.py (module 24).
Run: python3 scripts/test_measure.py
"""
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "plugins" / "family" / "lib"))

import measure  # noqa: E402
import values  # noqa: E402

ANSWER = {"measured": {"V1": {"of": ["h1", "font-size"], "value": "28px", "matches": 1}}, "width": 375, "path": "/"}


class MeasureTest(unittest.TestCase):
    def test_a_call_is_an_id_a_selector_and_what(self):
        for text, width in (('measure({"V1": [".hero h1", "font-size"], "U2": ["h1", "gap below", "h2 > a[href*=\\"x\\"]"]}, 375)', 375),
                            ('measure({"V1": ["h1", "--space-4"]});', 0), ('measure({"U1": ["body", "overflow"]})', 0)):
            with self.subTest(text=text):
                self.assertEqual(measure.parse(text)[1], width)

    def test_anything_else_is_refused(self):
        for text, words in (("fetch('/api')", "the only JavaScript"), ("", "the only JavaScript"),
                            ('measure({"V1": ["h1", "color"]}); fetch("/x")', "the only JavaScript"),
                            ('measure({"V1": ["h1", "color"]}, alert(1))', "the only JavaScript"),
                            ('measure({"V1": [alert(1), "color"]})', "not JSON"), ("measure({})", "1 to 60"),
                            ('measure({"X1": ["h1", "color"]})', "no row id"), ('measure({"V1": "h1"})', "not a list"),
                            ('measure({"V1": ["h1", "gap below"]})', "two selectors"),
                            ('measure({"V1": ["h1", "color", "h2"]})', "two selectors"),
                            ('measure({"V1": ["h1"]})', "two selectors"),
                            ('measure({"V1": ["h1", "color)"]})', "no CSS property")):
            with self.subTest(text=text), self.assertRaisesRegex(ValueError, words):
                measure.parse(text)

    def test_the_script_itself_is_a_call_too(self):
        for call in ('measure({"V1": ["h1", "color"], "U2": ["h1", "gap below", "h1 + p"]}, 375)', 'measure({"V1": ["é > p", "color"]})'):
            with self.subTest(call=call):
                code = measure.script(call)
                self.assertEqual(measure.parse(code), measure.parse(call))
                self.assertEqual(measure.script(code), code)

    def test_a_copy_escaped_once_too_often_is_read(self):
        # lab-13: a tester on haiku doubled the backslashes of the script, and measured nothing in a whole round
        self.assertNotIn("\\", measure.SCRIPT)
        code = measure.script('measure({"V1": ["a[href*=\\"x\\"]", "color"], "V2": ["é", "color"]}, 375)')
        self.assertIn("é", code)
        for copy in (code.replace("\\", "\\\\"), json.dumps(code)[1:-1], code + "\n", "\n" + json.dumps(code, ensure_ascii=False)[1:-1]):
            with self.subTest(copy=copy[:60]):
                self.assertNotEqual(copy, code)
                self.assertEqual(measure.script(copy), code)
        for changed in (json.dumps(code + "; fetch('/x')")[1:-1], json.dumps(json.dumps(code)[1:-1])[1:-1],
                        json.dumps(code.replace("8000", "9000"))[1:-1]):
            with self.subTest(changed=changed[-60:]), self.assertRaises(ValueError):
                measure.parse(changed)

    def test_the_script_runs_on_this_machine_only(self):
        # the pattern has no backslash, so it is the same in Python
        pattern = re.search(r"if \(!/(.+?)/\.test\(location", measure.SCRIPT).group(1)
        for host, local in (("localhost", True), ("127.0.0.1", True), ("[::1]", True), ("shop.localhost", True),
                            ("127a0b0c1", False), ("localhost.evil.com", False), ("evil.com", False), ("xlocalhost", False)):
            with self.subTest(host=host):
                self.assertEqual(re.search(pattern, host) is not None, local)

    def test_a_script_that_is_not_ours_is_refused(self):
        code = measure.script('measure({"V1": ["h1", "color"]}, 375)')
        for changed in (code + "; fetch('/x')", "fetch('/x'); " + code, code.replace("measured = {}", "measured = {}, x = fetch('/x')"),
                        code.replace("8000", "9000"), code.replace(", 375)", ", fetch('/x'))"), code.replace("375)", "375)(1)"),
                        code.replace('["h1", "color"]', '[alert(1), "color"]')):
            with self.subTest(changed=changed[:60]), self.assertRaises(ValueError):
                self.assertNotEqual(changed, code)
                measure.parse(changed)

    def test_the_testers_words_stay_data(self):
        hostile = 'h1"], "x": alert(1)}) `${alert(1)}` </script> \u2028 ROWS, WIDTH'
        code = measure.script("measure(" + json.dumps({"V1": [hostile, "color"]}) + ", 1440)")
        before, after = measure.SCRIPT.rsplit("ROWS, WIDTH", 1)
        self.assertTrue(code.startswith(before) and code.endswith(", 1440" + after))
        self.assertEqual(json.loads(code[len(before):-len(", 1440" + after)]), {"V1": [hostile, "color"]})

    def test_the_answer_is_found_in_any_shape(self):
        text = json.dumps(ANSWER)
        for response in (json.dumps(ANSWER, indent=2), text, text + "\n\nTab Context:\n- tab 1", [{"type": "text", "text": text}, {"type": "text", "text": "Tab"}],
                         {"content": [{"type": "text", "text": text}]}, json.dumps({"result": text})):
            with self.subTest(response=response):
                self.assertEqual(measure.answer(response), ANSWER)
        for response in ("family: not a page of this machine", None, {"a": 1}, "{broken", '{"measured": 1}'):
            self.assertEqual(measure.answer(response), {})

    def test_the_page_answers_with_an_object(self):
        # the browser tool cuts a text at 1,000 characters, about nine rows, and the record was lost (MODULE-24)
        self.assertIn("return {measured, width: at, path: location.pathname};", measure.SCRIPT)
        self.assertNotIn("JSON.stringify", measure.SCRIPT)

    def test_the_hook_is_wired_to_the_browsers_javascript(self):
        plugin = Path(measure.__file__).resolve().parents[1]
        hooks = json.loads((plugin / "hooks/hooks.json").read_text())["hooks"]["PostToolUse"]
        wired = [h["hooks"][0]["command"] for h in hooks if h["matcher"] == f"mcp__claude-in-chrome__{measure.TOOL}"]
        self.assertEqual([c.rsplit("/", 1)[1] for c in wired], ['measure_hook.py"'])
        self.assertTrue((plugin / "hooks/measure_hook.py").is_file())

    def test_the_last_measurement_wins_and_an_old_one_is_gone(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            self.assertEqual(measure.recorded(folder), {})
            measure.record(folder, ANSWER)
            measure.record(folder, {**ANSWER, "measured": {"V1": {"value": "40px"}}})
            with open(folder / measure.RECORD, "a") as out:
                out.write("not json\n" + json.dumps({"at": "2999", "width": 375, "measured": {"evil": {}, "V2": 1}}) + "\n")
            self.assertEqual(measure.recorded(folder)["V1"][375]["value"], "40px")
            self.assertEqual(measure.said(measure.recorded(folder)), "V1 40px at 375")
            self.assertEqual(measure.recorded(folder, "2999-01-01T00:00:00Z"), {})


class PageTest(unittest.TestCase):
    def test_a_value_and_the_pages(self):
        for value, got, agrees in (("16px", "16px", True), ("16px", "16.4px", True), ("16px", "24px", False), ("none", "0px", True),
                                   ("none", "8px", False), ("0", "0px", True), ("16px (--space-4)", "16px", True), ("600", "600", True),
                                   ("600", "400", False), ("1.5", "24px", None), ("#1A1A1A", "#1a1a1a", True), ("#fff", "#ffffff", True),
                                   ("#fff", "#000000", False), ("var(--space-4)", "16px", None), ("Semi Bold", "600", None),
                                   ("16px 24px", "16px", None), ("16px", "", None), ("-8px", "-8px", True)):
            with self.subTest(value=value, got=got):
                self.assertIs(values.page_agrees(value, got), agrees)

    def faults(self, line, measured, at="all"):
        rows = [["V1", "heading", "space below", at, "24px", "D1"]]
        given = values.results(line)
        wrong, confirmed, claimed = values.page_faults(rows, given, {"V1": {w: {"value": v} for w, v in measured.items()}} if measured else {})
        # `measured` that the page did not confirm is refused with the rows without proof (module 33)
        return wrong + (values.proof_faults(rows, given, Path("/nowhere"), claimed) if claimed else []), confirmed

    def test_the_page_has_the_last_word(self):
        self.assertIn("the page has 16px at 1440 and the table says 24px",
                      self.faults("- V1 — pass — `a.css:2` — `margin: 24px` = 24px", {1440: "16px"})[0][0])
        self.assertEqual(self.faults("- V1 — fail — measured 16px", {1440: "16px"}), ([], set()))
        self.assertEqual(self.faults("- V1 — pass — measured", {1440: "24px"}), ([], {"V1"}))

    def test_measured_needs_a_measurement(self):
        self.assertIn("This is missing for V1", self.faults("- V1 — pass — measured 24px at 1440", {})[0][0])
        self.assertEqual(self.faults("- V1 — pass — not measured, `a.css:2` says 24px", {})[0], [])

    def test_every_width_of_the_row_counts(self):
        self.assertEqual(self.faults("- V1 — pass — measured", {375: "24px", 1440: "24px"}, "375, 1440px"), ([], {"V1"}))
        self.assertIn("at every width the row names", self.faults("- V1 — pass — measured", {1440: "24px"}, "375, 1440")[0][0])
        self.assertEqual(self.faults("- V1 — pass — x", {768: "8px"}, "375"), ([], set()))  # another width says nothing

    def places(self, **measured):
        rows = [["V1", "each label", "space below", "all", "24px", "D1"]]
        return values.page_faults(rows, values.results("- V1 — pass — measured"), {
            name: {1440: {"value": v} if v else {"error": "no visible x"}} for name, v in measured.items()})

    def test_every_place_of_a_row_counts(self):
        self.assertEqual(self.places(V1a="24px", V1b="24px")[:2], ([], {"V1"}))
        self.assertIn("the page has 16px at 1440 (V1b) and", self.places(V1a="24px", V1b="16px")[0][0])
        self.assertEqual(self.places(V1a="24px", V1b="")[1], set())  # a place the page did not find
        self.assertEqual(self.places(V1="", V1a="24px")[1], {"V1"})  # the row itself was a wrong selector, its place is there
        self.assertEqual(self.places(V10="24px")[1], set())

    def test_an_error_never_replaces_a_value(self):
        with tempfile.TemporaryDirectory() as folder:
            folder = Path(folder)
            for answer in ({"value": "24px"}, {"error": "no visible .x"}):
                measure.record(folder, {**ANSWER, "measured": {"V1a": answer}})
            self.assertEqual(measure.said(measure.recorded(folder)), "V1a 24px at 375")
            measure.record(folder, {**ANSWER, "measured": {"V1a": {"value": "16px"}}})
            self.assertEqual(measure.said(measure.recorded(folder)), "V1a 16px at 375")


if __name__ == "__main__":
    unittest.main()
