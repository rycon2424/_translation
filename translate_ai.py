"""Translate the game data (quests, items, monsters, achievements...) with Claude, within a budget.

    python translate_ai.py estimate          # what it would cost (spends nothing)
    python translate_ai.py run --budget 20   # translate; stops before going over the budget
    python translate_ai.py status            # progress and money spent so far

Uses your own Anthropic API key: the ANTHROPIC_API_KEY environment variable or api_key.txt
next to this file. Requests go through the Message Batches API (half price; each batch can
take minutes to hours). You can close the window at any time: running it again picks up
the batches already sent and carries on.

How it keeps to the budget:
  * the cost of every batch is estimated before it is sent; a batch is only sent if the money
    already spent + batches still running + this batch stays under 95% of the budget;
  * the first batch is small, to measure the real cost per string before spending more;
  * the real cost of each finished batch is computed from the token counts the API reports,
    and later estimates are scaled up if the real cost was higher than estimated.
Set a monthly spend limit on your API key in the Claude Console as a second safety net.

Translation order: first names and titles (monsters, items, places, quests), then the long
texts, which get a glossary of the names already translated, so a monster or a town is
called the same everywhere. Every translation goes through checks.problems() (same
placeholders, macros, markup and spacing as the Russian); failures are retried up to twice
and otherwise left in Russian. Results go into strings/*.json ("en"), then run apply.bat.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from checks import problems  # noqa: E402

API = "https://api.anthropic.com/v1"
STRINGS = HERE / "strings"
STATE = HERE / "ai_state.json"
MODEL = "claude-sonnet-5-5"
# USD per million tokens, standard prices; the Batch API charges half of these.
PRICES = {"claude-sonnet-5-5": {"input": 2.00, "output": 10.00, "cache_write": 2.50, "cache_read": 0.10}}
BATCH_DISCOUNT = 0.5
TABLES = ("data", "items", "tips")
MAX_ATTEMPTS = 3
FIRST_BATCH_USD = 0.40
CHUNK_USD = 3.00
SAFETY = 0.95
POLL_SECONDS = 60

NAME_FIELDS = {
    "title", "nick", "area_title", "type_title", "kind_title", "create_title", "create_artikul_title",
    "artifact_title", "trend_title", "cat_name", "resource_title", "header", "group_title", "rune_prefix",
    "genitive", "lang", "country", "title2", "supress_name", "1", "2",
}
SOURCE_HINTS = [
    ("artifact_artikul_", "item"), ("achievement_", "achievement"), ("bestiary", "monster bestiary"),
    ("bots_info", "monster"), ("world_map_bots", "monster on the world map"), ("world_map_npc", "NPC"),
    ("world_map_shops", "shop"), ("world_map_resources", "resource"), ("world_map", "world map location"),
    ("events", "game event"), ("instance", "dungeon instance"), ("recipes", "crafting recipe"),
    ("collections", "collection"), ("pets", "pet"), ("library", "lore library"), ("bg", "battleground"),
    ("quest_info", "quest"), ("tutorial", "tutorial"), ("common", "game rules and settings"),
    ("user_stat", "player statistics"), ("seals", "seal"), ("clan", "clan"), ("auction", "auction item"),
    ("tenders", "item"), ("avatar", "avatar"), ("fish", "fishing"), ("mines", "mine"),
    ("emotions", "chat emote"), ("epic_phrases", "loading-screen tip"), ("companions", "companion"),
    ("punishments", "punishment"), ("chest", "chest"), ("farm", "farm"), ("slaughter", "event"),
]

GLOSSARY_SOURCES = {"monster bestiary", "monster", "monster on the world map", "NPC", "world map location",
                    "dungeon instance", "quest", "game event", "battleground", "shop", "companion", "pet"}

# Names chosen for the interface translation, so the data uses the same ones.
BASE_GLOSSARY = {
    "Джаггернаут": "Juggernaut", "Харадан": "Haradan", "Стальная Когорта": "Steel Cohort",
    "Лига Свободных": "League of the Free", "убернаут": "Ubernaut", "драконис": "draconis",
    "бриллианты": "diamonds", "рубины": "rubies", "золото": "gold", "героизм": "heroism",
    "эпичность": "epicness", "гремлин": "gremlin", "спутница": "companion", "спутник": "companion",
    "инстанс": "instance", "поле битвы": "battleground", "мастерство": "mastery", "заточка": "upgrade",
    "оправа": "setting", "руна": "rune", "инкрустация": "inlay", "раствор бездны": "abyss solution",
    "прикормка": "groundbait", "наживка": "bait", "делянка": "plot", "проклятие": "curse",
    "возмездие": "retribution", "Арконская крепость": "Arkon Fortress", "Крепость арконов": "Arkon Fortress",
    "Седьмовие": "Sedmovie", "Бранендаль": "Branendal", "Фортеция": "Fortecia", "Форт Крейна": "Fort Kreyn",
    "Форт Арка": "Fort Ark", "Артелларум": "Artellarum", "Снежбэр": "Snezhber", "Крисваард": "Krisvaard",
    "Ислгард": "Islgard", "Пустелье": "Pustelye", "Твердсберн": "Tverdsbern", "Бризстоль": "Brizstol",
    "Аквиллид": "Aquillid", "Эль-Шаад": "El-Shaad", "Пригород Бранендаля": "Branendal Outskirts",
    "Кристаллические пещеры": "Crystal Caves", "Башня мага": "Mage Tower", "Башня таинств": "Tower of Mysteries",
    "Ателье": "Atelier", "кузница": "forge", "Мастерская": "Workshop", "рюкзак": "backpack",
    "казна": "treasury", "клан": "clan", "альянс": "alliance", "фракция": "faction", "казнь": "execution",
    "ярость": "rage", "неистовство": "frenzy", "живучесть": "vitality", "ловкость": "agility",
    "сила": "strength", "ум": "intellect", "инициатива": "initiative", "эликсир": "elixir",
    "свиток": "scroll", "печать": "seal", "талант": "talent", "репутация": "reputation", "питомец": "pet",
    "ездовое": "mount", "Тенекамень": "Shadowstone", "патронташ": "bandolier",
    "колдовская эманация": "sorcerous emanation", "чернокровь": "blackblood", "адамантиум": "adamantium",
    "Путевой камень": "Waystone", "Просветители": "Enlighteners", "Инквизиторы": "Inquisitors",
    "Жрецы любви": "Priests of Love", "Колесо фортуны": "Wheel of Fortune", "премиум": "premium",
    "Арена Бранендаля": "Branendal Arena", "магическая перчатка": "magic glove", "наруч": "bracer",
    "Подземелье": "Dungeon", "Храм": "Temple",
}

SYSTEM = """You translate the Russian dark-fantasy browser MMORPG "Juggernaut" (Джаггернаут), set in the world of Haradan, into natural, fluent English for players. The texts are item names and descriptions, monster and NPC names, quest and event texts, achievements, lore and game rules taken from the game's data files.

Rules:
1. Translate meaning and tone, not word by word. Flavor text should read like good English fantasy writing; rules and numbers must stay exact.
2. Keep everything that is not human language exactly as it is, character for character:
   - HTML tags and their attributes (<b>, </b>, <br>, <font color="#990000">, <a href="...">...), except the visible text inside text="...", title="..." or alt="...", which you translate;
   - game macros: [[ARTIFACT 1078c9...]], [[MAP ...]], [[BOT ...]], [[MONEY ...]] stay unchanged;
   - #MAP[495,площади Бранендаля]#, #BOT[...]#, #ARTIFACT[...]#: keep the # signs, the macro name and the number before the comma, translate only the text after the comma (#MAP[495,Branendal Square]#);
   - #MONEY[3,100]#, #CLAN[19]# and other macros without text stay unchanged;
   - placeholders such as {0}, {1}, %s;
   - plural macros [[0:form1,form2,form3]]: keep the number and the number of forms, and write English forms (for example [[0:monster,monsters,monsters]]);
   - line breaks (\\n, \\r\\n) and spaces at the very start or end of a text.
3. Numbers, percentages and durations stay the same.
4. Names: translate names that have a meaning (Пещерный огр -> Cave Ogre, Хрустальный грот -> Crystal Grotto); write invented names in simple readable Latin letters without diacritics (Соверинг -> Sovering). Always use the glossary's English for the names it lists, in any grammatical case. Item, monster, NPC, location, quest and achievement names use Title Case.
5. Use English quotation marks “ ” instead of « ». Use no Cyrillic letters in the translation.
6. Translate every text you are given, even very short ones (single words, adjectives, color names).

Answer with one JSON object and nothing else: keys are the ids you were given, values are the English translations as JSON strings (escape quotes and line breaks properly)."""


# ---------------------------------------------------------------- API
class ApiError(RuntimeError):
    pass


def api_key() -> str:
    key = os.environ.get("ANTHROPIC_API_KEY", "").strip()
    f = HERE / "api_key.txt"
    if not key and f.exists():
        key = f.read_text(encoding="utf-8").strip()
    if not key:
        raise ApiError("No API key: set ANTHROPIC_API_KEY or put the key in api_key.txt")
    return key


def http(method: str, url: str, body: dict | None = None, raw: bool = False, tries: int = 6):
    if not url.startswith("http"):
        url = API + url
    data = json.dumps(body).encode("utf-8") if body is not None else None
    headers = {"x-api-key": api_key(), "anthropic-version": "2023-06-01", "content-type": "application/json"}
    delay = 5
    for attempt in range(tries):
        req = urllib.request.Request(url, data=data, method=method, headers=headers)
        try:
            with urllib.request.urlopen(req, timeout=300) as r:
                payload = r.read()
            return payload if raw else json.loads(payload.decode("utf-8"))
        except urllib.error.HTTPError as e:
            text = e.read().decode("utf-8", "replace")
            if e.code in (429, 500, 502, 503, 504, 529) and attempt < tries - 1:
                print(f"  API busy ({e.code}), retrying in {delay}s")
                time.sleep(delay)
                delay = min(delay * 2, 120)
                continue
            try:
                msg = json.loads(text)["error"]["message"]
            except (ValueError, KeyError, TypeError):
                msg = text[:300]
            raise ApiError(f"API error {e.code}: {msg}") from None
        except (urllib.error.URLError, TimeoutError, ConnectionError) as e:
            if attempt < tries - 1:
                print(f"  network problem ({e}), retrying in {delay}s")
                time.sleep(delay)
                delay = min(delay * 2, 120)
                continue
            raise ApiError(f"network problem: {e}") from None
    raise ApiError("giving up after retries")


# ---------------------------------------------------------------- work items
def load_tables() -> dict[str, list]:
    return {t: json.loads((STRINGS / f"{t}.json").read_text(encoding="utf-8"))
            for t in TABLES if (STRINGS / f"{t}.json").exists()}


def save_tables(tables: dict[str, list]) -> None:
    for t, rows in tables.items():
        p = STRINGS / f"{t}.json"
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
        tmp.replace(p)


def source_hint(where: list[str]) -> str:
    first = (where or [""])[0]
    for prefix, hint in SOURCE_HINTS:
        if first.startswith(prefix):
            return hint
    return "game text"


def collect(tables: dict[str, list]) -> tuple[dict[str, dict], int]:
    """Unique Russian texts still to translate: {ru: {"ru","field","hint","len"}}.

    Texts the interface translation already covers are filled in directly (returns how many)."""
    ui_en = {}
    ui = STRINGS / "ui.json"
    if ui.exists():
        for r in json.loads(ui.read_text(encoding="utf-8")):
            if r.get("en") and not r.get("keep"):
                ui_en[r["ru"]] = r["en"]
    todo, reused = {}, 0
    for t, rows in tables.items():
        for r in rows:
            if r.get("keep") or r.get("en"):
                continue
            ru = r["ru"]
            if ru in ui_en and not problems(ru, ui_en[ru]):
                r["en"] = ui_en[ru]
                r["by"] = "interface"
                reused += 1
                continue
            if ru not in todo:
                field = r.get("field") or ""
                todo[ru] = {"ru": ru, "field": field, "hint": source_hint(r.get("where", [])),
                            "phase": 1 if (field in NAME_FIELDS or len(ru) <= 40) else 2}
    return todo, reused


def stem_words(name: str) -> list[str]:
    return [w[:-2] if len(w) > 5 else w for w in re.findall(r"[А-Яа-яЁё]+", name.lower())]


_GLOSS_INDEX: dict[int, tuple[dict, list]] = {}


def glossary_for(texts: list[str], glossary: dict[str, str], limit: int = 40) -> dict[str, str]:
    """Glossary entries whose words (any grammatical ending) appear in the texts."""
    key = id(glossary)
    if key not in _GLOSS_INDEX or len(_GLOSS_INDEX[key][1]) != len(glossary):
        by_prefix: dict[str, list] = {}
        order = sorted(glossary, key=len, reverse=True)
        for ru in order:
            words = stem_words(ru)
            if words:
                by_prefix.setdefault(words[0][:4], []).append((ru, words))
        _GLOSS_INDEX.clear()
        _GLOSS_INDEX[key] = (by_prefix, order)
    by_prefix = _GLOSS_INDEX[key][0]
    blob = " ".join(texts).lower()
    prefixes = {w[:4] for w in re.findall(r"[а-яё]+", blob)}
    cands = [c for p in prefixes for c in by_prefix.get(p, [])]
    cands.sort(key=lambda c: len(c[0]), reverse=True)
    hits = {}
    for ru, words in cands:
        if all(w in blob for w in words):
            hits[ru] = glossary[ru]
            if len(hits) >= limit:
                break
    return hits


def learnable_item(it: dict) -> bool:
    """Names worth keeping in the glossary: monsters, NPCs, places, quests (not item titles,
    which other texts show through [[ARTIFACT ...]] macros anyway)."""
    return (it["phase"] == 1 and it["field"] in ("title", "nick", "area_title") and it["hint"] in GLOSSARY_SOURCES
            and bool(re.match("[А-ЯЁ]", it["ru"])) and len(it["ru"]) <= 40)


def make_requests(items: list[dict], glossary: dict[str, str], retry: bool) -> list[list[dict]]:
    """Group items into requests: same phase and source together, alphabetical (similar names
    end up side by side), at most 50 texts / 5000 characters (15 / 2000 for retries)."""
    max_n, max_chars = (15, 2000) if retry else (80, 5000)
    items = sorted(items, key=lambda x: (x["phase"], x["hint"], x["field"], x["ru"]))
    groups, cur, chars = [], [], 0
    for it in items:
        n = len(it["ru"])
        if cur and (len(cur) >= max_n or chars + n > max_chars or cur[0]["hint"] != it["hint"]):
            groups.append(cur)
            cur, chars = [], 0
        cur.append(it)
        chars += n
    if cur:
        groups.append(cur)
    return groups


def build_params(group: list[dict], glossary: dict[str, str], notes: dict[str, str]) -> tuple[dict, dict]:
    """Messages API params for one request, and the map short id -> Russian text."""
    ids, payload = {}, []
    for n, it in enumerate(group, 1):
        sid = str(n)
        ids[sid] = it["ru"]
        entry = {"id": sid, "ru": it["ru"]}
        if it["field"]:
            entry = {"id": sid, "field": it["field"], "ru": it["ru"]}
        if it["ru"] in notes:
            entry["previous_attempt_problem"] = notes[it["ru"]]
        payload.append(entry)
    gl = glossary_for([it["ru"] for it in group], glossary)
    parts = [f"These texts come from the game's {group[0]['hint']} data "
             f"(\"field\" is the data field the text is stored in)."]
    if gl:
        parts.append("Glossary (use exactly these English names):\n" + "\n".join(f"{k} = {v}" for k, v in gl.items()))
    parts.append("Texts to translate:\n" + json.dumps(payload, ensure_ascii=False, separators=(",", ":")))
    total_ru = sum(len(it["ru"]) for it in group)
    params = {
        "model": MODEL,
        "max_tokens": min(32000, int(total_ru / 2.0) + 40 * len(group) + 1500),
        "thinking": {"type": "between_tools"},   # no tools here, so no thinking is billed
        "output_config": {"effort": "medium"},
        "system": [{"type": "text", "text": SYSTEM, "cache_control": {"type": "ephemeral"}}],
        "messages": [{"role": "user", "content": "\n\n".join(parts)}],
    }
    return params, ids


# ---------------------------------------------------------------- cost
def estimate_cost(params: dict, group: list[dict], ratio_in: float) -> float:
    p = PRICES[MODEL]
    sys_tokens = len(SYSTEM) / 3.8
    in_tokens = len(params["messages"][0]["content"]) / ratio_in
    out_tokens = sum(len(it["ru"]) for it in group) / 3.4 + 14 * len(group) + 10
    usd = (sys_tokens * p["cache_write"] + in_tokens * p["input"] + out_tokens * p["output"]) / 1e6
    return usd * BATCH_DISCOUNT


def actual_cost(usage: dict) -> float:
    p = PRICES[MODEL]
    usd = (usage.get("input_tokens", 0) * p["input"]
           + usage.get("cache_creation_input_tokens", 0) * p["cache_write"]
           + usage.get("cache_read_input_tokens", 0) * p["cache_read"]
           + usage.get("output_tokens", 0) * p["output"]) / 1e6
    return usd * BATCH_DISCOUNT


def calibrate(samples: list[dict]) -> float:
    """Characters per input token for our prompts, measured with the (free) token counter."""
    chars = tokens = 0
    for params in samples:
        body = {k: params[k] for k in ("model", "system", "messages")}
        try:
            n = http("POST", "/messages/count_tokens", body)["input_tokens"]
        except ApiError as e:
            print(f"  (token count unavailable: {e}; using a cautious guess)")
            return 2.2
        sys_tokens = len(SYSTEM) / 3.8
        tokens += max(1, n - sys_tokens)
        chars += len(params["messages"][0]["content"])
    return max(1.5, chars / tokens) if tokens else 2.2


# ---------------------------------------------------------------- state
def load_state() -> dict:
    if STATE.exists():
        return json.loads(STATE.read_text(encoding="utf-8"))
    return {"model": MODEL, "spent": 0.0, "est_factor": 1.0, "ratio_in": None, "attempts": {},
            "notes": {}, "batches": [], "learned": {}}


def save_state(state: dict) -> None:
    tmp = STATE.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, ensure_ascii=False, indent=1), encoding="utf-8")
    tmp.replace(STATE)


def in_flight(state: dict) -> set[str]:
    out = set()
    for b in state["batches"]:
        if b["status"] != "done":
            for rus in b["requests"].values():
                out.update(rus)
    return out


# ---------------------------------------------------------------- results
def parse_answer(text: str) -> dict:
    text = text.strip()
    text = re.sub(r"^```(?:json)?\s*|\s*```$", "", text)
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        raise ValueError("no JSON object in the answer")
    obj = json.loads(text[start:end + 1])
    if not isinstance(obj, dict):
        raise ValueError("answer is not a JSON object")
    return {str(k): v for k, v in obj.items() if isinstance(v, str)}


def process_batch(b: dict, state: dict, tables: dict[str, list], index: dict[str, list]) -> None:
    info = http("GET", f"/messages/batches/{b['id']}")
    raw = http("GET", info["results_url"], raw=True)
    cost, good, bad, errors = 0.0, 0, 0, []
    learnable = set(b.get("learn", []))
    for line in raw.decode("utf-8").splitlines():
        if not line.strip():
            continue
        rec = json.loads(line)
        cid = rec.get("custom_id")
        ids = b["requests"].get(cid, {})
        result = rec.get("result", {})
        rus = list(ids.values())
        if result.get("type") != "succeeded":
            err = (result.get("error") or {}).get("error", {}).get("message") or result.get("type")
            errors.append(str(err))
            for ru in rus:  # not billed; try again
                state["attempts"][ru] = state["attempts"].get(ru, 0) + 1
            continue
        msg = result["message"]
        cost += actual_cost(msg.get("usage", {}))
        text = "".join(c.get("text", "") for c in msg.get("content", []) if c.get("type") == "text")
        try:
            answer = parse_answer(text)
        except ValueError as e:
            answer = {}
            note = f"the answer could not be read as JSON ({e})"
            if msg.get("stop_reason") == "max_tokens":
                note = "the answer was cut off; keep translations complete but concise"
            for ru in rus:
                state["notes"][ru] = note
        for sid, ru in ids.items():
            en = answer.get(sid)
            if en is None:
                state["attempts"][ru] = state["attempts"].get(ru, 0) + 1
                state["notes"].setdefault(ru, "this text was missing from the answer")
                bad += 1
                continue
            issues = problems(ru, en)
            if issues:
                state["attempts"][ru] = state["attempts"].get(ru, 0) + 1
                state["notes"][ru] = "; ".join(issues)
                bad += 1
                continue
            for row in index.get(ru, []):
                row["en"], row["by"] = en, MODEL
            state["notes"].pop(ru, None)
            if ru in learnable:
                state["learned"][ru] = en
            good += 1
    b["status"], b["cost"] = "done", round(cost, 4)
    state["spent"] = round(state["spent"] + cost, 4)
    if b.get("est"):
        ratio = cost / b["est"] if b["est"] else 1.0
        done = [x for x in state["batches"] if x["status"] == "done" and x.get("est")]
        total_est = sum(x["est"] for x in done)
        total_act = sum(x["cost"] for x in done)
        state["est_factor"] = max(0.8, total_act / total_est) if total_est else 1.0
        print(f"  batch cost ${cost:.2f} (estimated ${b['est']:.2f}, x{ratio:.2f})")
    print(f"  translated {good:,}, to retry {bad:,}, failed requests {len(errors)}")
    if errors and len(errors) == len(b["requests"]):
        save_state(state)
        raise ApiError(f"every request in the batch failed, for example: {errors[0]}")
    save_tables(tables)
    save_state(state)


def wait_for(b: dict) -> None:
    started = b.setdefault("sent_at", time.time())
    while True:
        info = http("GET", f"/messages/batches/{b['id']}")
        if info.get("processing_status") == "ended":
            return
        minutes = (time.time() - started) / 60
        print(f"  {time.strftime('%H:%M')} batch {b['chunk']} still running ({minutes:.0f} min so far; "
              f"batches usually take minutes to an hour, at most 24 h). You can close this window and "
              f"run it again later.")
        time.sleep(POLL_SECONDS)


def smoke_test(tables, state, index) -> None:
    """One small normal (not batch) request, to catch key or settings problems right away."""
    _, _, pending, glossary = plan(tables, state)
    sample = [it for it in pending if it["phase"] == 1][:5] or pending[:5]
    if not sample:
        return
    params, ids = build_params(sample, glossary, {})
    print("Test request with 5 texts...")
    msg = http("POST", "/messages", params)
    cost = actual_cost(msg.get("usage", {})) / BATCH_DISCOUNT  # normal requests are full price
    state["spent"] = round(state["spent"] + cost, 4)
    text = "".join(c.get("text", "") for c in msg.get("content", []) if c.get("type") == "text")
    answer = parse_answer(text)
    ok = 0
    for sid, ru in ids.items():
        en = answer.get(sid)
        if en is not None and not problems(ru, en):
            for row in index.get(ru, []):
                row["en"], row["by"] = en, MODEL
            ok += 1
            print(f"  {ru[:50]}  ->  {en[:60]}")
    print(f"  test OK: {ok}/{len(ids)} translated, cost ${cost:.4f}")
    if not ok:
        raise ApiError("the test request gave no usable translations; nothing more was sent")
    save_tables(tables)
    save_state(state)


# ---------------------------------------------------------------- commands
def plan(tables, state):
    todo, reused = collect(tables)
    busy = in_flight(state)
    glossary = {**BASE_GLOSSARY, **state["learned"]}
    pending = [it for ru, it in todo.items()
               if ru not in busy and state["attempts"].get(ru, 0) < MAX_ATTEMPTS]
    return todo, reused, pending, glossary


def estimate_cmd(args) -> int:
    tables = load_tables()
    state = load_state()
    todo, reused, pending, glossary = plan(tables, state)
    groups = make_requests(pending, glossary, retry=False)
    if not groups:
        print("Nothing left to translate.")
        return 0
    built = [build_params(g, glossary, {})[0] for g in groups]
    ratio = state.get("ratio_in")
    if args.count_tokens or ratio is None:
        sample = [built[i] for i in range(0, len(built), max(1, len(built) // 4))][:4]
        ratio = calibrate(sample)
    est = sum(estimate_cost(p, g, ratio) for p, g in zip(built, groups)) * state.get("est_factor", 1.0)
    chars = sum(len(it["ru"]) for it in pending)
    p1 = sum(1 for it in pending if it["phase"] == 1)
    print(f"To translate: {len(pending):,} texts ({chars:,} characters) in {len(groups):,} requests")
    print(f"  names/titles first: {p1:,}, then longer texts: {len(pending) - p1:,}")
    if reused:
        print(f"  {reused:,} texts reused from the interface translation")
    print(f"Estimated cost with {MODEL} (Batch API): about ${est:.2f} "
          f"(+ up to ~10% for retries); spent so far ${state['spent']:.2f}")
    return 0


def run_cmd(args) -> int:
    tables = load_tables()
    if not tables:
        print("No strings/*.json found; run extract.bat first.")
        return 1
    state = load_state()
    state["budget"] = args.budget
    index: dict[str, list] = {}
    for rows in tables.values():
        for r in rows:
            index.setdefault(r["ru"], []).append(r)
    todo, reused, _, _ = plan(tables, state)
    if reused:
        save_tables(tables)
        print(f"{reused:,} texts filled in from the interface translation.")
    if state.get("ratio_in") is None or not state.get("confirmed"):
        _, _, pending, glossary = plan(tables, state)
        groups = make_requests(pending, glossary, retry=False)
        built = [build_params(g, glossary, {})[0] for g in groups]
        if state.get("ratio_in") is None:
            print("Measuring token counts (free)...")
            sample = [built[i] for i in range(0, len(built), max(1, len(built) // 4))][:4]
            state["ratio_in"] = calibrate(sample) if sample else 2.2
            save_state(state)
        est = sum(estimate_cost(p, g, state["ratio_in"]) for p, g in zip(built, groups))
        print(f"{len(pending):,} texts to translate. Cautious estimate: up to about ${est:.2f} "
              f"(usually less). It stops before spending ${args.budget * SAFETY:.2f} of your ${args.budget:.2f} budget.")
        if not args.yes:
            ans = input("Start translating? Type yes and press Enter: ").strip().lower()
            if ans not in ("y", "yes"):
                print("Stopped; nothing was spent.")
                return 0
        state["confirmed"] = True
        save_state(state)
    if not state.get("smoke_ok"):
        smoke_test(tables, state, index)
        state["smoke_ok"] = True
        save_state(state)

    while True:
        for b in [x for x in state["batches"] if x["status"] != "done"]:
            print(f"Waiting for batch {b['chunk']} ({len(b['requests'])} requests)...")
            wait_for(b)
            process_batch(b, state, tables, index)
        todo, _, pending, glossary = plan(tables, state)
        phase1 = [it for it in pending if it["phase"] == 1]
        if phase1:
            work = phase1
        else:
            work = pending
        if not work:
            left = len(todo)
            print(f"\nFinished. Spent ${state['spent']:.2f}. "
                  + (f"{left:,} texts stay Russian after {MAX_ATTEMPTS} attempts." if left else "Everything is translated."))
            print("Now run apply.bat (with the game closed) to put the translation into the game.")
            return 0
        fresh = [it for it in work if state["attempts"].get(it["ru"], 0) == 0]
        retries = [it for it in work if state["attempts"].get(it["ru"], 0) > 0]
        groups = make_requests(fresh, glossary, retry=False) + make_requests(retries, glossary, retry=True)
        # what this batch may cost
        first = not any(b["status"] == "done" for b in state["batches"])
        cap = FIRST_BATCH_USD if first else CHUNK_USD
        room = args.budget * SAFETY - state["spent"]
        cap = min(cap, room)
        est_total, requests, learn = 0.0, {}, []
        n = len(state["batches"]) + 1
        reqs = []
        for i, g in enumerate(groups):
            params, ids = build_params(g, glossary, state["notes"])
            est = estimate_cost(params, g, state["ratio_in"]) * state["est_factor"]
            if est_total + est > cap:
                if not reqs and est <= room:
                    pass  # always allow one request if the budget has room for it
                else:
                    break
            cid = f"b{n}r{i + 1}"
            reqs.append({"custom_id": cid, "params": params})
            requests[cid] = ids
            learn += [it["ru"] for it in g if learnable_item(it)]
            est_total += est
        if not reqs:
            print(f"\nBudget reached: spent ${state['spent']:.2f} of ${args.budget:.2f}. "
                  f"{len(pending):,} texts left in Russian. Run apply.bat to use what is translated.")
            return 0
        texts = sum(len(v) for v in requests.values())
        print(f"\nSending batch {n}: {len(reqs)} requests, {texts:,} texts, estimated ${est_total:.2f} "
              f"(spent so far ${state['spent']:.2f} of ${args.budget:.2f})")
        created = http("POST", "/messages/batches", {"requests": reqs})
        state["batches"].append({"id": created["id"], "chunk": n, "status": "sent", "est": round(est_total, 4),
                                 "sent_at": time.time(),
                                 "phase": 1 if phase1 else 2, "requests": requests, "learn": learn})
        save_state(state)


def status_cmd(args) -> int:
    tables = load_tables()
    state = load_state()
    total = done = 0
    seen = set()
    for rows in tables.values():
        for r in rows:
            if r.get("keep") or r["ru"] in seen:
                continue
            seen.add(r["ru"])
            total += 1
            done += bool(r.get("en"))
    running = [b for b in state["batches"] if b["status"] != "done"]
    print(f"Translated {done:,} of {total:,} texts. Spent ${state['spent']:.2f}"
          + (f" of ${state['budget']:.2f}" if state.get("budget") else "") + ".")
    if running:
        print(f"{len(running)} batch(es) still running; run translate_ai.bat to collect them.")
    return 0


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    e = sub.add_parser("estimate")
    e.add_argument("--count-tokens", action="store_true", help="measure with the API token counter")
    r = sub.add_parser("run")
    r.add_argument("--budget", type=float, default=20.0)
    r.add_argument("--yes", action="store_true", help="don't ask before starting")
    sub.add_parser("status")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "estimate":
            return estimate_cmd(a)
        if a.cmd == "run":
            return run_cmd(a)
        if a.cmd == "status":
            return status_cmd(a)
    except ApiError as e:
        print(f"\n{e}")
        print("Nothing is lost: run it again to continue where it stopped.")
        return 1
    except KeyboardInterrupt:
        print("\nStopped. Batches already sent keep running; run it again to collect them.")
        return 1
    ap.print_help()
    return 2


if __name__ == "__main__":
    sys.exit(main())
