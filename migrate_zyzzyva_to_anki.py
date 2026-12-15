#!/usr/bin/env python3
r"""
migrate_zyzzyva_to_anki.py

Migrates Zyzzyva/Xerafin Leitner cardbox stats from Anagrams.db into
an existing Anki collection by writing directly to collection.anki2.
Only words in the cardbox are migrated; words that were quizzed but never
added to the cardbox stay new. A backup of collection.anki2 is saved next to
it first (turn off with --no-backup).

The same migration is available in the GUI (gui_deck_builder.py, "Import
Cardbox" tab).

IMPORTANT: Anki must be closed before running this script.

After running, open Anki. When you sync, choose "Upload to AnkiWeb".

Requirements: no extra packages needed

Usage:
    # Windows (Command Prompt):
    python migrate_zyzzyva_to_anki.py ^
        --db "path\to\Anagrams.db" ^
        --collection "C:\Users\you\AppData\Roaming\Anki2\ProfileName\collection.anki2" ^
        --deck "deckname"
 
    # Windows (PowerShell):
    python migrate_zyzzyva_to_anki.py `
        --db "path\to\Anagrams.db" `
        --collection "C:\Users\you\AppData\Roaming\Anki2\ProfileName\collection.anki2" `
        --deck "deckname"
 
    # macOS:
    python3 migrate_zyzzyva_to_anki.py \
        --db "path/to/Anagrams.db" \
        --collection "~/Library/Application Support/Anki2/ProfileName/collection.anki2" \
        --deck "deckname"
 
    # Linux:
    python3 migrate_zyzzyva_to_anki.py \
        --db "path/to/Anagrams.db" \
        --collection "~/.local/share/Anki2/ProfileName/collection.anki2" \
        --deck "deckname"
 
    # Dry run (any OS, add --dry-run to any of the above):
    python migrate_zyzzyva_to_anki.py --db ... --collection ... --deck "deckname" --dry-run
 
    # Test with a small batch first (recommended):
    python migrate_zyzzyva_to_anki.py ... --limit 10
"""

import argparse
import sys

from deck_builder.cardbox_migrator import MigrationError, migrate_cardbox


def main():
    parser = argparse.ArgumentParser(
        description="Migrate Zyzzyva/Xerafin cardbox stats to Anki (direct SQLite write)"
    )
    parser.add_argument("--db",         required=True, help="Path to Anagrams.db")
    parser.add_argument("--collection", required=True, help="Path to collection.anki2")
    parser.add_argument("--deck",       required=True, help="Anki deck name (exact, or parent)")
    parser.add_argument("--field",      default="Alphagram",
                        help="Note field containing the alphagram. Only needed for decks not made "
                             "with the Anki Deck Builder, which use the default: Alphagram")
    parser.add_argument("--dry-run",    action="store_true",
                        help="Print what would be done without making changes")
    parser.add_argument("--limit",      type=int, default=None,
                        help="Only process the first N cardbox words (for testing)")
    parser.add_argument("--no-backup",  action="store_true",
                        help="Don't copy collection.anki2 before changing it")
    args = parser.parse_args()

    try:
        migrate_cardbox(
            args.db, args.collection, args.deck, field_name=args.field,
            dry_run=args.dry_run, limit=args.limit, backup=not args.no_backup,
        )
    except MigrationError as error:
        print(f"ERROR: {error}")
        sys.exit(1)


if __name__ == "__main__":
    main()
