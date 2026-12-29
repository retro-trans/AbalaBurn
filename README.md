# AbalaBurn — translation project

An English translation of **AbalaBurn** (PlayStation, Takara, 1998), and the tools it is built with.
It supports the original Japanese release, **SLPS-01280**.

## Contribute

All the text is translated, but no human has proofread it yet, and only part of the game has been played through in English.
To help with proofreading, playtesting or bug reports, on this project or the next one, please join the Discord:

**[discord.gg/nZBZfTDfCP](https://discord.gg/nZBZfTDfCP)**

The parts that most need a player are listed under [Status](#status).

## Play it

The first public release is **[v0.8.0](https://github.com/retro-trans/AbalaBurn/releases/tag/v0.8.0)**. It covers:

- All cutscene captions of the eight stories, and the opening text.
- Menus, items, attack lists, help, options and memory card messages.
- Stage messages, and the title cards of the eight chapters.
- A proportional English font.

The staff roll and the text in the opening movie are already English on the Japanese disc and are unchanged, typos included.
The voices stay in Japanese.

### Apply

Open [Retro Trans](https://github.com/retro-trans/retro-trans-tools/releases/latest), choose **Automatic**, refresh the catalog, select your
Japanese `.bin`, and choose **Latest**. To patch by hand, use the file below with DeltaPatcher or xdelta3.

| Platform | Edition | Required input | Patch |
| --- | --- | --- | --- |
| PlayStation | Original (SLPS-01280) | Japanese disc as one raw `.bin` (2352 bytes per sector) | `AbalaBurn-English-v0.8.0.xdelta` |

Your `.bin` must match these values:

| | |
| --- | --- |
| Size | 744,911,328 bytes |
| SHA-256 | `efdc04413fa0f3e82b127b422d04ba67291e333ebd8bf6671c88d12074fee6e6` |
| SHA-1 | `f82d18cefb72c5400139a3dea1bda317bd2abc25` |
| MD5 | `0bef24df91380d72729cc8a5bd89f4d5` |

With xdelta3 on the command line:

    xdelta3 -d -s "AbalaBurn (Japan).bin" AbalaBurn-English-v0.8.0.xdelta "AbalaBurn (English) v0.8.0.bin"

The result must have the SHA-1 `0c89bf6f56a029d432056193d9fe42e975a724fa`. Copy the original `.cue` and change the file name inside it.

**Start the patched game from a cold boot.** Emulator save states from the Japanese disc keep the old program in memory. Saves made on a
memory card with the Japanese version have not been tested, so keep a backup.

## Check the translation

With your own disc extracted (the first three commands [below](#translate-it)), this prints the Japanese beside our English:

```sh
cd tools
python review.py 700 760     # cutscene files 700 to 760; the files run from 20 to 1702
```

The English is stored by its position on the disc. The Japanese script is not in this repository.

## Translate it

Fork it to fix a line, or to take the game into another language. The text to edit is in
[work/translation/en/batches/](work/translation/en/batches): one line of text per row, under the number of its file on the disc.

Put `AbalaBurn (Japan).bin` in this folder, then:

```sh
cd tools
python filetable.py         # extract the disc into work/source
python extract.py           # export the text
python apply_batches.py     # put the English from the batch files in
python build.py             # build the disc in work/output
python verify.py            # read the disc back and check it
python vcdiff.py make "../AbalaBurn (Japan).bin" "../work/output/AbalaBurn (English) v0.8.0.bin" "../work/output/my.xdelta"
```

Without any changes this rebuilds the exact 0.8.0 disc above. A caption line has room for 256 pixels, about 45 letters.

## What is here

| Path | Contents |
| --- | --- |
| [work/translation/en/batches/](work/translation/en/batches) | **start here**: the English text, one file per group of stories |
| [work/translation/en/](work/translation/en) | the same text as JSON with its position on the disc, and the title cards |
| [work/glossary/glossary.json](work/glossary/glossary.json) | names, places, terms and character voices |
| [work/ui/](work/ui) | labelled screenshots of the menus, with the position of every string |
| [tools/](tools) | extraction, build, checking, patch and playtest tools |
| [docs/debug_tools.md](docs/debug_tools.md) | every tool, memory addresses and drawing rules |
| [docs/coverage.md](docs/coverage.md) | what is translated and what was seen on screen |
| [docs/playtest.md](docs/playtest.md) | what was played, what was fixed and what was not tested |
| [docs/hardware_notes.md](docs/hardware_notes.md) | what could behave differently on a real console |
| [BASE_RULES.md](BASE_RULES.md) | general rules for a project like this |
| [CHANGELOG.md](CHANGELOG.md) | every version and what changed |
| [LICENSE.md](LICENSE.md) | what you may do with the tools and the translation |

## Using these tools

You need Python 3.11:

```sh
pip install numpy pillow capstone
```

The tools read the disc image and never change it. The patched copy goes to `work/output`. The playtest tools (`play.py`, `scene.py`,
`stage.py`, `sweep.py` and others) also need a local DuckStation controller in `work/emulator/duckstation`, which is not included.
You do not need them to build.

## Do not sell this

This patch is free. Do not sell it, and do not sell anything made with it: no pre-patched discs or images, no loaded memory cards or
consoles, no paywalled downloads.

You are welcome to fork it, fix it, or translate it into another language, for noncommercial use and with credit. The tools are under
[PolyForm Noncommercial 1.0.0](LICENSE-TOOLS.md). The English text, docs and patches are under [CC BY-NC 4.0](LICENSE-TEXT.txt).
[LICENSE.md](LICENSE.md) says what each one covers.

It is an unofficial fan translation, not connected to Takara or Tamsoft. This repository has no disc image and no Japanese script.
You need your own copy of the game.

## Credits

| Role | |
| --- | --- |
| Project lead | pow |

Translation, tools and reverse engineering were done with Claude (Anthropic), directed by pow. The translation is machine-produced
and was then reread once in full against the Japanese, also by machine.

The font is based on the hand-drawn one from our [Getter Robo Daikessen](https://github.com/retro-trans/Getter-Robo-Daikessen) translation.

## Status

| | |
| --- | --- |
| Translation | complete: 109 cutscene scripts, 487 program strings, 174 stage messages, 8 title cards |
| Human proofreading | not started. The script has had one machine editing pass |
| Playtesting | partial, in DuckStation only |

**Played in English (0.1.0):** stages 1 to 3 of Blood's story, every menu on the way, and a full arcade run as Blood.
**Seen through a test jump:** the cutscenes of all eight stories, the messages of all eight stages, Blood's ending and the credits.
**Rechecked in 0.1.1,** which only redraws "!" and "?": eight cutscenes, all stage messages and the opening text.
0.8.0 is the same disc image as 0.1.1, byte for byte.

**Not played yet:** Blood's stages 4 to 8, the other seven stories, two-player mode, three kinds of memory card error, and anything on a
real console.

[CHANGELOG.md](CHANGELOG.md) lists every version.
