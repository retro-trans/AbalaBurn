# Real hardware

The patch has only been run in an emulator. It has **not** been tested on a console.

What it stays within:
- The executable keeps its size, load address and entry point. The disc keeps its length and file table layout.
- Sector headers, EDC and ECC are recalculated for every changed sector.
- Text is still drawn with the game's own sprite calls, at most as many tiles per line as the game reserves
  (16 for captions, 20 for menus). Captions are uploaded once per line, not once per frame.

What could behave differently on a console:

| Change | Risk |
| --- | --- |
| Font and tile buffer at 0x801FDB6C-0x801FE7E0, between the last overlay and the stack | The stack must not grow below 0x801FE800. Lowest use seen: 0x801FF318, in an arcade fight. Modes checked: see `playtest.md` |
| Cutscene scripts 926 and 1163 grew and now sit near the end of the disc (sectors 316564 and up) | One longer seek when those scenes load. A bad burn at the disc edge would hit these first |
| Three routines of the executable replaced by new code | Same calls and register rules as before, but instruction cache timing differs |
| Tiles are now drawn right to left | Order only; same number of primitives |
| Double-width text (opening roll, Options, memory card) uses 15-pixel tiles instead of 16 | Up to 1 tile in 15 more per line; the longest line is still within what the game reserves |
| The roll's tile store is cleared one extra column wide at load: VRAM x 0x2FC, y 0x60, 1x160 | The column was unused in every scene checked. One extra small transfer when a cutscene loads |
| Texture steps at double width rely on the GPU's rounding (`u0 + i*R/W + 0.5`, right edge left out) | Worked out in the emulator, not checked on a console. If a console differed, single columns of a letter would look thin or doubled; nothing would crash |
| Yellow Options headings use the plain gradient style, not the smeared bold one | Fewer primitives |

To test on a console, start with: prologue, one story to its first stage, Start menu, save and load, one arcade fight.
