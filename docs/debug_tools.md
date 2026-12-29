# Debug tools

Run everything from `tools/` with `py -3.11`. The game runs in a private, muted, portable DuckStation in
`work/emulator/duckstation/`; no window opens. Only one tool can drive it at a time.

## Commands

| Tool | What it does |
| --- | --- |
| `filetable.py` | extract the executable and all files from the disc into `work/source` (first step in a new copy) |
| `sh boot.sh` | stop the private emulator, rebuild, boot the new image |
| `play.py OUT.png 'start wait:700' 'fast wait:900' load:6 save:4` | press buttons, save a contact sheet of what followed |
| `scene.py ROW PART OUT.png` | jump to any cutscene and show it |
| `sweep.py ROW[:PART] ...` | play cutscenes fast and keep their frames (`captures/sweep/ROW_PART`); resumes, delete a folder to replay it |
| `sweepcheck.py [ROW_PART ...]` | find every script line in those frames, pixel by pixel; writes `work/source/sweepcheck.json` |
| `pixstat.py ROW_PART ...` | which glyph pixels are missing on screen (found the shadow defect) |
| `stage.py N ...` | jump to stage N (0-7) and page all of its messages through the real message box; writes `work/source/stagecheck.json` |
| `build.py`, `build.py --unchanged` | build the patched disc; the second form puts the original text back through the same code and compares bytes |
| `verify.py` | read the finished image back and compare every script row, string reference, glyph and untouched byte |
| `prologue.py`, `oddruns.py` | boot, capture the opening roll into `captures/sweep/9_00`; check that every letter column is exactly 2 pixels wide |
| `sweep.py +b ROW:PART ...` | play scenes again and add frames named `b000...`, for captions shorter than the gap between two captures |
| `pt.py SHEET.png 'steps => Stage \| Screen \| route'` | playtest step that also files the picture in the newest gallery in `work/playtests` |
| `drive.py`, `bot.py` | read the player's position, heading and the fight bars, and steer with timed button presses; memory is only read |
| `uishots.py` | writes `work/ui`: labelled menu screenshots and `ui.json` with id, x, y, width and height of every string |
| `memcheck.py [label]` | compare the font in RAM with the build and print how close the stack has come |
| `cards.py SHEET.png [ROW ...]` | show the chapter title cards in the game |
| `titlecards.py` | redraw the English line of the chapter title cards |
| `coverage.py` | writes `docs/coverage.md` |
| `extract.py`, `apply_batches.py`, `review.py A B` | export text, put translations in, print scripts for review |
| `mipsdis.py`, `xref.py`, `masm.py` | disassemble, find references, assemble |
| `duck.py` (in the emulator folder) | registers, memory, breakpoints: `duck.py debug --help` |

Make the patch (check that it decodes to the same SHA-1 as the image; with a 2 GB `-B` it can run out of memory):

    xdelta3 -e -f -9 -B 268435456 -s "AbalaBurn (Japan).bin" "NEW.bin" "NEW.xdelta"

Map a line on screen to its record: search its English text in `work/translation/en/*.json`. `id` is
`FILE:ROW` for cutscenes, `exe:OFFSET` for the executable, `FILE:OFFSET` for stage messages.

## Checkpoints

Save states hold the code of the build that made them. Make them again after every rebuild.

| Slot | Place | How to make it |
| --- | --- | --- |
| 3 | title | after `boot.sh`: `'fast wait:2400' 'start wait:900' save:3`; check in the picture that it is the title |
| 6 | character select, Blood highlighted (needed by `scene`, `sweep`, `stage`) | then `'start wait:700' 'start wait:2500' 'wait:2500' save:6`; check in the picture that the screen has loaded |

## Addresses

Virtual address = offset in `SLPS_012.80` + 0x800ECC78.

| Address | Meaning |
| --- | --- |
| 0x1F800000 | game state struct: +2A state, +2C substate, +30 story, +32 part, +68 stage |
| 0x80197694 | jump table of the states (12 loads a stage, 20 stage, 29 loads a cutscene, 30 cutscene) |
| 0x800DBDA0 | cutscene table in RAM, 8 stories x 16 parts x 8 bytes |
| 0x801C2FE8 | pointer to the running script |
| 0x801CF118 | message box struct in a stage: +6 line, +8 list of line pointers |
| 0x8012EF70 | message box, next line |
| 0x801A27A4 | file lists of the stages |
| 0x801FAF60 | overlays (files 2614-2621) |

## Memory used by the font patch

| Address | Size | Use |
| --- | --- | --- |
| 0x801FDB6C | 2048 | tiles of the running cutscene line |
| 0x801FE36C | 1140 | font: 95 glyphs, 1 byte advance + 11 rows |
| 0x801C2FF8 | 480 + variables | line buffer, tile cache (old font work area) |
| 0x801227A8, 0x801081AC, 0x80121578 | 1056, 796, 552 | code, in place of the routines it replaces (the second is full) |

## Drawing rules found the hard way

- The game paints each tile's drop shadow after the tile added next to it. Tiles must be listed right to left,
  or every shadow erases the first pixel column of the next tile.
- At double width a 16-column tile shows columns 0-14 twice and column 15 once. Text that is drawn double
  therefore uses 15 columns per tile at a 30-pixel step in menus. The roll uses 16 over 33 pixels, with the
  neighbour tile or a blank one next to it in VRAM.
- `li` in `masm.py` always makes two instructions.

## How the jumps work

`scene.py` and `stage.py` write a few instructions to RAM at 0x801FE7E0 and point one entry of the state table
at them, so the game's own loader gets another story, part or stage number. Nothing of this is in the build.

## Limits

- Scratchpad memory cannot be written through the debugger, which is why the jumps use code.
- A jump does not set story flags, so a scene can show a different character than in normal play.
- Emulator screenshots stretch 224 lines to 240. `sweepcheck.UN` undoes that exactly before matching.
- Game frames are counted at 0x1F800004 (30 a second) and 0x1F80000C (60 a second). Time moving platforms by these, not by the clock.
- Use one debugger connection for repeated reads. Opening one per read uses up the local ports and stalls the game.
