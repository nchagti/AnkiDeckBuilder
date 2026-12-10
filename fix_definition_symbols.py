#!/usr/bin/env python3
r"""
fix_definition_symbols.py

Fixes lexicon symbols on word endings in the definitions of Anagram notes.

Anagram decks built with "Show lexicon symbols" before this fix gave word
endings in a definition's inflection list the symbol of an unrelated word:
"-ING" got the "#" of ING (a Collins-only word), so [v -ED, -ING#, -S] looked
as if the -ING form were Collins-only. This script reads notes exported from
Anki as plain text and gives each ending the symbol of the full word it forms
(EMBROIL + -ING = EMBROILING), as new decks now do. Only the definition text
changes. Import the output back into Anki to update the same notes in place,
keeping their review history.

Use the same lexicon .db file the deck was built from.

Requirements: no extra packages needed

Usage:
    # Windows:
    python fix_definition_symbols.py --notes "path\to\exported notes.txt" --db "path\to\CSW24.db"

    # macOS / Linux:
    python3 fix_definition_symbols.py --notes "path/to/exported notes.txt" --db "path/to/CSW24.db"

Writes "<notes name>_fixed.txt" next to the input unless --out is given.
"""

import argparse
import html
import re
import sqlite3
from pathlib import Path

# One entry row on the back of an Anagram card: the word column, then (in the
# same row) the definition column. Attributes are quoted with ' or, inside a
# quoted export field, with "".
_Q = r"(?:'|\"\")"
ROW_RE = re.compile(
    rf"(class={_Q}col anagram{_Q}>)([^<]*)"
    rf"(</div>(?:(?!entry-row).)*?class={_Q}col definition{_Q}>)([^<]*)(</div>)",
    re.S,
)
BRACKET_RE = re.compile(r"\[[^\]]*\]")


def load_symbols(db_path):
    with sqlite3.connect(f"file:{Path(db_path).as_posix()}?mode=ro", uri=True) as conn:
        rows = conn.execute(
            "SELECT word, lexicon_symbols FROM words "
            "WHERE lexicon_symbols IS NOT NULL AND lexicon_symbols != ''"
        ).fetchall()
    return {word: syms.strip() for word, syms in rows}


def make_fixer(lookup):
    # Any symbol character in the lexicon, as it appears in HTML-escaped text.
    sym_chars = sorted({html.escape(ch) for syms in lookup.values() for ch in syms},
                       key=len, reverse=True)
    sym_re = "(?:" + "|".join(re.escape(ch) for ch in sym_chars) + ")*" if sym_chars else ""
    suffix_re = re.compile(rf"(?<!\w)-([A-Z]+){sym_re}")
    stats = {"rows_changed": 0}

    def fix_definition(headword, definition):
        def suffix(match):
            return "-" + match.group(1) + html.escape(lookup.get(headword + match.group(1), ""))

        def bracket(match):
            return suffix_re.sub(suffix, match.group(0))

        return BRACKET_RE.sub(bracket, definition)

    def fix_row(match):
        open_word, word_text, middle, definition, close = match.groups()
        headword = re.sub(r"[^A-Z]", "", html.unescape(word_text))
        fixed = fix_definition(headword, definition)
        if fixed != definition:
            stats["rows_changed"] += 1
        return open_word + word_text + middle + fixed + close

    return fix_row, stats


def main():
    parser = argparse.ArgumentParser(
        description="Fix lexicon symbols on word endings in exported Anagram notes.")
    parser.add_argument("--notes", required=True, help="Notes exported from Anki as plain text (.txt)")
    parser.add_argument("--db", required=True, help="Lexicon .db file the deck was built from")
    parser.add_argument("--out", help="Output file (default: <notes name>_fixed.txt)")
    args = parser.parse_args()

    notes_path = Path(args.notes)
    out_path = Path(args.out) if args.out else notes_path.with_name(notes_path.stem + "_fixed.txt")

    lookup = load_symbols(args.db)
    if not lookup:
        raise SystemExit("No lexicon symbols found in the .db file; nothing to fix.")

    with open(notes_path, encoding="utf-8", newline="") as f:
        text = f.read()

    fix_row, stats = make_fixer(lookup)
    fixed_text, rows = ROW_RE.subn(fix_row, text)
    if rows == 0:
        raise SystemExit("No Anagram card definitions found. Export with "
                         "'Include HTML and media references' checked.")

    with open(out_path, "w", encoding="utf-8", newline="") as f:
        f.write(fixed_text)

    print(f"Checked {rows} words; fixed endings in {stats['rows_changed']} definitions.")
    print(f"Saved: {out_path}")
    print("Import it in Anki with File > Import and 'Existing notes' set to 'Update'.")


if __name__ == "__main__":
    main()
