# Anki Deck Builder

Build study decks using Anki — the most flexible, customizable, and intelligent flashcarding tool available.

<div align="center">

<a href="https://github.com/nchagti/AnkiDeckBuilder/actions/workflows/build-windows.yml"><img alt="Windows x64 build status" src="https://img.shields.io/github/actions/workflow/status/nchagti/AnkiDeckBuilder/build-windows.yml?label=Windows%20x64&labelColor=d7eafc&color=e3f2ff&style=flat-square&logo=data%3Aimage%2Fsvg%2Bxml%3Bbase64%2CPHN2ZyB4bWxucz0naHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmcnIHZpZXdCb3g9JzAgMCAyNCAyNCc%2BPHBhdGggZmlsbD0nIzFmMWQyYicgZD0nTTMgM2g4LjV2OC41SDN6TTEyLjUgM0gyMXY4LjVoLTguNXpNMyAxMi41aDguNVYyMUgzek0xMi41IDEyLjVIMjFWMjFoLTguNXonLz48L3N2Zz4%3D"></a>
<a href="https://github.com/nchagti/AnkiDeckBuilder/actions/workflows/build-macos.yml"><img alt="macOS Apple Silicon · Intel build status" src="https://img.shields.io/github/actions/workflow/status/nchagti/AnkiDeckBuilder/build-macos.yml?label=macOS%20Apple%20Silicon%20%C2%B7%20Intel&labelColor=e3d2f0&color=eee3fe&style=flat-square&logo=apple&logoColor=1f1d2b"></a>
<a href="https://github.com/nchagti/AnkiDeckBuilder/actions/workflows/build-linux.yml"><img alt="Linux x64 build status" src="https://img.shields.io/github/actions/workflow/status/nchagti/AnkiDeckBuilder/build-linux.yml?label=Linux%20x64&labelColor=f0ddb0&color=fbf5e5&style=flat-square&logo=linux&logoColor=1f1d2b"></a>
<br>
<a href="https://github.com/nchagti/AnkiDeckBuilder/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/nchagti/AnkiDeckBuilder?label=latest&labelColor=ffcba4&color=ffe7d3&style=flat-square"></a>
<a href="https://github.com/nchagti/AnkiDeckBuilder/releases"><img alt="Total downloads" src="https://img.shields.io/github/downloads/nchagti/AnkiDeckBuilder/total?label=downloads&labelColor=bfe3e7&color=ddf6f6&style=flat-square"></a>
<a href="LICENSE.md"><img alt="License" src="https://img.shields.io/github/license/nchagti/AnkiDeckBuilder?label=license&labelColor=f4c6cc&color=fff0f0&style=flat-square"></a>

</div>

## Table of Contents

- [Why Anki?](#why-anki)
- [Using Premade CSW24 Decks](#using-premade-csw24-decks)
- [Making Your Own Decks](#making-your-own-decks)
  - [Using the command line](#using-the-command-line)
- [Importing your Cardbox from Zyzzyva/Xerafin](#importing-your-cardbox-from-zyzzyvaxerafin)
- [Updating Your Decks](#updating-your-decks)
- [Customizing Your Decks](#customizing-your-decks)
  - [Finding cards with tags](#finding-cards-with-tags)
  - [Searching and sorting by field](#searching-and-sorting-by-field)
  - [Example: prioritize high-probability bingos and JQXZ words](#example-prioritize-high-probability-bingos-and-jqxz-words)
  - [Appearance and study settings](#appearance-and-study-settings)


## Why Anki?

**Anki** combines the **best of the three major study tools** word game players already use:

1. It has a **Desktop** & **Mobile** app like **Zyzzyva**, so you can keep studying offline.
2. Like **Xerafin**, you can study on a **web-based interface** called AnkiWeb so you don't have to download an app—*and* Anki will **automatically schedule** what you have to study next so you don't have to manually add new words to your cardbox every week. 
3. Anki's **FSRS algorithm** was the original inspiration behind **WordVault** *and* features an optimizer that uses machine learning to learn your memory patterns and to find parameters that best fit your review history  

If that's not enough, unlike other tools:
* Anki lets you upload **100k+ questions** per deck (so you can add the *entire dictionary* to your cardbox).
* Using the Anki Deck Builder, you can study **anagrams, leave values, *and* definitions**.
* The Anagrams Deck mobilizes [Anki's superpowered search feature](https://docs.ankiweb.net/searching.html), allowing you to search for *hyper-specific queries* like "all top 5000 probability 7-letter words that have only one anagram and are also nouns" **on your phone**. In this case, you'd search for ``tag:len7::prob::1-5000 tag:anagrams_1 tag:noun``. See [Customizing Your Decks](#customizing-your-decks) for more searches like this.

## Using Premade CSW24 Decks

Getting started with Anki is fast and easy.

### Step 1: Set up Anki

1. Create a [free AnkiWeb account](https://ankiweb.net/account/signup).
2. Download Anki for free on your [desktop](https://apps.ankiweb.net/) and/or your phone.*

> \***On iPhone or iPad**, AnkiMobile is a one-time $25 payment. If you'd rather not purchase it, you can use Anki on your desktop to import decks and then study on your phone at [AnkiWeb](https://ankiweb.net/). AnkiWeb lacks some features, though, so you won't get all the customization options.

### Step 2: Download a deck

Find the row that describes you:

| You are... | Download |
| --- | --- |
| **New to Anki** and a **beginner/intermediate** CSW player | One of the [Beginner-Intermediate collection packages](https://github.com/nchagti/AnkiDeckBuilder/tree/main/Sample_Anki_Decks/CSW24_Anagrams_decks/Beginner-Intermediate%20Collection%20Packages) (`.colpkg`) |
| **New to Anki** and an **expert** CSW player | One of the [Expert collection packages](https://github.com/nchagti/AnkiDeckBuilder/tree/main/Sample_Anki_Decks/CSW24_Anagrams_decks/Experts%20Decks%20Collection%20Packages) (`.colpkg`) |
| **Already using Anki** for other decks | One of the [individual decks](https://github.com/nchagti/AnkiDeckBuilder/tree/main/Sample_Anki_Decks/CSW24_Anagrams_decks/Individual%20decks) (`.apkg`). After importing it, **turn on FSRS** in the deck's options. |
| An **NWL/WOW** player | There are no premade decks yet, but you can [make your own](#making-your-own-decks). |

Each folder has the same deck in three tile orders: alphabetical, consonants first, or vowels first. Pick the one you prefer.

> [!WARNING]
> **If you already have decks in Anki, don't import a `.colpkg` file.** A collection package replaces your entire collection, so you would lose all your other decks. Use one of the individual decks (`.apkg`) instead.

### Step 3: Import the deck into Anki

- **Desktop**: In Anki, click **Import File** and choose the file you downloaded.
- **Android**: When the download finishes, your phone will give you the option to open the file in AnkiDroid.
- **iPhone or iPad**: Open your Downloads folder in the Files app and tap the file to open it in AnkiMobile.

Tada! The words now come at you in the order that you're supposed to learn them. Refer to [Customizing Your Decks](#customizing-your-decks) for tips on how to use the tags or the Fields to make specific decks, the Styling section to customize the cards to your liking, and the Study Options to change how often/how many of each type of card you get!

You can even migrate your Zyzzyva and Xerafin cardbox progress by following [these steps](#importing-your-cardbox-from-zyzzyvaxerafin). When there's a new release, you can [update your decks](#updating-your-decks) without losing your progress.

> **Tip**: While you study, click the tiles on the front of a card to open that alphagram's Neighborhood on [Studycade](https://www.studycade.com).

## Making Your Own Decks

The Anki Deck Builder turns a list of words or alphagrams into an Anki deck. It can make three types of decks:

- **Anagrams**: the usual flashcards where you test yourself on the anagrams for each alphagram.
- **Definitions**: test yourself on word definitions.
- **Leaves**: test yourself on leave values.

> In the Anagrams and Definitions decks, click the tiles or the word on the front of the card to wander through its Neighborhood on [Studycade](https://www.studycade.com).

### Step 1: Install the Anki Deck Builder

First, [set up Anki](#step-1-set-up-anki) if you haven't already. Then:

Download the file for your computer from the [latest Release](https://github.com/nchagti/AnkiDeckBuilder/releases) (under **Assets**), then follow the steps for your system below.

| System | File to download |
| --- | --- |
| Windows | `AnkiDeckBuilder-<version>-Windows-x64.zip` |
| Mac with Apple Silicon (M1, M2, M3, ...) | `AnkiDeckBuilder-<version>-macOS-arm64.zip` |
| Mac with an Intel processor | `AnkiDeckBuilder-<version>-macOS-x86_64.zip` |
| Linux | `AnkiDeckBuilder-<version>-Linux-x86_64.tar.gz` |

> Not sure which Mac you have? Click the Apple menu (top-left corner) → **About This Mac**. If it lists a **Chip** starting with "Apple", get the `arm64` file. If it lists an Intel **Processor**, get the `x86_64` file.

- **Windows**: **Extract** the `AnkiDeckBuilder` folder from the zip to an accessible location (like your Downloads folder). Its name includes the version number, e.g. `AnkiDeckBuilder v1.8`. From inside the extracted folder, double-click the .exe with the same name (e.g. `AnkiDeckBuilder v1.8.exe`).

  > **Important**: Make sure to *extract the entire* `AnkiDeckBuilder` *folder.* The .exe **will not run** without the `_internal` folder bundled inside it.
  >
  > If Windows shows "Windows protected your PC", click **More info**, then **Run anyway**. This appears because the app isn't signed with a paid certificate.

- **macOS**: Double-click the zip to unzip it, then drag `AnkiDeckBuilder.app` into your **Applications** folder.

  The app isn't signed by Apple, so macOS blocks it the first time you open it:
  1. Double-click `AnkiDeckBuilder.app`. When macOS says it can't verify the app, click **Done** (not **Move to Trash**).
  2. Open **System Settings** → **Privacy & Security**, scroll down to the message about AnkiDeckBuilder, and click **Open Anyway**. Confirm with your password if asked.
  3. From then on, the app opens normally.

  > If macOS says the app "is damaged and can't be opened", open **Terminal** and run the command below, then open the app again:
  > ```
  > xattr -dr com.apple.quarantine /Applications/AnkiDeckBuilder.app
  > ```

- **Linux**: Extract the archive and run the program inside the `AnkiDeckBuilder` folder:
  ```
  tar -xzf AnkiDeckBuilder-*-Linux-x86_64.tar.gz
  ./AnkiDeckBuilder/AnkiDeckBuilder
  ```
  > **Important**: Keep the whole `AnkiDeckBuilder` folder together. The program **will not run** without the `_internal` folder next to it. The Linux build needs a distro from 2022 or newer (e.g. Ubuntu 22.04+, Debian 12+, Fedora 36+).

- **Windows, macOS and Linux, from source**: Clone this repo and double-click `gui_deck_builder.py`.
  > Note: This presumes you have Python with Tk installed.

- **Command line**: see [Using the command line](#using-the-command-line).

### Step 2: Gather your word list and lexicon database

- **Word list**: For Anagrams and Definitions decks, make a `.txt` file with one word or alphagram per line. For Leaves decks, use a `.csv` or `.jqz` file of leaves and their values.

  Include *all* the words you want to study, even ones you'll get to much later. This becomes your Main Deck, which you can split into subdecks afterwards (see [Customizing Your Decks](#customizing-your-decks)).

- **Lexicon database** (`.db`, for Anagrams and Definitions decks): I recommend the [2nd ed. CSW24 Crowdsourced Definitions](https://github.com/jvc56/CrowdsourcedDefs/blob/main/editions/2/CSW24.zip), but you can also  find lexicon database files in Zyzzyva. Common locations:
    - Windows (Collins Zyzzyva): `C:\Users\<your name>\.collinszyzzyva\lexicons`
    - Windows (NASPA Zyzzyva): `C:\Users\<your name>\Zyzzyva\lexicons`
    - MacOS and Linux (Collins Zyzzyva): `~/.collinszyzzyva/lexicons`
    - MacOS and Linux (NASPA Zyzzyva): `~/Zyzzyva/lexicons`

### Step 3: Create the deck

1. Open the Anki Deck Builder. In the **Create Deck** tab, enter a deck name and choose the deck type.
2. Choose your options:
    - **Color-coding**: by number of anagrams (Anagrams), leave value (Leaves) or part of speech (Definitions).
    - **Tile order** (Anagrams): alphabetical, consonants first or vowels first.
    - **Back of card** (Anagrams): probability/playability order, definitions, front hooks, back hooks, inner hooks and lexicon symbols. Everything but lexicon symbols is on by default.
3. Select your list of words/alphagrams and lexicon database.
4. Optionally, choose where to save the deck. If you don't, it's saved in an `Anki Decks` folder in the working directory.
5. Choose the output format (`.apkg` for a new deck) and click **Create Deck**. The message under the button shows where your deck was saved.

![The Create Deck tab of the Anki Deck Builder](docs/images/gui_create_deck.png)

> To bring cards that are already in your Anki up to date, use the **Update Decks** tab instead (see [Updating Your Decks](#updating-your-decks)). The CSV output is only needed if you're importing into Anki some other way.

### Step 4: Import your deck into Anki

Open Anki on your computer, click **Import File**, and choose the `.apkg` file you just made. That's it! 

Adding more questions to an existing deck later? No problem. Just import another `.apkg` file with the **same deck name** to add words to it.

Next, see [Customizing Your Decks](#customizing-your-decks) to split your deck into subdecks and choose what you study first. If you're coming from Zyzzyva or Xerafin, you can also [migrate your cardbox](#importing-your-cardbox-from-zyzzyvaxerafin).

### Using the command line

You can also build decks with `cli_deck_builder.py`. Here's a breakdown of its arguments:

| Shortform | Longform          | Required  | Default      | Description                                                                                            |
| ----- | ------------- | --------- | ------------ | ------------------------------------------------------------------------------------------------------ |
| `-i`  | `--input`     |  Yes     | —            | Input file. Use `.txt` for defs/anagrams, `.csv` or `.jqz` for leaves.                                 |
| `-d`  | `--deck-name` |  Yes     | —            | Name of the output fille.                                                                                 |
| `-t`  | `--type`      |  Yes     | —            | Deck type: `leaves`, `defs`, or `anagrams`.                                                            |
| —     | `--db`        | Sometimes | —            | Path to lexicon `.db` file (required for `anagrams` and `defs`).                                       |
| `-c`     | `--color`     | No        | `False`      | Enable color-coding: number of anagrams (Anagrams), leave value ranges (Leaves), or part of speech (Defs). |
| —     | `--tile-order` | No       | `alpha`      | Tile display order for Anagrams decks: `alpha` (alphabetical), `cons` (consonants first), or `vow` (vowels first). |
| —     | `--lexicon-symbols` | No  | `False`      | Show lexicon symbols on anagram cards. Requires the `lexicon_symbols` column to be pre-populated in your `.db` file. Ignored for other deck types. |
| `-o`  | `--output`    | No        | `Anki Decks`  | Output folder for generated files. ``Anki Decks`` folder created in working directory if no output path is provided.                                                                     |
| `-f`  | `--format`    | No        | `apkg`       | Output format: `apkg` (default), `csv`, or `both`.                                                     |
| —     | `--no-order`  | No        | `False`      | Anagrams deck: hide the probability/playability order on the back of the card.                        |
| —     | `--no-front-hooks` | No   | `False`      | Anagrams deck: hide front hooks on the back of the card.                                               |
| —     | `--no-back-hooks` | No    | `False`      | Anagrams deck: hide back hooks on the back of the card.                                                |
| —     | `--no-inner-hooks` | No   | `False`      | Anagrams deck: hide the inner hook dots (`·`) on the back of the card.                                 |
| —     | `--no-definitions` | No   | `False`      | Anagrams deck: hide definitions on the back of the card.                                               |



- **Example**: Generate an Anagrams deck with color coding saved to ``Anki Decks`` in the working directory: 
  ```
  python cli_deck_builder.py -i words.txt -d MainDeck -t anagrams --db <path to .db file> -c
  ```

- **Example**: Generate a Leaves deck, saved to `./LeavesDecks`:
  ```
  python cli_deck_builder.py -i common_leaves.csv -d CommonLeaves -t leaves -o LeavesDecks
  ```

- **Example**: Generate an Anagrams deck with only the words and hooks on the back (no order numbers or definitions):
  ```
  python cli_deck_builder.py -i words.txt -d MainDeck -t anagrams --db <path to .db file> --no-order --no-definitions
  ```

## Importing your Cardbox from Zyzzyva/Xerafin

You can migrate your Zyzzyva and Xerafin cardbox progress into Anki. Every word in your cardbox will keep its schedule. 

**What you need**:
- An Anagrams deck in Anki that includes the words in your cardbox. [Make your own](#making-your-own-decks) or use a [premade deck](#using-premade-csw24-decks). Use the same lexicon as your cardbox.
- Your cardbox file, `Anagrams.db`, from Zyzzyva or Xerafin. In Zyzzyva, you can find it in the `quiz/data/<LEXICON>` folder (next to the `lexicons` folder listed in [Step 2](#step-2-gather-your-word-list-and-lexicon-database) of Making Your Own Decks).

### How to migrate your cardbox

1. **Close Anki.** The migrator writes to your Anki collection directly, and Anki can't be open while it does.
2. Open the Anki Deck Builder and go to the **Import Cardbox** tab.
3. Click **Select Anagrams.db** and choose your cardbox file.
4. Click **Select collection.anki2** and choose your Anki collection. It's in the folder named after your Anki profile (e.g. `User 1`) inside Anki's data folder:
    - Windows: `%APPDATA%\Anki2\<profile>\collection.anki2`
    - macOS: `~/Library/Application Support/Anki2/<profile>/collection.anki2`
    - Linux: `~/.local/share/Anki2/<profile>/collection.anki2`
5. Choose a **Deck**. This is the name of the deck that you created in Anki which will be updated with your cardbox information.
6. Click **Preview (no changes)**. The log lists each word in your cardbox with the schedule it will get in Anki, followed by a summary. Check that most of your cardbox was found in the deck (`Not in deck` means that there are words in your cardbox that are not in your Anki deck. If this is the case, run the Anki Deck Builder with the missing words and import the .apkg file into your Anki.).
7. Click **Migrate Cardbox** and confirm.
8. Open Anki and check your deck. Sync your deck (**Upload to AnkiWeb**) so that AnkiWeb and your other devices get the migrated schedule.

![The Import Cardbox tab of the Anki Deck Builder after a preview](docs/images/gui_import_cardbox.png)

### Heads up

- **Your collection is backed up first.** Before anything changes, a copy is saved next to it as `collection.anki2.before-cardbox-migration-<date>`. To undo the migration, close Anki and put the backup back in place of `collection.anki2`.
- **It's safe to run the migration again.** Cards you've already reviewed in Anki keep their Anki history and are not overwritten.
- **Used an earlier version of the migration script?** Running this version resets the cards it scheduled by mistake (words that were never in your cardbox) back to new.

### From the command line

```
python migrate_zyzzyva_to_anki.py --db <path to Anagrams.db> --collection <path to collection.anki2> --deck <deck name> --dry-run
```
`--dry-run` is the same as **Preview**: leave it off to make the changes. Add `--no-backup` to skip the backup. For an Anagrams deck that wasn't made with the Anki Deck Builder, add `--field <name>` to name the field that holds the alphagram (decks made with the Anki Deck Builder use `Alphagram`).

## Updating Your Decks

The **Update Decks** tab brings the Anagrams and Definitions decks already in your Anki up to date with the newest version of the Anki Deck Builder, **without losing any of your progress**.

This also allows you to **optionally** update definitions from any lexicon (e.g. a new Crowdsourced Definitions edition).

**What gets updated**:
- **Features your cards may be missing**, such as the `FrontHooks` and `BackHooks` fields for [searching](#searching-and-sorting-by-field), the shuffle/reset/hint buttons, the tile font, tiles that shrink to fit long words on your phone, definitions that wrap, and the hyperlink to each alphagram's Neighborhood on Studycade.
- **Definitions decks** get the new card layout: no hooks visible on the front of the card, the word in large capitals (Gabarito font) that stays at the top, still linked to Studycade, once the answer is shown, and the hooked word with its definition underneath.
- **Definitions, hooks, etc.**, if you choose a lexicon database.

**What stays the same**:
- Your **review history, schedule, tags and subdecks**.
- **How each card was built**: tile order, what the back of the card shows (order, hooks, inner hooks, definitions, lexicon symbols), and whether color-coding is on or off.
- **Anything you added under a definition**, like pictures.

### How to update your decks

1. **Sync everything first.**
2. **For extra safety, export a backup:** in Anki, go to **File > Export**, choose **Anki Collection Package (.colpkg)** and save it somewhere safe. If anything goes wrong, you can import it to get back to where you were.
3. **Close Anki.** The updater writes to your Anki collection directly, and Anki can't be open while it does.
4. Get the [latest version](https://github.com/nchagti/AnkiDeckBuilder/releases) of the Anki Deck Builder and, if you want new definitions, a lexicon database for your lexicon (see [Step 2](#step-2-gather-your-word-list-and-lexicon-database) of Making Your Own Decks). Open the Deck Builder and go to the **Update Decks** tab.
5. Click **Select collection.anki2** and choose your Anki collection. It's in the folder named after your Anki profile (e.g. `User 1`) inside Anki's data folder:
    - Windows: `%APPDATA%\Anki2\<profile>\collection.anki2`
    - macOS: `~/Library/Application Support/Anki2/<profile>/collection.anki2`
    - Linux: `~/.local/share/Anki2/<profile>/collection.anki2`
6. **Optional**: to update your definitions, click **Select .db File** and choose your lexicon database. Skip this to keep your definitions as they are.
7. Leave **Update styling and buttons** checked, unless you've edited your decks' styling (CSS) or buttons yourself and want to keep your version.
8. Click **Preview (no changes)**. The log shows how many cards will be updated, how many get a new definition (if you chose a lexicon database), and what else will change.
9. Click **Update Decks** and confirm.
10. Open Anki and look through a few cards, then sync. If the updater added fields to your deck, Anki asks how to sync: choose **Upload to AnkiWeb**. Your other devices will then download the updated decks.

![The Update Decks tab of the Anki Deck Builder after a preview](docs/images/gui_update_decks.png)

### Heads up

- **Your collection is backed up first.** Before anything changes, a copy is saved next to it as `collection.anki2.before-deck-update-<date>`. To undo the update, close Anki and put the backup back in place of `collection.anki2`.
- **Lexicon symbols**: if your cards show lexicon symbols and you choose a lexicon database, its `lexicon_symbols` column has to be filled in (Zyzzyva can build one for you). The updater stops and tells you if it isn't, so your symbols aren't lost. Updating without a lexicon database keeps them as they are.
- **Words that aren't in the lexicon database** (for example, from a different lexicon) keep their definitions; only their formatting is updated. They're listed in the log.
- **Leaves decks** aren't changed.
- **Missing fields are added for you.** Older Anagrams decks get any fields they're missing, in the same order as new decks, and fields you added yourself stay. That's why Anki asks for a one-way sync afterwards.

### From the command line

```
python update_anki_decks.py --collection <path to collection.anki2> --db <path to .db file> --dry-run
```
`--db` is optional: leave it out to keep your definitions and update only the formatting. `--dry-run` is the same as **Preview**: leave it off to make the changes. Add `--keep-styling` to keep your own styling and buttons, and `--no-backup` to skip the backup.


## Customizing Your Decks

Since FSRS is best trained on a global context, it's a good idea to **create a Main Deck** with a *lot* of questions and, within that Main Deck, **multiple subdecks** with different types of questions. Subdecks let you prioritize what you study: more top-probability bingos than JQXZ words, for example.

The Anki Deck Builder **automatically adds tags and fields** to every card, so you can use Anki's powerful [search](https://docs.ankiweb.net/searching.html) to pick out exactly the words you want.

### Finding cards with tags

In Anki, click **Browse** and type a search in the search bar. A few rules for combining searches:

- Searches separated by a space must **all** match: `tag:len7 tag:anagrams_1` finds 7-letter alphagrams with exactly one anagram.
- `OR` finds cards that match **either**. Put it in parentheses when you combine it with anything else: `deck:Anagrams (tag:len7 OR tag:len8)`.
- `-` **excludes**: `tag:len7 -tag:len7::jqxz` finds 7s without a J, Q, X or Z.
- `*` matches anything: `tag:len*::jqxz` finds JQXZ words of every length.
- Put deck names with spaces in quotes: `"deck:My Anagrams"`.

**Anagrams deck tags**

| To find... | Search for |
| --- | --- |
| Alphagrams of a given length (here, 7) | `tag:len7` |
| Alphagrams with exactly 1 anagram | `tag:anagrams_1` |
| Alphagrams with more than 1 anagram (here, 7s) | `tag:len7 -tag:anagrams_1` |
| 6s with exactly 2 vowels | `tag:len6::vowels::2` |
| Vowel-heavy racks (here, 7s with 4+ vowels) | `tag:len7::vowel_dump` |
| Consonant-heavy racks (no vowels, or only 1 in 5-8 letter words) | `tag:consonant_dump` |
| Words with a J, Q, X or Z (here, 5s) | `tag:len5::jqxz` |
| The top 1000 7s by probability | `tag:len7::prob::1-1000` |
| The 8s ranked 1001-2000 by probability | `tag:len8::prob::1001-2000` |
| The top 500 4s by playability | `tag:len4::play::1-500` |
| One specific word's probability rank (here, the 7 ranked 29th) | `tag:len7::prob::29` |
| High Fives (5s that start or end with F, H, K, V, W or Y, without J, Q, X or Z) | `tag:high_five` |
| A part of speech (also `verb`, `adjective`, `adverb`, ...) | `tag:noun` |
| Words with alternate spellings | `tag:alternate_spellings` |

Probability and playability ranges come in blocks of 500 (`1-500`, `501-1000`, ...), 1000 (`1-1000`, `1001-2000`, ...), 5000 and 10000, based on the alphagram's best-ranked anagram.

Mix and match them for hyper-specific study lists:

| To find... | Search for |
| --- | --- |
| Top 5000 7s with only one anagram that are also nouns | `tag:len7::prob::1-5000 tag:anagrams_1 tag:noun` |
| Top 1000 7s and 8s | `tag:len7::prob::1-1000 OR tag:len8::prob::1-1000` |
| Vowel-heavy 7s and 8s outside the top 10000 | `(tag:len7::vowel_dump OR tag:len8::vowel_dump) -tag:len7::prob::1-10000 -tag:len8::prob::1-10000` |
| JQXZ 4s and 5s with 2 vowels | `(tag:len4::jqxz OR tag:len5::jqxz) (tag:len4::vowels::2 OR tag:len5::vowels::2)` |

**Definitions deck tags**: part of speech (`tag:noun`, `tag:verb`, ...), `tag:alternate_spellings`, and `tag:inner_hook` (words that are hooks of shorter words).

**Leaves deck tags**: leave length (`tag:length::2`), blanks (`tag:blanks::no`, `tag:blanks::yes::1`), and leave value range (`tag:leave_value::16-20`, `tag:leave_value::-5to-1`).

### Searching and sorting by field

You can also search the information stored in each card's fields by typing `FieldName:value`. The Anagrams deck has these fields: `Alphagram`, `SortedAlphagram`, `Anagrams`, `FirstWord`, `FrontHooks`, `BackHooks`, `Length`, `NumVowels`, `NumUniqueLetters`, `PointValue`, `ProbOrderList`, `PlayOrderList`, `ProbSortKey`, `PlaySortKey` and `NumAnagrams`.

| To find... | Search for |
| --- | --- |
| Alphagrams where an anagram takes a back hook S | `BackHooks:*s*` |
| Alphagrams with no front hooks | `FrontHooks:` |
| Alphagrams worth exactly 10 points | `PointValue:10` |
| 7s with no repeated letters | `tag:len7 NumUniqueLetters:7` |
| 7s and 8s with an anagram that ends in -INGS | `(Anagrams:*INGS OR Anagrams:*INGS,*) (tag:len7 OR tag:len8)` |

The `Anagrams` field lists all of an alphagram's anagrams, separated by commas (`ANGRIES, EARINGS, ERASING, ...`). A field search checks the whole field, so in the -INGS example `*INGS` only finds an -INGS word at the end of the list, and `*INGS,*` finds one anywhere else (followed by a comma). 

**Numeric searches (Anki 26.11 and later)**: number fields can be compared with `=`, `<`, `<=`, `>` and `>=`, so you aren't limited to the fixed probability ranges in the tags.

| To find... | Search for |
| --- | --- |
| 7s and 8s of probability 351-700 | `Length>=7 Length<=8 ProbSortKey>350 ProbSortKey<=700` |
| Top 5000 playable multi-anagram 8s | `Length=8 NumAnagrams>=2 PlaySortKey<=5000` |
| Vowel-heavy 8s | `Length=8 NumVowels>=5` |
| High-scoring 5s | `Length=5 PointValue>=14` |

To sort the Browser by probability or playability, open **Tools > Manage Note Types**, select the `Anagram Model` note type, click **Fields**, choose `ProbSortKey` (or `PlaySortKey`) and tick **Sort by this field in the browser**. Then sort by the **Sort Field** column.


### Example: prioritize high-probability bingos and JQXZ words

Say your Main Deck is called `Anagrams`. You want to learn the top 1000 7- and 8-letter words by probability and the JQXZ words, with more bingos than JQXZ words each day. You'll split it into three subdecks: `High_Prob_Bingos`, `JQXZ_words`, and `Everything_Else`.

1. **After** importing your Main Deck, click **Create Deck** in Anki and name it `Anagrams::High_Prob_Bingos`. This creates an empty subdeck inside your Main Deck.
2. Click **Browse** and search for the words that belong in it:
   `deck:Anagrams Length>=7 Length<=8 ProbSortKey<=1000`
   This uses the [numeric field search](#searching-and-sorting-by-field), so you can change `1000` to any cutoff you like, such as `ProbSortKey<=1500`, or use `PlaySortKey` to pick words by playability instead. On Anki versions before 26.11, use the tags instead: `deck:Anagrams (tag:len7::prob::1-1000 OR tag:len8::prob::1-1000)`.
3. Select all cards (`Ctrl + A` on Windows or `Cmd + A` on macOS), right-click them, and click **Change Deck**. Choose `Anagrams::High_Prob_Bingos`.
4. Repeat steps 1-3 for a subdeck called `Anagrams::JQXZ_words`, using the search:
   `deck:Anagrams -deck:Anagrams::High_Prob_Bingos tag:len*::jqxz`
5. Repeat steps 1-3 for a subdeck called `Anagrams::Everything_Else`, using this search to find every card not already in a subdeck:
   `deck:Anagrams -deck:Anagrams::High_Prob_Bingos -deck:Anagrams::JQXZ_words`
6. For each subdeck, set the daily new card limit and review limit in the deck's options. Give the bingos a higher limit than the JQXZ words, and the JQXZ words a higher limit than everything else. You'll then see **more** high-probability words than JQXZ words, and **more** JQXZ words than all other words.
7. Make sure the Main Deck's limits are **at least as high as the subdecks' limits combined**. I recommend setting the review limit to 9999 (so you don't miss out on any reviews that are due) and adjusting the number of new cards to manage the workload.

Not ready for some words yet? Suspend them, or set that subdeck's new card limit to 0 until you are.

### Appearance and study settings

* **Appearance**:
  - The Anki Deck Builder provides **Zyzzyva-style formatting by default**.
  - It also includes **optional color-coding** for:
      - Alphagram answers by anagram count
      - Leaves by the leave-value range, and
      - (soon) Definitions by part of speech
  - The Anki app lets you easily **customize fonts, colors, and highlights**, no coding required!

* **Review behavior**:
  * With Anki, you can **control how many words you want to study** every day, just today, or by each deck.
  * You can even set **different schedules** for each day of the week (e.g., fewer cards on weekends)!
  * You won't be penalized for missing a day or week of studying. FSRS will **automatically reschedule** your due cards (though you can increase your limit for the day to work through them).

* **Organization**:
  * Create your own tags and use hierarchical tags (`category::subcategory`) to keep decks organized.
  * Use subdecks to categorize *types* of questions and prioritize them as you see fit.
  * Use flags to mark questions that you want to come back to later.

