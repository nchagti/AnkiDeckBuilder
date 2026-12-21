#---- bootstrap ----
# This section ensures that required dependencies are installed at runtime.

import os, sys, subprocess, importlib.util, re
from pathlib import Path

def _have(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except Exception:
        return False

def _ensure_tk_or_die():
    # Tk cannot be reliably installed via pip; it must come with Python/system pkgs
    if _have("tkinter"):
        return
    msg = (
        "[deps] tkinter is not available. The GUI cannot start without Tk.\n"
        "Suggested fixes by OS:\n"
        "  • Windows/macOS: Install Python from python.org (includes Tk).\n"
        "  • Ubuntu/Debian:  sudo apt-get install python3-tk\n"
        "  • Fedora:         sudo dnf install python3-tkinter\n"
        "  • Arch:           sudo pacman -S tk\n"
    )
    print(msg)
    sys.exit(1)

def _parse_requirements(req_path: Path) -> list[str]:
    """Return distribution specifiers exactly as written"""
    specs = []
    if not req_path.exists():
        return specs
    for line in req_path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        specs.append(line)
    return specs

def _dist_name(spec: str) -> str:
    """
    Extract distribution name from a requirement spec."""
    return re.split(r"[<>=;\[\s]", spec, maxsplit=1)[0]

def _module_name_from_dist(dist: str) -> str:
    """
    Best-effort mapping from distribution to import module.
    Handles common differences (e.g., PyYAML -> yaml).
    """
    special = {
        "PyYAML": "yaml",
    }
    if dist in special:
        return special[dist]
    # heuristic: normalize dashes to underscores, lowercase
    return dist.replace("-", "_").lower()

def _missing_modules_from_requirements(req_specs: list[str]) -> list[str]:
    missing = []
    for spec in req_specs:
        dist = _dist_name(spec)
        mod = _module_name_from_dist(dist)
        if not _have(mod):
            missing.append(spec)  # keep full spec for pip install
    return missing

def _pip_install(args: list[str]) -> bool:
    cmd = [sys.executable, "-m", "pip", "install"] + args
    try:
        subprocess.check_call(cmd)
        return True
    except subprocess.CalledProcessError as e:
        print(f"[deps] pip failed: {e}")
        return False

def _ensure_runtime_requirements():
    """
    If any modules in requirements.txt are missing, install them
    and re-execute the script exactly once.
    """
    project_dir = Path(__file__).resolve().parent
    req_path = project_dir / "requirements.txt"
    specs = _parse_requirements(req_path)
    if not specs:
        return  # no runtime requirements file; assume dev environment

    missing_specs = _missing_modules_from_requirements(specs)
    if not missing_specs:
        return  # all good

    if os.environ.get("ANKI_GUI_BOOTSTRAPPED") == "1":
        # already tried installing and restarted; avoid loops
        print("[deps] Missing modules remain after install attempt. Exiting.")
        sys.exit(1)

    print(f"[deps] Missing dependencies detected; installing from {req_path.name} ...")
    ok = _pip_install(["-r", str(req_path)])
    if not ok:
        print("[deps] Automatic install failed. Please run: pip install -r requirements.txt")
        sys.exit(1)

    # Re-execute the script so fresh modules are importable cleanly
    os.environ["ANKI_GUI_BOOTSTRAPPED"] = "1"
    os.execv(sys.executable, [sys.executable, *sys.argv])

# Order: Tk check first (cannot auto-install), then requirements
_ensure_tk_or_die()
_ensure_runtime_requirements()

# ---- end bootstrap ----




import customtkinter as ctk
import queue
import threading
from tkinter import filedialog, messagebox
from deck_builder import anagram_deck_builder, leaves_deck_builder, defs_deck_builder
from deck_builder.cardbox_migrator import MigrationError, list_deck_names, migrate_cardbox
from deck_builder.deck_updater import update_decks
from utils import save_last_folder, load_last_folder
import os

# Padding constants shared across build_ui and on_deck_type_change
LABEL_PADX = (15, 8)
WIDGET_PADX = (0, 15)
LOG_POLL_MS = 100
UPDATE_DB_HINT = ("Choose one to refresh your definitions (from any lexicon). "
                  "Leave it empty to keep your definitions and update only the formatting.")


def default_anki_folder():
    """Where Anki keeps its profiles (each profile folder holds a collection.anki2)."""
    if sys.platform == "win32":
        folder = Path(os.environ.get("APPDATA", Path.home())) / "Anki2"
    elif sys.platform == "darwin":
        folder = Path.home() / "Library" / "Application Support" / "Anki2"
    else:
        folder = Path(os.environ.get("XDG_DATA_HOME", Path.home() / ".local" / "share")) / "Anki2"
    return str(folder) if folder.is_dir() else os.getcwd()


class AnkiDeckBuilder(ctk.CTk):
    def __init__(self):
        super().__init__()

        self.title("Anki Deck Builder")
        # Fit smaller screens: the Create Deck form scrolls if the window is too short
        window_height = min(760, self.winfo_screenheight() - 120)
        self.geometry(f"640x{window_height}")
        self.resizable(True, True)

        # State variables
        self.deck_name_var = ctk.StringVar()
        self.deck_type_var = ctk.StringVar(value="Anagrams")
        self.db_path_var = ctk.StringVar()
        self.tile_order_var = ctk.StringVar(value="Alphabetical")
        self.use_anagrams_css_var = ctk.BooleanVar(value=False)
        self.use_leaves_css_var = ctk.BooleanVar(value=False)
        self.use_defs_css_var = ctk.BooleanVar(value=False)
        self.show_lexicon_symbols_var = ctk.BooleanVar(value=False)
        # Back of card (Anagrams): everything shown by default
        self.show_order_var = ctk.BooleanVar(value=True)
        self.show_front_hooks_var = ctk.BooleanVar(value=True)
        self.show_back_hooks_var = ctk.BooleanVar(value=True)
        self.show_inner_hooks_var = ctk.BooleanVar(value=True)
        self.show_definitions_var = ctk.BooleanVar(value=True)
        self.input_file_path = None
        self.last_input_dir = load_last_folder("input")
        self.db_path_var.set(load_last_folder("last_db_folder") or "")
        self.output_format_var = ctk.StringVar(value="APKG (Anki deck)")  # APKG (Anki deck) | CSV | Both
        self.save_folder_path = load_last_folder()

        # Clear save_folder_path if the folder was deleted
        if self.save_folder_path and not os.path.isdir(self.save_folder_path):
            self.save_folder_path = None
        self.user_chose_folder = False
        self.status_text = ctk.StringVar()

        # Import Cardbox tab
        self.cardbox_db_path = None
        self.collection_path = None
        self.migration_deck_var = ctk.StringVar()

        # Update Decks tab
        self.update_collection_path = None
        self.update_db_path = None
        self.update_styling_var = ctk.BooleanVar(value=True)

        # Import Cardbox and Update Decks run one job at a time on a worker thread
        self.job_thread = None

        # UI Setup
        self.build_ui()

    def build_ui(self):
        self.columnconfigure(0, weight=1)
        self.rowconfigure(0, weight=1)
        self.tabview = ctk.CTkTabview(self)
        self.tabview.grid(row=0, column=0, padx=10, pady=(0, 10), sticky="nsew")
        create_deck_scroll_area = ctk.CTkScrollableFrame(self.tabview.add("Create Deck"), fg_color="transparent")
        create_deck_scroll_area.pack(fill="both", expand=True)
        # The form is only as wide as its contents and centered, so it lines up
        # with the centered tabs and Create Deck button
        create_deck_form = ctk.CTkFrame(create_deck_scroll_area, fg_color="transparent")
        create_deck_form.pack()
        self.build_create_deck_tab(create_deck_form)
        self.build_import_cardbox_tab(self.tabview.add("Import Cardbox"))
        self.build_update_decks_tab(self.tabview.add("Update Decks"))
        self.tabview.set("Create Deck")

    def build_create_deck_tab(self, tab):
        # Grid layout: col 0 = labels (fixed width), col 1 = controls
        # Each row: label inline to the left of its control — landscape-friendly form
        tab.columnconfigure(0, weight=0, minsize=130)
        tab.columnconfigure(1, weight=0)

        # Row 0: Deck Name
        ctk.CTkLabel(tab, text="Deck Name:", anchor="w").grid(
            row=0, column=0, padx=LABEL_PADX, pady=(10, 0), sticky="w")
        self.deck_name_entry = ctk.CTkEntry(
            tab, placeholder_text="Create a deck name", textvariable=self.deck_name_var, width=250)
        self.deck_name_entry.grid(row=0, column=1, padx=WIDGET_PADX, pady=(10, 0), sticky="w")

        # Row 1: Deck Type
        ctk.CTkLabel(tab, text="Deck Type:", anchor="w").grid(
            row=1, column=0, padx=LABEL_PADX, pady=(14, 0), sticky="w")
        self.deck_type_menu = ctk.CTkOptionMenu(
            tab, values=["Anagrams", "Leaves", "Definitions"],
            variable=self.deck_type_var, command=self.on_deck_type_change, width=250, anchor="center")
        self.deck_type_menu.set("Anagrams")
        self.deck_type_menu.grid(row=1, column=1, padx=WIDGET_PADX, pady=(14, 0), sticky="w")

        # Row 2: Checkboxes — col 1 only, stacked in a transparent frame
        self.css_checkbox_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.css_checkbox_frame.grid(row=2, column=1, padx=(0, 10), pady=(5, 0), sticky="ew")

        # Color-code checkbox (deck-type specific, shown/hidden in on_deck_type_change)
        self.anagrams_css_checkbox = ctk.CTkCheckBox(
            self.css_checkbox_frame,
            text="Color-code answers by number of anagrams",
            variable=self.use_anagrams_css_var,
            checkbox_width=18, checkbox_height=18)
        self.leaves_css_checkbox = ctk.CTkCheckBox(
            self.css_checkbox_frame,
            text="Color-code questions by leave value range",
            variable=self.use_leaves_css_var,
            checkbox_width=18, checkbox_height=18)
        self.defs_css_checkbox = ctk.CTkCheckBox(
            self.css_checkbox_frame,
            text="Color-code definitions by part of speech",
            variable=self.use_defs_css_var,
            checkbox_width=18, checkbox_height=18)

        # Row 3: Tile Order (Anagrams only — gridded/removed in on_deck_type_change)
        self.tile_order_label = ctk.CTkLabel(tab, text="Tile order:", anchor="w")
        self.tile_order_menu = ctk.CTkOptionMenu(
            tab, values=["Alphabetical", "Consonant-first", "Vowel-first"],
            variable=self.tile_order_var, width=250, anchor="center")

        # Row 4: Back of card (Anagrams only — gridded/removed in on_deck_type_change)
        self.back_of_card_label = ctk.CTkLabel(tab, text="Back of card:", anchor="w")
        self.back_of_card_frame = ctk.CTkFrame(tab, fg_color="transparent")
        back_of_card_choices = [
            ("Probability/playability order", self.show_order_var),
            ("Definitions", self.show_definitions_var),
            ("Front hooks", self.show_front_hooks_var),
            ("Back hooks", self.show_back_hooks_var),
            ("Inner hooks (·)", self.show_inner_hooks_var),
            ("Lexicon symbols", self.show_lexicon_symbols_var),
        ]
        for position, (label_text, variable) in enumerate(back_of_card_choices):
            ctk.CTkCheckBox(
                self.back_of_card_frame, text=label_text, variable=variable,
                checkbox_width=18, checkbox_height=18,
            ).grid(row=position // 2, column=position % 2, padx=(0, 12), pady=2, sticky="w")
        ctk.CTkLabel(
            self.back_of_card_frame,
            text="Needs the lexicon_symbols column of your .db file filled in (choose your symbols in Zyzzyva).",
            text_color="gray", anchor="w", wraplength=300, justify="left"
        ).grid(row=3, column=0, columnspan=2, padx=(25, 0), pady=(1, 2), sticky="w")

        # Row 5: Input File — button + selected-file label stacked in col 1
        ctk.CTkLabel(tab, text="Input file:", anchor="w").grid(
            row=5, column=0, padx=LABEL_PADX, pady=(10, 0), sticky="nw")
        _if_frame = ctk.CTkFrame(tab, fg_color="transparent")
        _if_frame.grid(row=5, column=1, padx=WIDGET_PADX, pady=(10, 0), sticky="w")
        self.input_file_button = ctk.CTkButton(
            _if_frame, text="Select .txt File", command=self.select_input_file, width=250)
        self.input_file_button.grid(row=0, column=0, sticky="w")
        self.input_file_label = ctk.CTkLabel(
            _if_frame, text="", text_color="gray", anchor="w")
        self.input_file_label.grid(row=1, column=0, sticky="w")

        # Row 6: Lexicon Database (Anagrams/Definitions only — gridded/removed in on_deck_type_change)
        self.db_file_label_widget = ctk.CTkLabel(tab, text="Lexicon database:", anchor="w")
        self._db_frame = ctk.CTkFrame(tab, fg_color="transparent")
        self.db_file_button = ctk.CTkButton(
            self._db_frame, text="Select .db File", command=self.select_db_file, width=250)
        self.db_file_button.grid(row=0, column=0, sticky="w")
        self.db_file_path_display = ctk.CTkLabel(
            self._db_frame, text="", text_color="gray", anchor="w")
        self.db_file_path_display.grid(row=1, column=0, sticky="w")

        # Row 7: Save Folder
        ctk.CTkLabel(tab, text="Save folder:", anchor="w").grid(
            row=7, column=0, padx=LABEL_PADX, pady=(2, 0), sticky="nw")
        _sf_frame = ctk.CTkFrame(tab, fg_color="transparent")
        _sf_frame.grid(row=7, column=1, padx=WIDGET_PADX, pady=(2, 0), sticky="w")
        self.save_folder_button = ctk.CTkButton(
            _sf_frame, text="Choose Folder", command=self.select_save_folder, width=250)
        self.save_folder_button.grid(row=0, column=0, sticky="w")
        # Shows the chosen folder, like the file names under the buttons above. Until a
        # folder is chosen, decks go to an "Anki Decks" folder in the working directory,
        # and the success message shows the full path.
        self.save_folder_label = ctk.CTkLabel(
            _sf_frame, text="", text_color="gray", anchor="w", wraplength=320, justify="left")
        self.save_folder_label.grid(row=1, column=0, sticky="w")

        # Row 8: Output Format
        ctk.CTkLabel(tab, text="Output format:", anchor="w").grid(
            row=8, column=0, padx=LABEL_PADX, pady=(14, 4), sticky="w")
        self.format_menu = ctk.CTkOptionMenu(
            tab, values=["APKG (Anki deck)", "CSV", "Both"],
            variable=self.output_format_var, width=250, anchor="center")
        self.format_menu.grid(row=8, column=1, padx=WIDGET_PADX, pady=(14, 4), sticky="w")

        # Row 9: Create Deck — centered across both columns
        self.create_button = ctk.CTkButton(tab, text="Create Deck", command=self.create_deck, width=180)
        self.create_button.grid(row=9, column=0, columnspan=2, pady=(20, 8))

        # Row 10: Status (spans both columns)
        self.status_label = ctk.CTkLabel(
            tab, textvariable=self.status_text,
            text_color="white", wraplength=460, justify="left")
        self.status_label.grid(row=10, column=0, columnspan=2, padx=15, pady=(0, 10), sticky="ew")

        # Trigger initial state for Anagrams
        self.on_deck_type_change("Anagrams")

    def build_import_cardbox_tab(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)  # the log grows with the window
        # Rows 0-5 sit in a form that is only as wide as its contents and centered,
        # like the Create Deck tab
        form = ctk.CTkFrame(tab, fg_color="transparent")
        form.grid(row=0, column=0, sticky="n")
        form.columnconfigure(0, weight=0, minsize=130)
        form.columnconfigure(1, weight=0)

        # Row 0: What this does
        ctk.CTkLabel(
            form,
            text=("Copies your Zyzzyva/Xerafin cardbox (Anagrams.db) into an Anagrams deck you've already "
                  "imported into Anki. Words in your cardbox keep their schedule; every other card stays new.\n"
                  "Close Anki first. Your collection is backed up before anything changes."),
            text_color="gray", anchor="w", wraplength=470, justify="left",
        ).grid(row=0, column=0, columnspan=2, padx=15, pady=(10, 6), sticky="w")

        # Row 1: Anagrams.db
        ctk.CTkLabel(form, text="Cardbox:", anchor="w").grid(
            row=1, column=0, padx=LABEL_PADX, pady=(8, 0), sticky="nw")
        cardbox_frame = ctk.CTkFrame(form, fg_color="transparent")
        cardbox_frame.grid(row=1, column=1, padx=WIDGET_PADX, pady=(8, 0), sticky="w")
        ctk.CTkButton(cardbox_frame, text="Select Anagrams.db", command=self.select_cardbox_db,
                      width=250).grid(row=0, column=0, sticky="w")
        self.cardbox_db_label = ctk.CTkLabel(
            cardbox_frame, text="", text_color="gray", anchor="w", wraplength=320, justify="left")
        self.cardbox_db_label.grid(row=1, column=0, sticky="w")

        # Row 2: collection.anki2
        ctk.CTkLabel(form, text="Anki collection:", anchor="w").grid(
            row=2, column=0, padx=LABEL_PADX, pady=(4, 0), sticky="nw")
        collection_frame = ctk.CTkFrame(form, fg_color="transparent")
        collection_frame.grid(row=2, column=1, padx=WIDGET_PADX, pady=(4, 0), sticky="w")
        ctk.CTkButton(collection_frame, text="Select collection.anki2", command=self.select_collection,
                      width=250).grid(row=0, column=0, sticky="w")
        self.collection_label = ctk.CTkLabel(
            collection_frame, text="It's inside the folder named after your Anki profile (e.g. \"User 1\"). "
                                   "The file picker opens in Anki's data folder.",
            text_color="gray", anchor="w", wraplength=320, justify="left")
        self.collection_label.grid(row=1, column=0, sticky="w")

        # Row 3: Deck (filled in from the collection once it's chosen)
        ctk.CTkLabel(form, text="Deck:", anchor="w").grid(
            row=3, column=0, padx=LABEL_PADX, pady=(8, 0), sticky="w")
        self.migration_deck_menu = ctk.CTkComboBox(
            form, values=[], variable=self.migration_deck_var, width=250)
        self.migration_deck_menu.grid(row=3, column=1, padx=WIDGET_PADX, pady=(8, 0), sticky="w")

        # Row 4: Preview / Migrate
        button_frame = ctk.CTkFrame(form, fg_color="transparent")
        button_frame.grid(row=4, column=0, columnspan=2, pady=(18, 8))
        self.preview_button = ctk.CTkButton(
            button_frame, text="Preview (no changes)", width=180,
            command=lambda: self.start_migration(dry_run=True))
        self.preview_button.grid(row=0, column=0, padx=8)
        self.migrate_button = ctk.CTkButton(
            button_frame, text="Migrate Cardbox", width=180,
            command=lambda: self.start_migration(dry_run=False))
        self.migrate_button.grid(row=0, column=1, padx=8)

        # Below the form: the log
        self.migration_log = self.build_log_box(tab)

    def build_update_decks_tab(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)  # the log grows with the window
        form = ctk.CTkFrame(tab, fg_color="transparent")
        form.grid(row=0, column=0, sticky="n")
        form.columnconfigure(0, weight=0, minsize=130)
        form.columnconfigure(1, weight=0)

        # Row 0: What this does
        ctk.CTkLabel(
            form,
            text=("Brings the Anagrams and Definitions decks already in your Anki up to date with this version "
                  "of the Deck Builder. Your reviews, schedule and tags stay the same, each card keeps its layout, "
                  "and pictures you added to definitions are kept.\n"
                  "Close Anki first. Your collection is backed up before anything changes."),
            text_color="gray", anchor="w", wraplength=470, justify="left",
        ).grid(row=0, column=0, columnspan=2, padx=15, pady=(10, 6), sticky="w")

        # Row 1: collection.anki2
        ctk.CTkLabel(form, text="Anki collection:", anchor="w").grid(
            row=1, column=0, padx=LABEL_PADX, pady=(8, 0), sticky="nw")
        collection_frame = ctk.CTkFrame(form, fg_color="transparent")
        collection_frame.grid(row=1, column=1, padx=WIDGET_PADX, pady=(8, 0), sticky="w")
        ctk.CTkButton(collection_frame, text="Select collection.anki2", command=self.select_update_collection,
                      width=250).grid(row=0, column=0, sticky="w")
        self.update_collection_label = ctk.CTkLabel(
            collection_frame, text="It's inside the folder named after your Anki profile (e.g. \"User 1\").",
            text_color="gray", anchor="w", wraplength=320, justify="left")
        self.update_collection_label.grid(row=1, column=0, sticky="w")

        # Row 2: lexicon database
        ctk.CTkLabel(form, text="Lexicon database\n(optional):", anchor="w", justify="left").grid(
            row=2, column=0, padx=LABEL_PADX, pady=(4, 0), sticky="nw")
        database_frame = ctk.CTkFrame(form, fg_color="transparent")
        database_frame.grid(row=2, column=1, padx=WIDGET_PADX, pady=(4, 0), sticky="w")
        ctk.CTkButton(database_frame, text="Select .db File", command=self.select_update_db,
                      width=250).grid(row=0, column=0, sticky="w")
        self.update_db_label = ctk.CTkLabel(
            database_frame, text=UPDATE_DB_HINT, text_color="gray", anchor="w", wraplength=320, justify="left")
        self.update_db_label.grid(row=1, column=0, sticky="w")

        # Row 3: styling
        styling_frame = ctk.CTkFrame(form, fg_color="transparent")
        styling_frame.grid(row=3, column=1, padx=WIDGET_PADX, pady=(6, 0), sticky="w")
        ctk.CTkCheckBox(styling_frame, text="Update styling and buttons", variable=self.update_styling_var,
                        checkbox_width=18, checkbox_height=18).grid(row=0, column=0, sticky="w")
        ctk.CTkLabel(
            styling_frame,
            text="Color-coding stays on or off, as it is now. Turn this off if you've edited your decks' "
                 "styling or buttons yourself.",
            text_color="gray", anchor="w", wraplength=300, justify="left",
        ).grid(row=1, column=0, padx=(25, 0), pady=(1, 0), sticky="w")

        # Row 4: Preview / Update
        button_frame = ctk.CTkFrame(form, fg_color="transparent")
        button_frame.grid(row=4, column=0, columnspan=2, pady=(18, 8))
        self.update_preview_button = ctk.CTkButton(
            button_frame, text="Preview (no changes)", width=180,
            command=lambda: self.start_deck_update(dry_run=True))
        self.update_preview_button.grid(row=0, column=0, padx=8)
        self.update_button = ctk.CTkButton(
            button_frame, text="Update Decks", width=180,
            command=lambda: self.start_deck_update(dry_run=False))
        self.update_button.grid(row=0, column=1, padx=8)

        self.update_log = self.build_log_box(tab)

    def build_log_box(self, tab):
        log_box = ctk.CTkTextbox(tab, wrap="none", font=ctk.CTkFont(family="Consolas", size=12))
        log_box.grid(row=1, column=0, padx=15, pady=(0, 10), sticky="nsew")
        log_box.configure(state="disabled")
        return log_box

    def select_input_file(self):
        deck_type = self.deck_type_menu.get().lower()
        if deck_type == "leaves":
            filetypes = [("Leaves Data Files", "*.csv *.jqz"), ("All Files", "*.*")]
        else:
            filetypes = [("Text Files", "*.txt"), ("All Files", "*.*")]

        initial_dir = self.last_input_dir if self.last_input_dir and os.path.isdir(self.last_input_dir) else os.getcwd()

        file_path = filedialog.askopenfilename(filetypes=filetypes, initialdir=initial_dir)
        if file_path:
            self.input_file_path = file_path
            self.input_file_label.configure(text=os.path.basename(file_path))
            self.last_input_dir = os.path.dirname(file_path)
            save_last_folder(self.last_input_dir, key="input")

    def on_deck_type_change(self, selected_type):
        deck_type = selected_type.lower()

        # ── Checkboxes (col 1 frame) ──────────────────────────────────────────
        for checkbox_widget in self.css_checkbox_frame.winfo_children():
            checkbox_widget.pack_forget()

        if deck_type == "anagrams":
            self.anagrams_css_checkbox.pack(anchor="w")
        elif deck_type == "definitions":
            self.defs_css_checkbox.pack(anchor="w")
        elif deck_type == "leaves":
            self.leaves_css_checkbox.pack(anchor="w")

        # ── Tile order and back-of-card rows (Anagrams only) ──────────────────
        if deck_type == "anagrams":
            self.tile_order_label.grid(row=3, column=0, padx=LABEL_PADX, pady=(14, 8), sticky="w")
            self.tile_order_menu.grid(row=3, column=1, padx=WIDGET_PADX, pady=(14, 8), sticky="w")
            self.back_of_card_label.grid(row=4, column=0, padx=LABEL_PADX, pady=(2, 0), sticky="nw")
            self.back_of_card_frame.grid(row=4, column=1, padx=WIDGET_PADX, pady=(2, 0), sticky="w")
        else:
            self.tile_order_label.grid_remove()
            self.tile_order_menu.grid_remove()
            self.back_of_card_label.grid_remove()
            self.back_of_card_frame.grid_remove()

        # ── Input file button label ───────────────────────────────────────────
        if deck_type == "leaves":
            self.input_file_button.configure(text="Select .csv / .jqz File")
        else:
            self.input_file_button.configure(text="Select .txt File")

        # ── Lexicon DB row (Anagrams + Definitions only) ──────────────────────
        if deck_type in ("anagrams", "definitions"):
            self.db_file_label_widget.grid(row=6, column=0, padx=LABEL_PADX, pady=2, sticky="nw")
            self._db_frame.grid(row=6, column=1, padx=WIDGET_PADX, pady=2, sticky="ew")
        else:
            self.db_file_label_widget.grid_remove()
            self._db_frame.grid_remove()
            self.db_path_var.set("")
            self.db_file_path_display.configure(text="")

        # ── Output formats ────────────────────────────────────────────────────
        formats = self._allowed_formats_for(selected_type)
        self.format_menu.configure(values=formats)
        if self.output_format_var.get() not in formats:
            self.output_format_var.set(formats[0])

    def select_db_file(self):
        # Load the last used .db folder, fallback to current directory
        initial_dir = load_last_folder("last_db_folder") or os.getcwd()

        path = filedialog.askopenfilename(
            title="Select Lexicon Database",
            filetypes=[("SQLite DB", "*.db"), ("All Files", "*.*")],
            initialdir=initial_dir
        )
        if path:
            self.db_path_var.set(path)
            self.db_file_path_display.configure(text=os.path.basename(path))
            # Save the folder where this file was selected
            save_last_folder(os.path.dirname(path), key="last_db_folder")

    def _allowed_formats_for(self, deck_type: str):
        deck_type = deck_type.lower()
        return ["APKG (Anki deck)", "CSV", "Both"]


    def select_save_folder(self):
        initial_dir = self.save_folder_path if self.save_folder_path and os.path.isdir(self.save_folder_path) else os.getcwd()
        selected = filedialog.askdirectory(title="Select folder to save", initialdir=initial_dir)
        if selected:
            self.save_folder_path = selected
            self.user_chose_folder = True
            save_last_folder(selected)
            self.save_folder_label.configure(text=selected)


    def back_of_card_options(self):
        return anagram_deck_builder.BackOfCardOptions(
            show_order=self.show_order_var.get(),
            show_front_hooks=self.show_front_hooks_var.get(),
            show_back_hooks=self.show_back_hooks_var.get(),
            show_inner_hooks=self.show_inner_hooks_var.get(),
            show_definitions=self.show_definitions_var.get(),
        )

    def create_deck(self):
        name = self.deck_name_var.get().strip()
        deck_type = self.deck_type_var.get().lower()
        fmt = self.output_format_var.get()

        if not name:
            messagebox.showerror("Missing Info", "Please enter a deck name.")
            return
        if not self.input_file_path:
            messagebox.showerror("Missing Info", "Please select an input file.")
            return

        # Resolve save folder
        if self.user_chose_folder and self.save_folder_path and os.path.isdir(self.save_folder_path):
            save_path = self.save_folder_path
        else:
            default_folder = os.path.join(os.getcwd(), "Anki Decks")
            os.makedirs(default_folder, exist_ok=True)
            save_path = default_folder

        try:
            saved_files = []

            if deck_type == "anagrams":
                db_path = self.db_path_var.get()
                if not db_path:
                    messagebox.showerror("Missing Database", "Anagrams require a .db file.")
                    return

                tile_order_map = {
                    "Alphabetical": "alpha",
                    "Consonant-first": "cons",
                    "Vowel-first": "vow",
                }
                tile_order = tile_order_map.get(self.tile_order_var.get(), "alpha")

                # Build the data once
                cards = anagram_deck_builder.build_cards(
                    self.input_file_path, db_path, tile_order=tile_order,
                    show_lexicon_symbols=self.show_lexicon_symbols_var.get(),
                    back_options=self.back_of_card_options())

                # APKG?
                if fmt in ("APKG (Anki deck)", "Both"):
                    use_custom_css = self.use_anagrams_css_var.get()
                    apkg_path = anagram_deck_builder.create_anki_deck(cards, name, save_folder=save_path, use_custom_css=use_custom_css)
                    saved_files.append(apkg_path)


                # CSV?
                if fmt in ("CSV", "Both"):
                    csv_path = anagram_deck_builder.write_csv_for_anki(cards, name, save_folder=save_path)
                    saved_files.append(csv_path)

            elif deck_type == "definitions":
                db_path = self.db_path_var.get()
                if not db_path:
                    messagebox.showerror("Missing Database", "Definitions require a .db file.")
                    return
                cards = defs_deck_builder.parse_file(self.input_file_path, db_path)
                use_custom_css = self.use_defs_css_var.get()

                if fmt in ("APKG (Anki deck)", "Both"):
                    defs_deck_builder.create_anki_deck(cards, name, save_folder=save_path, use_custom_css=use_custom_css)
                    saved_files.append(os.path.join(save_path, f"{name}.apkg"))

                if fmt in ("CSV", "Both"):
                    csv_path = defs_deck_builder.write_csv_for_anki(cards, name, save_folder=save_path)
                    saved_files.append(csv_path)


            elif deck_type == "leaves":
                cards = leaves_deck_builder.parse_file(self.input_file_path)
                use_custom_css = self.use_leaves_css_var.get()

                if fmt in ("APKG (Anki deck)", "Both"):
                    leaves_deck_builder.create_anki_deck(cards, name, save_folder=save_path, use_custom_css=use_custom_css)
                    saved_files.append(os.path.join(save_path, f"{name}.apkg"))

                if fmt in ("CSV", "Both"):
                    csv_path = leaves_deck_builder.write_csv_for_anki(cards, name, save_folder=save_path)
                    saved_files.append(csv_path)



            # Report success
            if saved_files:
                msg = "Success! Generated\n" + "\n".join(saved_files)
                self.status_text.set(msg)
                self.status_label.configure(text_color="white")

        except Exception as e:
            self.status_text.set(f"Error: {str(e)}")
            self.status_label.configure(text_color="red")

    # ── Import Cardbox tab ────────────────────────────────────────────────────

    def select_cardbox_db(self):
        initial_dir = load_last_folder("last_cardbox_folder") or os.getcwd()
        path = filedialog.askopenfilename(
            title="Select your Zyzzyva/Xerafin cardbox (Anagrams.db)",
            filetypes=[("Zyzzyva cardbox", "Anagrams.db"), ("SQLite DB", "*.db"), ("All Files", "*.*")],
            initialdir=initial_dir if os.path.isdir(initial_dir) else os.getcwd())
        if path:
            self.cardbox_db_path = path
            self.cardbox_db_label.configure(text=path)
            save_last_folder(os.path.dirname(path), key="last_cardbox_folder")

    def select_collection(self):
        initial_dir = load_last_folder("last_collection_folder") or default_anki_folder()
        path = filedialog.askopenfilename(
            title="Select your Anki collection (collection.anki2 in your profile's folder)",
            filetypes=[("Anki collection", "collection.anki2"), ("All Files", "*.*")],
            initialdir=initial_dir if os.path.isdir(initial_dir) else os.getcwd())
        if not path:
            return
        self.collection_path = path
        self.collection_label.configure(text=path)
        save_last_folder(os.path.dirname(path), key="last_collection_folder")
        self.load_deck_choices()

    def load_deck_choices(self):
        """Fill the Deck menu with the collection's decks (you can still type a name)."""
        try:
            deck_names = list_deck_names(self.collection_path)
        except MigrationError as error:
            messagebox.showerror("Couldn't read the collection", str(error))
            return
        self.migration_deck_menu.configure(values=deck_names)
        if self.migration_deck_var.get() not in deck_names:
            # Prefer a top-level deck other than Anki's empty "Default" deck
            top_level_decks = [name for name in deck_names if "::" not in name and name != "Default"]
            self.migration_deck_var.set(top_level_decks[0] if top_level_decks else "")

    def start_migration(self, dry_run):
        if self.job_thread and self.job_thread.is_alive():
            return
        deck_name = self.migration_deck_var.get().strip()
        if not self.cardbox_db_path:
            messagebox.showerror("Missing Info", "Please select your cardbox (Anagrams.db).")
            return
        if not self.collection_path:
            messagebox.showerror("Missing Info", "Please select your Anki collection (collection.anki2).")
            return
        if not deck_name:
            messagebox.showerror("Missing Info", "Please choose the deck to migrate into.")
            return
        if not dry_run and not messagebox.askyesno(
                "Migrate cardbox",
                f"This changes the schedule of cards in '{deck_name}'.\n\n"
                "• Anki must be closed.\n"
                "• A backup of collection.anki2 is saved in the same folder first.\n"
                "• Afterwards, open Anki. When you sync, choose 'Upload to AnkiWeb'.\n\n"
                "Continue?"):
            return

        # Cards are matched through their "Alphagram" field, which every Anagrams deck made
        # with the Anki Deck Builder has (the command line's --field handles other decks).
        self.start_background_job(
            job=lambda log: migrate_cardbox(self.cardbox_db_path, self.collection_path, deck_name,
                                            dry_run=dry_run, log=log),
            log_box=self.migration_log,
            buttons=[self.preview_button, self.migrate_button],
            failure_title="Migration failed",
            on_success=self.show_migration_result)

    def show_migration_result(self, summary):
        if not summary.dry_run:
            messagebox.showinfo(
                "Cardbox migrated",
                f"Migrated {summary.migrated} cards; reset {summary.reset_to_new} to new.\n\n"
                f"Backup: {summary.backup_path}\n\n"
                "Open Anki to check your deck. When you sync, choose 'Upload to AnkiWeb'.")

    # ── Update Decks tab ──────────────────────────────────────────────────────

    def select_update_collection(self):
        initial_dir = load_last_folder("last_collection_folder") or default_anki_folder()
        path = filedialog.askopenfilename(
            title="Select your Anki collection (collection.anki2 in your profile's folder)",
            filetypes=[("Anki collection", "collection.anki2"), ("All Files", "*.*")],
            initialdir=initial_dir if os.path.isdir(initial_dir) else os.getcwd())
        if path:
            self.update_collection_path = path
            self.update_collection_label.configure(text=path)
            save_last_folder(os.path.dirname(path), key="last_collection_folder")

    def select_update_db(self):
        initial_dir = load_last_folder("last_db_folder") or os.getcwd()
        path = filedialog.askopenfilename(
            title="Select Lexicon Database",
            filetypes=[("SQLite DB", "*.db"), ("All Files", "*.*")],
            initialdir=initial_dir if os.path.isdir(initial_dir) else os.getcwd())
        if path:
            self.update_db_path = path
            self.update_db_label.configure(text=path)
            save_last_folder(os.path.dirname(path), key="last_db_folder")

    def start_deck_update(self, dry_run):
        if self.job_thread and self.job_thread.is_alive():
            return
        if not self.update_collection_path:
            messagebox.showerror("Missing Info", "Please select your Anki collection (collection.anki2).")
            return
        if not dry_run and not messagebox.askyesno(
                "Update decks",
                "This updates every Anagrams and Definitions deck in this collection.\n\n"
                "• Anki must be closed.\n"
                "• A backup of collection.anki2 is saved in the same folder first.\n"
                "• Afterwards, open Anki and sync. If fields were added, choose 'Upload to AnkiWeb'.\n\n"
                "Continue?"):
            return
        update_styling = self.update_styling_var.get()
        self.start_background_job(
            job=lambda log: update_decks(self.update_collection_path, self.update_db_path,
                                         update_styling=update_styling, dry_run=dry_run, log=log),
            log_box=self.update_log,
            buttons=[self.update_preview_button, self.update_button],
            failure_title="Update failed",
            on_success=self.show_update_result)

    def show_update_result(self, summary):
        if summary.dry_run:
            return
        sync_advice = ("Fields were added, so when you sync, choose 'Upload to AnkiWeb'."
                       if summary.needs_full_sync else "Then sync as usual.")
        messagebox.showinfo(
            "Decks updated",
            f"Updated {summary.anagram_notes_updated:,} Anagrams and "
            f"{summary.definitions_notes_updated:,} Definitions notes.\n\n"
            f"Backup: {summary.backup_path}\n\n"
            f"Open Anki to check your decks. {sync_advice}")

    # ── Running a job on a worker thread (Import Cardbox, Update Decks) ───────

    def start_background_job(self, job, log_box, buttons, failure_title, on_success):
        """
        Run job(log) on a worker thread, showing its log lines in log_box. The
        worker only puts messages on a queue; widgets are updated here, on the main thread.
        """
        log_queue = queue.Queue()

        def run_job():
            try:
                log_queue.put(("done", job(log_queue.put)))
            except MigrationError as error:
                log_queue.put(("error", str(error)))
            except Exception as error:  # anything unexpected still has to re-enable the buttons
                log_queue.put(("error", f"Unexpected error: {error}"))

        self.clear_log(log_box)
        for button in buttons:
            button.configure(state="disabled")
        self.job_thread = threading.Thread(target=run_job, daemon=True)
        self.job_thread.start()
        self.after(LOG_POLL_MS, self.poll_job_log, log_queue, log_box, buttons, failure_title, on_success)

    def poll_job_log(self, log_queue, log_box, buttons, failure_title, on_success):
        log_lines, finished = [], None
        while True:
            try:
                message = log_queue.get_nowait()
            except queue.Empty:
                break
            if isinstance(message, tuple):
                finished = message
            else:
                log_lines.append(message)
        if log_lines:
            self.append_log(log_box, "\n".join(log_lines) + "\n")

        if finished is None:
            self.after(LOG_POLL_MS, self.poll_job_log, log_queue, log_box, buttons, failure_title, on_success)
            return
        for button in buttons:
            button.configure(state="normal")
        outcome, detail = finished
        if outcome == "error":
            self.append_log(log_box, f"\nERROR: {detail}\n")
            messagebox.showerror(failure_title, detail)
        else:
            on_success(detail)

    def append_log(self, log_box, text):
        log_box.configure(state="normal")
        log_box.insert("end", text)
        log_box.see("end")
        log_box.configure(state="disabled")

    def clear_log(self, log_box):
        log_box.configure(state="normal")
        log_box.delete("1.0", "end")
        log_box.configure(state="disabled")


if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    app = AnkiDeckBuilder()
    # Used by the build workflows' smoke test: the app closes itself after this
    # many seconds, so a clean exit (code 0) proves the packaged app started up.
    smoke_test_seconds = os.environ.get("ANKI_DECK_BUILDER_SMOKE_TEST_SECONDS")
    if smoke_test_seconds:
        app.after(int(float(smoke_test_seconds) * 1000), app.destroy)
    app.mainloop()
