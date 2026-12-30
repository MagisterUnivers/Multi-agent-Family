#!/usr/bin/env python3
# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""Measuring a page on this machine (module 24).

The tester writes `measure({"V1": [".hero h1", "font-size"]}, 375)`. The write guard checks that form and puts the
script below in its place, or lets that same script through when auto mode asks for it; a hook records what the page
answered; the CLI compares the record with the Values table.
The tester's words never become code: they reach the script as JSON.
In auto mode the tester has to send the script itself, and a model that copies code doubles its backslashes: the script has
none, and a copy with one level of escaping too much is still read (module 40).
"""
import datetime
import json
import re
from pathlib import Path

TOOL = "javascript_tool"
RECORD = "measured.jsonl"  # in the task folder, where no child may write
CALL = re.compile(r"\s*measure\(\s*(\{.*\})\s*(?:,\s*(\d{3,4}|0)\s*)?\)\s*;?\s*", re.DOTALL)
ROW_ID = re.compile(r"[UV]\d+[a-z]?")  # V5a, V5b: the places of one row (module 37)
LETTERS = "abcdefghijklmnopqrstuvwxyz"
CSS_NAME = re.compile(r"-{0,2}[a-z][\w-]*")
# What takes a second element, and what is measured on one.
BETWEEN = ("gap below", "gap right", "inset top", "inset right", "inset bottom", "inset left")
ALONE = ("width", "height", "contrast", "overflow", "focused")
MAX_ROWS = 60
FORM = ('measure({"V1": [".hero h1", "font-size"], "V2": [".hero h1", "gap below", ".hero h2"]}, 1440): each row is an '
        "id (V1, V2, … for its row of the Values table, V5a, V5b, … for the places of one row, U1, U2, … for a check of your own), "
        "the element's "
        "CSS selector and what to measure (a CSS property, " + ", ".join(ALONE) + "; or, with a second "
        "selector, the space between the two: " + ", ".join(BETWEEN) + ", an inset for one inside the other); "
        "the number is the width, left out for the window as it is")

SCRIPT = """await (async (rows, width) => {
  if (!/^(localhost|127[.]0[.]0[.]1|[[]::1]|.+[.]localhost)$/.test(location.hostname)) return "family: not a page of this machine";
  let doc = document, frame;
  if (width && width !== innerWidth) {
    frame = Object.assign(document.createElement("iframe"), {src: location.href});
    frame.style.cssText = `position:fixed;left:-99999px;top:0;border:0;width:${width}px;height:900px`;
    const loaded = new Promise(done => { frame.onload = done; setTimeout(done, 8000); });
    document.body.append(frame);
    await loaded;
    await new Promise(done => setTimeout(done, 1000));
    doc = frame.contentDocument;
    if (!doc || !doc.body || doc.location.href === "about:blank") { frame.remove(); return "family: the page refuses a frame, measure without a width"; }
  }
  const view = doc.defaultView, measured = {};
  const px = n => Math.round(n * 100) / 100 + "px";
  const canvas = document.createElement("canvas").getContext("2d", {willReadFrequently: true});
  const rgba = c => { canvas.clearRect(0, 0, 1, 1); canvas.fillStyle = c; canvas.fillRect(0, 0, 1, 1); return [...canvas.getImageData(0, 0, 1, 1).data]; };
  const hex = c => "#" + rgba(c).slice(0, rgba(c)[3] === 255 ? 3 : 4).map(v => v.toString(16).padStart(2, "0")).join("");
  const light = c => c.slice(0, 3).map(v => (v /= 255) <= 0.03928 ? v / 12.92 : ((v + 0.055) / 1.055) ** 2.4).reduce((sum, v, i) => sum + v * [0.2126, 0.7152, 0.0722][i], 0);
  const seen = s => [...doc.querySelectorAll(s)].filter(e => e.getClientRects().length);
  const contrast = (a, css) => {
    let e = a, back = null;
    while (e && !back) {
      const s = view.getComputedStyle(e), c = rgba(s.backgroundColor);
      if (s.backgroundImage !== "none") return "unknown, over an image";
      if (c[3] === 255) back = c; else if (c[3]) return "unknown, over a see-through colour";
      e = e.parentElement;
    }
    if (rgba(css.color)[3] !== 255) return "unknown, see-through text";
    const [hi, lo] = [light(rgba(css.color)), light(back || [255, 255, 255])].sort((x, y) => y - x);
    return (Math.floor((hi + 0.05) / (lo + 0.05) * 100) / 100).toFixed(2);
  };
  for (const [id, of] of Object.entries(rows)) {
    const [selector, what, other] = of;
    try {
      const all = seen(selector), a = all[0], b = other && seen(other)[0];
      if (!a || (other && !b)) { measured[id] = {of, error: "no visible " + (a ? other : selector)}; continue; }
      const css = view.getComputedStyle(a);
      let r = a.getBoundingClientRect(), o = b && b.getBoundingClientRect();
      // either order of the two is fine: the inner one of an inset, the first one of a gap
      if (b && (what.startsWith("inset") ? a.contains(b) : what === "gap below" ? o.top < r.top : o.left < r.left)) [r, o] = [o, r];
      const kinds = {
        "gap below": () => px(o.top - r.bottom), "gap right": () => px(o.left - r.right),
        "inset top": () => px(r.top - o.top), "inset right": () => px(o.right - r.right),
        "inset bottom": () => px(o.bottom - r.bottom), "inset left": () => px(r.left - o.left),
        width: () => px(r.width), height: () => px(r.height), contrast: () => contrast(a, css),
        overflow: () => px(Math.max(0, doc.documentElement.scrollWidth - doc.documentElement.clientWidth)),
        focused: () => `${a === doc.activeElement}, outline ${css.outline}, shadow ${css.boxShadow}`,
      };
      const raw = css.getPropertyValue(what);
      const value = Object.hasOwn(kinds, what) ? kinds[what]() : /color$|^fill$|^stroke$/.test(what) && raw ? hex(raw) : raw;
      measured[id] = value ? {of, value, matches: all.length} : {of, error: "no property " + what};
    } catch (error) { measured[id] = {of, error: String(error).slice(0, 120)}; }
  }
  const at = view.innerWidth;
  if (frame) frame.remove();
  return {measured, width: at, path: location.pathname};  // an object: the browser tool cuts a text at 1,000 characters
})(ROWS, WIDTH)"""


def read(text: str) -> tuple:
    """(rows, width or 0) of a measure(…) call, or of the script it became, unchecked."""
    before, after = SCRIPT.rsplit("ROWS, WIDTH", 1)
    if text.startswith(before) and text.endswith(after):
        text = f"measure({text[len(before):-len(after)]})"
    call = CALL.fullmatch(text)
    if not call:
        raise ValueError(f"the only JavaScript is {FORM}")
    try:
        return json.loads(call.group(1)), int(call.group(2) or 0)
    except ValueError:
        raise ValueError(f"the rows are not JSON: {FORM}")


def parse(text: str) -> tuple:
    """(rows, width or 0) of a measure(…) call, or of the script it became; ValueError says what is wrong with it. A text
    with one level of escaping too much is read without it, the whole text or its backslashes alone. Such a copy never runs
    as it came: script() writes the family's own text with these rows."""
    text = text.strip()
    try:
        rows, width = read(text)
    except ValueError as wrong:
        for copy in (lambda: text.replace("\\\\", "\\"), lambda: json.loads(f'"{text}"', strict=False).strip()):
            try:
                rows, width = read(copy())
                break
            except ValueError:
                continue
        else:
            raise wrong
    if not rows or len(rows) > MAX_ROWS:
        raise ValueError(f"1 to {MAX_ROWS} rows in one call")
    for name, row in rows.items():
        if not ROW_ID.fullmatch(name):
            raise ValueError(f"'{name[:20]}' is no row id: V1 is a row of the Values table (V1a, V1b: its places), "
                             f"U1 a check of your own")
        if not isinstance(row, list) or not all(isinstance(part, str) and part.strip() for part in row):
            raise ValueError(f"{name} is not a list of texts: {FORM}")
        if len(row) != (3 if len(row) > 1 and row[1] in BETWEEN else 2):
            raise ValueError(f"{name}: {', '.join(BETWEEN)} take two selectors, everything else one")
        if row[1] not in BETWEEN + ALONE and not CSS_NAME.fullmatch(row[1]):
            raise ValueError(f"{name}: '{row[1][:40]}' is no CSS property: {FORM}")
    return rows, width


def script(text: str) -> str:
    """The script that a measure(…) call stands for; the script itself comes back as it is."""
    rows, width = parse(text)
    before, after = SCRIPT.rsplit("ROWS, WIDTH", 1)
    return f"{before}{json.dumps(rows, ensure_ascii=False)}, {width}{after}"


def answer(response) -> dict:
    """What the page answered, out of a tool's response of any shape; {} when it is no measurement."""
    if isinstance(response, dict):
        return next((found for v in response.values() if (found := answer(v))), {})
    if isinstance(response, list):
        return next((found for v in response if (found := answer(v))), {})
    if not isinstance(response, str) or not response.lstrip().startswith("{"):
        return {}
    try:
        found = json.JSONDecoder().raw_decode(response.lstrip())[0]
    except ValueError:
        return {}
    if isinstance(found.get("measured"), dict) and isinstance(found.get("width"), int):
        return found
    return answer({k: v for k, v in found.items() if k != "measured"})


def record(folder: Path, found: dict) -> None:
    at = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    with open(folder / RECORD, "a") as out:
        out.write(json.dumps({"at": at, **{k: found.get(k) for k in ("width", "path", "measured")}}) + "\n")


def recorded(folder: Path, since: str = "") -> dict:
    """{id: {width: {"value" | "error", "of", "matches"}}} measured since then; the last measurement of an id wins, but an
    error never takes the place of a value (module 37)."""
    found = {}
    path = folder / RECORD
    for line in path.read_text().splitlines() if path.is_file() else []:
        try:
            entry = json.loads(line)
            if entry["at"] >= since:
                rows = {name: row for name, row in entry["measured"].items() if ROW_ID.fullmatch(name) and isinstance(row, dict)}
                for name, row in rows.items():
                    at = found.setdefault(name, {})
                    if "value" in row or "value" not in at.get(entry["width"], {}):
                        at[entry["width"]] = row
        except (ValueError, KeyError, TypeError, AttributeError):
            continue
    return found


def said(rows: dict) -> str:
    """The measurements in one line: `V1 40px at 1440, V2 …`."""
    return "; ".join(f"{name} " + ", ".join(f"{row.get('value') or 'error: ' + str(row.get('error'))} at {width}"
                                            for width, row in sorted(at.items()))
                     for name, at in sorted(rows.items(), key=lambda kv: (kv[0][0], int(kv[0].rstrip(LETTERS)[1:]), kv[0])))
