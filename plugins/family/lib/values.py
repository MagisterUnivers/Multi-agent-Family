# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The Values table (module 31): every visual value of a task, where it comes from, and the tester's result for it.

A row is [id, element, property, at, value, source]. The functions return faults as text; the CLI rejects.
"""
import re
from pathlib import Path

COLUMNS = ("#", "Element", "Property", "At", "Value", "Source")
VISUAL_FILES = (".css", ".scss", ".sass", ".less", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html")
UNCHANGED = "unchanged"
SOURCES = '`AC1: "…"`, `brief: "…"`, `figma 12:34: "…"`, a file in backticks, `D1` or `V1`'
QUOTED = re.compile(r"""^(?:(brief|AC\d+)|figma\s+(?:node-id=)?(I?\d[\d:;-]*\d))\s*:?\s*["\u201c\u00ab'](.+)["\u201d\u00bb']$""", re.I)
CONFLICT = re.compile(r"\s*;\s*conflict:\s*", re.I)
FILE = re.compile(r"^`([^`]+?)(?::\d+(?:-\d+)?)?`$")
RESULT = re.compile(r"^\s*[-*]\s*[*`]*(V\d+)[*`]*\s*[—–:-]+\s*[*_`]*(pass|fail|not checked)\b[*_`]*(.*)$", re.I | re.M)


def flat(text: str) -> str:
    """Text as quotes are compared: one space, no markdown marks or table bars, lower case."""
    return " ".join(re.sub(r"[*_`|\\]", " ", text).split()).casefold()


def code(text: str) -> str:
    """Code as quotes of it are compared: braces and semicolons do not count."""
    return flat(re.sub(r"[{};]", " ", text))


def stands(quote: str, text: str) -> bool:
    """Whether the file has the quoted code. A quote shortened with … stands when its pieces do, in their order and
    in one block (module 32)."""
    if code(quote) in code(text):
        return True
    pieces = [re.escape(piece) for part in re.split(r"…|\.{3}", quote) if (piece := code(part))]
    # code() drops the braces; here a closing one stays, so the pieces cannot come from two rules
    kept = flat(re.sub(r"[{;]", " ", text))
    return len(pieces) > 1 and re.search(r"[^}]{0,400}?".join(pieces), kept) is not None


def says(value: str, text: str) -> bool:
    """Whether text states the value: every number and hex colour of it, or its words when it has none."""
    value, text = flat(re.split(r"\s\(", value)[0]), flat(text)  # `16px (--space-4)` is 16px; `var(--space-4)` is whole
    numbers = re.compile(r"#[0-9a-f]{3,8}\b|\d*\.?\d+")
    wanted = numbers.findall(value)
    if wanted:
        return set(wanted) <= set(numbers.findall(text))
    return value in ("none", "") or value in text


def bare(value: str, quote: str) -> bool:
    """Whether a quote is the value alone: `16px` stands somewhere in most tickets, and proves nothing about a spacing."""
    left = re.sub(r"#[0-9a-f]{3,8}\b|[\d.]+[a-z%]*", " ", flat(quote).replace(flat(value), " "))
    return not re.search(r"[^\W\d_]{2,}", left)


def widths(at: str) -> list:
    return [w.strip().removesuffix("px").strip() for w in at.casefold().split(",") if w.strip()]


def source_fault(value: str, source: str, rows: dict, brief: str, decisions: set, top: Path) -> str:
    """Why the source does not prove the value; '' when it does."""
    quoted, file = QUOTED.match(source), FILE.match(source)
    if quoted:
        where, _, quote = quoted.groups()
        if where and flat(quote) not in flat(brief):
            return f"quotes '{quote[:60]}', which is not in brief.md"
        if where and where.upper().startswith("AC") and not re.search(rf"^\s*-\s*{where}\b", brief, re.M | re.I):
            return f"cites {where}, which brief.md does not list"
        if bare(value, quote):
            return f"quotes only the value ('{quote[:60]}'): quote the words that say what it belongs to as well"
        return "" if says(value, quote) else f"says '{value}', but its quote '{quote[:60]}' does not"
    if file:
        path = top / file.group(1)
        if not path.is_file():
            return f"cites {file.group(1)}, which does not exist"
        return "" if says(value, path.read_text(errors="replace")) else f"says '{value}', which {file.group(1)} does not contain"
    if re.fullmatch(r"D\d+", source):
        return "" if source in decisions else f"cites {source}, which brief.md's Decisions does not list"
    if re.fullmatch(r"V\d+", source):
        other = rows.get(source)
        if other is None or re.fullmatch(r"V\d+", other[5]):
            return f"cites {source}, which is no row with a source of its own"
        return "" if flat(other[4]) == flat(value) else f"cites {source}, whose value is '{other[4]}', not '{value}'"
    return (f"has no source the family can check ({SOURCES}). A value no source has is the human's: "
            f"report needs-human and ask, with your proposal")


def source_faults(table: list, brief: str, decisions: set, top: Path) -> list:
    faults, rows = [], {}
    for row in table:
        if len(row) != len(COLUMNS) or not re.fullmatch(r"V\d+", row[0]) or not all(row[1:5]):
            faults.append(f"the Values row '{' | '.join(row)[:80]}' is not `| V1 | element | property | at | value | source |` "
                          f"(no | inside a cell)")
        elif row[0] in rows:
            faults.append(f"Values has {row[0]} twice")
        else:
            rows[row[0]] = row
    for v, (_, _, _, _, value, source) in rows.items():
        if flat(value) == UNCHANGED:
            continue
        for n, part in enumerate(CONFLICT.split(source)):
            # a conflict quotes another value: only the quote itself is checked there
            fault = source_fault("none" if n else value, part.strip(), rows, brief, decisions, top)
            if fault:
                faults.append(f"{v} {fault}")
    return faults


def coverage_faults(table: list) -> list:
    """An element without its spacing, or a property without a width the table uses."""
    used = list(dict.fromkeys(w for row in table for w in widths(row[3]) if w != "all"))
    elements, names = {}, {}  # one element may be written `Heading` and `heading`
    for row in table:
        elements.setdefault(names.setdefault(flat(row[1]), row[1]), {}).setdefault(flat(row[2]), set()).update(widths(row[3]))
    faults = []
    for element, properties in elements.items():
        missing = [p for p in ("space above", "space below") if p not in properties] if "spacing" not in properties else []
        if missing:
            faults.append(f"Values has no {' and no '.join(missing)} for {element}: add the row (`none` when there is "
                          f"none), or `spacing | all | unchanged` when the task leaves it as it is")
        for name, at in properties.items():
            gaps = [] if "all" in at else [w for w in used if w not in at]
            if gaps:
                faults.append(f"Values has no {name} of {element} at {', '.join(gaps)}")
    return faults


def conflicts(table: list) -> list:
    return [f"{row[0]} ({row[1]}, {row[2]}): {row[4]} from {row[5]}" for row in table if CONFLICT.search(row[5])]


def page_agrees(value: str, got: str):
    """Whether a measured value is the table's; None when the two cannot be compared (a token's name, a keyword)."""
    value, got = flat(re.split(r"\s\(", value)[0]), flat(got)
    if re.fullmatch(r"#[0-9a-f]{3}|#[0-9a-f]{6}|#[0-9a-f]{8}", value) and got.startswith("#"):
        return got == (value if len(value) > 4 else "#" + "".join(2 * c for c in value[1:]))
    number = re.compile(r"(-?\d*\.?\d+)(px)?")
    wanted, found = number.fullmatch("0px" if value == "none" else value), number.fullmatch(got)
    if not wanted or not found or (wanted.group(2) != found.group(2) and float(wanted.group(1)) != 0):
        return None
    return abs(float(wanted.group(1)) - float(found.group(1))) <= (0.5 if found.group(2) else 0.01)


def on_the_page(row: list, at: dict) -> tuple:
    """(confirmed, what contradicts it): a row against its measurements {width: {"value": …}}. Confirmed: the page
    has the value at every width the row names, or at the one measured when it names none."""
    named = [int(w) for w in widths(row[3]) if w.isdigit()]
    agreed, against = set(), []
    for width, measured in sorted(at.items()):
        if named and width not in named:
            continue
        agrees = page_agrees(row[4], measured.get("value") or "")
        if agrees:
            agreed.add(width)
        elif agrees is False:
            against.append(f"{measured['value']} at {width}")
    return bool(agreed) and set(named) <= agreed and not against, ", ".join(against)


def page_faults(table: list, given: dict, measured: dict) -> tuple:
    """(faults, the rows the page confirms): a pass the page contradicts, or a "measured" nobody measured."""
    faults, confirmed = [], set()
    for row in table:
        result, rest = given.get(row[0], ("", ""))
        ok, against = on_the_page(row, measured.get(row[0]) or {})
        if result == "pass" and against:
            faults.append(f"{row[0]} passes, but the page has {against} and the table says {row[4]}")
        elif result == "pass" and ok:
            confirmed.add(row[0])
        elif result == "pass" and re.search(r"\bmeasured\b", rest) and not re.search(r"\bnot measured\b", rest):
            faults.append(f"{row[0]} says measured, but no measurement of it at {row[3]} confirms {row[4]}: measure it, or "
                          f"prove it from the code")
    return faults, confirmed


def results(body: str) -> dict:
    """{V1: (result, the rest of the line)} of the test report's Values; the first line wins."""
    found = {}
    for v, result, rest in RESULT.findall(body):
        found.setdefault(v.upper(), (result.lower(), rest))
    return found


def proof_faults(table: list, given: dict, top: Path) -> list:
    """The passes that do not show where in the code the value is."""
    faults = []
    for row in table:
        result, rest = given.get(row[0], ("", ""))
        if result == "not checked" and not re.search(r"\w", rest):
            faults.append(f"{row[0]} is not checked without a reason")
        if result != "pass":
            continue
        files, quotes = {}, []
        for mark in re.findall(r"`([^`]+)`", rest):
            name = re.sub(r":\d+(-\d+)?$", "", mark)
            if (top / name).is_file():
                files[name] = (top / name).read_text(errors="replace")
                rest = rest.replace(f"`{mark}`", " ")  # a line number is no value
            else:
                quotes.append(mark)
        # a rule and its token are often quoted together, with words of the tester's between: one quote that is
        # there is the proof, but a bare selector is none when a declaration is quoted too
        tokens = [q for q in quotes if q.lstrip().startswith("--")]  # often declared in another file than its use
        used = [q for q in quotes if q not in tokens]
        quotes = [q for q in used if re.search(r"[:(]|-\[?\w*\d", q)] or (
            [q for q in used if not re.match(r"\s*[.#<&]", q)] + tokens if tokens else used)
        if not files or not quotes:
            faults.append(f"{row[0]} passes without its proof: `<file>:<line>` — `<the code there>` = {row[4]}")
        elif not any(stands(q, text) for q in quotes for text in files.values()):
            faults.append(f"{row[0]} quotes `{quotes[0][:60]}`, which is not in {', '.join(files)}: copy the code word for "
                          f"word from the file you name")
        elif not says(row[4], rest):
            faults.append(f"{row[0]} passes, but its line does not say {row[4]}: write what the code comes to")
    return faults
