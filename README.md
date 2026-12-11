# Juggernaut English Translation

An English translation patch for **Джаггернаут** (Juggernaut), IT Territory's Russian
browser MMORPG set in the world of Haradan. It covers the interface, the game data
(items, monsters, quests, achievements and lore), and the texts the server sends while
you play (quest descriptions, NPC dialogs, shop sections).

Everything was translated by hand, with a glossary (`glossary.json`) that keeps names
consistent and style rules in `STYLE.md`.

| Part | Texts | Status |
|---|---|---|
| Interface | 2,841 | done |
| Names and short labels (items, monsters, places, titles) | 31,882 | done |
| Gameplay texts (quests, achievements, skills, effects) | 10,115 | done |
| Long lore (item stories, bestiary legends) | 4,982 | done |
| Server texts (quest and dialog texts from the server) | 334 so far | grows as you play |

## Requirements

- Windows, with the game installed by the VK Play launcher.
- Python 3 (`py` or `python` on the PATH).
- This repository cloned into a folder named `_translation` inside the game folder,
  for example `F:\VK Play\Джаггернаут\_translation\`. The scripts look for the game
  one folder up.
- Only for rebuilding the server-text hook: [JPEXS Free Flash Decompiler](https://github.com/jindrapetrik/jpexs-decompiler/releases)
  (zip version, extracted to `tools/ffdec/`) and a **64-bit** Java runtime.

## Usage

Close the game before running any of these.

| Script | What it does |
|---|---|
| `apply.bat` | Puts the English into the game files. Run it again after every game update. |
| `restore.bat` | Puts the original Russian files back. |
| `build_hook.bat` | Builds the server-text hook into the three main swf files (in `hook/`). Needed once on a fresh clone and after an update that changes the swf files. |
| `collect_server_texts.bat` | After playing, gathers the server texts that were still Russian into `hook/captured.json`, ready to translate. |
| `extract.bat` | Collects all Russian text from the game files into `strings/` (keeps existing translations). |

### First setup

1. Clone the repo into the game folder as `_translation`.
2. Run `build_hook.bat` (needs JPEXS and Java, see Requirements). If you skip it,
   everything except the server texts is still translated.
3. Run `apply.bat`.

### After a game update

1. Run `apply.bat`.
2. If it says "run build_hook.bat", run `build_hook.bat`, then `apply.bat` again.
3. New texts from the update show in Russian until they are translated.

## How it works

### Game files

The game's text lives in Flash files (`*.swf`) and data files (`*.amf`, AMF3 format) in
`Pub1/`. `extract.py` pulls every Russian string out of them into tables in `strings/`,
keyed by the Russian text itself. That way a translation still applies when a text moves
or repeats, or the game updates.

`translate_patch.py` (run by `apply.bat`):

- keeps each original file in `backup/` (replaced by the newer original after an update);
- writes the translated copy into the game folder;
- updates the file's size and MD5 in the game's file list (`Build1.lst`), so the launcher
  accepts it;
- records what it did in `patch_info.json`, so unchanged files are skipped next time and
  updated files are noticed.

`checks.py` makes sure every translation keeps the original's tags, placeholders and
macros (`[[MAP …]]`, `[[ARTIFACT …]]`, `%s`, HTML and so on).

### Server texts (the hook)

Some text never exists in the local files. The server sends it at runtime: quest
descriptions and goals, NPC dialogs, reward lines and shop sections. To translate it,
`build_hook.py` adds a small hook to the game client:

1. It decompiles two classes from each of `main.swf`, `main_ui.swf` and
   `main_unity_flash.swf` with JPEXS: the network reply handler
   (`managers.network.HandlerHttp`) and the file loader (`managers.ResourcesManager`).
2. It inserts a function that walks every server reply and replaces Russian strings
   found in a lookup table. Then it recompiles the classes.
3. `apply.bat` fills the table with every translation, plus `hook/server_texts.json`.

Texts that aren't in the table are written to the browser console log (`Chrome.log` in
the game folder). `collect_server_texts.py` reads them from there, so each round of play
adds new texts to translate.

Player-written content is never touched or logged: names, chat, mail, clan texts and
message senders. See `SERVER_TEXTS.md` for the details and test history.

## Repository layout

| Path | Contents |
|---|---|
| `strings/` | Translation tables: `ui.json`, `data.json`, `items.json`, `tips.json` |
| `translations/` | Translated batches as produced in chat (`batch_NNNN.json`) |
| `hook/server_texts.json` | Translated server texts |
| `hook/hook.json` | Which original swf files the hook was built from |
| `glossary.json`, `STYLE.md` | Names and translation rules |
| `chat_tools/`, `chatwork.py` | Tools used to translate batch by batch in chat |
| `translate_ai.py` | Optional: translate with the Anthropic API under a set budget (not used for the current translation) |
| `HANDOVER.md`, `NOTES.md` | Working notes for continuing the project |

Not tracked (made on your PC): `backup/` (original game files), `patch/`, the hooked swf
files in `hook/`, `swf_src/` (decompiled code), `tools/` (JPEXS) and the play logs.

## Left in Russian on purpose

The game uses a few strings internally, so translating them would break things:

- the time letters д/ч/м, which double as the Russian keyboard table for fight hotkeys;
- "(бой)", a word the game looks for in Russian server messages;
- chat emotion codes and a few clan names in the data.

## Notes

- Tools that expect the Russian client: run `restore.bat` first.
- This is a fan translation. The game and its content belong to IT Territory / VK.
  The repository holds translations and tools only, never game files.
