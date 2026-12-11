# HANDOVER: how to continue the Juggernaut translation in a new chat

Read this file first, then STYLE.md (translation rules) and NOTES.md (findings and plans).
Last updated: 2026-12-11, after batch 0477 (translation complete).

## 1. What this project is
- Translating IT Territory's browser MMORPG "Джаггернаут" (Juggernaut, world: Haradan) from Russian
  into English, by hand in chat (no translation API).
- Game folder on the user's PC: `F:\VK Play\Джаггернаут\`. Our folder: `F:\VK Play\Джаггернаут\_translation\`.
- The user runs `apply.bat` (game closed) to put the English into the game files. `restore.bat`
  puts the Russian back. The patch script is `translate_patch.py`.
- The `_translation` folder is a git repository. The user commits and pushes with GitHub Desktop
  (private repo). `.gitignore` leaves out `backup/`, `patch/`, `__pycache__/`.

## 2. Ground rules (agreed with the user, keep to them)
- Folder access: only `F:\VK Play\Джаггернаут` (the user granted it). Don't ask for other folders.
- Write only inside `_translation\`. Game files are changed only by the user running apply.bat.
- Ask the user before running anything new on their PC (device shell, git, installers, game tools).
- Never repeat the account nick or any credentials that appear in the game logs.
- If an action is blocked by a safety check, don't work around it; tell the user.
- The user likes short, plain status messages. Commit saved work to their folder every 2 batches.

## 3. Progress (2026-12-11, end of session) - ALL TIERS DONE
| Tier | What | Status |
|---|---|---|
| 1 | names and short labels | 31,882 / 31,882 (100%) |
| 2 | gameplay texts | 10,115 / 10,115 (100%) |
| 3 | long lore | 4,982 / 4,982 texts, 2,904,691 / 2,904,691 characters (100%) |
Last batch: 0477. `chatwork.py next` now says "Nothing left to translate." and `open.json` is empty.
The next work is the server texts: a hook in main.swf is built (see SERVER_TEXTS.md);
it needs testing in the game, then collected texts get translated into hook/server_texts.json.
Check any time with: `python chatwork.py status 2>/dev/null | head -5`

## 4. Restore the chat workspace (first thing in a new chat)
Everything the chat tools need is in one archive: `_translation\chat_tools\chat_workspace.zip`
(the whole working folder: chatwork.py, checks.py, autofill/manual/tr/view/nearfill/step.sh,
glossary.json, strings/, translations/, chat_work/ with every earlier batch and its English,
extra_pairs.json, plural_extra.json, open.json, helpers/).
1. Stage it from the device (`device_stage_files` with
   `F:\VK Play\Джаггернаут\_translation\chat_tools\chat_workspace.zip`).
2. Unzip so the folder ends up at exactly `/home/claude/jugger_translate/chat`
   (step.sh has that path hard-coded):
   `mkdir -p /home/claude/jugger_translate && cd /home/claude/jugger_translate && unzip -q <staged zip>`
3. The user's folder is the source of truth. Compare `translations/` in the zip with the device's
   `_translation\translations\` (highest batch number, file sizes). If the device has newer or
   changed batch files or a newer glossary.json, stage those and copy them over the workspace copy.
4. Create the output mirror that step.sh copies into:
   `mkdir -p /mnt/user-data/outputs/_translation/translations /mnt/user-data/outputs/_translation/chat_tools`
5. Test: `cd /home/claude/jugger_translate/chat && python3 chatwork.py status 2>/dev/null | head -5`
At the end of every session, rebuild the zip and commit it (see section 8).

### 4b. Running directly on the user's PC (Claude Code desktop app, Windows) — used 2026-12-11
No device staging needed; the chat tools run with the user's Python 3.10 (Git Bash, command `python`).
1. Extract the zip into the session scratchpad with Python (no `unzip` on this PC):
   `python -c "import zipfile,sys;zipfile.ZipFile(sys.argv[1]).extractall(sys.argv[2])" "F:/VK Play/Джаггернаут/_translation/chat_tools/chat_workspace.zip" <scratch>/jt`
   -> working folder `<scratch>/jt/chat`; put t-files/v-files in `<scratch>/jt/w`.
2. Always `export PYTHONIOENCODING=utf-8 PYTHONUTF8=1` (Cyrillic output on Windows).
3. step.sh, tr.py, seq.py are now portable (no hard-coded /home, /tmp). Point step.sh's output at the
   project folder so each batch lands there directly (no separate commit step needed):
   `OUT="F:/VK Play/Джаггернаут/_translation" PY=python ./step.sh N`
4. `chat/loop.sh N` (W=../w by default): imports N from `$W/tN.txt`, opens the next batch, writes
   `$W/vN+1.txt`, and keeps going automatically through pure recipe/blank batches. Run it as
   `OUT="F:/VK Play/Джаггернаут/_translation" ./loop.sh N`.
5. New helpers: `helpers/rec.py vN.txt > tN.txt` (recipe "Для изготовления…/Для превращения
   заготовки…/Для того, чтобы изготовить…" texts, leftovers to stderr; extend its rule table for new
   professions/phrases); `helpers/phr.py vN.txt pairs.py [keys]` (ordered phrase table + automatic
   lookup of names between tags, e.g. the avatar certificates). For other repetitive batches a short
   Python script with replace() pairs over vN.txt works well (see the session notes in NOTES.md).
6. End of session: rebuild the zip with Python zipfile (skip `__pycache__` and `imp.log`) into
   `_translation\chat_tools\chat_workspace.zip`, copy `chat_work/open.json` to `_translation\open.json`.

Phrase-table workflow (batches 0392+): per-batch `w/pN.py` files import `chat_tools/common.py`
(shared phrases + regexes) and build from OWN pairs; `python helpers/phr.py vN.txt pN.py > tN.txt`,
then `save.sh N` (merges into acc.json) and `loop.sh N`. Copies of common.py, acc.json, save.sh and
lk.sh are in chat_tools/.
- common.py `_comp` keeps the source's malformed `<b` tag when a source has `<b39</b>` (no space/`>`).
- phr.py applies the P pairs (longest first) BEFORE the regexes, and COMMON pairs/CRX can pre-translate
  bits (e.g. "Рецепты" -> "Recipes", "Копи" -> "Mines", "(до <b>N</b>)" -> "(up to ...)"). A leftover
  view shows the text after those steps, so split your own pairs around such English bits.
- Long one-off lore texts (batches 0463+): put the English in `w/eN/k.txt` (real newlines) and let
  `pN.py` read it and pair it with the whole source line (newlines -> `\\r\\n`, trailing spaces/`\\r\\n`
  copied from the source). Reputation pages reuse earlier paragraphs: `p476.py`/`p477.py` split
  earlier pairs on `<br><br>`, look each paragraph up, and list the missing ones (`missN.txt` + `xN.py`).

Note: Сакральное знание клана = “Sacral Knowledge of the Clan”; Священное знание клана = “Sacred
Knowledge of the Clan”; Тайное знание клана = “Secret Knowledge of the Clan”. Keep them distinct.

Terms settled in batches 0311–0350 (besides glossary.json): образ = look (avatar certificates);
Facet of Orbs/Potions/Signs/Spheres, Silver/Golden Facet; Frostcrafter (Хладотворец); Tower of
Mysteries (Башня Таинств); Archaeologist's shop; Antiquities Hunter / Totem Desecrator / "Insider"
reputation; Spellcaster, Demonologist, Sign Reader, Potion Brewer; Healer/Prospector/Elementalist as
gathering professions; Retribution/Sacrifice/Brand/Purification/Triumph of <Element> spells;
Seasonal Mines; Time of Conquerors; Punishers' Emblems; Spheres of Freedom; Plague Collection.

## 5. Per-batch workflow (all commands run in /home/claude/jugger_translate/chat)
1. Optional pre-fill of near-duplicates of texts already done:
   `python3 nearfill.py N /tmp/afN.txt | tail -1`
2. View the batch (placeholders shown as {0},{1}...; identical templates grouped into key ranges):
   `python3 view.py N 2>/dev/null > /tmp/vN.txt; head -1 /tmp/vN.txt; tail -n +2 /tmp/vN.txt`
   Header line "X hand of Y" = X lines need translating. Lines look like `k|Russian text` or
   `3-5,9|template` (same template for several lines).
3. Look up names and earlier wording before translating (section 6).
4. Write `/tmp/tN.txt`: one line per key (or key group), `k|English`. Keys may be `k1,k2` or `k1-k5`.
5. Import and save, then show the next batch:
   `python3 tr.py N /tmp/tN.txt | tail -1; ./step.sh N 2>&1 | head -2`
   - "all N texts saved" = done. step.sh copies the batch json and glossary.json into
     /mnt/user-data/outputs/_translation/ and generates the next batch.
   - "need fixing" / "missing" = fix the t-file and run the same command again.
6. Every 2 batches commit to the user's PC with `device_commit_files`, force=true:
   - `/mnt/user-data/outputs/_translation/translations/batch_NNNN.json` ->
     `F:\VK Play\Джаггернаут\_translation\translations\batch_NNNN.json` (both batches)
   - `/mnt/user-data/outputs/_translation/glossary.json` -> `F:\VK Play\Джаггернаут\_translation\glossary.json`

### t-file rules (the importer checks tags/placeholders against the Russian)
- Keep every `{0}` placeholder, every `⟨n⟩` number marker, every HTML tag, attribute, link and
  `#CLAN[..]#` macro. Keep the SAME number of each tag as the source, even where the source's
  markup is broken (unclosed `<b>`, stray `</b>`): copy the brokenness.
- `\r\n` in the source stays `\r\n`. Leading/trailing spaces stay.
- No Cyrillic in the result; “ ” quotes instead of « ».
- Shell quoting when writing t-files with bash:
  - in an UNQUOTED heredoc (`<<EOF`) write `\r\n` (or `\\r\\n`, both end up as `\r\n`), escape `$`,
    no backticks; shell variables/functions can hold repeated phrases;
  - in a QUOTED heredoc (`<<'EOF'`) or single-quoted variables write `\r\n` exactly once;
  - a single-quoted variable containing `\\r\\n` produces a double backslash: wrong. Quick fix on the
    whole file: `sed -i 's/\\\\r\\\\n/\\r\\n/g' /tmp/tN.txt`
  - inside double-quoted variables escape `"` as `\"`.
- For very repetitive batches (offers, scroll descriptions, pet medallions, chest lists) it is faster
  to write a small Python script with exact replace() pairs over /tmp/vN.txt and print `k|English`,
  asserting no Cyrillic is left. `helpers/lst.py` does this for chest/box contents lists:
  `python3 helpers/lst.py /tmp/vN.txt 1,5-9 /tmp/xN.json > /tmp/tNb.txt`
  (xN.json = list of [russian, english] pairs applied first).
  PITFALL: when filtering view lines, the header line has no `|`; don't filter by `|` and then
  also drop the first element with `[1:]`, or line 1 goes missing.

### Fixing a batch after it is saved
Re-running tr.py/step.sh does NOT overwrite a batch that was already imported. Edit the saved file
directly in BOTH copies, keep it valid JSON, then commit it again:
`chat/translations/batch_NNNN.json` and `/mnt/user-data/outputs/_translation/translations/batch_NNNN.json`
(e.g. `perl -CSD -pi -e 's/old/new/g' <both files>`; check with `python3 -c "import json;json.load(open(f))"`).
Number-merged lines (with ⟨n⟩) are stored expanded with the real numbers, so search for those.

## 6. Keeping terms consistent
- `glossary.json` is updated automatically on import. Look things up before translating:
  - `python3 helpers/lookup.py grep 'regex' ...` (how Russian names/phrases were translated)
  - `python3 helpers/lookup.py exact 'Точное имя' ...` (?? = never translated)
  - `python3 helpers/lookup.py full 'regex'` (whole earlier texts, useful for repeated boilerplate)
  - English side: `grep -rhoi 'term' translations/ | sort | uniq -c`
- Fixed choices (besides STYLE.md): Leya the Benevolent; Night She-Wolves; the Marquise; the Mad Bull;
  Long Knives; Deadly Forest; Scorched Land; Arkon Fortress; Tablet of Knowledge;
  "Completion accelerator"; Possible loot / Possible additional loot; Ice Festivities;
  Warriors' Tournament; Five Rings Contests; Fortecia "Sea Pearl"; Juggernaut Guard; Prophet of the Masks;
  Lord of the Devourers; Warriors' Spruce; Sharg's Kennel; Miller Dellus; Shepherd Boy Timbi;
  Curse of the “Beauty Eitis”; Order of Dikhaon; Renounced; Shield Brotherhood; El-Shaad; Eymansi Island;
  Temple of the Moon; Enlighteners; Inquisition; Priests of Love; Seaside Front; Central Front;
  Great Slaughter; Large-Scale Battles; Meteor Shower; Carnival of Horrors; Festival of Autumn and Harvest;
  “Masks vs. Haradan”; “Hunt for the Two-Legged Vultures”; Coming of the Demiurges; Primal Matter;
  Warlord's Supply; Hero's Supply; Gift of the East/West/North/South Wind; Gift of the Abyss
  (Small/Medium/Generous/Great/Crushing/Boundless); Witch Hunter / Mage Hunter / Beast Tamer / Insider
  reputation; "Total reputation"; Shields of Honor; Bloody Feast tokens; Rune Table; setting (оправа);
  Artifacts of the Unknown; Footorbs; Shadowstones (Shimmering/Glowing/Burning); Healer/Prospector/
  Elementalist Gremlin; Well-Wisher's elixirs; Vagabond deck; Fortune-Telling deck; Undead Hunters' Coin;
  Battle Steward Balmor / Balmor's fighting pit; Craftsmen's Quarter; Blacksmith Chad's Craft Shop;
  Elder Snezhimir; Chest of the Guardian of the North; Commander Vellos Yul; Branendal; Radvey.
- Small conventions: "1 pc." but "2 pcs."; "Item lifetime: N days."; "Can be given to players of other
  factions."; "This gift is given to an entire clan and is displayed in the clan information window!";
  "The purchased item is already sharpened with a fine/famous/legendary/masterful sharpening!".

## 7. Things the user should know / recurring questions
- Game updates: when the launcher finds a new content version (Build1.ver changes, log line
  "Content: ...Build1.lst cur=X new=Y"), it re-downloads every file whose MD5 differs from the server
  list, which puts all our translated files back to Russian. Fix: let it finish, close the game,
  run apply.bat again (it handles updated files and refreshes the backups). Don't run restore.bat then.
- Server-sent texts (quest titles/descriptions/goals, item names in bag/shop, shop sections, map
  directions, NPC/monster names on the map panel) stay Russian even though the local files are
  English. Plan for AFTER tier 3 is in NOTES.md ("Approach for the server texts"): patch main.swf
  with the JPEXS decompiler (run by the user on their PC; it was blocked in the chat workspace),
  add a hook that logs untranslated server texts and replaces them from a shipped table.

## 8. End of a session
1. Commit the last batches + glossary.json (section 5, step 6).
2. Rebuild and commit the workspace zip so the next chat can restore it:
   `cd /home/claude/jugger_translate && rm -f /tmp/chat_workspace.zip && zip -qr -9 /tmp/chat_workspace.zip chat -x 'chat/__pycache__/*' 'chat/helpers/__pycache__/*' && cp /tmp/chat_workspace.zip /mnt/user-data/outputs/_translation/chat_tools/`
   then commit it to `F:\VK Play\Джаггернаут\_translation\chat_tools\chat_workspace.zip`
   (also copy `chat_work/open.json` to `_translation\open.json`).
3. Update the progress lines in this file and in NOTES.md.
4. Remind the user to commit and push in GitHub Desktop, and to run apply.bat to see the new texts.
