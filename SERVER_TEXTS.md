# Server texts (quests, item names from the server, map panel, shop sections)

The local game files are fully translated, but many texts arrive from the server at runtime
(s1.jugger.ru) and were still Russian. main.swf now has a small hook that fixes this. The game page can load any of three builds of
the client (`main.swf`, `main_ui.swf`, `main_unity_flash.swf`); all three get the hook.
First test (v2, main.swf only, 2026-12-11): nothing changed and no log lines, so the page runs
another build. v4 hooks all three and also writes a start marker to Flash local storage.
Second test (v4): the hook started (marker present) but HTTP replies held no Russian text at
all, and nothing changed. Names, quests and items come from the static .amf data files, which
the client loads through `managers.ResourcesManager`; the game shows them in Russian even
though our local copies are English, so they seem to come from the server.
v5 also hooks `ResourcesManager.urlLoadCompleteHandler`: every loaded `.amf` file is read,
translated with the table and handed on; each load is logged as `JTCAP|_file|<name> hits=N miss=M`
(collect_server_texts.py lists them in hook/files_seen.txt). The table now holds every
translation (SERVER_MAX = 100000, ~55,500 pairs, 16 MB).
Third test (v5): 268 .amf loads logged, every one "hits=0 miss=0", although world_map.amf has
a Russian title. Cause: the Cyrillic test was a regex literal `/[\u0400-\u04FF]/`. JPEXS keeps
`\u0400` as text inside the regex source, and Flash's regex engine (PCRE) doesn't know `\u`,
so it never matched; v2-v5 never saw a Russian string. v6 checks char codes 1024-1279 instead
and logs nodes/strings counted per file plus a self-test (`cyrtest=true/false` expected).
Fourth test (v6, 2026-12-11): WORKS. Map panel, monster list and quest titles English. 172
untranslated texts logged (quest descriptions/goals, NPC texts, reward lines, inflected
location names used by [[MAP]] macros, chat channel names, battle-pass task lists); all 172
translated into hook/server_texts.json. Nearly all .amf files load English (they are our local
copies), so the Russian came from HTTP replies.
v7: NPC dialog answers are in `answer_list[].message`; `message` was on the skip list (chat).
The hook now passes the parent key down and translates/logs player-text fields only inside
`answer_list` (JT_OPEN). Logged field names now look like `answer_list.message`.

Fifth test (v7): quest book fully English. Dialogs: the first answers are quest entries
(`quests[].welcome_message`), the NPC reply after an answer is `point.message`; both were
blocked by the msg/message skip rule. Also: names of other players were logged from bare lists
(`remove.0`), which the name rule missed. v8: JT_OPEN = answer_list, point, quest, quests,
action_list; bare list items (numeric keys) are never logged; collect_server_texts.py drops
them from old log lines too. The logged names were deleted from captured.json.

Sixth test (v8): dialogs work; 156 new texts (first answers, NPC replies, premium shop
section names `types.title`, shop item notes `artikuls.action_descr`, quest availability notes
`quests.not_available_reason`). hook/server_texts.json: 332 texts after this round.

Check after test 6: a player name was logged as `message.from` (a chat/mail sender).
v9: from/sender/author/recipient/owner added to the skip lists, and the hook no longer walks
into objects under message/msg/body/subject etc. (unless JT_OPEN). The collect script drops
such fields from old log lines. 334 server texts.

Translation rounds: inflected location names (Полях, Разоренных угодий...) are translated
WITH "the" (the Fields, the Ravaged Lands) because they are only used inside sentences.
Texts with [[MAP/ARTIFACT/BOT/NPC ...]] and #ARTIFACT[..]# macros keep them exactly.

## How it works
- Server replies come in over HTTP as AMF objects. `managers.network.HandlerHttp` reads them
  with `readObject()` in two places (single and multi replies). Right after each read, the hook
  `jtFix(data1)` walks the whole reply:
  - every string with Cyrillic that is in the table is replaced with its English;
  - a string that is not in the table is written once per session to the page console as
    `JTCAP|<field>|<url-encoded text>`. The game client keeps the console in
    `<game folder>\Chrome.log`. As a fallback it also keeps a start marker and the first
    ~15,000 characters of such texts in Flash local storage
    (`%APPDATA%\Macromedia\Flash Player\#SharedObjects\*\s1.jugger.ru\jt_capture.sol`);
  - fields players write are never touched: login, subject, body, msg/message, clan_title,
    note, motto, reason. Names (`nick`, `*name*`) are translated when they match the table
    (monsters and NPCs use `nick`) but never logged, so player names don't end up in the log.
- The table is every translated text from the game files (~55,500 pairs,
  `SERVER_MAX` in translate_patch.py), plus `hook/server_texts.json` (collected server texts,
  translated; these win). apply.bat writes it into main.swf in place of the placeholder
  string `@@JT_TABLE@@`. Format: `ru\x01en` entries joined by `\x02`.
- The fight and chat sockets (`HandlerSocket`) are not hooked yet.

## Files
| File | What |
|---|---|
| `build_hook.py` / `.bat` | Decompiles HandlerHttp from the ORIGINAL main.swf with JPEXS, adds the hook, recompiles into `hook/<file>.swf` for all three builds + `hook/hook.json` (original MD5s). Game files untouched. |
| `translate_patch.py` (apply.bat) | If the game's main.swf still has the MD5 in hook.json, uses `hook/main.swf` as the base, adds the table, then translates the interface strings as before. If the game updated main.swf, it says so and translates without the hook: run build_hook.bat, then apply.bat. |
| `collect_server_texts.py` / `.bat` | Reads `JTCAP` lines from Chrome.log and jt_capture.sol into `hook/captured.json` (`{ru: {field, seen}}`), skipping texts already in server_texts.json. |
| `hook/server_texts.json` | `{ru: en}` translations of collected server texts (made in chat). |
| `tools/ffdec/` | JPEXS 26.6.0 (zip version, from github.com/jindrapetrik/jpexs-decompiler). Not in git. |
| `swf_src/main/` | Full decompiled main.swf (3,564 classes) for reading. Not in git. |

## Requirements and gotchas
- Don't use `\u` escapes in regex literals in hook code (see v6 above); string literals are fine.
- JPEXS needs a 64-bit Java. The PC's default Java 8 is 32-bit (too little memory; a full
  export didn't get far). build_hook.py uses the Minecraft Launcher's 64-bit Java 8
  (`C:\Program Files (x86)\Minecraft Launcher\runtime\jre-x64\bin\java.exe`), or set `JT_JAVA`.
- Java 8 cannot open paths with Cyrillic (`Джаггернаут`); build_hook.py runs JPEXS with the jar
  given as a relative path from `_translation`, and the swf files in a temp folder.
- Full export for reading:
  `java -Xmx6g -jar ffdec-cli.jar -onerror ignore -export script <out> main.swf` (~35 s)
  (`-selectclass pkg.++` exports single packages).
- restore.bat puts the original main.swf back, which removes the hook as well.

## Cycle
1. Game closed: apply.bat. 2. Play: open quests, bag, shops, map. 3. collect_server_texts.bat
(or let Claude run collect_server_texts.py). 4. Translate `hook/captured.json` into
`hook/server_texts.json`. 5. apply.bat again.
