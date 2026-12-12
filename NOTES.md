
## Open issue: item names and shop categories still Russian (reported 2026-12-09)
- In-game shop and bag: item names (e.g. "Великий эликсир жизни") and shop category buttons
  ("Боеприпасы", "Квестовые вещи", "Талисманы") show Russian.
- Item descriptions in the same tooltip ARE English ("Restores life in battle by 50%"), as are "Level", "Elixir".
- All those names ARE translated in our tables (Great Elixir of Life, Ammunition, Quest Items, Talismans).
- So names/categories are not read from the patched local files: most likely sent by the server
  or kept in a separate file/cache we haven't found. To investigate after tier 2.

### Findings (2026-12-09, after tier 2 finished)
- The patched local files DO contain the English names: Pub1/images/locale/ru/amf/artifact_artikul_167.amf
  has title "Great Elixir of Life"; common.amf has "Ammunition", "Quest Items", "Talismans" and no
  Russian versions left. Their MD5s match Build1.lst and patch_info.json, so apply.bat worked.
- So the Russian names on screen are not coming from these files. Most likely the game server sends
  item names (inventory/shop lists) and the shop sections with its own data; descriptions are not
  sent, so they come from the local files (which is why they show English).
- Fixing that would mean changing the client code (main.swf) to show the local name instead of the
  server's. Not attempted: it needs an ActionScript decompiler and is riskier than text replacement.

## TO DO after tier 3 (lore) is finished
- Item names and shop sections still come from the server in Russian. Changing files can't fix that.
  The only route is changing the game program itself (main.swf) so it shows the name from the local
  files instead of the server's. That needs a decompiler (a tool that turns the program back into
  readable code). Running one was blocked by the automatic safety check on 2026-12-09, so this needs
  the user's go-ahead and a safe way to run it. The user will test the current patch first.

### Test after latest apply (2026-12-09 15:30), checked file by file
Local files checked on the user's PC after apply; all match Build1.lst and contain the English:
- world_map.amf: "To the Fields", "To Emilia's Swamp", "Warden Vortigen" (map directions/NPCs)
- world_map_bots.amf, bots_info.amf: "Venomous Hissa", "Swamp Wisp", "Wandering Ghost" (monsters)
- quest_info.amf: "With Open Arms", "The Swamp Captive" (quest titles)
Yet the game shows all of these in Russian -> the server sends them. Needs the main.swf change.
- Quest descriptions/goals (e.g. "Разыскивается плохой племянник", "Вставший на скользкую дорожку
  Юный Морроуз...") are not in ANY local file. Even a main.swf change could not look them up locally:
  we would first have to collect those texts (from the game/server) and ship our own table.
- Instance book: titles, bosses, monsters already English (instance.amf IS read locally). The long
  instance descriptions ("Расположение: Вход в Провал...") are still Russian because they are tier 3
  lore, not translated yet. These WILL turn English once tier 3 is done.

## Server-text hook (built 2026-12-11), see SERVER_TEXTS.md
- main.swf decompiled with JPEXS (64-bit Java needed). Server replies are AMF objects read in
  managers.network.HandlerHttp; a hook there swaps Russian strings for our English (table of
  ~50k translated texts written in by apply.bat) and logs the rest to Chrome.log for collecting.
- Status: built and checked offline (compiles, table embedded, hook in both read paths).
  Not yet tested in the game. Next: user runs apply.bat and plays, then collect_server_texts.py.

## PLAN after tier 3 (agreed with the user 2026-12-09) - do these together
1. Collect the server texts while the user plays: build a capture step that records every Russian
   text the server sends (quest titles, quest descriptions and goals, item names in bag/shop, shop
   sections, map directions, NPC and monster names on the map panel). Save them into a new table so
   they can be translated like the other tiers. Exact capture method still to be worked out (e.g. a
   logging hook in the patched main.swf, or reading the game's traffic/logs); confirm with the user
   before running anything new on their PC.
2. Translate the collected table.
3. Change main.swf so it shows our English for those server texts (local file name where one
   exists, otherwise the collected table).

## Progress at end of session 2026-12-11 (second session) - TRANSLATION COMPLETE
- Tier 1 (names, short labels): 100%. Tier 2 (gameplay texts): 100%.
- Tier 3 (long lore): 100% = 4,982 / 4,982 texts, 2,904,691 / 2,904,691 characters (batches up to 0477).
- Overall: 100% of the local game texts (5.34M characters).
- Run apply.bat (game closed) to see all texts in the game.
- Next: the server texts (quests, item names from the server, shop sections, map panel), see
  "PLAN after tier 3" above. Start by opening main.swf in JPEXS together with the user.
- checks.py change (2026-12-11): the "Cyrillic left" check now ignores color codes, because some
  source texts have a broken color like `#6600сс` (Cyrillic "с") that must stay exactly as in the source.

## Approach for the server texts (agreed 2026-12-09, do after tier 3)
No editor version or source code is needed; we work with the game as installed.

Chosen method: patch main.swf
- main.swf is ActionScript bytecode. A free decompiler (JPEXS / FFDec) can show readable code
  and save edited code back into the file. That replaces having the source.
- Find the handler that receives the server's messages (quests, shop lists, map panel) and add a
  small hook there that does two things:
  1. Capture: when a text contains Cyrillic and is not in our table yet, write it to a log
     (a local SharedObject works almost anywhere; a plain text file if the VK Play client's
     Flash runtime allows it). This is the "collect while the user plays" step.
  2. Replace: look the text up in a translated table shipped next to the game and show the
     English if found.
- Installed and undone the same way as now: apply.bat / restore.bat.

Workflow
- The JPEXS jar was blocked when I tried to run it in my workspace, so the user installs JPEXS on
  their PC, opens main.swf and sends the decompiled code of the relevant parts. I write the hook,
  the user pastes it back in (or we find a script-based route that stays within the limits).
- First step after tier 3: open main.swf in JPEXS and find the message handler together.

Alternatives considered
- Network logging (Fiddler / mitmproxy): usable for collecting only, if the traffic is plain HTTP.
  Rewriting server responses on the fly is fragile; not for replacing text.
- Memory scanning / injection (e.g. Cheat Engine): rejected. Breaks with every update, hard to
  automate, and looks the most like cheating to anti-cheat.
- Screenshots + OCR: last resort only. Slow, misses unseen texts, loses formatting.

Caveat: changing client files may go against the game's terms of service. Keep it to display text
only, nothing that touches gameplay, and keep restore.bat ready.

## Battle screen (3D fight view) stays Russian (reported 2026-12-12)
- "Бой окончен", "победа" / "поражение", the "статистика боя" and "выход" buttons and the
  "нанесённый урон" label are not text: they are pictures (textures) inside the Unity GUI bundle
  Pub1/images/unity/gui/ru.unity3d (wnd_victory, wnd_defeat, wnd_ended, damage_label,
  btn_text_statistica, btn_text_exit, timeout_*, wnd_wait_*, ...). The text patcher and the
  server-text hook can't change them. (main_unity_flash.swf has the same labels as text and they are
  already English there, but the 3D battle shows the Unity pictures.)
- The game also ships gui/en.unity3d (official English, dated 2012), but it is older: it lacks 16
  pictures the current ru bundle has (btn_text_exit, btn_text_statistica, front/left/right 1-3,
  sputnik_begin/end/button_selected/unselected, timeout_turnir_label). Copying en over ru would likely
  break those parts of the battle screen.
- Proper fix: build a new ru.unity3d that takes the English pictures from en.unity3d and gets new
  English pictures drawn for the missing ones, then register it in Build1.lst like the other patched
  files. It is a Unity 2.6.1 "UnityWeb" bundle (LZMA); UnityPy lists its contents but can't decode or
  rewrite textures of this old version, so a small reader/writer for the format is needed first.
- 2026-12-12: built unity/ru_english.unity3d = the current ru.unity3d with 32 pictures replaced:
  23 straight from en.unity3d (strike buttons, Fury, timers, damage label, Yes/No, all end-of-fight
  and waiting windows; en1/en2 = Fight Statistics/Exit), a few resized or cut from English labels
  ("Until the start", "Until capture"), and drawn ones for what en lacks: companion panels
  "Waiting For Fight to Start/End", "Attack the Enemy" buttons (font Pirata One, npm
  @fontsource/pirata-one), "Concentration" label. Icon-only pictures (front/left/right 1-3) unchanged.
  Preview: unity/preview.png. Tools: unity/tools (bundle26.py reads/writes Unity 2.x UnityWeb v6
  bundles; build_gui.py makes the file). Round-trip of an unchanged bundle is byte-identical.
- battle_english.bat installs it (only over the exact Russian file it was made from, MD5
  d8afd4ff...; original saved in backup/, Build1.lst updated); battle_russian.bat undoes it.
  Since 2026-12-12 apply.bat also runs it (battle_screen.py english) and restore.bat runs
  battle_screen.py russian. In-game test 2026-12-12: works (user confirmed).

## Server chat messages (requested 2026-12-12)
System lines in the chat (fight started/ended, chapter progress, "Вы получили: ...") stayed
Russian: they come over the chat socket, which the hook did not cover. Hook v10 covers
HandlerSocket and translates server-written chat messages by table + patterns
(hook/server_patterns.json); player chat is never touched or logged. Details in
SERVER_TEXTS.md ("Chat messages from the server"). First patterns are guesses from the user's
screenshot; the next play session's log (`_sys.*`, `_syskeys`) shows the real format.
In-game test 2026-12-12: works (log came in). Round 1 translated: 21 message patterns +
205 server texts. Hook v11 fixes name logging (see SERVER_TEXTS.md). Round 2: 34 patterns,
712 server texts. Next: apply.bat, play, collect.

