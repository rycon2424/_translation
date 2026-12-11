English translation for Juggernaut
==================================

apply.bat      Put the English translation into the game (game must be closed).
               Run it whenever new translations have arrived or the game has updated.
restore.bat    Put the original Russian files back.
extract.bat    Collect all Russian text into the strings folder (keeps translations).

Translated:    everything: the interface, all game data (names, quests, achievements,
               skills, lore) and the texts the server sends (quests, NPC dialogs, shop).
               glossary.json keeps names consistent; STYLE.md has the rules.
               README.md has the full instructions.

Left in Russian on purpose (the game uses these internally):
  - the time letters d/h/m ("д", "ч", "м"): also the game's Russian keyboard table
    that makes fight hotkeys work with a Russian keyboard layout
  - "(бой)": a word the game looks for in Russian server messages
  - chat emotion codes and a few clan names in the data

Your originals are in backup\. The bot needs Russian: run restore.bat before botting.
