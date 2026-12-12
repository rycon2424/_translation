"""English battle screen (the 3D fight view).

    python battle_screen.py english   # put the English battle-screen pictures into the game
    python battle_screen.py russian   # put the original Russian pictures back
    python battle_screen.py status

The fight view draws its labels as pictures from Pub1/images/unity/gui/ru.unity3d: the strike
buttons, Fury, "until the end of the turn", damage dealt, the end-of-fight windows, Fight
statistics / Exit, the companion panels and the Concentration label. unity/ru_english.unity3d is
that same file with 32 of those pictures replaced: 23 taken from the game's own English bundle
(en.unity3d), the rest drawn to match (see unity/preview.png; tools in unity/tools/).

It only replaces the exact Russian file it was built from. If a game update ever changes
ru.unity3d, it refuses and the English file has to be rebuilt first.
Like apply.bat, it updates the file's size and MD5 in Build1.lst. If the launcher puts the Russian
file back after an update, run apply.bat again. apply.bat runs "english" and restore.bat runs
"russian" automatically; battle_english.bat / battle_russian.bat do only this file.
"""
from __future__ import annotations

import sys

from translate_patch import BACKUP, HERE, PUB, Manifest, backup_manifest, game_running, md5

REL = "images/unity/gui/ru.unity3d"
LIVE = PUB / REL
ENGLISH = HERE / "unity" / "ru_english.unity3d"
SAVED = BACKUP / "Pub1" / REL                 # the original Russian bundle
BUILT_FROM = "d8afd4ff3abf41a95f62147c58597d40"  # MD5 of the Russian file the English one was made from


def install(data: bytes) -> None:
    backup_manifest()
    LIVE.write_bytes(data)
    man = Manifest()
    if not man.set(REL, data):
        print(f"note: {REL} is not in Build1.lst")
    man.save()


def english() -> int:
    eng = ENGLISH.read_bytes()
    live = LIVE.read_bytes()
    if md5(live) == md5(eng):
        print("The battle screen already uses the English pictures.")
        return 0
    if SAVED.exists() and md5(SAVED.read_bytes()) == BUILT_FROM and md5(live) == md5((PUB / "images/unity/gui/en.unity3d").read_bytes()):
        live = SAVED.read_bytes()          # an earlier test had copied the plain en.unity3d over it
    if md5(live) != BUILT_FROM:
        print("The game's ru.unity3d is not the version the English file was made from")
        print("(probably changed by a game update). Nothing was changed; the English file")
        print("needs to be rebuilt from the new version first.")
        return 1
    SAVED.parent.mkdir(parents=True, exist_ok=True)
    SAVED.write_bytes(live)
    install(eng)
    print("Done: the battle screen now uses English pictures.")
    return 0


def russian() -> int:
    live = LIVE.read_bytes()
    if md5(live) != md5(ENGLISH.read_bytes()):
        print("The battle screen already uses the Russian pictures.")
        return 0
    if not SAVED.exists():
        print(f"No saved Russian file in {SAVED}. Let the game launcher repair the file instead.")
        return 1
    install(SAVED.read_bytes())
    print("Done: the battle screen uses the original Russian pictures again.")
    return 0


def status() -> int:
    live = md5(LIVE.read_bytes())
    if live == md5(ENGLISH.read_bytes()):
        print("Battle screen pictures: English")
    elif live == BUILT_FROM:
        print("Battle screen pictures: Russian (run battle_english.bat to switch)")
    else:
        print("Battle screen pictures: Russian, but a different version than the English file was made from")
    return 0


if __name__ == "__main__":
    command = sys.argv[1] if len(sys.argv) > 1 else "status"
    actions = {"english": english, "russian": russian, "status": status}
    if command not in actions:
        print(__doc__)
        sys.exit(2)
    if command != "status" and game_running():
        print("The game is still running. Close it completely, then run this again.")
        sys.exit(1)
    sys.exit(actions[command]())
