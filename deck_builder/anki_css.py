def default_anagrams_css():
    return """
  @font-face {
      font-family: myfont;
      src: url("_protiles.ttf");
    }

  /* ---------- Set up ---------- */
  .card {
    /* Largest tile size, relative to the card's text size (2.5 x 16px = 40px by default), so the tiles
       grow with the text when it's made bigger: zoom on the desktop, AnkiMobile's font scaling, AnkiDroid's
       card zoom. Tiles shrink below this when a word is too long for the screen (see .rack).
       Everything that uses --tile-size keeps the card's text size, so em means the same thing everywhere. */
    --tile-max-size: 2.5em;
    --tile-size: var(--tile-max-size);
    --tile-gap: 2px;
    --tile-radius: 4px;

    --tile-face: #441b82;
    --tile-edge: #280f4d;
    --tile-text: #f7f7f7;
    --tile-shadow: rgba(22, 7, 43, 0.25);
  }

  .nightMode.card {
    /* Dark tiles */
    --tile-face: #381754;
    --tile-edge: #250f38;
    --tile-text: #f7f7f7;
    --tile-shadow: rgba(21,5,33,0.35);
  }

  a {
  text-decoration: none;
  display: block;
  }

  /* ---- Rack container for when i get my shit together ---- */
  .rack {
      /* Each tile takes about 1.1 tile sizes plus the gap, so divide the screen
         width (less the card's margins) by the number of tiles, set on each card as --tile-count. */
      --tile-size: min(var(--tile-max-size),
                       calc((100vw - 40px) / (var(--tile-count, 7) * 1.15)));
      position: relative;
      width: 100%;
      height: calc(var(--tile-size) * 1.2);
      padding-top: 5px;
      display: flex;
      justify-content: center;
      align-items: center;
    }


    /* ---------- Tile row ---------- */
    .tiles {
      position: relative;
      display: flex;
      justify-content: center;
      gap: var(--tile-gap);
    }

  /* ---------- Individual tile ---------- */
  .tile {
  width: calc(var(--tile-size) * 1.1);
  height: calc(var(--tile-size) * 1.1);
  border-radius: var(--tile-radius);

  display: grid;
  place-items: center;
            
  font-family: myfont;
  line-height: 1;
  color: var(--tile-text);
  letter-spacing: 0em ;

  background:
  linear-gradient(to bottom,
    rgba(255,255,255,0.05) 0%,
    rgba(255,255,255,0.0) 30%,
    var(--tile-face) 30%),
  var(--tile-face);

box-shadow:
  0 4px 6px var(--tile-shadow),
  inset 0 1px 0 rgba(249, 245, 252, 0.2),
  inset 0px -1px 0px rgba(20, 5, 40, 0.3),
  inset 1px 0px 1px 0px rgba(243, 235, 240, 0.2),
  inset -1px 0px 1px 0px rgba(243, 235, 240, 0.2);
  
  border-top: 3px solid rgba(180, 150, 255, 0.35);
}

.nightMode .tile {
  background:
  linear-gradient(to bottom,
    rgba(240,240,240,0.05) 0%,
    rgba(240,240,240,0.0) 30%,
    var(--tile-face) 30%),
  var(--tile-face);

  box-shadow:
    0 4px 6px var(--tile-shadow),
    inset 0 1px 0 rgba(240, 225, 252, 0.2),
    inset 0px -1px 0px rgba(22, 5, 36, 0.3),
    inset 1px 0px 1px 0px rgba(183, 157, 204, 0.2),
    inset -1px 0px 1px 0px rgba(183, 157, 204, 0.2);

  border-top: 3px solid rgba(155, 107, 194, 0.35);
}

/* The letter is as big as the tile; its padding (in em) scales with it */
.letter {
  font-size: var(--tile-size);
  padding-top: 0.125em;
  padding-left: 0.125em;
}

/* ---------- Buttons ---------- */
.controls {
  width: 100%; 
  display: flex;
  align-items: center;
  justify-content: center;
  text-align: center;
  gap: 0.6em;
  margin-top: 0.5em;
}


.rack, .controls {
box-sizing: border-box;
}

.ctrl-btn {
  font-size: inherit; /* buttons default to a smaller font, which would shrink them */
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: calc(var(--tile-size) * 0.95);
  height: calc(var(--tile-size) * 0.95);
  border-radius: 6px;
  border: 1.5px solid rgba(0, 0, 0, 0.15);
  background: rgba(0, 0, 0, 0.08);
  color: #555;
  cursor: pointer;
  transition: background 0.15s, border-color 0.15s, transform 0.1s;
  padding: 0;
}

.nightMode .ctrl-btn {
  border: 1.5px solid rgba(255, 255, 255, 0.25);
  background: rgba(255, 255, 255, 0.08);
  color: #ccc;
}

.ctrl-btn svg {
  width: calc(var(--tile-size) * 0.45);
  height: calc(var(--tile-size) * 0.45);
}

@media (hover: hover) {
  .ctrl-btn:hover {
    background: rgba(0, 0, 0, 0.14);
    border-color: rgba(0, 0, 0, 0.3);
    color: #222;
  }
  .nightMode .ctrl-btn:hover {
    background: rgba(255, 255, 255, 0.18);
    border-color: rgba(255, 255, 255, 0.45);
    color: #fff;
  }
}

@media (hover: none) {
  .ctrl-btn:active {
    background: rgba(0, 0, 0, 0.14);
    border-color: rgba(0, 0, 0, 0.3);
    color: #222;
  }
  .nightMode .ctrl-btn:active {
    background: rgba(255, 255, 255, 0.18);
    border-color: rgba(255, 255, 255, 0.45);
    color: #fff;
  }
  }

.tile.hint-active {
  box-shadow:
    0 4px 6px var(--tile-shadow),
    inset 0 1px 0 rgba(249, 245, 252, 0.2),
    inset 0px -1px 0px rgba(20, 5, 40, 0.3),
    inset 1px 0px 1px 0px rgba(243, 235, 240, 0.2),
    inset -1px 0px 1px 0px rgba(243, 235, 240, 0.2);
  
  border-top: 3px solid rgba(180, 150, 255, 0.35);
  transform: translateY(calc(var(--tile-size) * -0.3));
}

.nightMode .tile.hint-active {
  box-shadow:
    0 4px 10px var(--tile-shadow),
    inset 0 1px 0 rgba(240, 225, 252, 0.2), /* the tiny strip of light between the top edge and the tile face */
    inset 0px -1px 0px rgba(22, 5, 36, 0.3), /* inner shadow at the bottom */
    inset 1px 0px 1px 0px rgba(183, 157, 204, 0.2), /* light on the left */
    inset -1px 0px 1px 0px rgba(183, 157, 204, 0.2); /*light on the right */

  border-top: 3px solid rgba(155, 107, 194, 0.35);
  transform: translateY(calc(var(--tile-size) * -0.3));
}
    /* ----- Back of card ----- */

    .entry-table {
    font-family: 'MS Shell Dlg 2', Tahoma, sans-serif;
    font-size: 18px;
    display: grid;
    /* One variable per optional column, so the hide-* classes below can collapse it.
       minmax(0, 1fr) lets long definitions wrap instead of widening the card. */
    --order-column: minmax(3ch, max-content);
    --front-hooks-column: minmax(1ch, max-content);
    --back-hooks-column: minmax(1ch, max-content);
    --definition-column: minmax(0, 1fr);
    grid-template-columns: var(--order-column)
                            var(--front-hooks-column)
                            max-content
                            var(--back-hooks-column)
                            var(--definition-column);
    gap: 0.15em;
    margin-bottom: 1em;
    width: 100%;
    }

    .entry-row {
    display: contents;
    }

    .col.order {
    text-align: center;
    }

    .col.front {
    text-align: right;
    white-space: pre-wrap;
    padding-left: 0.6em;
    }

    .col.anagram {
    text-align: center;
    white-space: pre-wrap;
    padding-left: 0.15em;
    min-width: 4ch;
    }

    .col.back {
    text-align: left;
    white-space: pre-wrap;
    padding-left: 0.15em;
    }

    .col.definition {
    white-space: pre-wrap;
    word-break: normal;
    overflow-wrap: break-word;
    text-align: left;
    padding-left: 1em;
    }

    /* Columns turned off when the deck was built (Back of card options) */
    .entry-table.hide-order { --order-column: 0; }
    .entry-table.hide-front-hooks { --front-hooks-column: 0; }
    .entry-table.hide-back-hooks { --back-hooks-column: 0; }
    .entry-table.hide-definitions { --definition-column: 0; justify-content: center; }
    .entry-table.hide-order .col.order,
    .entry-table.hide-front-hooks .col.front,
    .entry-table.hide-back-hooks .col.back,
    .entry-table.hide-definitions .col.definition {
    padding: 0;
    }
    """

def custom_colors_css():
    return """
    
    /* COLORS FOR ANAGRAM TAGS */
    .anagrams_1 {
    background-color: #fdf4ec; /* orange */
    border: 2px solid #ffcba4;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_2 {
    background-color: #f8f2fc; /* lavender */
    border: 2px solid #e3d2f0;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_3 {
    background-color: #fdf3f3; /* rosewater */
    border: 2px solid #f4c6cc;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_4 {
    background-color: #f0f8f4; /* mint */
    border: 2px solid #c2f2dd;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_5 {
    background-color: #f7f3f0; /* mocha */
    border: 2px solid #daccc3;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_6 {
    background-color: #eaf1f7; /* sky blue */
    border: 2px solid #d7eafc;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_7 {
    background-color: #faf4e5; /* beige yellow */
    border: 2px solid #f0ddb0;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_8 {
    background-color: #efeff7; /* Dusty violet-gray */
    border: 2px solid #d8d7e2;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_9 {
    background-color: 	#f9ece8; /* peach */
    border: 2px solid 	#e6ccc1;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_10 {
    background-color: #eef6ee; /* sage */
    border: 2px solid #cfe3d0;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_11 {
    background-color: #f8ebeb; /* rose-red */
    border: 2px solid #fdaaaa;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_12 {
    background-color: 	#f0f8f9; /* soft teal */
    border: 2px solid 	#bfe3e7;
    padding: 8px;
    border-radius: 6px;
    }

    .anagrams_13 {
    background-color: 	#f8f2eb; /* ochre */
    border: 2px solid 	#fad2a4;
    padding: 8px;
    border-radius: 6px;
    }
    
    /* NIGHTMODE */
    .nightMode .anagrams_1 {
	  color: black;
    background-color: #ffe7d3; /* orange */
    border: 2px solid #e8b289;
    padding: 8px;
    border-radius: 6px;
    }
    
    .nightMode .anagrams_2 {
    color: black;
    background-color: #eee3fe; /* purple */
    border: 2px solid #c3a5da;
    padding: 8px;
    border-radius: 6px;
    }

    .nightMode .anagrams_3 {
    color: black;
    background-color: #fff0f0; /* pink */
    border: 2px solid #e7a6af;
    padding: 8px;
    border-radius: 6px;
    }
    
    .nightMode .anagrams_4 {
    color: black;
    background-color: #e3fcf0; /* green */
    border: 2px solid #92d8ba;
    padding: 8px;
    border-radius: 6px;
    }
    
    .nightMode .anagrams_5 {
    color: black;
    background-color: #ffebdb; /* brown */
    border: 2px solid #caa48c;
    padding: 8px;
    border-radius: 6px;
    }

    .nightMode .anagrams_6 {
    color: black;
    background-color: #e3f2ff; /* blue */
    border: 2px solid #7da7cf;
    padding: 8px;
    border-radius: 6px;
    }

    .nightMode .anagrams_7 {
    color: black;
    background-color: #fbf5e5; /* yellow */
    border: 2px solid #d8c18c;
    padding: 8px;
    border-radius: 6px;
    }

    .nightMode .anagrams_8 {
    color: black;
    background-color: #efefff; /* violet-gray */
    border: 2px solid #b2b0ca;
    padding: 8px;
    border-radius: 6px;
    }

    .nightMode .anagrams_9 {
    color: black;
    background-color: #e9fbe9; /* green */
    border: 2px solid #a8d4aa;
    padding: 8px;
    border-radius: 6px;
    }

    .nightMode .anagrams_10 {
    color: black;
    background-color: #f9ece8; /* peach */
    border: 2px solid #d7af9e;
    padding: 8px;
    border-radius: 6px;
    }

    .nightMode .anagrams_11 {
    color: black;
    background-color: #f7e7e7; /* rose-red */
    border: 2px solid #fdaaaa;
    padding: 8px;
    border-radius: 6px;}

    .nightMode .anagrams_12 {
    color: black;
    background-color: #ddf6f6; /* blue */
    border: 2px solid #91c0c4;
    padding: 8px;
    border-radius: 6px;}

    .nightMode .anagrams_13 {
    color: black;
    background-color: 	#f8f2eb; /* ochre */
    border: 2px solid 	#fad2a4;
    padding: 8px;
    border-radius: 6px;
    }
    """

def custom_anagrams_css():
    return default_anagrams_css() + "\n\n" + custom_colors_css()

def default_leaves_css():
    return """.card { 
            font-family: 'MS Shell Dlg 2', Tahoma, sans-serif;
            font-size: 28px;
            text-align: center; 
        }"""

def custom_leaves_css():
    return default_leaves_css() + """
.question-highlight {
        padding-left: 0.6em;
        padding-right: 0.6em;
        border-radius: 4px;
        display: inline-block;
    }

/* NEGATIVE RANGES - red to purple */
.leave_value_less_than_-21 {
  background-color: rgb(70, 0, 88);
  color: white;
} /* deep purple */

.leave_value_-20to-16 {
  background-color: rgb(95, 14, 116);
  color: white;
} /* dark violet */

.leave_value_-15to-11 {
  background-color: rgb(75, 2, 2);
  color: white;
} /* dark red */

.leave_value_-10to-6 {
  background-color: rgb(135, 3, 3);
  color: white;
} /* crimson */

.leave_value_-5to-1 {
  background-color: rgb(251, 52, 52);
  color: black;
} /* light red */

/* NEUTRAL TO POSITIVE - greens to blues */
.leave_value_0-5 {
  background-color: rgb(166, 231, 166);
  color: black;
} /* pale green */

.leave_value_6-10 {
  background-color: rgb(98, 187, 98);
  color: black;
}

.leave_value_11-15 {
  background-color: rgb(30, 120, 30);
  color: white;
} /* foresty? green */

.leave_value_16-20 {
  background-color: rgb(0, 55, 0);
  color: white;
} /* dark green */

.leave_value_21-25 {
  background-color: rgb(0, 88, 75);
  color: white;
} /* bluer-green */

.leave_value_26-30 {
  background-color: rgb(0, 68, 78);
  color: white;
} /* dark teal */

.leave_value_31-35 {
  background-color: rgb(3, 29, 70);
  color: white;
} /* deeper blue */

.leave_value_greater_than_36 {
  background-color: rgb(25, 9, 62);
  color: white;
} /* midnight blue */"""


def default_defs_css():
    return """
        @font-face {
            font-family: Gabarito;
            src: url("_gabarito.ttf");
        }

        .card {
            font-family: "MS Shell Dlg 2", "Tahoma", sans-serif;
            font-size: 28px;
            text-align: center;

            /* The word stands out; the definition is a soft gray, and the hooks a dimmer gray */
            --word-color: #1f1d2b;
            --hooks-color: #8a8a92;
            --definition-color: #55555d;
        }

        .nightMode.card {
            --word-color: #f3f1f8;
            --hooks-color: #8e8e96;
            --definition-color: #c9c9cf;
        }

        /* The word being defined: large, capitals, Gabarito. Sizes are in em so they
           grow with the card's text size (desktop zoom, AnkiMobile/AnkiDroid font scaling). */
        .word-link,
        .hooks-line {
            font-family: Gabarito, "MS Shell Dlg 2", Tahoma, sans-serif;
            text-transform: uppercase;
            color: var(--word-color);
            line-height: 1.15;
        }

        /* Front of card (repeated at the top of the back): the word links to its
           Neighborhood on Studycade. It looks like plain text, with an underline on hover as a hint. */
        .word-link {
            display: inline-block;
            font-size: 2em;
            font-weight: 700;
            letter-spacing: 0.02em;
            text-decoration: none;
            -webkit-tap-highlight-color: transparent; /* no blue flash when tapped on phones */
        }

        /* Never show the link in blue (unvisited) or purple (visited): Anki and the phone apps
           have their own link colors, so the word's color is forced in every link state. */
        .word-link:link,
        .word-link:visited,
        .word-link:hover,
        .word-link:active,
        .word-link:focus {
            color: var(--word-color) !important;
            outline: none;
        }

        @media (hover: hover) {
            .word-link:hover {
                text-decoration: underline;
                text-decoration-thickness: 0.06em;
                text-underline-offset: 0.12em;
            }
        }

        /* Back of card, the answer: "front hooks ·WORD· back hooks", then the definition right under it */
        .definition-back {
            margin-top: 0.9em;
        }

        /* Flex lets the hooks wrap onto the next line on narrow screens, instead of
           running off the edge (there are no spaces between them and the word to wrap at) */
        .hooks-line {
            display: flex;
            flex-wrap: wrap;
            justify-content: center;
            align-items: baseline;
            column-gap: 0.35em;
            font-size: 1.25em;
            font-weight: 600;
        }

        /* A word with no front or back hooks has an empty span; hide it so it doesn't add a gap */
        .hooks-line .front-hooks:empty,
        .hooks-line .back-hooks:empty {
            display: none;
        }

        /* Hooks are lowercase letters, so they keep their case */
        .hooks-line .front-hooks,
        .hooks-line .back-hooks {
            text-transform: none;
            font-weight: 500;
            font-size: 0.8em;
            color: var(--hooks-color);
        }

        /* The definition: smaller than the word and in its own color.
           inline-block centers a short definition under the word, while a long one
           wraps as left-aligned lines. */
        .definition-answer {
            display: inline-block;
            max-width: 100%;
            margin-top: 0.4em;
            text-align: left;
            font-size: 0.7em;
            line-height: 1.4;
            color: var(--definition-color);
            white-space: pre-wrap;
            overflow-wrap: break-word;
            font-family: 'MS Shell Dlg 2', Tahoma, sans-serif;
        }

        /* Cards made before the divider was removed */
        .definition-back hr {
            display: none;
        }
        """

def custom_defs_css():
    return default_defs_css() + """
    """