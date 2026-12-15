"""
Migrates Zyzzyva/Xerafin Leitner cardbox stats from Anagrams.db into an
existing Anki collection by writing directly to collection.anki2.

Only words that are in the cardbox are migrated. Anagrams.db also keeps a row
for every word ever quizzed (with a NULL cardbox) — those are skipped, so they
stay new in Anki.

Anki must be closed while this runs. Used by both migrate_zyzzyva_to_anki.py
(command line) and the GUI.
"""

import json
import shutil
import sqlite3
import time
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

SECONDS_PER_DAY = 86400
PROGRESS_EVERY = 1000
SQLITE_VARIABLES_PER_QUERY = 500  # stays under SQLite's bound-parameter limit

# Every review-log entry this migrator writes looks like this. A later run uses
# the signature to tell its own entries apart from reviews done in Anki.
MIGRATED_REVIEW_EASE = 3          # "Good"
MIGRATED_REVIEW_TIME_MS = 10000
REVLOG_TYPE_REVIEW = 1

CARD_TYPE_NEW = 0
CARD_TYPE_REVIEW = 2

# Keys in cards.data that hold FSRS memory state. They describe the old review
# history, so they're dropped whenever this migrator rewrites that history.
FSRS_MEMORY_KEYS = ("s", "d", "dr", "decay", "lrt")

DECK_SEPARATOR_IN_DB = "\x1f"     # how Anki stores "Parent::Child" deck names
FIELD_SEPARATOR = "\x1f"


class MigrationError(Exception):
    """A problem the user has to fix (wrong path, Anki open, deck not found ...)."""


@dataclass
class MigrationSummary:
    dry_run: bool
    cardbox_words: int = 0              # rows in Anagrams.db that are in the cardbox
    migrated: int = 0                   # cards given the cardbox schedule
    not_in_deck: int = 0                # cardbox words with no card in the Anki deck
    kept_studied_in_anki: int = 0       # cardbox words whose card already has Anki reviews
    reset_to_new: int = 0               # cards an earlier migration wrongly scheduled
    backup_path: str | None = None


# ── Opening files ─────────────────────────────────────────────────────────────

def _unicase_collation(left, right):
    # Anki's schema declares some columns with its own "unicase" collation.
    # SQLite refuses to compare those columns unless a collation by that name exists.
    left_folded, right_folded = left.casefold(), right.casefold()
    return (left_folded > right_folded) - (left_folded < right_folded)


def open_collection(collection_path, read_only=False):
    """Open collection.anki2, with a clear error if Anki still has it open."""
    path = Path(collection_path).expanduser()
    if not path.is_file():
        raise MigrationError(f"Anki collection not found: {path}")
    if read_only:
        connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    else:
        connection = sqlite3.connect(str(path))
    connection.create_collation("unicase", _unicase_collation)
    try:
        connection.execute("SELECT crt FROM col").fetchone()
    except sqlite3.OperationalError as error:
        connection.close()
        if "locked" in str(error):
            raise MigrationError("The Anki collection is locked. Close Anki and try again.") from error
        raise MigrationError(f"Couldn't read the Anki collection: {error}") from error
    return connection


def load_cardbox_questions(zyzzyva_db_path, limit=None):
    """
    Return (rows in the cardbox, alphagrams quizzed but never in the cardbox).
    Zyzzyva leaves cardbox and next_scheduled NULL for words that were quizzed
    but never added to the cardbox.
    """
    path = Path(zyzzyva_db_path).expanduser()
    if not path.is_file():
        raise MigrationError(f"Anagrams.db not found: {path}")
    connection = sqlite3.connect(f"{path.as_uri()}?mode=ro", uri=True)
    connection.row_factory = sqlite3.Row
    try:
        cardbox_query = """
            SELECT question, correct, incorrect, cardbox, last_correct, next_scheduled
            FROM questions
            WHERE cardbox IS NOT NULL AND next_scheduled IS NOT NULL
        """
        parameters = []
        if limit:
            cardbox_query += " LIMIT ?"
            parameters.append(int(limit))
        cardbox_rows = connection.execute(cardbox_query, parameters).fetchall()
        non_cardbox_alphagrams = [
            row["question"] for row in connection.execute(
                "SELECT question FROM questions WHERE cardbox IS NULL OR next_scheduled IS NULL")
        ]
    except sqlite3.DatabaseError as error:
        raise MigrationError(
            f"{path.name} doesn't look like a Zyzzyva/Xerafin Anagrams.db ({error})") from error
    finally:
        connection.close()
    return cardbox_rows, non_cardbox_alphagrams


# ── Collection lookups ────────────────────────────────────────────────────────

def list_deck_names(collection_path):
    """Deck names in the collection, written the way Anki shows them ("Parent::Child")."""
    connection = open_collection(collection_path, read_only=True)
    try:
        return sorted(name for _deck_id, name in _all_decks(connection))
    finally:
        connection.close()


def _all_decks(connection):
    # Anki 2.1.45+ keeps decks in their own table; older versions use JSON in col.decks.
    try:
        rows = connection.execute("SELECT id, name FROM decks").fetchall()
    except sqlite3.OperationalError:
        decks_json = connection.execute("SELECT decks FROM col").fetchone()[0]
        rows = [(deck_id, deck_info.get("name", "")) for deck_id, deck_info in json.loads(decks_json).items()]
    return [(int(deck_id), name.replace(DECK_SEPARATOR_IN_DB, "::")) for deck_id, name in rows]


def find_deck_ids(connection, deck_name):
    """IDs of the named deck and all of its subdecks."""
    deck_ids = {
        deck_id for deck_id, name in _all_decks(connection)
        if name == deck_name or name.startswith(deck_name + "::")
    }
    if not deck_ids:
        raise MigrationError(f"Deck '{deck_name}' not found in the Anki collection.")
    return deck_ids


def find_field_ordinals(connection, field_name):
    """{note type id: position of field_name in that note type}."""
    ordinal_by_notetype = {}
    try:
        # Anki 2.1.45+ keeps fields in their own table. Names are compared in
        # Python so the query doesn't depend on Anki's "unicase" collation.
        for notetype_id, ordinal, name in connection.execute("SELECT ntid, ord, name FROM fields"):
            if name == field_name:
                ordinal_by_notetype[notetype_id] = ordinal
    except sqlite3.OperationalError:
        pass
    if not ordinal_by_notetype:
        # Older versions keep field definitions as JSON in col.models.
        try:
            models_json = connection.execute("SELECT models FROM col").fetchone()[0] or "{}"
            for notetype_id, model in json.loads(models_json).items():
                for field in model.get("flds", []):
                    if field.get("name") == field_name:
                        ordinal_by_notetype[int(notetype_id)] = field.get("ord", 0)
        except (sqlite3.OperationalError, json.JSONDecodeError):
            pass
    if not ordinal_by_notetype:
        raise MigrationError(
            f"No note type in this collection has a field named '{field_name}'. "
            "Import an Anagrams deck made with the Anki Deck Builder first. "
            "(For decks made another way, use the command line's --field option "
            "to name the field that holds the alphagram.)")
    return ordinal_by_notetype


def build_alphagram_index(connection, deck_name, field_name, log=print):
    """{alphagram: card row} for every card in the deck (and its subdecks)."""
    log(f"Building alphagram index for deck '{deck_name}' ...")
    ordinal_by_notetype = find_field_ordinals(connection, field_name)
    deck_ids = find_deck_ids(connection, deck_name)
    log(f"  Found {len(deck_ids)} deck(s) matching '{deck_name}'.")

    placeholders = ",".join("?" * len(deck_ids))
    card_rows = connection.execute(f"""
        SELECT c.id, c.nid, c.type, c.data, n.mid, n.flds
        FROM cards c
        JOIN notes n ON c.nid = n.id
        WHERE c.did IN ({placeholders})
    """, list(deck_ids)).fetchall()

    card_by_alphagram = {}
    for card_id, note_id, card_type, card_data, notetype_id, fields in card_rows:
        ordinal = ordinal_by_notetype.get(notetype_id)
        if ordinal is None:
            continue
        field_values = fields.split(FIELD_SEPARATOR)
        if ordinal < len(field_values):
            alphagram = field_values[ordinal].strip()
            if alphagram:
                card_by_alphagram[alphagram] = {
                    "id": card_id, "note_id": note_id, "type": card_type, "data": card_data,
                }
    if not card_by_alphagram:
        raise MigrationError(
            f"Deck '{deck_name}' has no cards with an '{field_name}' field. "
            "Choose the Anagrams deck you made with the Anki Deck Builder.")
    log(f"Index built: {len(card_by_alphagram)} alphagrams mapped to card IDs.")
    return card_by_alphagram


def _review_history_kinds(connection, card_ids):
    """
    Return (cards with reviews done in Anki, cards with entries this migrator wrote).
    A card can be in both sets.
    """
    studied_in_anki, migrated_before = set(), set()
    card_ids = list(card_ids)
    for start in range(0, len(card_ids), SQLITE_VARIABLES_PER_QUERY):
        chunk = card_ids[start:start + SQLITE_VARIABLES_PER_QUERY]
        placeholders = ",".join("?" * len(chunk))
        for card_id, is_migrated_entry in connection.execute(f"""
            SELECT DISTINCT cid, (ease = ? AND time = ? AND type = ?)
            FROM revlog WHERE cid IN ({placeholders})
        """, [MIGRATED_REVIEW_EASE, MIGRATED_REVIEW_TIME_MS, REVLOG_TYPE_REVIEW, *chunk]):
            (migrated_before if is_migrated_entry else studied_in_anki).add(card_id)
    return studied_in_anki, migrated_before


# ── Conversions ───────────────────────────────────────────────────────────────

def compute_interval(next_scheduled, now):
    """Days from now until the word is next due in Zyzzyva (at least 1)."""
    return max(1, (next_scheduled - now) // SECONDS_PER_DAY)


def compute_factor(lapses, correct):
    difficulty = max(1.0, min(10.0, 5 + lapses - 0.5 * correct))
    factor = int(2500 - (difficulty - 5) * 150)
    return max(1300, min(3500, factor))


def compute_due_day(next_scheduled, collection_created):
    """Review cards are due on a day number counted from the collection's creation (col.crt)."""
    return max(0, (next_scheduled - collection_created) // SECONDS_PER_DAY)


def _without_fsrs_memory(card_data):
    try:
        data = json.loads(card_data) if card_data else {}
    except json.JSONDecodeError:
        return card_data
    if not isinstance(data, dict):
        return card_data
    for key in FSRS_MEMORY_KEYS:
        data.pop(key, None)
    return json.dumps(data, separators=(",", ":")) if data else ""


def _unused_revlog_id(preferred_id, used_ids):
    # revlog.id is the review time in milliseconds and must be unique.
    revlog_id = preferred_id
    while revlog_id in used_ids:
        revlog_id += 1
    used_ids.add(revlog_id)
    return revlog_id


def backup_collection(collection_path):
    """Copy collection.anki2 next to itself before it is modified; return the copy's path."""
    path = Path(collection_path).expanduser()
    timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
    backup_path = path.with_name(f"{path.name}.before-cardbox-migration-{timestamp}")
    shutil.copy2(path, backup_path)
    return str(backup_path)


# ── Main entry point ──────────────────────────────────────────────────────────

def migrate_cardbox(zyzzyva_db_path, collection_path, deck_name, field_name="Alphagram",
                    dry_run=False, limit=None, backup=True, log=print):
    """
    Give each card in deck_name the schedule its word has in the Zyzzyva/Xerafin
    cardbox. Words outside the cardbox are left alone, and cards that an earlier
    version of this migrator scheduled by mistake are reset to new.
    Raises MigrationError for problems the user has to fix.
    """
    summary = MigrationSummary(dry_run=dry_run)
    log(f"Opening {zyzzyva_db_path} ...")
    cardbox_rows, non_cardbox_alphagrams = load_cardbox_questions(zyzzyva_db_path, limit=limit)
    summary.cardbox_words = len(cardbox_rows)
    log(f"Loaded {len(cardbox_rows)} cardbox questions from Anagrams.db "
        f"(skipping {len(non_cardbox_alphagrams)} quizzed words that aren't in the cardbox).")
    if dry_run:
        log("*** DRY RUN — no changes will be made ***\n")

    connection = open_collection(collection_path, read_only=dry_run)
    try:
        collection_created = connection.execute("SELECT crt FROM col").fetchone()[0]
        log(f"Collection epoch: {collection_created} "
            f"({datetime.fromtimestamp(collection_created).strftime('%Y-%m-%d')})")

        card_by_alphagram = build_alphagram_index(connection, deck_name, field_name, log=log)
        studied_in_anki, migrated_before = _review_history_kinds(
            connection, (card["id"] for card in card_by_alphagram.values()))

        now = int(time.time())
        start_time = time.time()
        card_updates, revlog_inserts, migrated_card_ids = [], [], []
        used_revlog_ids = set()

        for row_number, row in enumerate(cardbox_rows):
            alphagram = row["question"]
            correct = row["correct"] or 0
            incorrect = row["incorrect"] or 0
            last_correct = row["last_correct"] or 0
            next_scheduled = row["next_scheduled"]

            card = card_by_alphagram.get(alphagram)
            if card is None:
                log(f"  SKIP  {alphagram}  (not in deck)")
                summary.not_in_deck += 1
                continue
            if card["id"] in studied_in_anki:
                # Reviews done in Anki are newer than the cardbox; don't overwrite them.
                log(f"  KEEP  {alphagram}  (already studied in Anki)")
                summary.kept_studied_in_anki += 1
                continue

            reps = correct + incorrect
            lapses = incorrect
            interval_days = compute_interval(next_scheduled, now)
            factor = compute_factor(lapses, correct)
            due_day = compute_due_day(next_scheduled, collection_created)

            if dry_run:
                due_date = datetime.fromtimestamp(next_scheduled, tz=timezone.utc).strftime('%Y-%m-%d')
                log(f"  {alphagram:16s}  cardbox={row['cardbox']}  reps={reps}  lapses={lapses}"
                    f"  ivl={interval_days}d  ease={factor / 10:.0f}%  due={due_date}")
            else:
                card_updates.append((
                    CARD_TYPE_REVIEW, CARD_TYPE_REVIEW,  # type, queue
                    interval_days, due_day, reps, lapses, factor,
                    _without_fsrs_memory(card["data"]), now, card["id"],
                ))
                preferred_revlog_id = (last_correct * 1000 if last_correct > 0 else now * 1000) + row_number % 1000
                revlog_inserts.append((
                    _unused_revlog_id(preferred_revlog_id, used_revlog_ids),
                    card["id"],
                    -1,                      # usn: needs sync
                    MIGRATED_REVIEW_EASE,
                    interval_days,
                    interval_days,           # lastIvl == ivl keeps the entry self-consistent
                    factor,
                    MIGRATED_REVIEW_TIME_MS,
                    REVLOG_TYPE_REVIEW,
                ))
                migrated_card_ids.append(card["id"])
            summary.migrated += 1

            if summary.migrated % PROGRESS_EVERY == 0:
                elapsed = time.time() - start_time
                rate = summary.migrated / elapsed if elapsed > 0 else 0
                log(f"  Queued: {summary.migrated} cards  |  {rate:.0f} cards/s")

        # Cards that an earlier version scheduled from words outside the cardbox.
        # Only cards whose whole history is that migration's entry are reset.
        cards_to_reset = []
        for alphagram in non_cardbox_alphagrams:
            card = card_by_alphagram.get(alphagram)
            if (card and card["type"] != CARD_TYPE_NEW
                    and card["id"] in migrated_before and card["id"] not in studied_in_anki):
                cards_to_reset.append(card)
                log(f"  RESET {alphagram}  (not in cardbox; scheduled by an earlier migration)")
        summary.reset_to_new = len(cards_to_reset)

        if not dry_run:
            summary.backup_path = _write_changes(
                connection, collection_path, card_updates, revlog_inserts,
                migrated_card_ids, cards_to_reset, now, backup, log)
    finally:
        connection.close()

    _log_summary(summary, time.time() - start_time, log)
    return summary


def _write_changes(connection, collection_path, card_updates, revlog_inserts,
                   migrated_card_ids, cards_to_reset, now, backup, log):
    backup_path = None
    if backup and (card_updates or cards_to_reset):
        backup_path = backup_collection(collection_path)
        log(f"\nBacked up the collection to {backup_path}")

    log(f"Writing {len(card_updates)} card updates, {len(revlog_inserts)} review-log entries "
        f"and {len(cards_to_reset)} resets ...")
    cursor = connection.cursor()
    try:
        cursor.executemany("""
            UPDATE cards
            SET type=?, queue=?, ivl=?, due=?, reps=?, lapses=?, factor=?, left=0,
                data=?, mod=?, usn=-1
            WHERE id=?
        """, card_updates)

        # Remove the entries earlier runs wrote, so each card ends up with exactly one.
        cards_with_old_entries = migrated_card_ids + [card["id"] for card in cards_to_reset]
        for start in range(0, len(cards_with_old_entries), SQLITE_VARIABLES_PER_QUERY):
            chunk = cards_with_old_entries[start:start + SQLITE_VARIABLES_PER_QUERY]
            placeholders = ",".join("?" * len(chunk))
            cursor.execute(f"""
                DELETE FROM revlog
                WHERE cid IN ({placeholders}) AND ease = ? AND time = ? AND type = ?
            """, [*chunk, MIGRATED_REVIEW_EASE, MIGRATED_REVIEW_TIME_MS, REVLOG_TYPE_REVIEW])

        cursor.executemany("""
            INSERT INTO revlog (id, cid, usn, ease, ivl, lastIvl, factor, time, type)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, revlog_inserts)

        for card in cards_to_reset:
            cursor.execute("""
                UPDATE cards
                SET type=?, queue=?, ivl=0, due=?, reps=0, lapses=0, factor=0, left=0,
                    data=?, mod=?, usn=-1
                WHERE id=?
            """, (CARD_TYPE_NEW, CARD_TYPE_NEW, _new_card_position(cursor, card["note_id"]),
                  _without_fsrs_memory(card["data"]), now, card["id"]))

        # Changing the schema time makes Anki's next sync a one-way full sync, so
        # AnkiWeb takes this collection as it is instead of merging old review entries back in.
        cursor.execute("UPDATE col SET scm = ?, mod = ?", (now * 1000, now * 1000))
        connection.commit()
        log("Committed successfully.")
    except sqlite3.Error as error:
        connection.rollback()
        raise MigrationError(f"Couldn't write to the collection, nothing was changed: {error}") from error
    return backup_path


def _new_card_position(cursor, note_id):
    """
    Put a reset card back near its original place in the new-card queue: next to
    the new card imported just before it (notes are numbered in import order).
    """
    previous = cursor.execute(
        "SELECT due FROM cards WHERE type = ? AND nid < ? ORDER BY nid DESC LIMIT 1",
        (CARD_TYPE_NEW, note_id)).fetchone()
    if previous:
        return previous[0]
    last = cursor.execute("SELECT MAX(due) FROM cards WHERE type = ?", (CARD_TYPE_NEW,)).fetchone()
    return (last[0] or 0) + 1


def _log_summary(summary, elapsed_seconds, log):
    log(f"\n{'=' * 60}")
    log(f"Done in {elapsed_seconds:.1f}s.")
    log(f"  Cardbox words         : {summary.cardbox_words}")
    log(f"  Migrated              : {summary.migrated}")
    log(f"  Not in deck (skipped) : {summary.not_in_deck}")
    log(f"  Already studied in Anki (kept): {summary.kept_studied_in_anki}")
    log(f"  Reset to new          : {summary.reset_to_new}  (scheduled by mistake by an earlier migration)")
    if summary.dry_run:
        log("  (Dry run — no actual changes were written)")
    else:
        log("  Open Anki to verify. When you sync, choose 'Upload to AnkiWeb'.")
