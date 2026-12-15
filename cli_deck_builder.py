import argparse
import os
from deck_builder import anagram_deck_builder, leaves_deck_builder, defs_deck_builder

def main():
    parser = argparse.ArgumentParser(description="Create an Anki deck from a custom format")
    parser.add_argument('--input', '-i', required=True,
                        help='Input file: .txt for defs/anagrams, .csv or .jqz for leaves')
    parser.add_argument('--deck-name', '-d', required=True, help='Name of the Anki deck')
    parser.add_argument('--type', '-t', required=True,
                        choices=['leaves', 'defs', 'anagrams'], help='Type of deck to build')
    parser.add_argument('--db', help='Path to lexicon .db file (required for anagrams and defs type)')
    parser.add_argument('--color', '-c', action='store_true', help='Color-code Anagrams deck answers by number of anagrams, Leaves deck questions by leave value range, and Definitions deck answers by part of speech.')
    parser.add_argument('--tile-order', choices=['alpha', 'cons', 'vow'], default='alpha', help='Tile display order (alphabetical, consonants first, or vowels first) for Anagrams deck. Alphabetical sort by default')
    parser.add_argument('--output', '-o', default='Anki Decks', help='Output folder for the .apkg file')
    parser.add_argument('--lexicon-symbols', action='store_true',
                        help='Show lexicon symbols on anagram cards. Requires the lexicon_symbols column to be pre-populated in your .db file. Ignored for other deck types.')
    parser.add_argument('--format', '-f', choices=['apkg', 'csv', 'both'], default='apkg', help='Output format: apkg (default), csv, or both')

    # Anagrams deck: details to leave off the back of the card (all shown by default)
    parser.add_argument('--no-order', action='store_true',
                        help='Anagrams deck: hide the probability/playability order on the back of the card')
    parser.add_argument('--no-front-hooks', action='store_true',
                        help='Anagrams deck: hide front hooks on the back of the card')
    parser.add_argument('--no-back-hooks', action='store_true',
                        help='Anagrams deck: hide back hooks on the back of the card')
    parser.add_argument('--no-inner-hooks', action='store_true',
                        help='Anagrams deck: hide the inner hook dots (·) on the back of the card')
    parser.add_argument('--no-definitions', action='store_true',
                        help='Anagrams deck: hide definitions on the back of the card')

    args = parser.parse_args()

    os.makedirs(args.output, exist_ok=True)

    saved_files = []

    if args.type in ('anagrams', 'defs') and not args.db:
        parser.error(f"--db is required for {args.type} deck types")

    if args.type == 'anagrams':
        back_options = anagram_deck_builder.BackOfCardOptions(
            show_order=not args.no_order,
            show_front_hooks=not args.no_front_hooks,
            show_back_hooks=not args.no_back_hooks,
            show_inner_hooks=not args.no_inner_hooks,
            show_definitions=not args.no_definitions,
        )
        cards = anagram_deck_builder.build_cards(args.input, args.db, tile_order=args.tile_order,
                                                 show_lexicon_symbols=args.lexicon_symbols,
                                                 back_options=back_options)

        if args.format in ('apkg', 'both'):
            path = anagram_deck_builder.create_anki_deck(
                cards, args.deck_name, save_folder=args.output, use_custom_css=args.color
            )
            saved_files.append(path)
        if args.format in ('csv', 'both'):
            path = anagram_deck_builder.write_csv_for_anki(cards, args.deck_name, save_folder=args.output)
            saved_files.append(path)

    elif args.type == 'defs':
        cards = defs_deck_builder.parse_file(args.input, args.db)
        if args.format in ('apkg', 'both'):
            defs_deck_builder.create_anki_deck(
                cards, args.deck_name, save_folder=args.output, use_custom_css=args.color
            )
            saved_files.append(os.path.join(args.output, f"{args.deck_name}.apkg"))
        if args.format in ('csv', 'both'):
            path = defs_deck_builder.write_csv_for_anki(cards, args.deck_name, save_folder=args.output)
            saved_files.append(path)

    elif args.type == 'leaves':
        cards = leaves_deck_builder.parse_file(args.input)
        if args.format in ('apkg', 'both'):
            leaves_deck_builder.create_anki_deck(
                cards, args.deck_name, save_folder=args.output, use_custom_css=args.color
            )
            saved_files.append(os.path.join(args.output, f"{args.deck_name}.apkg"))
        if args.format in ('csv', 'both'):
            path = leaves_deck_builder.write_csv_for_anki(cards, args.deck_name, save_folder=args.output)
            saved_files.append(path)

    else:
        raise ValueError("Unknown deck type")

    if saved_files:
        print("Success! Generated\n" + "\n".join(saved_files))


if __name__ == '__main__':
    main()
