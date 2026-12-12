"""Build the server-text hook into main.swf (run again after a game update changes main.swf).

    python build_hook.py

What it does:
  1. Takes the game's ORIGINAL main.swf (backup/ copy if apply.bat has patched it).
  2. Decompiles the class managers.network.HandlerHttp with JPEXS (tools/ffdec).
  3. Adds a small hook: every reply the server sends is walked, and every Russian text that is
     in our table is replaced with the English. Texts not in the table are written to the
     page console (Chrome.log in the game folder) as "JTCAP|<field>|<url-encoded text>", once
     each per session, so they can be collected and translated (collect_server_texts.py).
     Fields players write themselves (mail, chat, clan titles, notes) are left alone; names
     (nick, *name*) are translated when they match the table but never logged.
  4. Also hooks managers.network.HandlerSocket (chat and fight connections, v10): messages the
     server writes into the chat itself (no sender: fight started/ended, rewards, progress) are
     translated by exact text or by a pattern from hook/server_patterns.json; untranslated ones
     are logged as "JTCAP|_sys.<channel>|..." with numbers, links and names masked. Player chat is
     never translated or logged; item, monster and place names in links are translated everywhere.
  5. Recompiles the classes into hook/main.swf etc. and writes hook/hook.json.
The table itself is not built in here: apply.bat (translate_patch.py) puts it in each time,
in place of the placeholder strings @@JT_TABLE@@ and @@JT_PATTERNS@@.

Needs a 64-bit Java 8+ (the 32-bit one is too small for JPEXS) and tools/ffdec/ffdec-cli.jar.
Game files are not touched; apply.bat does that.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from swf import Swf, strings_in  # noqa: E402

GAME = HERE.parent
# The game page loads one of these (they are builds of the same client); hook all of them.
RELS = ["images/swf/main.swf", "images/swf/main_ui.swf", "images/swf/main_unity_flash.swf"]
INFO = HERE / "patch_info.json"
HOOK_DIR = HERE / "hook"
FFDEC = HERE / "tools" / "ffdec" / "ffdec-cli.jar"
JAR = "tools/ffdec/ffdec-cli.jar"   # relative: Java 8 cannot open the Cyrillic game path
CLASS = "managers.network.HandlerHttp"
RM_CLASS = "managers.ResourcesManager"
SOCK_CLASS = "managers.network.HandlerSocket"
PLACEHOLDER = "@@JT_TABLE@@"
PATTERNS = "@@JT_PATTERNS@@"
HOOK_VERSION = 11

JAVA_CANDIDATES = [
    os.environ.get("JT_JAVA", ""),
    r"C:\Program Files (x86)\Minecraft Launcher\runtime\jre-x64\bin\java.exe",
    r"C:\Program Files\Java\jre1.8.0_261\bin\java.exe",
    "java",
]

HOOK = r'''
      private static const JT_TABLE:String = "@@JT_TABLE@@";

      private static const JT_PATS:String = "@@JT_PATTERNS@@";

      private static const JT_KEEP:RegExp = /login|subject|body|msg|message|clan_title|note|motto|reason|from|sender|author|recipient|owner/;
      
      private static const JT_NOLOG:RegExp = /nick|name|login|subject|body|msg|message|clan_title|note|motto|reason|from|sender|author|recipient|owner/;

      private static var jtNodes:int = 0;
      
      private static var jtStrs:int = 0;
      
      private static function jtIsCyr(s:String) : Boolean
      {
         var i:int = 0;
         var c:int = 0;
         var n:int = int(s.length);
         while(i < n)
         {
            c = int(s.charCodeAt(i));
            if(c >= 1024 && c <= 1279)
            {
               return true;
            }
            i++;
         }
         return false;
      }

      private static var jtMap:Object;

      private static var jtSeen:Object = {};

      private static var jtLogged:int = 0;
      
      private static var jtHits:int = 0;
      
      private static var jtMiss:int = 0;
      
      private static var jtQuiet:Boolean = false;
      
      private static var jtFiles:int = 0;
      
      public static function jtFixFile(name:String, data:*) : *
      {
         var ba:ByteArray = data as ByteArray;
         var obj:* = undefined;
         var out:ByteArray = null;
         if(ba == null || name == null || name.indexOf(".amf") == -1)
         {
            return data;
         }
         try
         {
            if(jtMap == null)
            {
               jtInit();
            }
            ba.position = 0;
            obj = ba.readObject();
            if(ba.position != ba.length)
            {
               ba.position = 0;
               jtFileLog(name,"multi");
               return data;
            }
            jtHits = 0;
            jtMiss = 0;
            jtNodes = 0;
            jtStrs = 0;
            jtQuiet = true;
            jtWalk(obj,0);
            jtQuiet = false;
            jtFileLog(name,"hits=" + jtHits + " miss=" + jtMiss + " nodes=" + jtNodes + " strs=" + jtStrs + " type=" + typeof obj + " cyrtest=" + jtIsCyr("\u0416") + "/" + jtIsCyr("abc"));
            if(jtHits == 0)
            {
               ba.position = 0;
               return data;
            }
            out = new ByteArray();
            out.writeObject(obj);
            out.position = 0;
            return out;
         }
         catch(e:Error)
         {
            jtQuiet = false;
            ba.position = 0;
            jtFileLog(name,"error " + e.message);
         }
         return data;
      }
      
      private static function jtFileLog(name:String, what:String) : void
      {
         if(jtFiles >= 500)
         {
            return;
         }
         jtFiles++;
         jtSay("JTCAP|_file|" + encodeURIComponent(name + " " + what));
      }

      private static function jtInit() : void
      {
         var parts:Array = null;
         var p:String = null;
         var i:int = 0;
         jtMap = {};
         jtPats = [];
         if(JT_PATS.length > 20)
         {
            for each(p in JT_PATS.split("\u0002"))
            {
               i = int(p.indexOf("\u0001"));
               if(i > 0)
               {
                  try
                  {
                     jtPats.push({
                        "re":new RegExp(p.substr(0,i),"s"),
                        "en":p.substr(i + 1)
                     });
                  }
                  catch(e2:Error)
                  {
                     jtSay("JTCAP|_file|" + encodeURIComponent("bad pattern " + p.substr(0,i)));
                  }
               }
            }
         }
         jtSay("JTCAP|_start|v@@VER@@ " + JT_TABLE.length + " p" + JT_PATS.length);
         jtStore("_start","v@@VER@@ " + JT_TABLE.length + " " + new Date().toString());
         if(JT_TABLE.length > 20)
         {
            parts = JT_TABLE.split("\u0002");
            for each(p in parts)
            {
               i = int(p.indexOf("\u0001"));
               if(i > 0)
               {
                  jtMap[p.substr(0,i)] = p.substr(i + 1);
               }
            }
         }
      }

      public static function jtFix(o:*) : void
      {
         try
         {
            if(jtMap == null)
            {
               jtInit();
            }
            jtChat(o,0);
            jtWalk(o,0);
         }
         catch(e:Error)
         {
         }
      }

      public static function jtFixSock(o:*) : void
      {
         try
         {
            if(jtMap == null)
            {
               jtInit();
            }
            jtChat(o,0);
            jtWalk(o,0);
         }
         catch(e:Error)
         {
         }
      }

      private static var jtPats:Array;

      private static const JT_SLOT:RegExp = /\{(\d+)\}/g;

      private static const JT_MACRO:RegExp = /\[\[([A-Z_]+)\s+[a-z0-9]+\]\]/g;

      private static const JT_NUM:RegExp = /\d+([.,]\d+)?/g;

      private static const JT_RAW:Object = {"BOT":1,"ARTIFACT":1,"ARTIFACT_ITEM":1,"ARTIFACT_IMG":1,"MAP":1,"ACHIV":1,"BOOK":1,"NPC":1,"ACTION":1,"SHOW_MODULE":1,"RANK":1};

      private static var jtNick:String = null;

      private static const JT_CHAN:Object = {"system":1,"main":1,"trade":1,"clan":1,"party":1,"party_search":1,"alliance":1,"kind":1,"raid":1,"capture":1,"companion_bg":1,"pvp_leaders":1};

      private static const JT_PLAYER:RegExp = /^(from|sender|author|login)$|nick/;

      // Chat messages (msg + a chat channel type + ctime/macroses), wherever they are in a reply or packet.
      private static function jtChat(o:*, depth:int) : void
      {
         var k:* = undefined;
         var v:* = undefined;
         if(o == null || depth > 8 || o is ByteArray || typeof o != "object")
         {
            return;
         }
         if(o["msg"] is String && JT_CHAN[o["type"]] == 1 && ("ctime" in o || "macroses" in o))
         {
            jtChatMsg(o);
            return;
         }
         for(k in o)
         {
            v = o[k];
            if(v != null && typeof v == "object")
            {
               jtChat(v,depth + 1);
            }
         }
      }

      // Only messages the server writes itself (no sender or nick field) are translated or logged.
      // Item, monster, place and fight names in links (macroses) are translated in every message.
      private static function jtChatMsg(m:*) : void
      {
         var player:Boolean = false;
         var mc:* = undefined;
         var k:* = undefined;
         var keys:String = "";
         var s:String = null;
         var en:* = undefined;
         for(k in m)
         {
            keys += String(k) + ",";
            if(JT_PLAYER.test(String(k)) && Boolean(m[k]))
            {
               player = true;
            }
         }
         jtLog("_syskeys",String(m["type"]) + (player ? " p " : " s ") + keys);
         if(m["macroses"] != null && typeof m["macroses"] == "object")
         {
            for each(mc in m["macroses"])
            {
               if(mc != null && typeof mc == "object")
               {
                  jtMacro(mc,player);
               }
            }
         }
         if(player)
         {
            return;
         }
         if(m["is_translatable"])
         {
            jtFlat(m);
         }
         s = m["msg"] as String;
         if(s == null || !jtIsCyr(s))
         {
            return;
         }
         en = jtSysText(s,0);
         if(en is String)
         {
            m["msg"] = en;
         }
         else
         {
            jtLog("_sys." + m["type"],jtMask(s));
         }
      }

      private static function jtMacro(mc:*, player:Boolean) : void
      {
         var t:String = String(mc["macro_type"]);
         var f:String = null;
         var v:* = undefined;
         var en:* = undefined;
         if(t == "USER")
         {
            return;
         }
         for each(f in ["macro_text","title","fight_title","nick"])
         {
            if(f == "nick" && t != "BOT")
            {
               continue;
            }
            v = mc[f];
            if(!(v is String) || !jtIsCyr(v))
            {
               continue;
            }
            en = jtSysText(v,0);
            if(en is String)
            {
               mc[f] = en;
            }
            else if(!player)
            {
               jtLog("_sysm." + t + "." + f,JT_RAW[t] == 1 ? v : jtMask(v));
            }
         }
      }

      // A template message (is_translatable): fill it in the way AddChatMessage would, so the
      // whole text can be matched; then AddChatMessage shows it as it is.
      private static function jtFlat(m:*) : void
      {
         var ls:* = jtDef("constants.locale.LocaleStrings");
         var md:* = jtDef("com.adobe.crypto.MD5");
         var tpl:* = undefined;
         var subs:* = m["substitutions"];
         var trs:* = m["translate_substitutions"];
         var out:String = null;
         var k:* = undefined;
         var v:* = undefined;
         if(ls == null || md == null)
         {
            return;
         }
         tpl = ls[md.hash(m["msg"])];
         if(!(tpl is String))
         {
            return;
         }
         if(subs != null && trs != null)
         {
            for each(k in trs)
            {
               v = subs[k];
               if(v is String && ls[md.hash(v)] is String)
               {
                  subs[k] = ls[md.hash(v)];
               }
            }
         }
         out = tpl;
         if(subs != null)
         {
            for(k in subs)
            {
               out = out.split("{" + k + "}").join(String(subs[k]));
            }
         }
         m["msg"] = out;
         m["is_translatable"] = false;
         delete m["lng"];
      }

      private static function jtDef(n:String) : *
      {
         try
         {
            return getDefinitionByName(n);
         }
         catch(e:Error)
         {
         }
         return null;
      }

      // Exact text from the table, else the first pattern that matches (hook/server_patterns.json).
      private static function jtSysText(s:String, d:int) : *
      {
         var en:* = jtMap[s];
         var p:Object = null;
         var r:Array = null;
         if(en is String)
         {
            return en;
         }
         if(d > 2 || jtPats == null)
         {
            return null;
         }
         for each(p in jtPats)
         {
            r = (p.re as RegExp).exec(s);
            if(r != null)
            {
               return jtFill(String(p.en),r,d);
            }
         }
         return null;
      }

      private static function jtFill(en:String, r:Array, d:int) : String
      {
         return en.replace(JT_SLOT,function(m0:*, g1:*, ... rest):String
         {
            return jtCap(r[int(g1)],d);
         });
      }

      // A captured part (a name, a fight title, a number): translated if we can, else kept.
      private static function jtCap(c:*, d:int) : String
      {
         var q:String = null;
         var en:* = undefined;
         if(c == null)
         {
            return "";
         }
         q = String(c);
         en = jtMap[q];
         if(en is String)
         {
            return en;
         }
         if(!jtIsCyr(q))
         {
            return q;
         }
         if(q.length > 2 && (q.charAt(0) == "\u00ab" && q.charAt(q.length - 1) == "\u00bb" || q.charAt(0) == "\"" && q.charAt(q.length - 1) == "\""))
         {
            return "\"" + jtCap(q.substr(1,q.length - 2),d) + "\"";
         }
         en = jtSysText(q,d + 1);
         if(en is String)
         {
            return en;
         }
         return q;
      }

      // For the log only: links, numbers and names masked, so no player names are written.
      private static function jtMask(s:String) : String
      {
         s = jtMaskNames(s.replace(JT_MACRO,"[[$1]]"));
         return s.replace(JT_NUM,"{n}");
      }

      private static const JT_TAG:RegExp = /<[^>]*>/g;

      private static function jtMaskNames(s:String) : String
      {
         var tags:Array = s.match(JT_TAG);
         var w:Array = s.replace(JT_TAG,"\u0003").split(" ");
         var bits:Array = null;
         var out:String = null;
         var i:int = 0;
         var j:int = 0;
         var e:int = 0;
         var c:int = 0;
         var word:String = null;
         var core:String = null;
         var low:String = null;
         var start:Boolean = true;
         var mask:Boolean = false;
         var latin:Boolean = false;
         var digit:Boolean = false;
         var cyr:Boolean = false;
         var pm:* = undefined;
         if(jtNick == null)
         {
            try
            {
               pm = jtDef("managers.PersManager");
               if(pm != null && pm.MyPers != null && pm.MyPers.Nick)
               {
                  jtNick = String(pm.MyPers.Nick).toLowerCase();
                  if(jtNick.length >= 4)
                  {
                     jtNick = jtNick.substr(0,jtNick.length - 1);
                  }
               }
            }
            catch(e1:Error)
            {
            }
         }
         i = 0;
         while(i < w.length)
         {
            word = String(w[i]);
            j = 0;
            while(j < word.length && !jtLetter(word.charCodeAt(j)))
            {
               j++;
            }
            e = word.length;
            while(e > j && !jtLetter(word.charCodeAt(e - 1)))
            {
               e--;
            }
            core = word.substring(j,e);
            mask = false;
            if(core.length > 0 && word.indexOf("{") == -1 && word.indexOf("[") == -1)
            {
               low = core.toLowerCase();
               latin = false;
               digit = false;
               cyr = false;
               c = 0;
               while(c < core.length)
               {
                  e = int(core.charCodeAt(c));
                  if(e >= 48 && e <= 57)
                  {
                     digit = true;
                  }
                  else if(e >= 1024)
                  {
                     cyr = true;
                  }
                  else if(jtLetter(e))
                  {
                     latin = true;
                  }
                  c++;
               }
               e = word.length;
               while(e > j && !jtLetter(word.charCodeAt(e - 1)))
               {
                  e--;
               }
               if(word.substring(0,j).indexOf("\"") != -1 || word.substring(0,j).indexOf("\u00ab") != -1 || word.substring(0,j).indexOf("\u0003") != -1)
               {
                  start = true;
               }
               c = int(core.charCodeAt(0));
               if(latin || digit && cyr || jtNick != null && (jtNick.length >= 3 ? low.indexOf(jtNick) != -1 : low == jtNick))
               {
                  mask = true;
               }
               else if(!start && (c >= 1040 && c <= 1071 || c == 1025) && !(jtMap[core] is String))
               {
                  mask = true;
               }
            }
            if(mask)
            {
               w[i] = word.substring(0,j) + "{w}" + word.substring(e);
            }
            if(word.length > 0)
            {
               c = int(word.charCodeAt(word.length - 1));
               start = c == 46 || c == 33 || c == 63 || c == 58 || c == 3;
            }
            i++;
         }
         out = w.join(" ");
         if(tags == null || tags.length == 0)
         {
            return out;
         }
         bits = out.split("\u0003");
         out = String(bits[0]);
         i = 1;
         while(i < bits.length)
         {
            out += (i - 1 < tags.length ? String(tags[i - 1]) : "") + String(bits[i]);
            i++;
         }
         return out;
      }

      private static function jtLetter(c:int) : Boolean
      {
         return c >= 65 && c <= 90 || c >= 97 && c <= 122 || c >= 48 && c <= 57 || c >= 1024 && c <= 1279;
      }

      private static const JT_OPEN:Object = {"answer_list":1,"point":1,"quest":1,"quests":1,"action_list":1};
      
      private static function jtWalk(o:*, depth:int, ctx:String = "") : void
      {
         var k:* = undefined;
         var v:* = undefined;
         var key:String = null;
         var en:* = undefined;
         var open:Boolean = JT_OPEN[ctx] == 1;
         if(o == null || depth > 40 || o is ByteArray || o["macro_type"] == "USER")
         {
            return;
         }
         jtNodes++;
         for(k in o)
         {
            v = o[k];
            if(v is String)
            {
               key = String(k);
               jtStrs++;
               if(!open && JT_KEEP.test(key) || !jtIsCyr(v))
               {
                  continue;
               }
               en = jtSysText(v,0);
               if(en is String)
               {
                  o[k] = en;
                  jtHits++;
               }
               else
               {
                  jtMiss++;
                  if(!jtQuiet && isNaN(Number(key)) && (open || !JT_NOLOG.test(key)))
                  {
                     jtLog(ctx != "" ? ctx + "." + key : key,ctx == "fight" || key == "fight_title" || key == "macro_text" ? jtMask(v) : v);
                  }
               }
            }
            else if(v != null && typeof v == "object")
            {
               key = String(k);
               if(isNaN(Number(key)) && JT_OPEN[key] != 1 && JT_KEEP.test(key))
               {
                  continue;
               }
               jtWalk(v,depth + 1,isNaN(Number(key)) ? key : ctx);
            }
         }
      }

      private static function jtLog(key:String, text:String) : void
      {
         if(jtSeen[text] || jtLogged >= 20000)
         {
            return;
         }
         jtSeen[text] = 1;
         jtLogged++;
         jtSay("JTCAP|" + key + "|" + encodeURIComponent(text));
         jtStore(key,text);
      }
      
      private static var jtSo:SharedObject;
      
      private static var jtSoChars:int = -1;
      
      private static function jtStore(key:String, text:String) : void
      {
         var t:* = undefined;
         try
         {
            if(jtSo == null)
            {
               jtSo = SharedObject.getLocal("jt_capture","/");
               if(!jtSo.data.t)
               {
                  jtSo.data.t = {};
               }
               jtSoChars = 0;
               for(t in jtSo.data.t)
               {
                  jtSoChars += String(t).length;
               }
            }
            if(key == "_start")
            {
               jtSo.data.start = text;
               jtSo.data.runs = int(jtSo.data.runs) + 1;
               jtSo.flush();
               return;
            }
            if(jtSo.data.t[text] || jtSoChars + text.length > 15000)
            {
               return;
            }
            jtSoChars += text.length;
            jtSo.data.t[text] = key;
            jtSo.data.n = int(jtSo.data.n) + 1;
            if(jtLogged % 10 == 1)
            {
               jtSo.flush();
            }
         }
         catch(e:Error)
         {
         }
      }
      
      private static function jtSay(line:String) : void
      {
         try
         {
            if(ExternalInterface.available)
            {
               ExternalInterface.call("console.log",line);
            }
         }
         catch(e:Error)
         {
         }
      }

      public static function Send('''


def md5(data: bytes) -> str:
    return hashlib.md5(data).hexdigest()


def find_java() -> str:
    for j in JAVA_CANDIDATES:
        if not j or (j != "java" and not Path(j).exists()):
            continue
        try:
            out = subprocess.run([j, "-XshowSettings:properties", "-version"],
                                 capture_output=True, text=True).stderr
        except OSError:
            continue
        if "sun.arch.data.model = 64" in out:
            return j
    sys.exit("No 64-bit Java found. Install one, or set JT_JAVA to its java.exe.")


def original(rel: str) -> bytes:
    """The game's own (Russian, unhooked) file."""
    live = (GAME / "Pub1" / rel).read_bytes()
    info = json.loads(INFO.read_text(encoding="utf-8")) if INFO.exists() else {}
    rec = info.get("files", {}).get(rel)
    if rec and md5(live) == rec.get("patched_md5"):
        bak = HERE / "backup" / "Pub1" / rel
        if not bak.exists():
            sys.exit(f"{rel} is patched but backup/ has no original. Run restore.bat first.")
        return bak.read_bytes()
    return live


def add_hook(src: str) -> str:
    if "jtFix" in src:
        raise SystemExit("The class already has the hook (built from a patched file?).")
    imp = "   import flash.events.SecurityErrorEvent;\n"
    if imp not in src:
        raise SystemExit("HandlerHttp has changed: import line not found. The hook needs updating.")
    extra = "   import flash.external.ExternalInterface;\n   import flash.net.SharedObject;\n"
    if "import flash.utils.getDefinitionByName;" not in src:
        extra += "   import flash.utils.getDefinitionByName;\n"
    src = src.replace(imp, imp + extra, 1)
    for call in ("data1 = ba.readObject();", "data1 = buffer.readObject();"):
        if src.count(call) != 1:
            raise SystemExit(f"HandlerHttp has changed: '{call}' not found once. The hook needs updating.")
        src = src.replace(call, call + "\n                  jtFix(data1);")
    anchor = "\n      public static function Send("
    if src.count(anchor) != 1:
        raise SystemExit("HandlerHttp has changed: Send() not found. The hook needs updating.")
    return src.replace(anchor, HOOK.replace("@@VER@@", str(HOOK_VERSION)), 1)


def build(java: str, rel: str, tmp: Path) -> dict:
    name = Path(rel).name
    orig = original(rel)
    (tmp / "in.swf").write_bytes(orig)
    print(f"{name}: decompiling HandlerHttp ...")
    shutil.rmtree(tmp / "src", ignore_errors=True)
    subprocess.run([java, "-Xmx2g", "-jar", JAR, "-selectclass", CLASS + "," + RM_CLASS + "," + SOCK_CLASS,
                    "-export", "script", str(tmp / "src"), str(tmp / "in.swf")],
                   check=True, capture_output=True, cwd=HERE)
    src = (tmp / "src" / "scripts" / "managers" / "network" / "HandlerHttp.as").read_text(encoding="utf-8")
    (tmp / "hooked.as").write_text(add_hook(src), encoding="utf-8")
    rm = (tmp / "src" / "scripts" / "managers" / "ResourcesManager.as").read_text(encoding="utf-8")
    (tmp / "hooked_rm.as").write_text(add_rm_hook(rm), encoding="utf-8")
    replace = [CLASS, str(tmp / "hooked.as"), RM_CLASS, str(tmp / "hooked_rm.as")]
    sock = tmp / "src" / "scripts" / "managers" / "network" / "HandlerSocket.as"
    if sock.exists():
        (tmp / "hooked_sock.as").write_text(add_sock_hook(sock.read_text(encoding="utf-8")), encoding="utf-8")
        replace += [SOCK_CLASS, str(tmp / "hooked_sock.as")]
    else:
        print(f"{name}: no HandlerSocket class; chat and fight messages are not hooked in this file")
    print(f"{name}: recompiling with the hook ...")
    (tmp / "out.swf").unlink(missing_ok=True)
    r = subprocess.run([java, "-Xmx2g", "-jar", JAR, "-replace", str(tmp / "in.swf"),
                        str(tmp / "out.swf"), *replace],
                       capture_output=True, text=True, cwd=HERE)
    if r.returncode or not (tmp / "out.swf").exists():
        sys.exit("JPEXS could not compile the hook:\n" + r.stdout + r.stderr)
    out = (tmp / "out.swf").read_bytes()
    found = [p for _, p in strings_in(Swf.load(out))]
    for ph in (PLACEHOLDER, PATTERNS):
        if not any(ph in p for p in found):
            sys.exit(f"{name}: the hooked file has no {ph} placeholder; something went wrong.")
    (HOOK_DIR / name).write_bytes(out)
    return {"file": name, "original_md5": md5(orig), "hooked_md5": md5(out)}


def add_rm_hook(src: str) -> str:
    if "jtFixFile" in src:
        raise SystemExit("ResourcesManager already has the hook.")
    anchor = ("      private static function urlLoadCompleteHandler(param1:Event) : void\n      {\n"
              "         var _loc2_:URLLoader = param1.target as URLLoader;\n"
              "         var _loc3_:String = names[_loc2_];\n")
    if src.count(anchor) != 1:
        raise SystemExit("ResourcesManager has changed: urlLoadCompleteHandler not found. The hook needs updating.")
    src = src.replace(anchor, anchor + "         _loc2_.data = HandlerHttp.jtFixFile(_loc3_,_loc2_.data);\n", 1)
    return src.replace("package managers\n{\n", "package managers\n{\n   import managers.network.HandlerHttp;\n", 1)


def add_sock_hook(src: str) -> str:
    """Chat and fight packets: HandlerHttp.jtFixSock() right after each packet is read."""
    if "jtFixSock" in src:
        raise SystemExit("HandlerSocket already has the hook.")
    found = re.findall(r"\n(\s*)(\w+) = (\w+)\.readObject\(\);", src)
    if len(found) != 1:
        raise SystemExit("HandlerSocket has changed: readObject() not found once. The hook needs updating.")
    ind, var, ba = found[0]
    line = f"{var} = {ba}.readObject();"
    return src.replace(line, line + f"\n{ind}HandlerHttp.jtFixSock({var});", 1)


def main() -> int:
    if not FFDEC.exists():
        sys.exit(f"JPEXS not found at {FFDEC}")
    java = find_java()
    HOOK_DIR.mkdir(exist_ok=True)
    files = {}
    with tempfile.TemporaryDirectory() as tmp:
        for rel in RELS:
            if (GAME / "Pub1" / rel).exists():
                files[rel] = build(java, rel, Path(tmp))
    (HOOK_DIR / "hook.json").write_text(json.dumps({
        "files": files, "placeholder": PLACEHOLDER, "patterns_placeholder": PATTERNS,
        "version": HOOK_VERSION}, indent=1), encoding="utf-8")
    print(f"Done: {len(files)} file(s) in hook/. Run apply.bat to put them into the game.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
