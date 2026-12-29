# Changelog

## 0.8.0

First public release. The disc image is the same as 0.1.1, byte for byte; only the version number is new. It includes everything
listed under 0.1.0 and 0.1.1.

## 0.1.1 (not released)

- "!" and "?" redrawn. Both stopped two rows above the line the letters stand on, and "!" was one pixel wide and touched
  the shadow of the letter before it. They are now as tall as a capital; "!" is two pixels wide with a clear gap in front.
  This changes captions, menus, message boxes and the opening text. No wording changed, and every line still fits.
- Tools: `filetable.py` now also extracts the executable, so a fresh copy of the repository can build from the disc alone.

## 0.1.0 (not released)

First complete English build.

- Translated all cutscene scripts, menus, items, attack lists, help, memory card and stage messages, and the
  top line of the 8 chapter title cards. The staff roll was already in English.
- Added a proportional font for captions, rolls, menus and message boxes.
- Text tiles are drawn right to left. Left to right, the drop shadow of each tile erased the first column of the next.
- Double-width text (opening roll, Options, memory card) has even letter columns. The two yellow headings in Options
  use the plain gradient style, because the bold one made "Story" look like "Slory".
- Memory card prompts reworded: a line shared by two messages did not fit one of them.
- Stage overlay 2619 keeps its original size, because the game keeps a live variable right after it.
- Cutscene scripts 926 and 1163 moved to unused sectors at the end of the disc.
- Tools: labelled UI screenshots, title card viewer, memory check, builder with byte-exact self-check, independent verifier, cutscene and stage jumps, on-screen text
  matching, coverage report. See `docs/debug_tools.md`.
- Playtest: stages 1 to 3 of Blood's story and a full arcade run played by button input. No defects found, build unchanged.
  See `docs/playtest.md`.
