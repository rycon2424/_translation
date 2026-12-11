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
  4. Recompiles the class into hook/main.swf and writes hook/hook.json.
The table itself is not built in here: apply.bat (translate_patch.py) puts it in each time,
in place of the placeholder string @@JT_TABLE@@.

Needs a 64-bit Java 8+ (the 32-bit one is too small for JPEXS) and tools/ffdec/ffdec-cli.jar.
Game files are not touched; apply.bat does that.
"""
from __future__ import annotations

import hashlib
import json
import os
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
PLACEHOLDER = "@@JT_TABLE@@"
HOOK_VERSION = 9

JAVA_CANDIDATES = [
    os.environ.get("JT_JAVA", ""),
    r"C:\Program Files (x86)\Minecraft Launcher\runtime\jre-x64\bin\java.exe",
    r"C:\Program Files\Java\jre1.8.0_261\bin\java.exe",
    "java",
]

HOOK = r'''
      private static const JT_TABLE:String = "@@JT_TABLE@@";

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
         jtSay("JTCAP|_start|v@@VER@@ " + JT_TABLE.length);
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
            jtWalk(o,0);
         }
         catch(e:Error)
         {
         }
      }

      private static const JT_OPEN:Object = {"answer_list":1,"point":1,"quest":1,"quests":1,"action_list":1};
      
      private static function jtWalk(o:*, depth:int, ctx:String = "") : void
      {
         var k:* = undefined;
         var v:* = undefined;
         var key:String = null;
         var en:* = undefined;
         var open:Boolean = JT_OPEN[ctx] == 1;
         if(o == null || depth > 40 || o is ByteArray)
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
               en = jtMap[v];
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
                     jtLog(ctx != "" ? ctx + "." + key : key,v);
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
    src = src.replace(imp, imp + "   import flash.external.ExternalInterface;\n   import flash.net.SharedObject;\n", 1)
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
    subprocess.run([java, "-Xmx2g", "-jar", JAR, "-selectclass", CLASS + "," + RM_CLASS, "-export", "script",
                    str(tmp / "src"), str(tmp / "in.swf")], check=True, capture_output=True, cwd=HERE)
    src = (tmp / "src" / "scripts" / "managers" / "network" / "HandlerHttp.as").read_text(encoding="utf-8")
    (tmp / "hooked.as").write_text(add_hook(src), encoding="utf-8")
    rm = (tmp / "src" / "scripts" / "managers" / "ResourcesManager.as").read_text(encoding="utf-8")
    (tmp / "hooked_rm.as").write_text(add_rm_hook(rm), encoding="utf-8")
    print(f"{name}: recompiling with the hook ...")
    (tmp / "out.swf").unlink(missing_ok=True)
    r = subprocess.run([java, "-Xmx2g", "-jar", JAR, "-replace", str(tmp / "in.swf"),
                        str(tmp / "out.swf"), CLASS, str(tmp / "hooked.as"),
                        RM_CLASS, str(tmp / "hooked_rm.as")],
                       capture_output=True, text=True, cwd=HERE)
    if r.returncode or not (tmp / "out.swf").exists():
        sys.exit("JPEXS could not compile the hook:\n" + r.stdout + r.stderr)
    out = (tmp / "out.swf").read_bytes()
    if not any(PLACEHOLDER in p for _, p in strings_in(Swf.load(out))):
        sys.exit(f"{name}: the hooked file has no table placeholder; something went wrong.")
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
        "files": files, "placeholder": PLACEHOLDER, "version": HOOK_VERSION}, indent=1), encoding="utf-8")
    print(f"Done: {len(files)} file(s) in hook/. Run apply.bat to put them into the game.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
