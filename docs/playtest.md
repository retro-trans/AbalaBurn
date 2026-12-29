# Playtest record, version 0.1.0

Version 0.8.0 is the same disc image as 0.1.1, byte for byte, so the results for 0.1.1 below apply to it.

Emulator only (private DuckStation, software renderer, muted). Nothing here was tested on a console.
The pictures and saves under `work/playtests/` are kept locally and are not in the repository.
Pictures: `work/playtests/abalaburn-20261228-1250/index.html`, labelled menus: `work/ui/`.

## Played as a player would

| Part | Result |
| --- | --- |
| Cold boot, logos, opening roll, title, story and arcade menus | fine |
| Options: every entry readable, values change, headings legible | fine |
| Controller Setup: reassign, defaults, back | fine |
| Options save, overwrite prompt, load (CPU Level 6 went back to the saved 4) | fine |
| Memory card messages: no card, full card, no options data, no player data | correct |
| Player save, then a cold boot, Continue, world map, stage 2 | fine; the card entry has an English title |
| Stage 1: Start menu, Status, Attack, Map, Help | fine |
| Stage 2: opening messages, one enemy beaten | fine |
| Arcade: 1P Game against Aquila for 40 seconds, pause menu, VS Computer select, Data Load menus, Ranking | fine |

## Reached with a test jump

A jump skips the story before a scene, so it proves the text and drawing, not the way there.

| Part | Result |
| --- | --- |
| All 128 scene slots (8 stories x 16; some slots are empty) | every caption the original shows was matched pixel by pixel, see [coverage.md](coverage.md) |
| All 8 stages load, all their messages paged | 248 of 248 match pixel by pixel |
| 8 chapter title cards | correct on screen |
| Blood's ending, credits, "Thank you for playing", restart | fine |

On a jump the "Save your data?" screen shows purple blocks. The original disc does the same after the same jump, so it is
not caused by the patch.

Builds: Blood's and Pooly's stories, scenes 2:10, 3:0 and 6:1 (and Kleude's ending 2:13), and the opening roll were captured again
on the final build. The other scenes were captured on earlier 0.1.0 builds with the same text and the same caption
drawing order. The stage messages were checked on the build just before the last change, which only reworded five memory card lines.

## Defects found and fixed

| ID | Defect | Fix | Checked |
| --- | --- | --- | --- |
| B01 | Options: smeared yellow headings, thin last column of every 16-pixel tile | 15-column tiles, plain gradient | seen on the rebuilt game |
| B02 | "Which player will load?" was followed by "with the Memory Card.", a line shared with another message | both messages reworded | seen on the rebuilt game |
| B03 | Captions, menus, message boxes: drop shadow erased the first column of the next tile | tiles drawn right to left | 23 stage messages that failed the strict match now pass |
| B04 | Opening roll: uneven letter columns, stray dots at line ends | new tile widths, blank tile, cleared column | all lines match, all columns 2 pixels wide |
| B05 | "!" small and tight against the last letter, "?" short (reported by the user on 0.1.0) | both redrawn at capital height, "!" two pixels wide with a gap (0.1.1) | see the next section |

## Version 0.1.1: new "!" and "?"

Build 0.1.1-6c06b5e5. Only those two glyphs and the line widths they change differ from 0.1.0; wording and code are the same.
Everything else in this file was checked on 0.1.0.

- Measured: widest changed caption 246 of 256 pixels, no line above the 16 tiles the game reserves.
- Eight cutscenes replayed twice (0:9, 1:9, 3:0, 4:9, 5:13, 6:9, 6:13, 7:0): 169 of 183 lines with "!" or "?" matched pixel
  by pixel. The other 14 were not on screen in any captured frame (10 of them in scene 3:0); none was drawn wrong.
- All 8 stages: 248 of 248 messages match. Opening roll: both lines with "!" match.
- Not looked at again: the other cutscenes, menu and memory card prompts with "?". The pictures in `work/ui` show 0.1.0.
- Pictures: `work/playtests/abalaburn-20261229-0.1.1/`.

## Memory next to the font

The font in RAM was intact in every mode checked. The stack never came lower than 0x801FF318; the font ends at 0x801FE7E0.
Modes: boot, title, card load, world map, stage, arcade fight, cutscene, ending, credits.

## Played by button input, 2026-12-28 to 29

Same final build (0.1.0-b7dc2cf6), Blood's story, with save states to retry fights and jumps. No defects found.

- Stages 1, 2 and 3 cleared, with bosses, clear scenes, saves, world map and the next title card; stage 4 entered.
- Defeat, Game Over and Continue from the card; every pause menu page rechecked after each stage.
- Every title Option value, option save and load.
- Arcade: nine fights won, losses by time and by knockout, name entry, ranking save, and ranking load after a restart. VS Computer.

Record, 177 pictures and saves: `work/playtests/abalaburn-20261228-1512/`.

## Not tested

- Real console.
- A story played from start to finish. Stages 5 to 8 were only entered by a jump; stage 4 was reached by playing but not played through.
- Two players, VS Human.
- Card messages for formatting, a wrong data version and a read error. A blank card only gave "no player data".
- Saves made with the Japanese disc.

## Wording worth a second look

- "Avis": spelling from the game's own graphics; no outside source found.
- "Hand Guards" (item) and "Big Crash" (attack): free renderings.
- Lines about Lemuria's vessel, and file 0836 row 011: the Japanese is ambiguous.
