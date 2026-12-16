import sqlite3
from html import escape
from .common import make_deck_id, parse_definition, POS_MAP
import os
import sys
from pathlib import Path
import genanki
from .anki_css import default_defs_css, custom_defs_css

# The font for the word on Definitions cards. Like the tile font, it's bundled in
# sys._MEIPASS when running as a PyInstaller .exe, and sits next to this file otherwise.
# The leading underscore stops Anki's "Check Media" from deleting it as unused.
_assets_base = Path(sys._MEIPASS) if getattr(sys, 'frozen', False) else Path(__file__).resolve().parent
word_font_path = _assets_base / "assets" / "_gabarito.ttf"


def parse_file(filepath, db_path):
    cards = {}

    with open(filepath, 'r', encoding='utf-8') as f:
        words = [line.strip().upper() for line in f if line.strip()]

    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        BATCH_SIZE = 900

        for i in range(0, len(words), BATCH_SIZE):
            batch = words[i:i + BATCH_SIZE]
            placeholders = ','.join('?' for _ in batch)
            query = f"""
            SELECT word, is_front_hook, is_back_hook, front_hooks, back_hooks, definition
                FROM words 
                WHERE word IN ({placeholders})
            """
            cursor.execute(query, batch)
            results = cursor.fetchall()

            for word, is_front_hook, is_back_hook, front_hooks, back_hooks, def_text in results:
                # The front shows only the word, so the hooks don't give the answer away.
                # They go on the back, above the definition.
                question = word
                hooks_line = build_hooks_line(word, is_front_hook, is_back_hook, front_hooks, back_hooks)

                # Tag part of speech for each definition and alt spellings
                tags = set()
                definitions = [d.strip() for d in def_text.split(' / ') if d.strip()]
                for d in definitions:
                    try:
                        root, clean_def, alt_spellings, pos, conj = parse_definition(d)
                    except ValueError:
                        continue

                    if pos in POS_MAP:
                        tags.add(POS_MAP[pos])
                    if alt_spellings:
                        tags.add("alternate_spellings")

                if is_front_hook or is_back_hook:
                    tags.add("inner_hook")

                cards[question] = {
                    "hooks_line": hooks_line,
                    "answer": def_text,
                    "tags": sorted(tags)
                }

    return cards


def build_hooks_line(word, is_front_hook, is_back_hook, front_hooks, back_hooks):
    """HTML for 'front hooks ·WORD· back hooks', with · marking inner hooks."""
    display_word = word
    if is_front_hook:
        display_word = '·' + display_word
    if is_back_hook:
        display_word = display_word + '·'
    return (
        "<div class='hooks-line'>"
        f"<span class='front-hooks'>{escape(front_hooks or '')}</span>"
        f"<span class='hooked-word'>{escape(display_word)}</span>"
        f"<span class='back-hooks'>{escape(back_hooks or '')}</span>"
        "</div>"
    )


STUDYCADE_NEIGHBORHOOD_URL = "https://www.studycade.com/neighborhood"


def front_template():
    """Front of the card: the word, linked to its Neighborhood on Studycade (like the tiles on Anagrams cards)."""
    return f"<a class='word-link' href='{STUDYCADE_NEIGHBORHOOD_URL}?query={{{{text:Question}}}}'>{{{{Question}}}}</a>"


def build_answer_html(data):
    # The answer: the word with its hooks, then the definition right under it (no divider line).
    return data["hooks_line"] + f"<div class='definition-answer'>{data['answer']}</div>"


# The back of the card repeats the front ({{FrontSide}}), so the Studycade link is still there
# once the answer is shown. id="answer" marks where the answer starts, so Anki scrolls to it on long cards.
BACK_TEMPLATE = '{{FrontSide}}<div id="answer" class="definition-back {{Tags}}">{{Answer}}</div>'

def write_csv_for_anki(cards: dict, deck_name: str, save_folder: str | None = None) -> str:
    """
    Writes a CSV with columns that exactly match the note type's field order.
    """
    import csv

    if save_folder is None:
        save_folder = os.path.join(os.getcwd(), "Anki Decks")
    os.makedirs(save_folder, exist_ok=True)

    csv_path = os.path.join(save_folder, f"{deck_name}.csv")

    # Deterministic order: alphabetical by Question
    items = sorted(cards.items(), key=lambda kv: kv[0])

    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f, quoting=csv.QUOTE_ALL)
        for question, data in items:
            w.writerow([question, build_answer_html(data)])

    print(f"CSV saved to: {csv_path}")
    return csv_path


def create_anki_deck(cards, deck_name, save_folder=None, use_custom_css=False):
    deck_id = make_deck_id(deck_name)

    # Create "Anki Decks" folder if it doesn't exist
    if save_folder is None:
        save_folder = os.path.join(os.getcwd(), "Anki Decks")

    os.makedirs(save_folder, exist_ok=True)
    output_file = os.path.join(save_folder, f"{deck_name}.apkg")


    model = genanki.Model(
        1443640762,
        'Definitions Model',
        fields=[{'name': 'Question'}, {'name': 'Answer'}],
        templates=[{
            'name': 'Card 1',
            'qfmt': front_template(),
            'afmt': BACK_TEMPLATE
        }],
        css=custom_defs_css() if use_custom_css else default_defs_css()
    )

    deck = genanki.Deck(deck_id, deck_name)

    for word, data in cards.items():
        note = genanki.Note(
            model=model,
            fields=[word, build_answer_html(data)],
            tags=data['tags']
        )
        deck.add_note(note)


    # Ship the word font (Gabarito) inside the deck, so the cards look the same on every device
    package = genanki.Package(deck)
    if word_font_path.exists():
        package.media_files = [str(word_font_path)]
    package.write_to_file(output_file)
    print(f"Anki deck '{deck_name}' saved to: {output_file}")
