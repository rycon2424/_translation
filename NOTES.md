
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
