# Coverage, version 0.1.0

Written by `tools/coverage.py`. Translation coverage and in-game coverage are separate numbers.

## Translation

| Text | Records | Translated | Left as they are |
| --- | --- | --- | --- |
| Cutscene scripts (109 files) | 3583 | 3583 | 0 |
| Staff roll (file 0021) | 178 | 0 | 178, already in English on the original disc |
| Menus, items, help, memory card (executable) | 496 | 487 | 9, not text or never shown |
| Stage messages (8 overlays) | 178 | 174 | 4, not text |
| Chapter title cards (images) | 8 | 8 | 0 |

## Seen in the game

Cutscenes were played in the emulator with `sweep.py` and every line searched for in the captured frames.

- Distinct cutscene lines with text: 2015
- Matched on screen, pixel by pixel: 2012 (99.9%)
- Scenes captured with text: 99
- The rest are captions the original disc does not show either (scenes 2:10, 3:0 and 5:13, two runs each):
- Not matched: file 1053 rows 002; file 1097 rows 029; file 1442 rows 020

Stages were loaded with `stage.py`, which pages every message through the real message box.

- Stages loaded: 8 of 8
- Stage, item, pickup and trap messages matched on screen: 248 of 248

Menus and other modes: see [playtest.md](playtest.md).
