English translation for Juggernaut
==================================

apply.bat      Put the English translation into the game (game must be closed).
               Run it whenever new translations have arrived or the game has updated.
restore.bat    Put the original Russian files back.
extract.bat    Collect all Russian text into the strings folder (keeps translations).

Translated:    the whole interface (2,841 texts, in strings\ui.json)
In progress:   the game data, translated in chat batch by batch (translations\),
               most visible text first:
                 tier 1  names and short labels   (items, monsters, places, titles)
                 tier 2  gameplay texts            (quests, achievements, skills, effects)
                 tier 3  long lore                 (item stories, bestiary legends)
               glossary.json keeps names consistent; STYLE.md has the rules.

Left in Russian on purpose (the game uses these internally):
  - the time letters d/h/m ("д", "ч", "м"): also the game's Russian keyboard table
    that makes fight hotkeys work with a Russian keyboard layout
  - "(бой)": a word the game looks for in Russian server messages
  - chat emotion codes and a few clan names in the data

Your originals are in backup\. The bot needs Russian: run restore.bat before botting.
