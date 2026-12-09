# Juggernaut translation: rules and workflow

## Rules for every translation
1. Natural, fluent English for players of a dark-fantasy MMORPG (world: Haradan). Translate meaning and
   tone, not word by word. Rules, numbers and conditions stay exact.
2. Keep everything that is not language exactly as it is:
   - HTML tags and attributes (`<b>`, `<br>`, `<font color="#990000">`, `<a href="...">`), except visible
     text inside `text="..."`, `title="..."`, `alt="..."`, which is translated;
   - macros `[[ARTIFACT 1078c9...]]`, `[[MAP ...]]`, `[[BOT ...]]`, `[[MONEY ...]]` unchanged;
   - `#MAP[495,площади Бранендаля]#`: keep `#MAP[495,` and `]#`, translate the text after the comma;
   - `#MONEY[3,100]#`, `#CLAN[19]#`, `{0}`, `%s` unchanged;
   - plural macros `[[0:форма1,форма2,форма3]]`: same index, same number of forms, English forms;
   - `⟨1⟩ ⟨2⟩` (numbers in merged texts): each marker exactly once;
   - line breaks (`\n`, `\r\n`) and spaces at the very start or end.
3. Names: translate meaningful names (Пещерный огр -> Cave Ogre, Хрустальный грот -> Crystal Grotto);
   transliterate invented names simply, without diacritics (Соверинг -> Sovering). Always use the
   glossary's English, in any grammatical case.
4. Title Case for names of items, monsters, NPCs, locations, quests, achievements and recipes;
   sentence case for everything else. Lower-case Russian labels stay lower case.
5. English quotation marks “ ” instead of « ». No Cyrillic letters in the result.
6. Interface terms are fixed (see glossary.json): backpack, gold, diamonds, rubies, heroism, epicness,
   companion, gremlin, instance, battleground, mastery, sharpening (заточка; item names and texts use
   it, only the interface menu says Upgrade), upgrade (улучшение), setting (оправа), inlay,
   plot (делянка), curse, retribution, Steel Cohort, League of the Free, Ubernaut, draconis.
   Stats: Strength (Сила), Health (Здоровье), Defense (Защита), Agility (Ловкость), Frenzy (Неистовство),
   Fortitude (Стойкость), Initiative (Инициатива), Vampirism (Вампиризм).

## Workflow (one session = several batches)
1. `python chatwork.py next` writes `chat_work/batch_NNNN.txt` (most visible text first).
2. Translate it into `chat_work/batch_NNNN.en.json` as `{"unit id": "English", ...}`.
3. `python chatwork.py import chat_work/batch_NNNN.en.json` checks every text and saves good ones to
   `translations/batch_NNNN.json`; it lists anything to fix. Fix and import again.
4. Copy `translations/`, `glossary.json` and `chat_work/open.json` to the game's `_translation` folder.
   `apply.bat` picks the translations up from there.

## Helpers (faster batches)
- `python autofill.py NNNN` fills patterned lines (achievement families, item sizes/qualities, gear sets,
  spells, recipes, reputations, mosaics, inkwells, etc.) from earlier pairs into
  `chat_work/batch_NNNN.auto.json` and prints only the lines left for hand translation.
  Name pairs it reuses live in `chat_work/extra_pairs.json` and `chat_work/plural_extra.json`.
- Write the hand lines to a small json `{"line no": "English"}` and run
  `python manual.py NNNN hand.json`: it merges auto + hand into `batch_NNNN.en.json`, lists anything
  still missing, and records Large/Small/Great/Mythic/Divine… item bases for later autofill.
- Tier 2+ (sentences with [[ARTIFACT …]] placeholders): `python view.py NNNN` shows the hand lines with
  placeholders shortened to {0},{1}… and identical templates grouped by line ranges. Write a text file of
  `lines|English with {0} {1}` (e.g. `9-51|Obtain the pet {0}.`, `\r\n` allowed) and run
  `python tr.py NNNN file.txt`: it puts the real placeholders back and calls manual.py.
- `./step.sh NNNN` imports the batch, copies results to the output folder and opens the next batch.
- Terms fixed so far: заклятье = Spell, Ветхий = Tattered, душегуб = Soulslayer, хранитель (gear) = Keeper,
  страж = Guardian, злость = Fury, Хана всем X = Curtains for All X, Раздраконить = Rile Up,
  Карта «X» = Card “X”, Колода «X» = Deck “X”, Коллекция «X» = Collection “X”.

## Continuing in a new chat
Stage `_translation/strings/*.json`, `_translation/translations/*`, `glossary.json`, `STYLE.md`,
`chatwork.py`, `checks.py`, `chat_work/open.json` and everything in `chat_tools/` (autofill.py,
manual.py, step.sh, extra_pairs.json, plural_extra.json — put the two json files into `chat_work/`) from the game folder into one working folder,
run `python chatwork.py status`, and continue with step 1.
