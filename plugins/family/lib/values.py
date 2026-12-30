# Copyright (c) 2026 Andrii Shaposhnikov (MagisterUnivers). All rights reserved.
# Use requires his written permission; see LICENSE.
"""The Values table (module 31): every visual value of a task, where it comes from, and the tester's result for it.

A row is [id, element, property, at, value, source]. The functions return faults as text; the CLI rejects.
"""
import posixpath
import re
import subprocess
from pathlib import Path, PurePosixPath

COLUMNS = ("#", "Element", "Property", "At", "Value", "Source")
VISUAL_FILES = (".css", ".scss", ".sass", ".less", ".tsx", ".jsx", ".vue", ".svelte", ".astro", ".html")
UNCHANGED = "unchanged"
SOURCES = '`AC1: "…"`, `brief: "…"`, `figma 12:34: "…"`, a file in backticks (a quote of it may follow), `D1` or `V1`; several with `; ` between them'
NODES = r"figma\s+(?:node-id=)?(I?\d[\d:;-]*\d(?:(?:,|\s+and)\s+(?:figma\s+)?I?\d[\d:;-]*\d)*)"
QUOTED = re.compile(rf"""^(?:(brief|AC\d+|D\d+)|{NODES})\s*:?\s*["\u201c\u00ab'](.+)["\u201d\u00bb']$""", re.I)
SEEN = re.compile(rf"^{NODES}\b\s*:?\s*(.+)$", re.I)  # an absence has no text to quote: "first child, no padding"
# A source cell is cut at `; ` outside its quotes and code marks; CSS inside a quote keeps its semicolons.
CLAUSE = re.compile(r'''(?:\\"|"(?:\\"|[^"])*"|\u201c[^\u201d]*\u201d|`[^`]*`|;(?!\s)|[^;])+''')
NUMBER = re.compile(r"#[0-9a-f]{3,8}\b|\d*\.?\d+")
WORD = re.compile(r"[^\W\d_]+(?:-[^\W\d_]+)*")
SAME_WORD = {"centred": "center", "centered": "center", "centre": "center", "stretches": "stretch", "stretched": "stretch",
             "kept": "keep", "keeps": "keep", "stays": "keep"}
FILLER = {"items", "item", "aligned", "align", "the", "to", "on", "both", "axes", "and", "of", "in", "vertically", "horizontally"}
AXES = {"vertically", "horizontally"}  # a tester's `centred horizontally` is no proof of `centred vertically`
CONFLICT = re.compile(r"\s*;\s*conflict:\s*", re.I)
FILE = re.compile(r"^`([^`]+?)(?::\d+(?:-\d+)?)?`$")
FILE_QUOTED = re.compile(r"""^`([^`]+?)(?::\d+(?:-\d+)?)?`\s*[:—–-]?\s*(?:["\u201c\u00ab'](.+)["\u201d\u00bb']|`(.+)`)$""")  # module 36
ROW = re.compile(r"(?<![#\w.-])V\d+\b", re.I)  # another row named in a value: `V36`, `none beyond V1`
PAGE_TEXT = re.compile(r'''"[^"]*"|\u201c[^\u201d]*\u201d|\u00ab[^\u00bb]*\u00bb''')  # a text the user reads is no value
AMOUNT_SHOWN = re.compile(r"(#[0-9a-f]{3,8}\b)|(\d*\.?\d+)(px|rem|em|%|ms|vh|vw|deg|fr|pt)?", re.I)
CAPITALS = re.compile(r"(?<![\w#-])[A-Z][A-Z0-9_]+(?![\w-])")  # a constant's name: `PRIMARY LARGE`
SHORTENED = re.compile(r"…|\.{3}")
DECLARATION = re.compile(r"[\w-]+\s*:\s+\S")  # `margin: 0`, `variant: CtaVariant.PRIMARY`
# a quote that says a value, not only where it is: `{…}`, `calc(…)`, `mt-4`, `margin:1`, a declaration
VALUED = re.compile(r"[{(]|-\[?\w*\d|:\s*-?\.?[\d#]|[\w-]+\s*:\s+\S")
# what a tester measured, never code of the file: `button[type='submit']`, `form > button`, `li:nth-child(2)`
MEASURED_ON = re.compile(r"(?<!-)\[[\w-]+\s*[*^$~|]?=|\s[>+~]\s|:(?:nth-[a-z-]+|not|has|is|where)\(")
LINES = r"(?::\d+(?:-\d+)?(?:,\s*:?\d+(?:-\d+)?)*)"  # `:12`, `:12-14`, `:166, 249, 255`
FILE_NAME = re.compile(r"[\w@()\[\]./+-]+\.[A-Za-z]\w{0,5}")
# D4: "a" and "b": two quotes of one source
BETWEEN_QUOTES = re.compile(r"""["\u201d\u00bb]\s*(?:and|und|и|\+|,|&)\s*["\u201c\u00ab]""")
BETWEEN_CODE = re.compile(BETWEEN_QUOTES.pattern + r"|`\s*(?:and|\+|,|&)\s*`")
# `everything else`, or with the elements the row names before it: `field error and everything else`
REST = re.compile(r"(.+(,|\band)\s+)?((everything|anything|all) else|(the )?rest|(all )?(the )?other elements)")
RESULT = re.compile(r"^\s*[-*]\s*[*`]*(V\d+[a-z]?)[*`]*\s*[—–:-]+\s*[*_`]*(pass|fail|not checked)\b[*_`]*(.*)$", re.I | re.M)


def flat(text: str) -> str:
    """Text as quotes are compared: one space, none before a comma, no markdown marks or table bars, lower case."""
    return re.sub(r" ,", ",", " ".join(re.sub(r"[*_`|\\]", " ", text).split())).casefold()


def code(text: str) -> str:
    """Code as quotes of it are compared: braces and semicolons do not count."""
    return flat(re.sub(r"[{};]", " ", text))


def stands(quote: str, text: str) -> bool:
    """Whether the file has the quoted code. A quote shortened with … stands when its pieces do, in their order and
    in one block (module 32); one piece is enough when it has a declaration: `.a { color: red; … }` (module 39)."""
    if code(quote) in code(text):
        return True
    parts_ = SHORTENED.split(quote)
    pieces = [re.escape(piece) for part in parts_ if (piece := code(part))]
    if len(pieces) == 1 < len(parts_):
        return DECLARATION.search(quote) is not None and code("".join(parts_)) in code(text)
    # code() drops the braces; here a closing one stays, so the pieces cannot come from two rules
    kept = flat(re.sub(r"[{;]", " ", text))
    return len(pieces) > 1 and re.search(r"[^}]{0,400}?".join(pieces), kept) is not None


def in_one_line(quote: str, text: str) -> bool:
    """Whether a quote of pasted CSS stands in one line of the text with declarations left out between its own. Each
    declaration, and the layer's name before the first, stands there word for word and in order; the name may have a
    line of its own above the CSS."""
    pieces = [p for p in re.split(r";\s+", quote) if flat(p)]
    if pieces and pieces[0].count(": ") > 1:
        pieces[:1] = pieces[0].split(": ", 1)
    pattern = ".*?".join(rf"(?<!\w){re.escape(flat(p).rstrip(';'))}(?!\w)" for p in pieces)
    lines = re.sub(r":[ \t]*\n(?=\S)", ": ", text).splitlines()
    return len(pieces) > 1 and any(re.search(pattern, flat(line)) for line in lines)


def alone(value: str) -> str:
    """The value without its note: `16px (--space-4)` is 16px; `var(--space-4)` is whole."""
    return flat(re.split(r"\s\(", value)[0])


def stays(value: str) -> bool:
    """Whether the task leaves the value alone: `unchanged`, `unchanged (section padding)`; `unchanged, 24px on the phone`
    is a value, `unchanged; adds to V3` is not."""
    return (re.split(r"[;,(]", flat(value))[0].strip() == UNCHANGED
            and not re.search(r"#[0-9a-f]{3,8}\b|(?<![\w.])\.?\d", alone(value)))


def the_rest(row: list) -> bool:
    """Whether a row answers for the spacing of every element without one of its own (module 34)."""
    return REST.fullmatch(alone(row[1])) is not None and alone(row[2]) == "spacing" and nothing(row[4])


def nothing(value: str) -> bool:
    """`none`, `none beyond the card's padding`, `none beyond V1`: nothing to find in a source."""
    said = ROW.sub(" ", alone(value))
    return re.match(r"(none\b|$)", said) is not None and not NUMBER.search(said)


def says(value: str, text: str) -> bool:
    """Whether text states the value: every number and hex colour of it, or its words when it has none."""
    value, text = alone(value), flat(text)
    wanted = NUMBER.findall(value)
    if wanted:
        return set(wanted) <= set(NUMBER.findall(text))
    return value in text


def tells(value: str, quote: str) -> bool:
    """Whether a quote states the value, in any order and in the words a person uses for CSS: `column, centred` for
    `flex-direction: column; align-items: center`. A name such as `border-accent` must stand there whole."""
    if says(value, quote) or NUMBER.search(alone(value)):
        return says(value, quote)
    said = {SAME_WORD.get(w, w) for word in WORD.findall(flat(quote)) for w in (word, *word.split("-"))}
    if re.search(r"display:\s*flex", flat(quote)) and "column" not in said:
        said.add("row")
    wanted = {SAME_WORD.get(w, w) for w in WORD.findall(alone(value))} - FILLER
    return bool(wanted) and wanted <= said


def six(colour: str) -> str:
    colour = colour.casefold()
    return "#" + "".join(2 * c for c in colour[1:]) if len(colour) == 4 else colour


def asked(value: str, rows=None) -> tuple:
    """(amounts, names) a tester's line has to say of a value (module 35): its numbers and colours, and the names the code
    has to carry, which are what the row writes in backticks or in capitals. What it says in plain words is the planner's
    description, a text in quotes is the page's, and a row it names (`V36`) is that row's value."""
    head = re.split(r"\s\(", value)[0]
    other = (rows or {}).get(head.strip(" `*").upper()) if ROW.fullmatch(head.strip(" `*")) else None
    if other:  # a row that names a row that names a row: each one is asked once
        return asked(other[4], {k: row for k, row in rows.items() if row is not other})
    head = PAGE_TEXT.sub(" ", ROW.sub(" ", head))
    names, text = [], []
    for n, piece in enumerate(head.split("`")):
        if n % 2 == 0 or DECLARATION.search(piece) or re.search(r"[;(]", piece):  # pasted CSS is compared by its amounts
            text.append(piece)
            continue
        for word in (w.strip(",;.") for w in piece.split()):  # `body-sm, text-error`
            if word:
                (text if AMOUNT_SHOWN.fullmatch(word) else names).append(word)
    text = " ".join(text)
    amounts = {}
    for colour, number, unit in AMOUNT_SHOWN.findall(text):
        key = six(colour) if colour else number
        if unit or key not in amounts:
            amounts[key] = colour or number + unit
    return amounts, list(dict.fromkeys(names + CAPITALS.findall(text)))


TOKEN = re.compile(r"var\(\s*(--[\w-]+)\s*(?:,[^()]*)?\)|(?<![\w-])(--[\w-]+)")


def tokens(top: Path) -> dict:
    """{--space-6: 24px} of the project's stylesheets (module 39). One with two values, a theme's, is left out."""
    found = {}
    for name in project_files(top):
        if name.lower().endswith((".css", ".scss", ".sass", ".less")) and (top / name).is_file():
            text = re.sub(r"/\*.*?\*/", " ", (top / name).read_text(errors="replace"), flags=re.S)
            for token, value in re.findall(r"(?<![\w-])(--[\w-]+)\s*:\s*([^;{}]+)", text):
                found.setdefault(token, set()).add(" ".join(value.split()))
    return {token: next(iter(said)) for token, said in found.items() if len(said) == 1}


def resolved(value: str, known: dict) -> str:
    """The value with its tokens as what they come to; as it is when one of them is not known."""
    text = value
    for _ in range(5):  # a token may name another
        names = {a or b for a, b in TOKEN.findall(text)}
        if not names:
            return text
        if not names <= set(known):
            break
        text = TOKEN.sub(lambda m: known[m.group(1) or m.group(2)], text)
    return value


def has_name(name: str, text: str) -> bool:
    return re.search(rf"(?<![a-z0-9]){re.escape(flat(name))}(?![a-z0-9])", flat(text)) is not None


def unsaid(value: str, line: str, rows=None) -> list:
    """What of a value a tester's line does not say, as the table writes it: an amount, a name, or an axis whose opposite
    the line has (`centred horizontally` is no proof of `centred vertically`)."""
    amounts, names = asked(value, rows)
    said = flat(line)
    there = {six(n) if n.startswith("#") else n for n in NUMBER.findall(said)}
    gone = [shown for key, shown in amounts.items() if key not in there]
    gone += [name for name in names if not has_name(name, line)]
    words = {SAME_WORD.get(w, w) for word in WORD.findall(said) for w in (word, *word.split("-"))}
    wanted = set(WORD.findall(flat(PAGE_TEXT.sub(" ", re.split(r"\s\(", value)[0]))))
    return gone + [axis for axis in sorted(AXES & wanted) if axis not in words and (AXES - {axis}) & words]


def same(value: str, other: str) -> bool:
    """Whether two cells hold one value: `24px (V54)`, `24px to the button` and `24px` do."""
    amounts = [set(re.findall(r"#[0-9a-f]{3,8}\b|\d*\.?\d+(?:%|[a-z]+)?", alone(cell))) for cell in (value, other)]
    return alone(value) == alone(other) or bool(amounts[0]) and amounts[0] == amounts[1]


def within(value: str, other: str) -> bool:
    """Whether a cell has the value among others: `--space-3` of `--space-3 --space-4` (module 39)."""
    (amounts, names), (more, others) = asked(value), asked(other)
    return bool(amounts or names) and set(amounts.values()) <= set(more.values()) and set(names) <= set(others)


def bare(value: str, quote: str) -> bool:
    """Whether a quote is the value alone: `16px` stands somewhere in most tickets, and proves nothing about a spacing.
    A declaration (`align-self: stretch`) names its property, so it is never bare."""
    if re.search(r"[a-z][\w-]*\s*:\s*\S", flat(quote)):
        return False
    left = re.sub(r"#[0-9a-f]{3,8}\b|[\d.]+[a-z%]*", " ", flat(quote).replace(flat(value), " "))
    return not re.search(r"[^\W\d_]{2,}", left)


def widths(at: str) -> list:
    return [w.strip().removesuffix("px").strip() for w in at.casefold().split(",") if w.strip()]


def source_fault(value: str, source: str, rows: dict, brief: str, decisions: set, top: Path) -> str:
    """Why the cell does not prove the value; '' when it does. One of its sources is enough, or all of them together
    (module 40), but none may be false, and none may give another number: that is a conflict, and the row has to say so."""
    clauses = [without_remark(c.strip()) for c in CLAUSE.findall(source) if c.strip()] or [""]
    found = [clause_fault(value, clause, rows, brief, decisions, top) for clause in clauses]
    false = [fault for fault in found if re.search(r"which is not in |does not exist|does not list|is no row", fault)]
    for clause, fault in zip(clauses, found):
        if "" in found and "but its quote" in fault and NUMBER.search(QUOTED.match(clause).group(3)):
            false.append(f"{fault}: when two sources differ, the first wins and the other follows `; conflict: `")
    if false:
        return false[0]
    if "" in found or len(clauses) > 1 and together(value, clauses, rows, top):
        return ""
    return next((fault for fault in found if not fault.startswith("has no source")), found[0])


def together(value: str, clauses: list, rows: dict, top: Path) -> bool:
    """Whether the sources of a row give its value between them, each one a part of it: `22px`, `600`, `tabular-nums` from
    three lines of the project's code (module 40)."""
    amounts, names = asked(value, rows)
    left = {*amounts, *names}
    for clause in clauses:
        quoted, file = QUOTED.match(clause), FILE.match(clause) or FILE_QUOTED.match(clause)
        if quoted:
            text = quoted.group(3)
        elif file:
            text = next((q for q in file.groups()[1:] if q), "") or (top / file.group(1)).read_text(errors="replace")
        elif clause in rows:
            there = asked(rows[clause][4], rows)
            text = " ".join([*there[0].values(), *there[1]])
        else:
            return False
        numbers = {six(n) if n.startswith("#") else n for n in NUMBER.findall(flat(text))}
        gives = {key for key in amounts if key in numbers} | {name for name in names if has_name(name, text)}
        if not gives:
            return False
        left -= gives
    return bool(amounts or names) and not left


def grounded(v: str, rows: dict, seen=()) -> bool:
    """Whether a row has a source that is no row, itself or at the end of the rows it cites."""
    if v not in rows or v in seen:
        return False
    cited = [without_remark(c.strip()) for c in CLAUSE.findall(CONFLICT.split(rows[v][5])[0]) if c.strip()]
    return any(grounded(c, rows, (*seen, v)) if re.fullmatch(r"V\d+", c) else True for c in cited)


def a_source(text: str) -> bool:
    """Whether the text has the form of a source, whatever it proves. An absence seen in Figma is any words, so it says nothing here."""
    return any(form.match(text) for form in (QUOTED, FILE, FILE_QUOTED)) or re.fullmatch(r"[DV]\d+", text) is not None


def without_remark(clause: str) -> str:
    """`D18: "below them 24px" (the row above gives the rest)` is its source: what follows one in brackets or behind a
    dash is the planner's remark (module 38). `brief (AC11: "…")` is `AC11: "…"`."""
    clause = re.sub(r"^brief\s*\(((?:AC|D)\d+\s*:.+)\)$", r"\1", clause, flags=re.I)
    if a_source(clause):
        return clause
    heads = (clause[:cut.start()] for cut in re.finditer(r"\s+(?=\(|[—–-]\s)", clause))
    return next((head for head in heads if a_source(head)), clause)


def clause_fault(value: str, source: str, rows: dict, brief: str, decisions: set, top: Path) -> str:
    quoted, file, seen = QUOTED.match(source), FILE.match(source) or FILE_QUOTED.match(source), SEEN.match(source)
    if quoted:
        where, _, quote = quoted.groups()
        quote = quote.replace('\\"', '"')
        apart = BETWEEN_QUOTES.split(quote)
        if where and len(apart) > 1 and all(flat(q) in flat(brief) or stands(q, brief) for q in apart):
            wanted = set(NUMBER.findall(alone(value)))
            if lone := next((q for q in apart if wanted & set(NUMBER.findall(flat(q))) and bare(value, q)), ""):
                return f"quotes only the value ('{lone[:60]}'): quote the words that say what it belongs to as well"
            quote = " ".join(apart)
        elif where and flat(quote) not in flat(brief) and not stands(quote, brief) and not in_one_line(quote, brief):
            return f"quotes '{quote[:60]}', which is not in brief.md (mark words you leave out with …)"
        if where and where.upper().startswith("D"):
            return "" if where.upper() in decisions else f"cites {where}, which brief.md's Decisions does not list"
        if where and where.upper().startswith("AC") and not re.search(rf"^\s*-\s*{where}\b", brief, re.M | re.I):
            return f"cites {where}, which brief.md does not list"
        if nothing(value):
            return ""
        if bare(value, quote):
            return f"quotes only the value ('{quote[:60]}'): quote the words that say what it belongs to as well"
        return "" if tells(value, quote) else f"says '{value}', but its quote '{quote[:60]}' does not"
    if seen and nothing(value) and len(WORD.findall(seen.group(2))) > 2:
        return ""
    if file:
        path = top / file.group(1)
        if not path.is_file():
            return f"cites {file.group(1)}, which does not exist"
        text, words = path.read_text(errors="replace"), next((q for q in file.groups()[1:] if q), "")
        quotes = [words] if not words or stands(words, text) else BETWEEN_CODE.split(words)
        if false := next((q for q in quotes if q and not stands(q, text)), ""):
            return f"quotes '{false[:60]}', which is not in {file.group(1)}"
        if nothing(value) or tells(value, words) or says(value, text):
            return ""
        # the project's own code says it in its own words: only the numbers, colours and names are looked for (module 39)
        amounts, names = asked(value, rows)
        there = {six(n) if n.startswith("#") else n for n in NUMBER.findall(flat(text))}
        gone = [shown for key, shown in amounts.items() if key not in there]
        gone += [name for name in names if not has_name(name, text) and PurePosixPath(name).name != path.name]
        if gone or not (amounts or names or words):
            return (f"says '{value}', which {file.group(1)} does not contain"
                    + (f" ({', '.join(gone)})" if gone else ": quote the code that says it"))
        return ""
    if re.fullmatch(r"D\d+", source):
        return "" if source in decisions else f"cites {source}, which brief.md's Decisions does not list"
    if re.fullmatch(r"V\d+", source):
        other = rows.get(source)
        if other is None or not grounded(source, rows):
            return f"cites {source}, which is no row with a source of its own, nor one that leads to such a row"
        return "" if same(value, other[4]) or within(value, other[4]) else f"cites {source}, whose value is '{other[4]}', not '{value}'"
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
        if stays(value) or the_rest(rows[v]):  # the planner's own word that nothing is added: no source has it (module 39)
            continue
        for n, part in enumerate(CONFLICT.split(source)):
            # a conflict quotes another value: only the quote itself is checked there
            fault = source_fault("none" if n else value, part.strip(), rows, brief, decisions, top)
            if fault.startswith("has no source") and not n and nothing(value) and len(WORD.findall(part)) > 1:
                continue  # nothing is there, and the planner says why in words (module 40)
            if fault:
                faults.append(f"{v} {fault}")
    return faults


def properties_of(name: str) -> list:
    """The properties a cell names: `space above and below` is two, `padding (all sides)` is `padding`."""
    name = flat(name)
    if re.search(r"\b(space|margin)\b", name):
        sides = [side for side, words in (("space above", r"\b(above|top)\b"), ("space below", r"\b(below|bottom)\b"))
                 if re.search(words, name)]
        if sides:
            return sides + ([alone(name)] if "padding" in name else [])
    return [alone(name)]


def parts(name: str) -> set:
    return set(re.split(r",\s*(?:and\s+)?|\s+and\s+", name))


JOINED = re.compile(r"^(\s*[-*]\s*)((?:[*`]*V\d+[a-z]?[*`]*\s*(?:,|and|&|\+)\s*)+[*`]*V\d+[a-z]?[*`]*)\s*[—–:-]+\s*(.*)$", re.I)
ONE_OF_THEM = r"\b{}\b\W{{0,4}}(pass|fail|not checked)\b(.*?)(?=\bV\d+[a-z]?\W{{0,4}}(?:pass|fail|not checked)\b|$)"


def result_lines(body: str) -> list:
    """[(id, result, the rest of the line)] of the test report's Values. A line for several rows is one for each: `- V19, V21
    — pass — …`, or with each result in it: `- V19, V21 — as before: V19 pass (…); V21 pass (…)` (module 40)."""
    lines = []
    for line in body.splitlines():
        joined = JOINED.match(line)
        ids = re.findall(r"V\d+[a-z]?", joined.group(2), re.I) if joined else []
        if ids and not re.match(r"[*_`]*(pass|fail|not checked)\b", joined.group(3), re.I):
            own = {v: re.search(ONE_OF_THEM.format(v), joined.group(3), re.I) for v in ids}
            lines += [f"- {v} — {said.group(1)}{said.group(2)}" for v, said in own.items() if said]
        else:
            lines += [f"- {v} — {joined.group(3)}" for v in ids] or [line]
    return RESULT.findall("\n".join(lines))


PLACES = re.compile(r"\s*\(([^()]*;[^()]*)\)\s*$")


def places(row: list) -> dict:
    """{V19a: "card", V19b: "order page"} of a row whose element names its places: `refusal reason (card; order page)`
    (module 38); {} of any other."""
    listed = PLACES.search(row[1])
    names = [name.strip() for name in listed.group(1).split(";") if name.strip()] if listed else []
    return {f"{row[0]}{chr(ord('a') + n)}": name for n, name in enumerate(names[:26])} if len(names) > 1 else {}


# words that many a line has and that name no place: `measured on the page`, `the left padding`
NO_PLACE = {"page", "pages", "list", "row", "rows", "line", "lines", "text", "table", "block", "element", "side", "left", "right", "top",
            "bottom", "out", "and", "the", "of", "in", "on", "at", "a", "an", "with", "for", "all", "same", "both"}


def single_words(text: str) -> set:
    return {part for word in WORD.findall(flat(text)) for part in (word, *word.split("-"))}


# words of a component's kind, which many files have: `PinForm` is a place by `Pin`
NO_PLACE_OF_A_FILE = NO_PLACE | {"form", "field", "card", "button", "dialog", "label", "title", "name", "component", "module", "index",
                                 "src", "app", "lib", "ui", "styles", "global", "globals", "common", "shared"}
CODE_FILES = (".tsx", ".jsx", ".ts", ".js", ".vue", ".svelte", ".astro")
MODULE = re.compile(r"""(?:from|import|require\(|import\()\s*["']([^"']+)["']""")


def path_words(name: str) -> set:
    """The words of a file's path or of code, `src/app/shows/[id]/SeatPicker.tsx`: seat, picker, show, shows, …"""
    words = {w.casefold() for w in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])", name)}
    return words | {w[:-1] for w in words if w.endswith("s")}


def users(cited: set, top: Path, known: list) -> set:
    """The files cited and every file of the project that uses one of them, itself or through another (module 40)."""
    if not known:
        known.extend(project_files(top))
    code = [f for f in known if f.endswith(CODE_FILES) and (top / f).is_file()]
    uses = {}
    for name in code:
        for at in MODULE.findall((top / name).read_text(errors="replace")):
            whole = posixpath.normpath(posixpath.join(posixpath.dirname(name), at)) if at.startswith(".") else re.sub(r"^[@~]?/", "", at)
            uses.setdefault(name, []).append((at.startswith("."), whole))
    found, new = set(cited), set(cited)
    while new:
        stems = {s for f in new for s in (f, f.rsplit(".", 1)[0], re.sub(r"/index\.\w+$", "", f))}
        new = {name for name, all_ in uses.items() if name not in found and any(
            whole in stems or not near and "/" in whole and any(s.endswith("/" + whole) for s in stems) for near, whole in all_)}
        found |= new
    return found


def places_left(row: list, body: str, measured: dict, top=None, known=None) -> list:
    """The places of a row that nothing speaks for: no line and no measurement `V19b`, and in the row's own lines neither
    `V19b`, nor its name, nor a word that only this place has (module 39). With `top` (module 40) a cited file speaks too: its path
    has that word, or the path of a file that uses it; or a file that uses it names the place in its code (`ticket type`), which
    says nothing of a page: the checkout's code speaks of the order as well."""
    lines = [(v.upper(), rest) for v, _, rest in result_lines(body)]
    own = " ".join(rest for v, rest in lines if row_of(v) == row[0].upper())
    seen = {v for v, _ in lines} | {name.upper() for name in (*by_place(measured, row[0]), *re.findall(r"\bV\d+[a-z]\b", own, re.I))}
    said, words = flat(own), single_words(re.sub(r"`[^`]*`", " ", own))  # a file's name counts below, by its path
    names, left, known = places(row), [], known if known is not None else []
    for name, place in names.items():
        others = single_words(" ".join(p for n, p in names.items() if n != name))
        own_words = single_words(place) - others - NO_PLACE
        if name.upper() not in seen and flat(place) not in said and not (own_words - single_words(PLACES.sub("", row[1]))) & words:
            left.append((name, place, own_words - NO_PLACE_OF_A_FILE))
    if left and top and (cited := set(marks(own, top, known)[0])):
        used = users(cited, top, known)
        paths = {word for f in used for word in path_words(f)}
        code_ = [path_words(re.sub(r"[./]", " ", (top / f).read_text(errors="replace"))) for f in used if f.endswith(CODE_FILES)]
        left = [(name, place, own_words) for name, place, own_words in left if not own_words & paths and (
            "page" in single_words(place) or not any(single_words(place) <= said_there for said_there in code_))]
    return [f"{name} ({place})" for name, place, _ in left]


def coverage_faults(table: list) -> list:
    """An element without its spacing, or a property without a width the table uses."""
    used = list(dict.fromkeys(w for row in table for w in widths(row[3]) if w != "all"))
    elements, names, left = {}, {}, {}  # one element may be written `Heading` and `heading`
    for row in table:
        element = PLACES.sub("", row[1])  # a row may name the places of an element, another row the element alone
        element = names.setdefault(flat(element), element)
        for name in properties_of(row[2]):
            elements.setdefault(element, {}).setdefault(name, set()).update(widths(row[3]))
        gone = flat(row[2]) == "presence" and nothing(row[4])
        left[element] = (left.get(element, (False, True))[0] or gone, left.get(element, (False, True))[1] and stays(row[4]))
    faults, without = [], {}
    covered = any(the_rest(row) for row in table)
    for element, properties in elements.items():
        # an element that is not there, or that the task leaves alone, has no spacing to say
        missing = [p for p in ("space above", "space below") if p not in properties]
        if missing and not ("spacing" in properties or any(left[element]) or covered):
            without.setdefault(" and no ".join(missing), []).append(element)
        for name, at in properties.items():
            # `direction and alignment` at one width is in `direction, alignment and width` at the other
            gaps = [] if "all" in at else [w for w in used if w not in at and not parts(name) <= {
                part for other, there in properties.items() if {w, "all"} & there for part in parts(other)}]
            if gaps:
                faults.append(f"Values has no {name} of {element} at {', '.join(gaps)}")
    if without:
        gone = "; no ".join(f"{missing} for {', '.join(names)}" for missing, names in without.items())
        faults.insert(0, f"Values has no {gone}: add the row, or one row for both: `spacing | all | none`, or `unchanged` when "
                         f"the task leaves it as it is. Elements whose space the other rows already give (inside a row with its "
                         f"gap, a box with its padding) take one row together: `everything else | spacing | all | none beyond the "
                         f"rows above`")
    return faults


def conflicts(table: list) -> list:
    return [f"{row[0]} ({row[1]}, {row[2]}): {row[4]} from {row[5]}" for row in table if CONFLICT.search(row[5])]


DISTANCE = re.compile(r"(gap|inset) \w+")  # measured between two elements: borders, padding and centring count in it
AMOUNT = re.compile(r"(-?\d*\.?\d+)(px)?")
DRAWN = re.compile(r"background(-color)?|(border|outline)(-(top|right|bottom|left))?|box-shadow")
COLOUR = re.compile(r"#[0-9a-f]{3}|#[0-9a-f]{6}|#[0-9a-f]{8}")


def page_form(text: str) -> str:
    """A value as the page and the table are compared: colours as six-digit hex, what draws nothing as `none`."""
    text = re.sub(r"rgb\((\d+), (\d+), (\d+)\)", lambda m: "#%02x%02x%02x" % tuple(min(int(n), 255) for n in m.groups()), flat(text))
    text = re.sub(r"#([0-9a-f]{3})(?![0-9a-f])", lambda m: "#" + "".join(2 * c for c in m.group(1)), text)
    return "none" if re.fullmatch(r"none|normal|transparent|#[0-9a-f]{6}00|rgba\(0, 0, 0, 0\)|0px none( .*)?", text) else text


def measurable(value: str) -> bool:
    """Whether the page can answer for the value: one number, one colour, or nothing at all."""
    value = page_form(alone(value))
    return nothing(value) or bool(AMOUNT.fullmatch(value) or COLOUR.fullmatch(value))


def page_agrees(value: str, got: str, what: str = ""):
    """Whether a measured value is the table's, `what` being the property measured; None when that says neither yes nor
    no: a name, one part of a row with several values, a distance that has a border or a padding in it."""
    value, got = page_form(alone(value).removeprefix(f"{what}:").strip()), page_form(got)
    if nothing(value):
        value = "none"
    if got and value == f"{what}-{got}":
        return True  # the class `cursor-pointer`
    if not got or value == got:
        return bool(got) or None
    if COLOUR.fullmatch(value) and COLOUR.fullmatch(got):
        return False
    if "none" in (value, got) and DRAWN.fullmatch(what) and (value == "none" or NUMBER.search(value)):
        return False  # something is drawn where the table has nothing, or the other way round
    if " " in value and NUMBER.sub("#", value) == NUMBER.sub("#", got) and set(re.findall(r"#\w+", value)) != set(re.findall(r"#\w+", got)):
        return False  # one shape, another colour
    if " " in value and re.sub(r"[\d.]+", "0", value) == re.sub(r"[\d.]+", "0", got):
        return all(abs(float(a) - float(b)) <= 0.5 for a, b in zip(re.findall(r"\d*\.?\d+", value), re.findall(r"\d*\.?\d+", got)))
    if " " in got and got in value and set(NUMBER.findall(value)) == set(NUMBER.findall(got)):
        return True  # `right border of the column, 1px solid #1188cc`
    wanted, found = AMOUNT.fullmatch("0px" if value == "none" else value), AMOUNT.fullmatch(got)
    if not wanted or not found or (wanted.group(2) != found.group(2) and float(wanted.group(1)) != 0):
        return None
    more = float(found.group(1)) - float(wanted.group(1))
    if abs(more) <= (0.5 if found.group(2) else 0.01):
        return True
    return None if DISTANCE.fullmatch(what) and more > 0 and (value == "none" or more <= 2) else False


def on_the_page(row: list, at: dict, known=None) -> tuple:
    """(confirmed, what contradicts it): a row against its measurements {width: {"value": …}}. Confirmed: the page
    has the value at every width the row names, or at the one measured when it names none. `known`: the
    project's tokens. A token's value confirms a row and never contradicts it: what was measured may be another element, and
    then the code has to show the token (module 39)."""
    wanted = resolved(row[4], known or {})
    named = [int(w) for w in widths(row[3]) if w.isdigit()]
    agreed, against = set(), []
    for width, measured in sorted(at.items()):
        if named and width not in named:
            continue
        got, what = measured.get("value") or "", (measured.get("of") or ["", ""])[1]
        agrees = page_agrees(wanted, got, what) or page_agrees(row[4], got, what)
        if agrees:
            agreed.add(width)
        elif agrees is False:
            against.append(f"{measured['value']} at {width}")
    return bool(agreed) and set(named) <= agreed and not against, ", ".join(against)


def row_of(name: str) -> str:
    """The row an id belongs to: `V5` of `V5`, and of `V5b`, one of its places (module 37)."""
    return re.sub(r"(?<=\d)[a-z]$", "", name, flags=re.I).upper()


def by_place(measured: dict, row: str) -> dict:
    """{id: {width: measurement}} of a row: its own id and those of its places that the page gave a value for."""
    return {name: at for name, at in measured.items() if row_of(name) == row.upper() and any("value" in m for m in at.values())}


def page_faults(table: list, given: dict, measured: dict, known=None) -> tuple:
    """(faults, the rows the page confirms, the rows that only say so): a pass the page contradicts is a fault. A row with
    several places is confirmed when each one measured is. `everything else` is no one element: the page may confirm it, never
    contradict it (module 39)."""
    faults, confirmed, claimed = [], set(), set()
    for row in table:
        result, rest = given.get(row[0], ("", ""))
        places = {name: on_the_page(row, at, known) for name, at in sorted(by_place(measured, row[0]).items())}
        unseen = [name for name in measured if name != row[0] and row_of(name) == row[0] and name not in places]  # only errors
        ok = bool(places) and not unseen and all(agrees for agrees, _ in places.values())
        against = ", ".join(wrong + (f" ({name})" if len(places) > 1 else "") for name, (_, wrong) in places.items() if wrong)
        if result == "pass" and against and not the_rest(row):
            faults.append(f"{row[0]} passes, but the page has {against} and the table says {row[4]}: a fail, unless you measured "
                          f"another element or a distance with a border or padding in it; then measure the property itself "
                          f"(`padding-top`, `margin-top`, `row-gap`) under the same id")
        elif result == "pass" and ok:
            confirmed.add(row[0])
        elif result == "pass" and re.search(r"\bmeasured\b", rest) and not re.search(r"\bnot measured\b", rest):
            claimed.add(row[0])
    return faults, confirmed, claimed


def results(body: str) -> dict:
    """{V1: (result, the rest of the line)} of the test report's Values; the first line of an id wins. The lines of a
    row's places (`V5a`, `V5b`) are one: it fails when one does, and passes when all do (module 37)."""
    lines = {}
    for v, result, rest in result_lines(body):
        lines.setdefault(v.upper(), (result.lower(), rest))
    found = {}
    for v, (result, rest) in lines.items():
        found.setdefault(row_of(v), []).append((result, rest))
    return {v: (next(r for r in ("fail", "not checked", "pass") if r in [result for result, _ in all_]),
                "; ".join(rest for _, rest in all_)) for v, all_ in found.items()}


def project_files(top: Path) -> list:
    """Every file of the project by its path from the top, new ones included: a tester may name one by its name alone."""
    try:
        out = subprocess.run(["git", "-C", str(top), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
                             capture_output=True, text=True, timeout=30)
        if out.returncode == 0:
            return [f for f in out.stdout.split("\0") if f]
    except (OSError, subprocess.SubprocessError):
        pass
    return [p.relative_to(top).as_posix() for p in top.rglob("*")
            if p.is_file() and not {".git", "node_modules"} & set(p.relative_to(top).parts)]


def marks(rest: str, top: Path, known: list) -> tuple:
    """({file: its text}, the code quoted, the line without its files, the names several files have, the code on the lines
    it cites) of a tester's line (module 35). A mark in backticks is a file (`src/a.ts:12`, `a.ts:12-14`, `a.ts:3, 40`; by its name alone when one
    file of the project has it), a line of the file before it (`:57`), what was measured (a selector), or code."""
    files, quotes, unclear, cited_code, last = {}, [], [], [], ""
    for mark in re.findall(r"`([^`]+)`", rest):
        name = re.sub(LINES + "$", "", mark).strip()
        cited = name != mark.strip()
        if not name or (top / name).is_file():
            found = name
        elif FILE_NAME.fullmatch(name):
            if not known:
                known.extend(project_files(top))
            there = [f for f in known if (f == name or f.endswith("/" + name)) and (top / f).is_file()]  # not one just deleted
            found = there[0] if len(there) == 1 else ""
            if len(there) > 1:
                unclear.append(name)
            elif not found and not cited:  # `CtaSize.LARGE` is code; `gone.ts:12` is a file that is not there
                found = None
        else:
            found = None
        if found is None:
            if not MEASURED_ON.search(mark) or "{" in mark or DECLARATION.search(mark):  # a rule with its body is code
                quotes.append(mark)
            continue
        if found:
            files[found] = (top / found).read_text(errors="replace")
        last = found or last
        if cited and last in files:
            cited_code.append(code_at(files[last], mark.strip()[len(name):], last))
        rest = rest.replace(f"`{mark}`", " ")  # a line number is no value
    return files, quotes, rest, unclear, "\n".join(cited_code)


def code_at(text: str, where: str, name: str) -> str:
    """The code on the lines `:12-14, 20` of a file; in a stylesheet with the selector those lines stand under (module 38)."""
    lines, found = text.splitlines(), []
    for first, last in re.findall(r"(\d+)(?:-(\d+))?", where):
        start, end = int(first) - 1, int(last or first)
        if start >= len(lines):
            continue  # the tester's line numbers may be older than the file
        if name.endswith((".css", ".scss", ".sass", ".less")) and "{" not in "".join(lines[start:end]):
            while start > 0 and "{" not in lines[start] and "}" not in lines[start - 1]:
                start -= 1
            while start > 0 and lines[start - 1].rstrip().endswith(","):  # a selector list, one a line
                start -= 1
        found += lines[max(start, 0):end]
    return "\n".join(found)


def in_the_code(name: str, files: dict, top: Path, known: list) -> bool:
    """Whether a name a value asks for is a file of the project that the line cites, or that a file it cites names, as an
    import does (module 37). Any other name has to stand in the line."""
    if not FILE_NAME.fullmatch(name):
        return False
    if not known:
        known.extend(project_files(top))
    there = [f for f in known if f == name or f.endswith("/" + name)]
    return any(f in files for f in there) or bool(there) and any(PurePosixPath(name).name in text for text in files.values())


def proof_faults(table: list, given: dict, top: Path, claimed=(), rows=None, unnamed=None, measured=None) -> list:
    """The passes that do not show where in the code the value is; one fault for all the rows with the same cause.
    `claimed`: the rows that say `measured` and that the page did not confirm whole. `rows`: the whole table by id, for
    a value that names another row. `unnamed`: gets {row: fault} of a proof that stands but for a name the family does not
    find in the line; those are not returned (module 37). `measured`: what the page answered in this round."""
    faults, partly, unproved, known = [], [], [], []
    rows = rows or {row[0].upper(): row for row in table}
    for row in table:
        result, rest = given.get(row[0], ("", ""))
        if result == "not checked" and not re.search(r"\w", rest):
            faults.append(f"{row[0]} is not checked without a reason")
        if result != "pass":
            continue
        if the_rest(row):  # no place in the code to quote: what the tester looked through
            if len(WORD.findall(rest)) < 3:
                faults.append(f"{row[0]} passes without saying where you looked for other spacing")
            continue
        files, quotes, rest, unclear, there = marks(rest, top, known)
        if unclear and not files:
            faults.append(f"{row[0]} names `{unclear[0]}`, and several files of the project are called that: write its path")
            continue
        # a rule and its token are often quoted together, with words of the tester's between: one quote that is
        # there is the proof, but a bare selector is none when a declaration is quoted too
        tokens = [q for q in quotes if q.lstrip().startswith("--")]  # often declared in another file than its use
        used = [q for q in quotes if q not in tokens]
        quotes = [q for q in used if VALUED.search(q)] or (
            [q for q in used if not re.match(r"\s*[.#<&]", q)] + tokens if tokens else used)
        if not files or not quotes:
            (partly if row[0] in claimed else unproved).append(row[0])
        elif not any(stands(q, text) for q in quotes for text in files.values()):
            short = next((q for q in quotes if SHORTENED.search(q)), "")
            faults.append(f"{row[0]} quotes `{(short or quotes[0])[:60]}`, " + (
                f"a quote shortened with `…`, and {', '.join(files)} does not have its parts together: copy the whole code, without `…`"
                if short else f"which is not in {', '.join(files)}: copy the code word for word from the file you name"))
        elif nothing(row[4]):
            if not re.search(r"\b(no|none|without|0(px)?)\b", flat(rest)):
                faults.append(f"{row[0]} passes, but its line does not say {row[4]}: write what the code comes to")
        elif gone := [name for name in unsaid(row[4], rest, rows) if not in_the_code(name, files, top, known)
                      and not (name in asked(row[4], rows)[1] and has_name(name, there))]:
            fault = f"{row[0]} passes, but its line does not say {', '.join(gone)}: write what the code comes to"
            if unnamed is not None and set(gone) <= set(asked(row[4], rows)[1]):
                unnamed[row[0]] = fault
            else:
                faults.append(fault)
    add = "add the code: `measured`, `<file>:<line>` — `<the code there>` = <the value>"
    if old := [v for v in partly if measured is not None and not by_place(measured, v)]:
        faults.append(f"`measured`, but the page did not answer since the coder's last change, and an older answer does not "
                      f"count. Measure again under the row's id, or {add}. This is missing for {', '.join(old)}")
    if partly := [v for v in partly if v not in old]:
        faults.append(f"`measured` alone proves a row only when it is one value (a number, a colour, a token of the stylesheets, a "
                      f"keyword) and the page gave it at every width the row names. Measure what is missing, or {add}. This is "
                      f"missing for {', '.join(partly)}")
    if unproved:
        faults.append(f"a pass without its proof, `<file>:<line>` — `<the code there>` = <the value>: {', '.join(unproved)}")
    return faults
