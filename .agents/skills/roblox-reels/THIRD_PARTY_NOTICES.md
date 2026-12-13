# Third-party notices

This repository bundles skills written by other people. Each keeps its own MIT license file inside its folder.

| Folder | Source | License | Changes made here |
|---|---|---|---|
| `skills/roblox-in-this-town` | https://github.com/laSenu/roblox-in-this-town | MIT, (c) 2026 the roblox-in-this-town contributors | none |
| `skills/claude-animated-shorts` | https://github.com/mromidev/claude-animated-shorts | MIT, (c) 2026 Mr omi | skill `name` changed from `cartoon-3d-short` to `claude-animated-shorts` so it does not clash with the newer skill below; `references/frames/` and `references/sheets/` (frames of reference videos) left out, get them from the source repo |
| `skills/cartoon-3d-short` | https://github.com/fahniazz/claude-shorts-skills | MIT, (c) 2026 Fahni | none |
| `skills/captions` | https://github.com/fahniazz/claude-shorts-skills | MIT, (c) 2026 Fahni | license file copied into the folder |
| `skills/minecraft-shorts` | https://github.com/fahniazz/claude-shorts-skills | MIT, (c) 2026 Fahni | license file copied into the folder |
| `skills/minecraft-story` | https://github.com/fahniazz/claude-shorts-skills | MIT, (c) 2026 Fahni | license file copied into the folder |
| `skills/growkaz-cutout-tales` | Grow With Kaz (supplied by the repository owner) | MIT, (c) 2026 Grow With Kaz | pycairo compatibility fix (`te()`), name tags size to their subtitle, new `render.py` (parallel encode, in-memory QC), `voice.py`, `mix.py`, faster-whisper option in `align.py`, `sfx.py` works with any shot module, SKILL.md rewritten |

`skills/roblox-reels` is new work in this repository (MIT, see `LICENSE`). Its `scripts/short_qa.py` comes from `claude-animated-shorts` (MIT, (c) 2026 Mr omi), and `scripts/captions.py` is a new implementation of the rules described in the `captions` skill.

## Preview GIFs
The GIFs in `docs/skills/` are 4-second previews for the README and the site.
- `cartoon-3d-short.gif` is cut from the "Cut the Rope" demo in https://github.com/fahniazz/claude-shorts-skills (MIT, (c) 2026 Fahni).
- `claude-animated-shorts.gif` is an illustration drawn for this repository.
- `growkaz-cutout-tales.gif` is cut from that skill's own `examples/dustwater_western.py` render.
- The other GIFs come from this repository's own renders or are drawn for this repository.

## Audio
`skills/roblox-reels/assets/audio/` holds `numbers-bgm.mp3`, `in-this-town-huss.mp3` and `huss-huss-huss.mp3`. They are provided as supplied by the repository owner, with no license statement attached to the files. Confirm you have the right to use a track before publishing a video that contains it, or replace it with your own.

Roblox and Minecraft are trademarks of their owners. This project is not affiliated with or endorsed by Roblox Corporation, Mojang or Microsoft.
