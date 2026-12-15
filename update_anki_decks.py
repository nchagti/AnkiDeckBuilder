#!/usr/bin/env python3
r"""
update_anki_decks.py

Brings the Anagrams and Definitions decks already in your Anki collection up to
date with this version of the Anki Deck Builder, without touching your review
history, scheduling or tags. Give it a lexicon database (--db, any lexicon) to
also refresh your definitions; leave --db out to keep your cards' words and
definitions as they are and update only their formatting.

Each card keeps the way it was built (tile order, which details the back shows,
inner hooks, lexicon symbols, color-coding), and pictures you added to
definitions stay with their word. Fields that newer versions use are added to
older decks. A backup of collection.anki2 is saved next to it first (turn off
with --no-backup).

The same update is available in the GUI (gui_deck_builder.py, "Update Decks" tab).

IMPORTANT: Anki must be closed before running this script.

Requirements: no extra packages needed

Usage:
    # Windows (Command Prompt):
    python update_anki_decks.py ^
        --collection "C:\Users\you\AppData\Roaming\Anki2\ProfileName\collection.anki2" ^
        --db "path\to\lexicon.db"

    # macOS:
    python3 update_anki_decks.py \
        --collection "~/Library/Application Support/Anki2/ProfileName/collection.anki2" \
        --db "path/to/lexicon.db"

    # Linux:
    python3 update_anki_decks.py \
        --collection "~/.local/share/Anki2/ProfileName/collection.anki2" \
        --db "path/to/lexicon.db"

    # Formatting only, keeping your definitions (any OS):
    python update_anki_decks.py --collection ...

    # See what would change first (any OS):
    python update_anki_decks.py --collection ... --db ... --dry-run

    # Keep your own CSS and Anagrams buttons as they are:
    python update_anki_decks.py --collection ... --db ... --keep-styling
"""

import argparse
import sys

from deck_builder.deck_updater import UpdateError, update_decks
from deck_builder.cardbox_migrator import MigrationError


def main():
    parser = argparse.ArgumentParser(
        description="Update Anagrams and Definitions decks already in Anki (direct SQLite write)")
    parser.add_argument("--collection", required=True, help="Path to collection.anki2")
    parser.add_argument("--db", default=None,
                        help="Path to a lexicon database (.db) to refresh definitions from. "
                             "Leave out to keep your definitions and update only the formatting.")
    parser.add_argument("--keep-styling", action="store_true",
                        help="Don't replace the decks' CSS or the Anagrams shuffle/reset/hint buttons "
                             "(use this if you've edited them yourself)")
    parser.add_argument("--dry-run", action="store_true",
                        help="Print what would change without changing anything")
    parser.add_argument("--no-backup", action="store_true",
                        help="Don't copy collection.anki2 before changing it")
    args = parser.parse_args()

    try:
        update_decks(args.collection, args.db, update_styling=not args.keep_styling,
                     dry_run=args.dry_run, backup=not args.no_backup)
    except (UpdateError, MigrationError) as error:
        print(f"ERROR: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
