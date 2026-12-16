"""
Brings Anagrams and Definitions decks already in Anki up to date with the
current version of the Anki Deck Builder, and optionally with the definitions
in a (newer) lexicon database, by writing directly to collection.anki2.

Notes are changed in place, so review history, scheduling and tags stay as
they are. Each card keeps the layout it was built with: tile order, which
columns the back shows, inner hooks, lexicon symbols and color-coding are all
read from the cards and styling already in the collection. Anything added to a
definition by hand after the definition text (pictures, usually
<div class="image"><img ...></div>) is carried over to the same word.

Anki must be closed while this runs. Used by both update_anki_decks.py
(command line) and the GUI.
"""

import hashlib
import html
import random
import re
import shutil
import sqlite3
import time
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path

from .anagram_deck_builder import (ANAGRAM_BACK_TEMPLATE, ANAGRAM_FIELDS, BackOfCardOptions,
                                   anagrams_css, build_card_data, build_front_html,
                                   control_buttons, sort_tiles, _back_html_from_data, font_path)
from .anki_css import default_defs_css
from .cardbox_migrator import MigrationError, open_collection
from .defs_deck_builder import (BACK_TEMPLATE as DEFINITIONS_BACK_TEMPLATE, build_answer_html,
                                build_hooks_line, front_template, word_font_path)

FIELD_SEPARATOR = "\x1f"

# Note types are recognized by their fields (Anagrams) or by name/ID (Definitions,
# whose Question/Answer fields are shared with the Leaves note type).
ANAGRAM_REQUIRED_FIELDS = ("Alphagram", "FrontHTML", "Back")
DEFINITIONS_NOTE_TYPE_NAME = "Definitions Model"
DEFINITIONS_NOTE_TYPE_IDS = {1443640762, 1223340762}  # current and earlier Deck Builder versions

# Positions inside Anki's settings for note types, card templates and fields (protobuf messages)
NOTETYPE_CONFIG_SORT_FIELD = 2
NOTETYPE_CONFIG_CSS = 3
TEMPLATE_CONFIG_FRONT = 1
TEMPLATE_CONFIG_BACK = 2
FIELD_CONFIG_FONT_NAME = 3
FIELD_CONFIG_FONT_SIZE = 4
FIELD_CONFIG_ID = 9

ENTRY_TABLE_CLASSES = re.compile(r"class=[\"']entry-table([^\"']*)[\"']")
ENTRY_ROW_START = re.compile(r"<div class=[\"']entry-row[\"']>")
ANAGRAM_CELL = re.compile(r"class=[\"']col anagram[\"']>(.*?)</div>", re.S)
DEFINITION_CELL_START = re.compile(r"class=[\"']col definition[\"']>")
DEFINITION_TEXT = re.compile(r"class=[\"']col definition[\"']>([^<]*)")
TILE_LETTER = re.compile(r"class=[\"']letter[\"']>([A-Z?])</span>")
# In a definition, a word in capitals (or a suffix like -S) is otherwise only
# followed by a space or punctuation; any other mark there is a lexicon symbol.
SYMBOL_AFTER_WORD = re.compile(r"(?:[A-Z]{2,}|-[A-Z]+)[^\w\s,.;:'\"()\[\]/-]")
BUTTONS_START = '<div class="controls">'
BUTTONS_END = "</script>"


class UpdateError(MigrationError):
    """A problem the user has to fix (wrong file, Anki open, ...)."""


@dataclass
class UpdateSummary:
    dry_run: bool
    used_lexicon: bool = False             # False: definitions and backs were kept as they are
    anagram_notes: int = 0
    anagram_notes_updated: int = 0
    definitions_changed: int = 0          # Anagrams cards with at least one new definition
    pictures_kept: int = 0
    definitions_notes: int = 0
    definitions_notes_updated: int = 0
    fields_added: list = field(default_factory=list)      # (note type name, [field names])
    settings_changed: list = field(default_factory=list)  # descriptions of styling/template changes
    skipped: list = field(default_factory=list)           # notes or pictures left as they were, with why
    backup_path: str | None = None

    @property
    def needs_full_sync(self):
        return bool(self.fields_added)


# ── Anki's settings blobs (protobuf) ─────────────────────────────────────────
# Note type, card template and field settings are small protobuf messages. Only
# a few entries (CSS, templates, sort field) need changing, so the messages are
# read entry by entry, those entries replaced, and everything else copied as is.

def _read_varint(data, position):
    value, shift = 0, 0
    while True:
        byte = data[position]
        position += 1
        value |= (byte & 0x7F) << shift
        if byte < 0x80:
            return value, position
        shift += 7


def _encode_varint(value):
    encoded = bytearray()
    while True:
        byte = value & 0x7F
        value >>= 7
        if value:
            encoded.append(byte | 0x80)
        else:
            encoded.append(byte)
            return bytes(encoded)


def _protobuf_entries(message):
    """[(entry number, wire type, value bytes or int, raw bytes of the whole entry)]"""
    entries, position = [], 0
    while position < len(message):
        start = position
        key, position = _read_varint(message, position)
        entry_number, wire_type = key >> 3, key & 7
        if wire_type == 0:
            value, position = _read_varint(message, position)
        elif wire_type == 1:
            value, position = message[position:position + 8], position + 8
        elif wire_type == 2:
            length, position = _read_varint(message, position)
            value, position = message[position:position + length], position + length
        elif wire_type == 5:
            value, position = message[position:position + 4], position + 4
        else:
            raise UpdateError("Couldn't read the note type settings in this collection.")
        entries.append((entry_number, wire_type, value, message[start:position]))
    return entries


def _encode_text_entry(entry_number, text):
    text_bytes = text.encode("utf-8")
    return _encode_varint(entry_number << 3 | 2) + _encode_varint(len(text_bytes)) + text_bytes


def _encode_number_entry(entry_number, number):
    return _encode_varint(entry_number << 3) + _encode_varint(number)


def read_protobuf_text(message, entry_number, default=""):
    for number, wire_type, value, _raw in _protobuf_entries(message):
        if number == entry_number and wire_type == 2:
            return value.decode("utf-8")
    return default


def read_protobuf_number(message, entry_number, default=0):
    for number, wire_type, value, _raw in _protobuf_entries(message):
        if number == entry_number and wire_type == 0:
            return value
    return default


def replace_protobuf_entries(message, new_texts=None, new_numbers=None):
    """
    Copy of message with text entries ({entry number: text}) and number entries
    ({entry number: number}) replaced. Entries not stored yet are added at the end
    (protobuf leaves out entries that hold the default, like "" or 0).
    """
    remaining_texts, remaining_numbers = dict(new_texts or {}), dict(new_numbers or {})
    output = bytearray()
    for number, wire_type, _value, raw in _protobuf_entries(message):
        if number in remaining_texts and wire_type == 2:
            output += _encode_text_entry(number, remaining_texts.pop(number))
        elif number in remaining_numbers and wire_type == 0:
            output += _encode_number_entry(number, remaining_numbers.pop(number))
        else:
            output += raw
    for number, text in remaining_texts.items():
        output += _encode_text_entry(number, text)
    for number, value in remaining_numbers.items():
        output += _encode_number_entry(number, value)
    return bytes(output)


def new_field_config():
    """Settings for a field added by the updater: what Anki gives a field added in Manage Note Types."""
    return (_encode_text_entry(FIELD_CONFIG_FONT_NAME, "Arial")
            + _encode_number_entry(FIELD_CONFIG_FONT_SIZE, 20)
            + _encode_number_entry(FIELD_CONFIG_ID, random.getrandbits(63)))


# ── How Anki indexes a note ──────────────────────────────────────────────────

def _strip_html_keeping_media_names(text):
    text = re.sub(r"<img[^>]*?src=[\"']?([^\"'>\s]+)[\"']?[^>]*>", r" \1 ", text, flags=re.I)
    text = re.sub(r"<!--.*?-->", "", text, flags=re.S)
    text = re.sub(r"<(style|script)\b.*?</\1>", "", text, flags=re.S | re.I)
    text = re.sub(r"<[^>]+>", "", text)
    return html.unescape(text).replace("\xa0", " ")


def sort_field_value(field_text):
    return _strip_html_keeping_media_names(field_text)


def first_field_checksum(field_text):
    """Anki's duplicate-check value: the first 8 hex digits of the SHA-1 of the stripped first field."""
    digest = hashlib.sha1(_strip_html_keeping_media_names(field_text).encode("utf-8")).hexdigest()
    return int(digest[:8], 16)


# ── Reading the collection ───────────────────────────────────────────────────

def _note_types(connection):
    """[{"id", "name", "config", "fields": [(name, config) in order], "templates": [(ord, config)]}]"""
    try:
        note_types = {
            notetype_id: {"id": notetype_id, "name": name, "config": config, "fields": [], "templates": []}
            for notetype_id, name, config in connection.execute("SELECT id, name, config FROM notetypes")
        }
        for notetype_id, _ordinal, name, config in connection.execute(
                "SELECT ntid, ord, name, config FROM fields ORDER BY ntid, ord"):
            if notetype_id in note_types:
                note_types[notetype_id]["fields"].append((name, config))
        for notetype_id, ordinal, config in connection.execute(
                "SELECT ntid, ord, config FROM templates ORDER BY ntid, ord"):
            if notetype_id in note_types:
                note_types[notetype_id]["templates"].append((ordinal, config))
    except sqlite3.OperationalError as error:
        raise UpdateError("This collection was made by an older Anki. Update Anki, open and close "
                          "this profile once, then try again.") from error
    for note_type in note_types.values():
        note_type["field_names"] = [name for name, _config in note_type["fields"]]
    return list(note_types.values())


def _notes_of_type(connection, notetype_id):
    return connection.execute("SELECT id, flds FROM notes WHERE mid = ?", (notetype_id,)).fetchall()


# ── Anagrams: fields ─────────────────────────────────────────────────────────

def plan_field_layout(field_names):
    """
    The note type's fields once any the Deck Builder now uses are added, and which
    were added. Each one goes right after the field that comes before it in
    ANAGRAM_FIELDS, so a deck that had all the old fields ends up in the same order
    as a new deck. Fields added by the user stay where they are.
    """
    layout = list(field_names)
    added = []
    for index, name in enumerate(ANAGRAM_FIELDS):
        if name in layout:
            continue
        position = 0
        for earlier_name in reversed(ANAGRAM_FIELDS[:index]):
            if earlier_name in layout:
                position = layout.index(earlier_name) + 1
                break
        layout.insert(position, name)
        added.append(name)
    return layout, added


# ── Anagrams: cards ──────────────────────────────────────────────────────────

def detect_back_options(old_back):
    """
    How this card's back was built: columns turned off carry a hide-* class
    (cards made before that option existed show everything), inner hooks show
    as ·, and lexicon symbols are any other marks next to a word, either in the
    word column or after a word or suffix in a definition (ORDINATELY#, -S#).
    """
    class_match = ENTRY_TABLE_CLASSES.search(old_back)
    hidden_classes = set(class_match.group(1).split()) if class_match else set()
    word_cells = [html.unescape(cell) for cell in ANAGRAM_CELL.findall(old_back)]
    definition_texts = [html.unescape(text) for text in DEFINITION_TEXT.findall(old_back)]

    def column_is_shown(cell_class, hide_class):
        # Some older versions left whole columns out, so the cell has to be there too
        has_cell = re.search(rf"class=[\"']col {cell_class}[\"']", old_back) is not None
        return has_cell and hide_class not in hidden_classes

    back_options = BackOfCardOptions(
        show_order=column_is_shown("order", "hide-order"),
        show_front_hooks=column_is_shown("front", "hide-front-hooks"),
        show_back_hooks=column_is_shown("back", "hide-back-hooks"),
        show_inner_hooks=any("·" in cell for cell in word_cells),
        show_definitions=column_is_shown("definition", "hide-definitions"),
    )
    shows_lexicon_symbols = (any(re.sub(r"[A-Z·\s]", "", cell) for cell in word_cells)
                             or any(SYMBOL_AFTER_WORD.search(text) for text in definition_texts))
    return back_options, shows_lexicon_symbols


def _added_html_in_definition_cell(cell_and_rest):
    """The HTML after the definition text in a definition cell (pictures etc.),
    without the closing </div> tags of the cell, row and table."""
    first_tag_position = cell_and_rest.find("<")
    if first_tag_position < 0:
        return ""
    added_html = cell_and_rest[first_tag_position:].rstrip()
    while (added_html.endswith("</div>")
           and added_html.count("</div>") > len(re.findall(r"<div\b", added_html))):
        added_html = added_html[:-len("</div>")].rstrip()
    return added_html


def added_html_by_word(old_back):
    """{word: HTML added after its definition} for every word on an old card back."""
    html_by_word = {}
    for row_html in ENTRY_ROW_START.split(old_back)[1:]:
        word_match = ANAGRAM_CELL.search(row_html)
        definition_match = DEFINITION_CELL_START.search(row_html)
        if not word_match or not definition_match:
            continue
        word = re.sub(r"[^A-Z]", "", html.unescape(word_match.group(1)))
        added_html = _added_html_in_definition_cell(row_html[definition_match.end():])
        if added_html:
            html_by_word[word] = added_html
    return html_by_word


def _attach_added_html(entry_html, added_html):
    """Put added HTML at the end of a freshly built row's definition cell
    (a built row always ends with the definition cell's </div>, then the row's)."""
    row_ending = "</div></div>"
    return entry_html[:-len(row_ending)] + added_html + row_ending


def _lexicon_has_symbols(lexicon_connection):
    columns = {row[1] for row in lexicon_connection.execute("PRAGMA table_info(words)")}
    if "lexicon_symbols" not in columns:
        return False
    return lexicon_connection.execute(
        "SELECT 1 FROM words WHERE lexicon_symbols IS NOT NULL AND lexicon_symbols != '' LIMIT 1"
    ).fetchone() is not None


def plan_anagram_updates(connection, lexicon_connection, note_type, summary, log):
    """Return [(note id, new field values)] for the notes of one Anagrams note type."""
    old_field_names = note_type["field_names"]
    new_field_names = note_type["new_field_names"]
    layout_changed = new_field_names != old_field_names
    field_position = {name: position for position, name in enumerate(new_field_names)}
    notes = _notes_of_type(connection, note_type["id"])
    summary.anagram_notes += len(notes)
    log(f"'{note_type['name']}': {len(notes):,} notes")

    # Put each note's values in the new field layout (added fields start empty)
    notes_in_new_layout = []
    for note_id, fields_text in notes:
        old_values = dict(zip(old_field_names, fields_text.split(FIELD_SEPARATOR)))
        notes_in_new_layout.append((note_id, [old_values.get(name, "") for name in new_field_names]))

    card_data_by_note = {}
    if lexicon_connection is not None:
        card_data_by_note = _rebuild_from_lexicon(lexicon_connection, notes_in_new_layout, field_position)

    updates = []
    for note_id, field_values in notes_in_new_layout:
        alphagram = field_values[field_position["Alphagram"]].strip()
        card_data = card_data_by_note.get(note_id)
        if card_data is not None:
            new_values = _new_anagram_field_values(field_values, field_position, alphagram, card_data, summary)
        else:
            if lexicon_connection is not None:
                summary.skipped.append(f"{alphagram}: not in this lexicon database, so only its formatting was updated")
            new_values = _formatting_only_anagram_values(field_values, field_position, alphagram)
        values_changed = any(field_values[field_position[name]] != value for name, value in new_values.items())
        for name, value in new_values.items():
            field_values[field_position[name]] = value
        if values_changed or layout_changed:   # a new layout means every note's fields change
            updates.append((note_id, field_values))
    summary.anagram_notes_updated += len(updates)
    return updates


def _rebuild_from_lexicon(lexicon_connection, notes_in_new_layout, field_position):
    """{note id: card data from the lexicon}, built the way each card was built before.
    Notes are grouped by how their backs were built, so each group is rebuilt the same way."""
    note_groups = {}
    for note_id, field_values in notes_in_new_layout:
        back_options, shows_lexicon_symbols = detect_back_options(field_values[field_position["Back"]])
        group_key = (back_options.show_order, back_options.show_front_hooks, back_options.show_back_hooks,
                     back_options.show_inner_hooks, back_options.show_definitions, shows_lexicon_symbols)
        note_groups.setdefault(group_key, []).append((note_id, field_values))

    if any(group_key[-1] for group_key in note_groups) and not _lexicon_has_symbols(lexicon_connection):
        raise UpdateError(
            "Some of your Anagrams cards show lexicon symbols, but this lexicon database has none. "
            "Fill in its lexicon_symbols column first (see the README), choose a database that has them, "
            "or update without a lexicon database to keep your definitions as they are.")

    card_data_by_note = {}
    for (show_order, show_front_hooks, show_back_hooks, show_inner_hooks, show_definitions,
         shows_lexicon_symbols), group_notes in note_groups.items():
        back_options = BackOfCardOptions(show_order, show_front_hooks, show_back_hooks,
                                         show_inner_hooks, show_definitions)
        alphagrams = [field_values[field_position["Alphagram"]].strip() for _note_id, field_values in group_notes]
        card_data_by_alphagram = build_card_data(
            lexicon_connection, alphagrams,
            show_lexicon_symbols=shows_lexicon_symbols, back_options=back_options)
        for note_id, field_values in group_notes:
            card_data_by_note[note_id] = card_data_by_alphagram.get(field_values[field_position["Alphagram"]].strip())
    return card_data_by_note


def _tile_letters(field_values, field_position, alphagram):
    """The card's tiles in the order it already shows them (alphabetical, vowels first, ...)."""
    old_tile_letters = "".join(TILE_LETTER.findall(field_values[field_position["FrontHTML"]]))
    return old_tile_letters if sorted(old_tile_letters) == sorted(alphagram) else None


def _hooks_from_back(back, cell_class):
    """Every hook shown in one hooks column of a card back, pooled and sorted like the FrontHooks/BackHooks fields."""
    cells = re.findall(rf"class=[\"']col {cell_class}[\"']>([^<]*)</div>", back)
    return "".join(sorted(set(re.sub(r"\s", "", html.unescape("".join(cells))))))


def _formatting_only_anagram_values(field_values, field_position, alphagram):
    """
    Without a lexicon database the card keeps its words, definitions and back as they
    are: the front gets the current tile markup, and fields added by this update are
    filled in from what the card already shows.
    """
    sorted_alphagram = _tile_letters(field_values, field_position, alphagram) or sort_tiles(alphagram)
    front_html = field_values[field_position["FrontHTML"]]
    first_word = (field_values[field_position["FirstWord"]].strip() if "FirstWord" in field_position else "")
    if not first_word:
        link_word = re.search(r"[?&]word=([A-Z]+)", front_html)
        first_word = link_word.group(1) if link_word else alphagram
    new_values = {"FrontHTML": build_front_html(sorted_alphagram, alphagram, first_word)}

    back = field_values[field_position["Back"]]
    values_if_empty = {
        "SortedAlphagram": sorted_alphagram,
        "FirstWord": first_word,
        "FrontHooks": _hooks_from_back(back, "front"),
        "BackHooks": _hooks_from_back(back, "back"),
    }
    for name, value in values_if_empty.items():
        if name in field_position and not field_values[field_position[name]].strip():
            new_values[name] = value
    return new_values


def _new_anagram_field_values(field_values, field_position, alphagram, card_data, summary):
    old_back = field_values[field_position["Back"]]

    sorted_alphagram = _tile_letters(field_values, field_position, alphagram) or card_data["sorted_alphagram"]

    html_to_carry_over = added_html_by_word(old_back)
    new_entries = []
    for entry_html in card_data["entries"]:
        word = re.sub(r"[^A-Z]", "", html.unescape(ANAGRAM_CELL.search(entry_html).group(1)))
        if word in html_to_carry_over:
            added_html = html_to_carry_over.pop(word)
            summary.pictures_kept += added_html.count("<img")
            entry_html = _attach_added_html(entry_html, added_html)
        new_entries.append(entry_html)
    for word in html_to_carry_over:
        summary.skipped.append(f"{alphagram}: what was added to {word}'s definition "
                               "(the word is no longer in this lexicon)")
    new_back = _back_html_from_data({**card_data, "entries": new_entries})
    if DEFINITION_TEXT.findall(old_back) != DEFINITION_TEXT.findall(new_back):
        summary.definitions_changed += 1

    new_values = {
        "SortedAlphagram": sorted_alphagram,
        "FrontHTML": build_front_html(sorted_alphagram, alphagram, card_data["first_word"]),
        "Back": new_back,
        "Anagrams": card_data["anagrams"],
        "FirstWord": card_data["first_word"],
        "FrontHooks": card_data["front_hooks_field"],
        "BackHooks": card_data["back_hooks_field"],
        "Length": card_data["length"],
        "NumVowels": card_data["num_vowels"],
        "NumUniqueLetters": card_data["num_unique_letters"],
        "PointValue": card_data["point_value"],
        "ProbOrderList": card_data["prob_orders"],
        "PlayOrderList": card_data["play_orders"],
        "ProbSortKey": card_data["prob_sort_key"],
        "PlaySortKey": card_data["play_sort_key"],
        "NumAnagrams": card_data["num_anagrams"],
    }
    return {name: value for name, value in new_values.items() if name in field_position}


# ── Anagrams: styling and card template ──────────────────────────────────────

def color_coding_is_on(css):
    """Color-coded decks include the anagram colors; plain decks have them switched off in @media not all."""
    return ".anagrams_1" in css and "@media not all" not in css


def updated_anagram_front_template(front):
    """
    The front template with the current shuffle/reset/hint buttons. An existing
    button block (from <div class="controls"> to its </script>) is replaced, and
    anything else in the template is kept.
    """
    buttons = control_buttons().strip()
    buttons_start = front.find(BUTTONS_START)
    if buttons_start >= 0:
        buttons_end = front.rfind(BUTTONS_END)
        if buttons_end < buttons_start:
            return front   # not the Deck Builder's button block; leave it alone
        return front[:buttons_start] + buttons + front[buttons_end + len(BUTTONS_END):]
    if "{{FrontHTML}}" in front:
        insert_at = front.index("{{FrontHTML}}") + len("{{FrontHTML}}")
        return front[:insert_at] + "\n" + buttons + front[insert_at:]
    # Decks from before the tiles showed another field on the front
    return "{{FrontHTML}}\n" + buttons


def updated_anagram_back_template(back):
    """Color-coding needs the back wrapped in <div class="{{Tags}}">; older decks didn't have it."""
    return back if "{{Tags}}" in back else ANAGRAM_BACK_TEMPLATE


# ── Definitions ──────────────────────────────────────────────────────────────

def word_from_question(question):
    """'bcfkm ·AAS·' (older decks) or 'AAS' -> 'AAS'. Hooks are lowercase; the word is the uppercase part."""
    uppercase_parts = re.findall(r"[A-Z]+", _strip_html_keeping_media_names(question))
    return uppercase_parts[0] if len(uppercase_parts) == 1 else ""


OLD_DEFINITIONS_QUESTION = re.compile(r"\s*([^\sA-Z·]*)\s*(·?)([A-Z]+)(·?)\s*([^\sA-Z·]*)\s*")
# The line that used to separate the hooked word from the definition
OLD_ANSWER_DIVIDER = re.compile(r"<hr id=[\"']answer[\"']>")


def _definitions_answer_without_lexicon(old_question, old_answer):
    """
    The new back of the card, built from what the card already shows: older cards
    have the hooks on the front ('w ·AAH· s'); they move to the back, above the
    definition, which is kept as it is. Returns None if the front can't be read.
    """
    if "hooks-line" in old_answer:
        # Already has the hooks on the back; only take out the old divider line
        return OLD_ANSWER_DIVIDER.sub("", old_answer, count=1)
    question_match = OLD_DEFINITIONS_QUESTION.fullmatch(_strip_html_keeping_media_names(old_question))
    if not question_match:
        return None
    front_hooks, front_dot, word, back_dot, back_hooks = question_match.groups()
    hooks_line = build_hooks_line(word, bool(front_dot), bool(back_dot), front_hooks, back_hooks)
    return build_answer_html({"hooks_line": hooks_line, "answer": old_answer})


def plan_definitions_updates(connection, lexicon_connection, note_type, summary, log):
    field_position = {name: position for position, name in enumerate(note_type["field_names"])}
    notes = _notes_of_type(connection, note_type["id"])
    summary.definitions_notes += len(notes)
    log(f"'{note_type['name']}': {len(notes):,} notes")
    updates = []
    for note_id, fields_text in notes:
        field_values = fields_text.split(FIELD_SEPARATOR)
        old_question = field_values[field_position["Question"]]
        old_answer = field_values[field_position["Answer"]]
        word = word_from_question(old_question)
        lexicon_row = lexicon_connection.execute(
            "SELECT is_front_hook, is_back_hook, front_hooks, back_hooks, definition FROM words WHERE word = ?",
            (word,)).fetchone() if word and lexicon_connection is not None else None
        if lexicon_row is not None:
            hooks_line = build_hooks_line(word, lexicon_row["is_front_hook"], lexicon_row["is_back_hook"],
                                          lexicon_row["front_hooks"], lexicon_row["back_hooks"])
            new_answer = build_answer_html({"hooks_line": hooks_line, "answer": lexicon_row["definition"]})
        else:
            new_answer = _definitions_answer_without_lexicon(old_question, old_answer)
            if new_answer is None or not word:
                summary.skipped.append(f"{_strip_html_keeping_media_names(old_question)} "
                                       "(couldn't read the word on this card)")
                continue
            if lexicon_connection is not None:
                summary.skipped.append(f"{word}: not in this lexicon database, so its definition was kept")
        if old_question != word or old_answer != new_answer:
            field_values[field_position["Question"]] = word
            field_values[field_position["Answer"]] = new_answer
            updates.append((note_id, field_values))
    summary.definitions_notes_updated += len(updates)
    return updates


# ── Note type settings ───────────────────────────────────────────────────────

def plan_note_type_settings(note_type, kind, update_styling, summary):
    """
    Work out the note type's new settings and card templates, and store them on
    note_type as "new_config" and "new_templates" ({ord: config}). Only changes are stored.
    """
    new_texts, new_numbers, new_templates, descriptions = {}, {}, {}, []
    old_css = read_protobuf_text(note_type["config"], NOTETYPE_CONFIG_CSS)

    if kind == "anagrams":
        if note_type["new_field_names"] != note_type["field_names"]:
            # The sort field is stored by position, so it moves with the fields added before it
            old_sort_position = read_protobuf_number(note_type["config"], NOTETYPE_CONFIG_SORT_FIELD)
            sort_field_name = note_type["field_names"][old_sort_position]
            new_numbers[NOTETYPE_CONFIG_SORT_FIELD] = note_type["new_field_names"].index(sort_field_name)
        if update_styling:
            color_coded = color_coding_is_on(old_css)
            if old_css != anagrams_css(color_coded):
                new_texts[NOTETYPE_CONFIG_CSS] = anagrams_css(color_coded)
                descriptions.append(f"styling (color-coding kept {'on' if color_coded else 'off'})")
            for ordinal, template_config in note_type["templates"][:1]:
                old_front = read_protobuf_text(template_config, TEMPLATE_CONFIG_FRONT)
                old_back = read_protobuf_text(template_config, TEMPLATE_CONFIG_BACK)
                new_front = updated_anagram_front_template(old_front)
                new_back = updated_anagram_back_template(old_back)
                if new_front != old_front:
                    descriptions.append("shuffle/reset/hint buttons")
                if new_back != old_back:
                    descriptions.append("back template (for color-coding)")
                if new_front != old_front or new_back != old_back:
                    new_templates[ordinal] = replace_protobuf_entries(template_config, {
                        TEMPLATE_CONFIG_FRONT: new_front, TEMPLATE_CONFIG_BACK: new_back})
    else:
        if update_styling and old_css != default_defs_css():
            new_texts[NOTETYPE_CONFIG_CSS] = default_defs_css()
            descriptions.append("styling")
        # The card template changes with the cards (plain word on the front, hooks on the back),
        # so it's always updated
        for ordinal, template_config in note_type["templates"][:1]:
            if (read_protobuf_text(template_config, TEMPLATE_CONFIG_FRONT) != front_template()
                    or read_protobuf_text(template_config, TEMPLATE_CONFIG_BACK) != DEFINITIONS_BACK_TEMPLATE):
                new_templates[ordinal] = replace_protobuf_entries(template_config, {
                    TEMPLATE_CONFIG_FRONT: front_template(), TEMPLATE_CONFIG_BACK: DEFINITIONS_BACK_TEMPLATE})
                descriptions.append("card template")

    note_type["new_config"] = (replace_protobuf_entries(note_type["config"], new_texts, new_numbers)
                               if new_texts or new_numbers else None)
    note_type["new_templates"] = new_templates
    if descriptions:
        summary.settings_changed.append(f"'{note_type['name']}': {', '.join(descriptions)}")


# ── Main entry point ─────────────────────────────────────────────────────────

def backup_collection(collection_path):
    path = Path(collection_path).expanduser()
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = path.with_name(f"{path.name}.before-deck-update-{timestamp}")
    shutil.copy2(path, backup_path)
    return str(backup_path)


def _open_lexicon(lexicon_db_path):
    path = Path(lexicon_db_path).expanduser()
    if not path.is_file():
        raise UpdateError(f"Lexicon database not found: {path}")
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        columns = {row[1] for row in connection.execute("PRAGMA table_info(words)")}
    except sqlite3.DatabaseError as error:
        connection.close()
        raise UpdateError(f"{path.name} isn't a lexicon database ({error})") from error
    if not {"alphagram", "word", "definition", "front_hooks", "back_hooks"} <= columns:
        connection.close()
        raise UpdateError(f"{path.name} doesn't look like a lexicon database (no words table with definitions).")
    return connection


def update_decks(collection_path, lexicon_db_path=None, update_styling=True, dry_run=False,
                 backup=True, log=print):
    """
    Update every Anagrams and Definitions note in the collection, keeping each
    card's layout and anything added to its definitions. With a lexicon database
    (any lexicon), definitions, hooks and orders are refreshed from it; without one,
    the cards keep their words and definitions and only their formatting is updated.
    Fields that newer Deck Builder versions use are added to older Anagrams note types.
    update_styling also brings the CSS (keeping color-coding on or off) and the
    Anagrams buttons up to date. The Definitions card template is always updated,
    because the card content changes with it.
    Raises UpdateError (or MigrationError) for problems the user has to fix.
    """
    summary = UpdateSummary(dry_run=dry_run, used_lexicon=bool(lexicon_db_path))
    start_time = time.time()
    lexicon_connection = _open_lexicon(lexicon_db_path) if lexicon_db_path else None
    try:
        connection = open_collection(collection_path, read_only=dry_run)
    except BaseException:
        if lexicon_connection is not None:
            lexicon_connection.close()
        raise
    if dry_run:
        log("*** PREVIEW: nothing will be changed ***\n")
    if lexicon_connection is None:
        log("No lexicon database chosen: your cards keep their words and definitions, "
            "and only their formatting is updated.\n")
    try:
        anagram_types, definitions_types = [], []
        for note_type in _note_types(connection):
            field_names = note_type["field_names"]
            if all(name in field_names for name in ANAGRAM_REQUIRED_FIELDS):
                anagram_types.append(note_type)
            elif ((note_type["name"].startswith(DEFINITIONS_NOTE_TYPE_NAME)
                   or note_type["id"] in DEFINITIONS_NOTE_TYPE_IDS)
                  and {"Question", "Answer"} <= set(field_names)):
                definitions_types.append(note_type)
        if not anagram_types and not definitions_types:
            raise UpdateError("This collection has no Anagrams or Definitions decks made with the Anki Deck Builder.")

        note_updates = []   # (note id, field values, note type)
        for note_type in anagram_types:
            note_type["new_field_names"], added_fields = plan_field_layout(note_type["field_names"])
            if added_fields:
                summary.fields_added.append((note_type["name"], added_fields))
            plan_note_type_settings(note_type, "anagrams", update_styling, summary)
            note_updates += [(note_id, values, note_type) for note_id, values in
                             plan_anagram_updates(connection, lexicon_connection, note_type, summary, log)]
        for note_type in definitions_types:
            note_type["new_field_names"] = note_type["field_names"]
            plan_note_type_settings(note_type, "definitions", update_styling, summary)
            note_updates += [(note_id, values, note_type) for note_id, values in
                             plan_definitions_updates(connection, lexicon_connection, note_type, summary, log)]

        note_types = anagram_types + definitions_types
        has_changes = note_updates or any(
            note_type["new_config"] or note_type["new_templates"]
            or note_type["new_field_names"] != note_type["field_names"] for note_type in note_types)
        if not dry_run and has_changes:
            if backup:
                summary.backup_path = backup_collection(collection_path)
                log(f"\nBacked up the collection to {summary.backup_path}")
            _write_changes(connection, note_updates, note_types, summary.needs_full_sync)
            _add_fonts(collection_path, anagram_types, definitions_types, log)
    finally:
        connection.close()
        if lexicon_connection is not None:
            lexicon_connection.close()

    _log_summary(summary, time.time() - start_time, log)
    return summary


def _write_changes(connection, note_updates, note_types, needs_full_sync):
    now = int(time.time())
    note_rows = []
    for note_id, field_values, note_type in note_updates:
        new_config = note_type["new_config"] or note_type["config"]
        sort_position = read_protobuf_number(new_config, NOTETYPE_CONFIG_SORT_FIELD)
        note_rows.append((
            FIELD_SEPARATOR.join(field_values),
            sort_field_value(field_values[sort_position]),
            first_field_checksum(field_values[0]),
            now, note_id))
    try:
        for note_type in note_types:
            if note_type["new_field_names"] != note_type["field_names"]:
                # Rewrite the note type's field list in its new order; existing fields keep their settings
                config_by_name = dict(note_type["fields"])
                connection.execute("DELETE FROM fields WHERE ntid = ?", (note_type["id"],))
                connection.executemany(
                    "INSERT INTO fields (ntid, ord, name, config) VALUES (?, ?, ?, ?)",
                    [(note_type["id"], ordinal, name, config_by_name.get(name) or new_field_config())
                     for ordinal, name in enumerate(note_type["new_field_names"])])
            if note_type["new_config"] or note_type["new_field_names"] != note_type["field_names"]:
                connection.execute("UPDATE notetypes SET config=?, mtime_secs=?, usn=-1 WHERE id=?",
                                   (note_type["new_config"] or note_type["config"], now, note_type["id"]))
            for ordinal, template_config in note_type["new_templates"].items():
                connection.execute("UPDATE templates SET config=?, mtime_secs=?, usn=-1 WHERE ntid=? AND ord=?",
                                   (template_config, now, note_type["id"], ordinal))
        connection.executemany("UPDATE notes SET flds=?, sfld=?, csum=?, mod=?, usn=-1 WHERE id=?", note_rows)
        if needs_full_sync:
            # Adding fields changes the collection's structure: like Anki itself, mark it so
            # the next sync is a one-way upload
            connection.execute("UPDATE col SET scm = ?, mod = ?", (now * 1000, now * 1000))
        else:
            connection.execute("UPDATE col SET mod = ?", (now * 1000,))
        connection.commit()
    except sqlite3.Error as error:
        connection.rollback()
        raise UpdateError(f"Couldn't write to the collection, nothing was changed: {error}") from error


def _add_fonts(collection_path, anagram_types, definitions_types, log):
    """
    Anagrams decks use the tile font and Definitions decks the word font (Gabarito);
    put each one the collection needs in its media folder if it's missing.
    """
    media_folder = Path(collection_path).expanduser().with_name("collection.media")
    if not media_folder.is_dir():
        return
    needed_fonts = []
    if anagram_types:
        needed_fonts.append(("tile font", font_path))
    if definitions_types:
        needed_fonts.append(("Definitions word font", word_font_path))
    for description, needed_font_path in needed_fonts:
        if needed_font_path.exists() and not (media_folder / needed_font_path.name).exists():
            shutil.copy2(needed_font_path, media_folder / needed_font_path.name)
            log(f"Added the {description} ({needed_font_path.name}) to your media folder.")


def _log_summary(summary, elapsed_seconds, log):
    would = "would be " if summary.dry_run else ""
    log(f"\n{'=' * 60}")
    log(f"Done in {elapsed_seconds:.1f}s.")
    if summary.anagram_notes:
        log(f"  Anagrams notes             : {summary.anagram_notes:,}  "
            f"({summary.anagram_notes_updated:,} {would}updated)")
        if summary.used_lexicon:
            log(f"    with a new definition    : {summary.definitions_changed:,}")
            log(f"    pictures kept            : {summary.pictures_kept:,}")
        else:
            log("    definitions and pictures : kept as they are")
    if summary.definitions_notes:
        log(f"  Definitions notes          : {summary.definitions_notes:,}  "
            f"({summary.definitions_notes_updated:,} {would}updated)")
    for note_type_name, added_fields in summary.fields_added:
        log(f"  Fields {would}added to '{note_type_name}': {', '.join(added_fields)}")
    for description in summary.settings_changed:
        log(f"  {'Would update' if summary.dry_run else 'Updated'}: {description}")
    if summary.skipped:
        log(f"  Left as they were ({len(summary.skipped)}):")
        for description in summary.skipped[:50]:
            log(f"    {description}")
        if len(summary.skipped) > 50:
            log(f"    ... and {len(summary.skipped) - 50} more")
    if summary.dry_run:
        log("  (Preview: nothing was changed)")
    elif summary.backup_path:
        log(f"  Backup: {summary.backup_path}")
        if summary.needs_full_sync:
            log("  Open Anki to check your decks. Fields were added, so when you sync, choose 'Upload to AnkiWeb'.")
        else:
            log("  Open Anki to check your decks, then sync.")
