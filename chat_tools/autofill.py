"""Fill in batch lines that follow known patterns, from names already translated.

    python autofill.py NNNN     -> chat_work/batch_NNNN.auto.json (only the lines it could fill)

Names come from earlier translated batches (chat_work/batch_*.txt + .en.json), so a monster
or item is spelled exactly as before. Everything it can't fill is translated by hand.
"""
import json
import re
import sys
from pathlib import Path

W = Path(__file__).resolve().parent / "chat_work"


def rows(path):
    d = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        m = re.match(r"(\d+)\| (.*)$", line)
        if m:
            d[m.group(1)] = json.loads('"' + m.group(2) + '"')
    return d


def known_pairs():
    """All (Russian, English) pairs translated so far."""
    pairs = {}
    extra = W / "extra_pairs.json"   # names translated inside other texts, for later reuse
    if extra.exists():
        pairs.update(json.loads(extra.read_text(encoding="utf-8")))
    for txt in sorted(W.glob("batch_*.txt")):
        en = txt.with_name(txt.stem + ".en.json")
        if en.exists():
            ru, e = rows(txt), json.loads(en.read_text(encoding="utf-8"))
            for k, v in ru.items():
                if k in e:
                    pairs[v] = e[k]
    return pairs


ADJ = {"гениального": "Brilliant", "искусного": "Skilled", "начинающего": "Novice", "непревзойденного": "Peerless",
       "опытного": "Experienced", "умелого": "Adept", "легендарного": "Legendary", "прославленного": "Renowned"}
SUFFIX = [(" - строго по рецепту!", " - Strictly by the Recipe!"), (" оптом и в розницу!", " Wholesale and Retail!"),
          (": кто больше?", ": Who Gives More?"), (": сделано с любовью!", ": Made with Love!"),
          (": сделано с любовью", ": Made with Love"), (": не могу остановиться!", ": Can't Stop!"),
          (": не могу остановиться", ": Can't Stop"), (" оптом и в розницу", " Wholesale and Retail"),
          (" - моё коронное блюдо", " - My Signature Dish"), (" - пальчики оближешь", " - Finger-Licking Good"), ("", "")]
REP_TIER = {"благодетель ты наш!": "Our Benefactor!", "кумир миллионов": "Idol of Millions",
            "многообещающее начало": "A Promising Start", "постою в сторонке": "I'll Stand Aside",
            "проверка на прочность": "Put to the Test"}
VERB = {"Победить монстра": "Defeat the monster", "Наловить": "Catch", "Создать": "Create", "Изготовить": "Craft",
        "Произвести": "Produce", "Собрать": "Gather"}
ASH = {"аконита": "Aconite", "алоэ": "Aloe", "кладонии": "Cladonia", "мяты": "Mint", "цереуса": "Cereus"}
PRODUCT = {"Первосортная приманка": "Premium Lure", "Первосортные чернила": "Premium Ink", "Пассинит": "Passinite",
           "Озонит": "Ozonite", "Ацинит": "Acinite", "Игнисит": "Ignisite", "Эфирит": "Etherite",
           "Простая приманка": "Simple Lure", "Простые чернила": "Simple Ink", "Простая выжимка": "Simple Extract",
           "Простой рыбий клей": "Simple Fish Glue", "Совершенные чернила": "Perfect Ink", "Чудесные чернила": "Wondrous Ink",
           "Драгоценные чернила": "Precious Ink", "Качественная выжимка": "Quality Extract",
           "Качественная приманка": "Quality Lure", "Качественные чернила": "Quality Ink",
           "Качественный рыбий клей": "Quality Fish Glue"}
for k, v in ASH.items():
    PRODUCT[f"Пепел {k}"] = f"{v} Ash"
for k, v in {"изумруда": "Emerald", "сибнита": "Sibnite", "сподумена": "Spodumene", "хрусталя": "Crystal",
             "циркона": "Zircon"}.items():
    PRODUCT[f"Раствор {k}"] = f"{v} Solution"
for k, v in {"айриума": "Airium", "аргентиума": "Argentium", "куприума": "Cuprium", "лакриума": "Lacrium",
             "палладиума": "Palladium", "ферриума": "Ferrium"}.items():
    PRODUCT[f"Слиток {k}"] = f"{v} Ingot"
    PRODUCT[f"Слитки {k}"] = f"{v} Ingots"


def product(base, pairs=None):
    if base in PRODUCT:
        return PRODUCT[base]
    if pairs and base in pairs and len(base) < 40:
        return pairs[base]
    m = re.fullmatch(r"(Отмычка|Отмычки) (\w+) взломщика", base)
    if m and m.group(2) in ADJ:
        return f"{ADJ[m.group(2)]} Burglar's Lockpick" + ("s" if m.group(1) == "Отмычки" else "")
    m = re.fullmatch(r"(Пентагерон|Пентагероны|Пентагероын) (\w+) некроманта", base)
    if m and m.group(2) in ADJ:
        return f"{ADJ[m.group(2)]} Necromancer's Pentageron" + ("" if m.group(1) == "Пентагерон" else "s")
    return None


def fill(ru, plural, pairs):
    if ru in pairs:
        return pairs[ru]
    m = re.fullmatch(r"(.+?)( ?[*+])", ru)
    if m:
        inner = fill(m.group(1), plural, pairs)
        if inner:
            return inner + m.group(2)
    m = re.fullmatch(r"(.+?)( \[(?:\d+|⟨\d⟩)\])", ru)
    if m:
        inner = fill(m.group(1), plural, pairs)
        if inner:
            return inner + m.group(2)
    m = re.fullmatch(r"(.+?)( (?:⟨\d⟩|\d+)(?:[-_](?:⟨\d⟩|\d+))?)", ru)
    if m and not re.search(r"\d", m.group(1)[-2:]):
        inner = fill(m.group(1), plural, pairs)
        if inner:
            return inner + m.group(2)
    m = re.fullmatch(r"(Ветхий рецепт|Рецепт|Старый рецепт|Архаичный рецепт|Древний рецепт): (\[!\] )?(.*)", ru)
    if m:
        inner = fill(m.group(3), plural, pairs)
        if inner:
            pre = {"Ветхий рецепт": "Tattered Recipe", "Рецепт": "Recipe", "Старый рецепт": "Old Recipe",
                   "Архаичный рецепт": "Archaic Recipe", "Древний рецепт": "Ancient Recipe"}[m.group(1)]
            return f"{pre}: {m.group(2) or ''}{inner}"
    c = compose(ru, pairs)
    if c:
        return c
    m = re.fullmatch(r"(Временный|Постоянный|Анонимный подарочный|Годовой|Годовой весенний|Подарочный|Подарить|Подарить постоянный) смайл (:[^:]+:)(\s*)", ru)
    if m:
        kind = {"Временный": "Temporary", "Постоянный": "Permanent", "Анонимный подарочный": "Anonymous Gift",
                "Годовой": "Yearly", "Годовой весенний": "Yearly Spring", "Подарочный": "Gift",
                "Подарить": "Give", "Подарить постоянный": "Give Permanent"}[m.group(1)]
        return f"{kind} Smiley {m.group(2)}{m.group(3)}"
    m = re.fullmatch(r"(Открыть|Использовать|Надеть|Вручить|Выпить) (.+)", ru)
    if m:
        rest = m.group(2).strip()
        inner = fill(rest[:1].upper() + rest[1:], plural, pairs)
        if inner:
            verb = {"Открыть": "Open", "Использовать": "Use", "Надеть": "Put On", "Вручить": "Hand Over",
                    "Выпить": "Drink"}[m.group(1)]
            return f"{verb} the {inner}{ru[len(ru.rstrip()):]}"
    m = re.fullmatch(r"(\[!\] +)(.+)", ru)
    if m:
        inner = fill(m.group(2), plural, pairs)
        if inner:
            return m.group(1) + inner
    m = re.fullmatch(r"Собрать (.+)", ru)
    if m:
        rest = m.group(1).strip()
        words = rest.split(" ")
        def a2n(w):
            for a, b in (("ую", "ая"), ("юю", "яя"), ("у", "а"), ("ю", "я")):
                if len(w) > 2 and w.endswith(a) and not w.startswith(("«", '"')):
                    return w[:-len(a)] + b
            return w
        cands = [rest]
        for n in (1, 2, 3):
            if len(words) >= n:
                cands.append(" ".join([a2n(x) for x in words[:n]] + words[n:]))
        for c in cands:
            inner = fill(c[:1].upper() + c[1:], plural, pairs)
            if inner:
                return f"Assemble the {inner}{ru[len(ru.rstrip()):]}"
    m = re.fullmatch(r"(Изучить|Изучение) (.+)", ru)
    if m:
        rest = m.group(2).strip()
        inner = fill(rest[:1].upper() + rest[1:], plural, pairs)
        if inner:
            sp = ru[len(ru.rstrip()):]
            return f"{'Study' if m.group(1) == 'Изучить' else 'Studying'} {inner}{sp}"
    m = re.fullmatch(r"Изначальн\w+ мифическ\w+ (.+?)( [IVX]+)?", ru)
    if m:
        rest = m.group(1)
        inner = fill(rest[:1].upper() + rest[1:], plural, pairs)
        if inner:
            return f"Original Mythic {inner}{m.group(2) or ''}"
    m = re.fullmatch(r"(Ветх|Кланов|Прочн|Заговорённ|Заговоренн|Зачарованн|Древн|Временн|Контрабандн|Легендарн|Эпическ|Мифическ|Священн|Раритетн|Славн|Сияющ|Слаб|Сильн|Улучшенн|Благодатн|Эфемерн)(?:ий|ый|ая|ое|ие|ые|ее) (.+)", ru)
    if m:
        rest = m.group(2)
        rom = re.search(r"( [IVX]+)$", rest)
        inner = fill(rest[:1].upper() + rest[1:], plural, pairs)
        if not inner and rom:
            base = rest[:rom.start()]
            inner = fill(base[:1].upper() + base[1:], plural, pairs)
            inner = inner + rom.group(1) if inner else None
        if inner:
            pre = {"Ветх": "Tattered", "Кланов": "Clan", "Прочн": "Durable", "Заговорённ": "Charmed",
                   "Заговоренн": "Charmed", "Зачарованн": "Bewitched", "Древн": "Ancient", "Временн": "Temporary", "Контрабандн": "Contraband",
                   "Легендарн": "Legendary", "Эпическ": "Epic", "Мифическ": "Mythic", "Священн": "Sacred", "Раритетн": "Vintage", "Славн": "Glorious", "Сияющ": "Shining", "Слаб": "Weak", "Сильн": "Strong", "Улучшенн": "Improved", "Благодатн": "Blessed", "Эфемерн": "Ephemeral"}[m.group(1)]
            return f"{pre} {inner}"
    for pre, fmt in (("Кровавая баня для ", "Bloodbath for {}"), ("Некуда прятать трупы ", "Nowhere Left to Hide the Bodies of {}"),
                     ("Опытный охотник на ", "Experienced Hunter of {}"), ("По локоть в крови ", "Elbow-Deep in the Blood of {}")):
        if ru.startswith(pre) and ru[len(pre):] in plural:
            return fmt.format(plural[ru[len(pre):]])
    m = re.fullmatch(r'Получить достижение "(.*)"', ru, re.S)
    if m and m.group(1) in pairs:
        return f'Earn the achievement "{pairs[m.group(1)]}"'
    m = re.fullmatch(r"(" + "|".join(VERB) + r") (\[\[[A-Z]+ [0-9a-f]+\]\]) (⟨1⟩|\d+) раз\(а\)", ru)
    if m:
        return f"{VERB[m.group(1)]} {m.group(2)} {m.group(3)} time(s)"
    m = re.fullmatch(r'Посетить локацию "(.*)" (\d+) раз\(а\)', ru)
    if m and m.group(1) in pairs:
        return f'Visit the location "{pairs[m.group(1)]}" {m.group(2)} time(s)'
    m = re.fullmatch(r'Пройти квест "(.*)" (\d+) раз\(а\)', ru)
    if m and m.group(1) in pairs:
        return f'Complete the quest "{pairs[m.group(1)]}" {m.group(2)} time(s)'
    m = re.fullmatch(r"Репутация (.*): (.*)", ru)
    if m and m.group(2) in REP_TIER and m.group(1) in FACTION:
        return f"{FACTION[m.group(1)]} Reputation: {REP_TIER[m.group(2)]}"
    m = re.fullmatch(r"Ух ты! (.*?)!( ?)", ru)
    if m and m.group(1) in pairs:
        v = pairs[m.group(1)]
        return f"Wow! {v[:1].upper() + v[1:]}!{m.group(2)}"
    m = re.fullmatch(r"Хана всем +(.*?)(!?)", ru)
    if m and stem(m.group(1)) in PLURAL_STEM:
        return f"Curtains for All {PLURAL_STEM[stem(m.group(1))]}{m.group(2)}"
    m = re.fullmatch(r"Творец (Ледян.*)", ru)
    if m and m.group(1) in pairs:
        return f"Creator of the {pairs[m.group(1)]}"
    m = re.fullmatch(r"Я здесь был: (.*)", ru)
    if m and m.group(1) in pairs:
        return f"I Was Here: {pairs[m.group(1)]}"
    w = ru.split(" ", 1)
    if len(w) == 2 and w[0][:-2] in FOOD_ADJ and w[1] in DISH:
        return f"{FOOD_ADJ[w[0][:-2]]} {DISH[w[1]]}"
    if ru[:1].lower() + ru[1:] in DISH:
        return DISH[ru[:1].lower() + ru[1:]]
    m = re.fullmatch(r"(\w+) (\w+) руна (\w+)", ru)
    if m and m.group(1) in RUNE_SIZE and m.group(2) in RUNE_STONE and m.group(3) in RUNE:
        return f"{RUNE_SIZE[m.group(1)]} {RUNE_STONE[m.group(2)]} Rune {RUNE[m.group(3)]}"
    m = re.fullmatch(r"(\w+) руна (\w+)", ru)
    if m and m.group(1)[:1].lower() + m.group(1)[1:] in RUNE_STONE and m.group(2) in RUNE:
        return f"{RUNE_STONE[m.group(1)[:1].lower() + m.group(1)[1:]]} Rune {RUNE[m.group(2)]}"
    m = re.fullmatch(r"(\w+ )?[Сс]виток модификации (\w+)", ru)
    if m and (m.group(1) or "") in MOD_ADJ and m.group(2) in MOD_SLOT:
        return f"{MOD_ADJ[m.group(1) or '']}Scroll of {MOD_SLOT[m.group(2)]} Modification"
    w = ru.split(" ", 1)
    if len(w) == 2 and w[0] in SIZES and "size:" + w[1].lower() in pairs:
        return f"{SIZES[w[0]]} {pairs['size:' + w[1].lower()]}"
    m = re.fullmatch(r"Раздраконить (.*)", ru)
    if m and m.group(1) in pairs:
        return f"Rile Up {pairs[m.group(1)]}"
    for sru, sen in SUFFIX:
        if sru and ru.endswith(sru) or not sru:
            base = ru[:len(ru) - len(sru)] if sru else ru
            p = product(base, pairs)
            if p:
                return p + sen
    return None


FACTION = {}
RING_NAMES = {}
Q_ADJ = {"Непробиваемый": "Impenetrable", "Простой": "Simple", "Прочный": "Sturdy", "Укрепленный": "Reinforced",
         "Искусный": "Skillful", "Совершенный": "Perfect", "Ветхий": "Tattered", "Средний": "Medium", "Малый": "Small",
         "Большой": "Large", "Великий": "Great"}
Q_ADJ_GEN = {"непробиваемого": "Impenetrable", "простого": "Simple", "прочного": "Sturdy", "укрепленного": "Reinforced"}
SHIELD = {"боевой": "Battle", "ратный": "War", "учебный": "Training", "элитный": "Elite"}
SHIELD_GEN = {"боевого": "Battle", "ратного": "War", "учебного": "Training", "элитного": "Elite"}
SIGN = {"жизни": "Life", "погибели": "Doom", "рассеивания": "Dispelling", "спасения": "Salvation", "воскрешения": "Resurrection",
        "скверны": "Filth", "несокрушимости": "Invincibility"}
STAT = {"защиты": "Defense", "ловкости": "Agility", "неистовства": "Frenzy", "силы": "Strength", "живучести": "Vitality"}
IDOL_METAL = {"бронзовый": "Bronze", "золотой": "Gold", "серебряный": "Silver"}
CRYSTAL_ADJ = {"Увесистый": "Hefty", "Невесомый": "Weightless", "Легкий": "Light", "Лёгкий": "Light", "Массивный": "Massive", "Тяжелый": "Heavy", "Тяжёлый": "Heavy",
               "Громоздкий": "Bulky", "Мелкий": "Small", "Крупный": "Large", "Небольшой": "Small", "Средний": "Medium"}
CRYSTAL_COLOR = {"Алого": "Scarlet", "Бирюзового": "Turquoise", "Изумрудного": "Emerald", "Лазурного": "Azure",
                 "Лилового": "Lilac", "Многоцветного": "Multicolored", "Прозрачного": "Clear", "Солнечного": "Solar"}


GEAR_SLOT = {"Кираса": "Cuirass", "Капюшон": "Hood", "Кинжал": "Dagger", "Катана": "Katana", "Наплечники": "Pauldrons",
             "Наручи": "Bracers", "Наруч": "Bracer", "Перчатки": "Gloves", "Перчатка": "Glove", "Поножи": "Greaves", "Пояс": "Belt",
             "Сапоги": "Boots", "Шлем": "Helmet", "Меч": "Sword", "Посох": "Staff", "Щит": "Shield", "Топор": "Axe",
             "Молот": "Hammer", "Булава": "Mace", "Копьё": "Spear", "Копье": "Spear", "Лук": "Bow", "Арбалет": "Crossbow",
             "Секира": "Battle Axe", "Палица": "Club", "Клинок": "Blade", "Жезл": "Wand", "Шапка": "Cap", "Маска": "Mask",
             "Плащ": "Cloak", "Мантия": "Robe", "Венец": "Circlet", "Корона": "Crown", "Серьга": "Earring", "Кольцо": "Ring",
             "Амулет": "Amulet", "Браслет": "Bracelet", "Глефа": "Glaive", "Фламберг": "Flamberge", "Сабля": "Saber",
             "Шпага": "Rapier", "Кистень": "Flail", "Ятаган": "Yataghan", "Бердыш": "Bardiche", "Алебарда": "Halberd",
             "Чалма": "Turban", "Тюрбан": "Turban", "Шлем-маска": "Helm-Mask", "Ранец": "Knapsack", "Сумка": "Bag",
             "Шестопер": "Flanged Mace", "Тесак": "Cleaver", "Чекан": "War Pick", "Коготь": "Claw", "Костомол": "Bonecrusher",
             "Клэймор": "Claymore", "Коса": "Scythe"}
GEAR_SET = {"душегуба": "Soulslayer's", "мстителя": "Avenger's", "броненосца": "Ironclad's", "потрошителя": "Ripper's",
            "смерторуба": "Deathcleaver's", "хранителя": "Keeper's", "тирана": "Tyrant's", "гиганта": "Giant's",
            "Воителя": "Warrior's", "Ратника": "Man-at-Arms'", "убийцы": "Assassin's", "рекрута": "Recruit's", "стража": "Guardian's",
            "вождя": "Chieftain's", "наемника": "Mercenary's", "наёмника": "Mercenary's", "гладиатора": "Gladiator's",
            "амазонки": "Amazon's", "ветерана": "Veteran's", "новобранца": "Rookie's", "мародера": "Marauder's",
            "ангела": "Angel's", "вершителя": "Arbiter's", "громовержца": "Thunderer's", "дракона": "Dragon",
            "карателя": "Punisher's", "феникса": "Phoenix", "законника": "Lawman's", "надзирателя": "Overseer's",
            "обвинителя": "Accuser's", "обличителя": "Denouncer's", "усмирителя": "Pacifier's", "экзекутора": "Executioner's",
            "чемпиона": "Champion's", "тяжеловеса": "Heavyweight's", "мага": "Mage's", "воина": "Warrior's"}


SPELL_ADJ = {"быстр": "Quick", "велик": "Great", "мощн": "Powerful", "прост": "Simple", "слаб": "Weak", "сильн": "Strong",
             "средн": "Medium", "малого": "Small", "мал": "Small"}
SPELL_TYPE = {"оберегающ": "Warding", "отводящ": "Deflecting", "охранн": "Protective"}
SPELL_OF = {"увечий": "Maiming", "избавления": "Deliverance", "освобождения": "Liberation", "лёгкости": "Lightness",
            "легкости": "Lightness", "непробиваемости": "Impenetrability", "безудержности": "Unrestraint",
            "благополучия": "Well-Being", "вампирических орбов": "Vampiric Orbs", "героизма": "Heroism",
            "жертвенных орбов": "Sacrificial Orbs", "жизни": "Life", "искусности": "Skill", "многоопытности": "Experience",
            "наблюдательности": "Observation", "наведения порчи": "Hexing", "несокрушимости": "Invincibility",
            "обогащения": "Enrichment", "оправдания": "Justification", "отрицания": "Negation",
            "полного исцеления": "Full Healing", "сокрушающих орбов": "Crushing Orbs", "усиливающих орбов": "Empowering Orbs",
            "усмирения": "Pacification", "чудодейства": "Wonderworking", "эликсиров богатыря": "Hero's Elixirs",
            "эликсиров жизни": "Elixirs of Life", "эпичности": "Epicness", "волшебства": "Sorcery", "защиты": "Defense",
            "здоровья": "Health", "ловкости": "Agility", "неистовства": "Frenzy", "непоколебимости": "Steadfastness",
            "призыва": "Summoning", "силы": "Strength", "стремительности": "Swiftness", "скорости": "Speed",
            "кислоты": "Acid", "льда": "Ice", "молнии": "Lightning", "огня": "Fire", "света": "Light", "тьмы": "Darkness"}


def spell(phrase):
    """'мощного оберегающего заклятья' / 'Великое заклятье увечий' -> English spell name, or None."""
    m = re.fullmatch(r"(?:(\w+?)(?:ого|ое) )?(?:(\w+?)(?:его|ее|ого|ое) )?[Зз]аклят(?:ья|ье)(?: (.+))?", phrase, re.I)
    if not m:
        return None
    a, t, x = (m.group(1) or "").lower(), (m.group(2) or "").lower(), m.group(3)
    if a and a not in SPELL_ADJ and a in SPELL_TYPE and not t:
        a, t = "", a
    if (a and a not in SPELL_ADJ) or (t and t not in SPELL_TYPE) or (x and x not in SPELL_OF):
        return None
    parts = [SPELL_ADJ[a]] if a else []
    parts += [SPELL_TYPE[t]] if t else []
    return " ".join(parts + ["Spell"]) + (f" of {SPELL_OF[x]}" if x else "")


CLAN_GEAR_Q = {"изысканное": "Exquisite", "крепкое": "Sturdy", "надежное": "Reliable", "простое": "Simple", "роскошное": "Luxurious"}
CLAN_GEAR_WHO = {"амазонки": "Amazon", "гладиатора": "Gladiator", "девы": "Maiden", "дитя": "Child", "князя": "Prince",
                 "наемницы": "Mercenary", "северянки": "Northerner", "триумфатора": "Triumphator", "фурии": "Fury",
                 "эльфийки": "Elf", "мстительного князя": "Vengeful Prince"}


INK_COLOR = {"аметистовая": "Amethyst", "бирюзовая": "Turquoise", "бордовая": "Burgundy", "васильковая": "Cornflower",
             "голубая": "Light Blue", "желтая": "Yellow", "жёлтая": "Yellow", "зеленая": "Green", "зелёная": "Green",
             "коричневая": "Brown", "красная": "Red", "оливковая": "Olive", "оранжевая": "Orange", "розовая": "Pink",
             "светло-зеленая": "Light Green", "серая": "Gray", "серебристая": "Silvery", "синяя": "Blue",
             "темно-зеленая": "Dark Green", "темно-синяя": "Dark Blue", "темно-фиолетовая": "Dark Purple",
             "фиолетовая": "Purple", "черная": "Black", "чёрная": "Black", "белая": "White", "золотая": "Gold",
             "золотистая": "Golden", "лиловая": "Lilac", "алая": "Scarlet", "изумрудная": "Emerald", "лазурная": "Azure",
             "малиновая": "Crimson", "пурпурная": "Purple-Red", "салатовая": "Lime", "бежевая": "Beige", "бронзовая": "Bronze"}
CUP = {"Богов": "Gods", "Властителей": "Rulers", "Драконоборца": "Dragonslayer", "Паладина": "Paladin", "Побед": "Victories",
       "Судьбы": "Fate", "Торжеств": "Celebrations"}
FRAG_ADJ = {"Гладкий": "Smooth", "Дивный": "Wondrous", "Изумительный": "Amazing", "Красивый": "Beautiful", "Крохотный": "Tiny",
            "Маленький": "Little", "Крупный": "Large", "Малый": "Small", "Большой": "Large", "Великий": "Great",
            "Легендарный": "Legendary", "Средний": "Medium", "Мелкий": "Small",
            "Небольшой": "Small", "Незаметный": "Inconspicuous", "Основной": "Basic",
            "Увесистый": "Hefty", "Солидный": "Solid"}
FRAG_MAT = {"": "", "адамантовый ": "Adamantine ", "бриллиантовый ": "Diamond ", "золотой ": "Gold ", "серебряный ": "Silver "}
LETTER = dict(zip("АБВГДЕЁЖЗИЙКЛМНОПРСТУФХЦЧШЩЪЫЬЭЮЯ",
                  ["A", "B", "V", "G", "D", "E", "Yo", "Zh", "Z", "I", "Y", "K", "L", "M", "N", "O", "P", "R", "S", "T", "U",
                   "F", "Kh", "Ts", "Ch", "Sh", "Shch", "Hard Sign", "Y", "Soft Sign", "E", "Yu", "Ya"]))


GUARD_BEAST = {"аликорн": "Alicorn", "василиск": "Basilisk", "волк": "Wolf", "грифон": "Griffin", "дракон": "Dragon", "змей": "Serpent",
               "лев": "Lion", "мантихор": "Manticore", "орёл": "Eagle", "орел": "Eagle", "сокол": "Falcon", "феникс": "Phoenix",
               "ящер": "Lizard"}
MOSAIC = {"Гекарт": "Gekart", "Зверарх": "Beastarch", "Зверхонт": "Zverkhont", "Крабнид": "Crabnid", "Лангерд": "Langerd",
          "Ордин": "Ordin", "Пушок": "Fluffy", "Серпенты": "Serpents", "Соверинг": "Sovering", "Урсула": "Ursula",
          "Хидеус": "Hideus", "Хозяин копей": "Master of the Mines", "Церанида": "Ceranida", "Цергос": "Tsergos",
          "Шайла-эн": "Shayla-en", "Шергергори": "Shergergori", "Эмилия": "Emilia"}
SPIRIT_Q = {"Надежный": "Reliable", "Слабый": "Weak", "Сильный": "Strong", "Могучий": "Mighty", "Простой": "Simple",
            "Великий": "Great", "Совершенный": "Perfect", "Мифический": "Mythic", "Древний": "Ancient", "Легендарный": "Legendary",
            "Крепкий": "Sturdy", "Стойкий": "Steadfast", "Верный": "Loyal"}
SPIRIT_OF = {"веры": "Faith", "власти": "Power", "воли": "Will", "защиты": "Defense", "мощи": "Might", "натиска": "Onslaught",
             "опоры": "Support", "разума": "Reason", "силы": "Strength", "упорства": "Persistence",
             "наживы": "Greed", "резни": "Carnage", "обороны": "Defense"}
RUNE_ADJ_GEN = {"божественной": "Divine", "большой": "Large", "великой": "Great", "малой": "Small", "мифической": "Mythic",
                "средней": "Medium"}


WPN_Q = {"Реликтов": "Relic", "Легендарн": "Legendary", "Мифическ": "Mythic", "Эпическ": "Epic", "Деревянн": "Wooden",
         "Древн": "Ancient", "Божественн": "Divine"}
WPN = {"гвизарма": "Guisarme", "глефа": "Glaive", "коса": "Scythe", "клэймор": "Claymore", "крушитель": "Crusher",
       "молот": "Hammer", "фламберг": "Flamberge", "чекан": "War Pick", "эспадон": "Espadon"}
WPN_OWNER = {"дракона": ("Dragon ", ""), "карателя": ("Punisher's ", ""), "смерти": ("", " of Death"), "ангела": ("Angel's ", ""),
             "гиганта": ("Giant's ", ""), "феникса": ("Phoenix ", ""), "вершителя": ("Arbiter's ", ""),
             "громовержца": ("Thunderer's ", ""), "тирана": ("Tyrant's ", "")}
SOCK_COLOR = {"желтый": "Yellow", "зеленый": "Green", "красный": "Red", "синий": "Blue"}
SOCK_ADJ = {"веселый": "Cheerful", "любимый": "Favorite", "очаровательный": "Charming", "праздничный": "Holiday"}


GW_Q = {"Изысканное": "Exquisite", "Крепкое": "Sturdy", "Надежное": "Reliable", "Простое": "Simple", "Роскошное": "Luxurious"}
GW = {"безмятежной девы": "Serene Maiden", "воительницы-северянки": "Northern Warrior Woman", "начинающего гладиатора": "Novice Gladiator",
      "начинающего триумфатора": "Novice Triumphator", "неискушенной наемницы": "Inexperienced Mercenary",
      "притаившейся фурии": "Lurking Fury", "сумеречной эльфийки": "Twilight Elf", "тревожного дитя": "Anxious Child",
      "юной амазонки": "Young Amazon", "мстительного князя": "Vengeful Prince",
      "безжалостного гладиатора": "Ruthless Gladiator", "безжалостного триумфатора": "Ruthless Triumphator",
      "безумного дитя": "Mad Child", "знаменитой наемницы": "Famous Mercenary", "искусной амазонки": "Skilled Amazon",
      "исступленного дитя": "Frenzied Child", "карающей девы": "Punishing Maiden", "кровожадной фурии": "Bloodthirsty Fury",
      "амазонки": "Amazon", "гладиатора": "Gladiator", "девы": "Maiden", "дитя": "Child", "наемницы": "Mercenary",
      "северянки": "Northerner", "триумфатора": "Triumphator", "фурии": "Fury", "эльфийки": "Elf", "князя": "Prince",
      "лютой фурии": "Fierce Fury", "мстительной девы": "Vengeful Maiden", "неистового князя": "Furious Prince",
      "неумолимой наемницы": "Relentless Mercenary", "ночной эльфийки": "Night Elf", "прославленной амазонки": "Renowned Amazon",
      "разъяренного князя": "Enraged Prince", "северянки-королевы": "Northern Queen", "владычицы-северянки": "Northern Sovereign",
      "тёмной эльфийки": "Dark Elf", "честолюбивого князя": "Ambitious Prince", "яростного гладиатора": "Fierce Gladiator",
      "яростного триумфатора": "Fierce Triumphator", "яростной наемницы": "Fierce Mercenary"}


JQ = {"Ветх": "Tattered", "Бесценн": "Priceless", "Драгоценн": "Precious", "Изысканн": "Exquisite", "Редк": "Rare", "Совершенн": "Perfect",
      "Прост": "Simple", "Обычн": "Ordinary", "Ценн": "Valuable", "Легендарн": "Legendary", "Мифическ": "Mythic",
      "Эпическ": "Epic", "Уникальн": "Unique", "Великолепн": "Magnificent", "Роскошн": "Luxurious", "Божественн": "Divine",
      "Искусн": "Skillful", "Улучшенн": "Improved", "Качественн": "Quality", "Первосортн": "Premium", "Бесподобн": "Peerless",
      "Изумительн": "Amazing", "Чудесн": "Marvelous", "Дивн": "Wondrous", "Блестящ": "Shiny", "Скромн": "Modest"}
JS = {"серьга": "Earring", "кольцо": "Ring", "амулет": "Amulet", "браслет": "Bracelet"}
JO = {"амазонки": "Amazon", "безжалостного триумфатора": "Ruthless Triumphator", "великого князя": "Great Prince",
      "заклинательницы змей": "Snake Charmer", "огненной фурии": "Fiery Fury", "одержимой": "Possessed",
      "прирожденного гладиатора": "Born Gladiator", "светозарной девы": "Radiant Maiden", "северянки": "Northerner",
      "эльфийки": "Elf"}
JV = {"Желания": "Desire", "Неотразимости": "Irresistibility", "Очарования": "Charm", "Страсти": "Passion"}
SHIELD_KIND = {"жреческий": "Priestly", "инквизиторский": "Inquisitorial", "просветительский": "Enlightener's",
               "скомороший": "Jester's", "тестерский": "Tester's"}


def compose(ru, pairs):
    """Item names built from parts (shields, signs, hexes, idols, crystal shards, gear sets, spells)."""
    m = re.fullmatch(r"(\w+?)(?:ая|ое|ый|ий|ые) (\w+) (.+)", ru)
    if m and m.group(1) in JQ and m.group(2).lower() in JS:
        q, sl, x = JQ[m.group(1)], JS[m.group(2).lower()], m.group(3).strip()
        if x in JO:
            return f"{q} {JO[x]} {sl}"
        if x in JV:
            return f"{q} {sl} of {JV[x]}"
        if x == '"Звездный свет"':
            return f'{q} {sl} "Starlight"'
    m = re.fullmatch(r"(\w+?)(?:ая|ое|ый|ий|ые) (\w+) щит", ru)
    if m and m.group(1) in JQ and m.group(2) in SHIELD_KIND:
        return f"{JQ[m.group(1)]} {SHIELD_KIND[m.group(2)]} Shield"
    m = re.fullmatch(r"(\w+) снаряжение (?:снаряжение )?(.+?)( ?[*+]| НЕИСПОЛЬЗУЕТСЯ)?", ru)
    if m and m.group(1) in GW_Q and m.group(2) in GW:
        suf = (m.group(3) or "").replace("НЕИСПОЛЬЗУЕТСЯ", "NOT USED")
        return f"{GW_Q[m.group(1)]} {GW[m.group(2)]} Gear{suf}"
    m = re.fullmatch(r"(\w+?)(?:ая|ый|ий|ое) (\w+) (\w+)", ru)
    if m and m.group(1) in WPN_Q and m.group(2) in WPN and m.group(3) in WPN_OWNER:
        pre, post = WPN_OWNER[m.group(3)]
        return f"{WPN_Q[m.group(1)]} {pre}{WPN[m.group(2)]}{post}"
    m = re.fullmatch(r"(Правый|Левый) (\w+) (\w+) носок", ru)
    if m and m.group(2) in SOCK_COLOR and m.group(3) in SOCK_ADJ:
        return f"{'Right' if m.group(1) == 'Правый' else 'Left'} {SOCK_COLOR[m.group(2)]} {SOCK_ADJ[m.group(3)]} Sock"
    m = re.fullmatch(r"Редкая ледяная буква «(.)»", ru)
    if m and m.group(1) in LETTER:
        return f"Rare Ice Letter “{LETTER[m.group(1)]}”"
    m = re.fullmatch(r"(\w+) (?:(небесный|тайный|мифический) )?дух (\w+)( [IVX]+)?( НЕ ИСПОЛЬЗУЕТСЯ)?", ru)
    if m and m.group(1) in SPIRIT_Q and m.group(3) in SPIRIT_OF:
        mid = {"небесный": "Heavenly ", "тайный": "Secret ", "мифический": "Mythic ", None: ""}[m.group(2)]
        return f"{SPIRIT_Q[m.group(1)]} {mid}Spirit of {SPIRIT_OF[m.group(3)]}{m.group(4) or ''}{' NOT USED' if m.group(5) else ''}"
    m = re.fullmatch(r"Набор колец «(.+)»(\*| \(повтор, не используется\))?", ru)
    if m and m.group(1) in RING_NAMES:
        suf = {"*": "*", " (повтор, не используется)": " (duplicate, not used)", None: ""}[m.group(2)]
        return f"Ring Set “{RING_NAMES[m.group(1)]}”{suf}"
    m = re.fullmatch(r"Осколки (\w+) руны судьбы", ru)
    if m and m.group(1) in RUNE_ADJ_GEN:
        return f"Shards of a {RUNE_ADJ_GEN[m.group(1)]} Rune of Fate"
    m = re.fullmatch(r"(?:(\w+) )?(\S+) непроливайка", ru)
    if m and (not m.group(1) or m.group(1) in SIZES) and m.group(2).lower() in INK_COLOR:
        size = SIZES[m.group(1)] + " " if m.group(1) else ""
        return f"{size}{INK_COLOR[m.group(2).lower()]} Inkwell"
    m = re.fullmatch(r"(\w+) осколок кубка (\w+)", ru)
    if m and m.group(1) in CRYSTAL_ADJ and m.group(2) in CUP:
        return f"{CRYSTAL_ADJ[m.group(1)]} Shard of the Cup of {CUP[m.group(2)]}"
    m = re.fullmatch(r"(\w+) (\w+ )?обломок (кольца|серьги)", ru)
    if m and m.group(1) in FRAG_ADJ and (m.group(2) or "") in FRAG_MAT:
        return f"{FRAG_ADJ[m.group(1)]} {FRAG_MAT[m.group(2) or '']}{'Ring' if m.group(3) == 'кольца' else 'Earring'} Fragment"
    m = re.fullmatch(r"Коробка (для редкого идола|с редким идолом) (\w+)( \[\d+\])?", ru)
    if m and m.group(2) in pairs:
        how = "for a" if m.group(1).startswith("для") else "with a"
        return f"Box {how} Rare Idol of the {pairs[m.group(2)]}{m.group(3) or ''}"
    m = re.fullmatch(r"(\w+)-хранитель", ru)
    if m and m.group(1).lower() in GUARD_BEAST:
        return f"Guardian {GUARD_BEAST[m.group(1).lower()]}"
    m = re.fullmatch(r"Фрагмент мозаики «(.+)» ([IVX]+)", ru)
    if m and m.group(1) in MOSAIC:
        return f"Mosaic Fragment “{MOSAIC[m.group(1)]}” {m.group(2)}"
    m = re.fullmatch(r"Плита познания «(.+)»", ru)
    if m and (m.group(1) in LETTER or not re.search("[А-Яа-яЁё]", m.group(1))):
        return f"Tablet of Knowledge “{LETTER.get(m.group(1), m.group(1))}”"
    m = re.fullmatch(r"Ледяная буква «(.)»", ru)
    if m and m.group(1) in LETTER:
        return f"Ice Letter “{LETTER[m.group(1)]}”"
    m = re.fullmatch(r"(Клановый )?[Рр]ецепт (.+)", ru)
    if m and spell(m.group(2)):
        return f"{'Clan ' if m.group(1) else ''}Recipe: {spell(m.group(2))}"
    if spell(ru):
        return spell(ru)
    m = re.fullmatch(r"Клановое (\w+) снаряжение (.+)", ru)
    if m and m.group(1) in CLAN_GEAR_Q and m.group(2) in CLAN_GEAR_WHO:
        return f"Clan {CLAN_GEAR_Q[m.group(1)]} {CLAN_GEAR_WHO[m.group(2)]} Gear"
    m = re.fullmatch(r"(\S+) (великого )?(драконоборца-)?(\w+)", ru)
    if m and m.group(1) in GEAR_SLOT and m.group(4) in GEAR_SET:
        pre = ("Great " if m.group(2) else "") + ("Dragonslayer " if m.group(3) else "")
        return f"{pre}{GEAR_SET[m.group(4)]} {GEAR_SLOT[m.group(1)]}"
    m = re.fullmatch(r"(\S+) смерти", ru)
    if m and m.group(1) in GEAR_SLOT:
        return f"{GEAR_SLOT[m.group(1)]} of Death"
    m = re.fullmatch(r"(\w+) (\w+) щит", ru)
    if m and m.group(1) in Q_ADJ and m.group(2) in SHIELD:
        return f"{Q_ADJ[m.group(1)]} {SHIELD[m.group(2)]} Shield"
    m = re.fullmatch(r"Заготовка (\w+) (\w+) щита", ru)
    if m and m.group(1) in Q_ADJ_GEN and m.group(2) in SHIELD_GEN:
        return f"{Q_ADJ_GEN[m.group(1)]} {SHIELD_GEN[m.group(2)]} Shield Blank"
    m = re.fullmatch(r"(\w+) знак (\w+)", ru)
    if m and m.group(1) in Q_ADJ and m.group(2) in SIGN:
        return f"{Q_ADJ[m.group(1)]} Sign of {SIGN[m.group(2)]}"
    m = re.fullmatch(r"(\w+) сглаз (\w+)", ru)
    if m and m.group(1) in Q_ADJ and m.group(2) in STAT:
        return f"{Q_ADJ[m.group(1)]} Hex of {STAT[m.group(2)]}"
    m = re.fullmatch(r"(Редкий|Обычный|Простой)? ?(\w+) идол (\w+)( \[(?:\d+|⟨1⟩)\])?", ru)
    if m and m.group(2).lower() in IDOL_METAL and m.group(3) in pairs:
        pre = {"Редкий": "Rare ", "Обычный": "Common ", "Простой": "Simple ", None: ""}[m.group(1)]
        return f"{pre}{IDOL_METAL[m.group(2).lower()]} Idol of the {pairs[m.group(3)]}{m.group(4) or ''}"
    m = re.fullmatch(r"(\w+) осколок (\w+) кристалла", ru)
    if m and m.group(1) in CRYSTAL_ADJ and m.group(2) in CRYSTAL_COLOR:
        return f"{CRYSTAL_ADJ[m.group(1)]} Shard of {CRYSTAL_COLOR[m.group(2)]} Crystal"
    m = re.fullmatch(r"Грамота (.*)", ru)
    if m and m.group(1) in FACTION:
        return f"{FACTION[m.group(1)]} Charter"
    return None
SIZES = {"Большая": "Large", "Большой": "Large", "Большое": "Large", "Большие": "Large", "Малая": "Small", "Малый": "Small",
         "Малое": "Small", "Малые": "Small", "Средняя": "Medium", "Средний": "Medium", "Среднее": "Medium", "Средние": "Medium",
         "Великая": "Great", "Великий": "Great", "Великое": "Great", "Великие": "Great",
         "Мифическая": "Mythic", "Мифический": "Mythic", "Мифическое": "Mythic", "Мифические": "Mythic",
         "Легендарная": "Legendary", "Легендарный": "Legendary", "Легендарное": "Legendary", "Легендарные": "Legendary",
         "Божественная": "Divine", "Божественный": "Divine", "Божественное": "Divine", "Божественные": "Divine",
         "Эпическая": "Epic", "Эпический": "Epic", "Эпическое": "Epic", "Эпические": "Epic"}
FOOD_ADJ = {"Аппетитн": "Appetizing", "Бесподобн": "Peerless", "Вкусн": "Tasty", "Восхитительн": "Delicious",
            "Изысканн": "Exquisite", "Сытн": "Hearty", "Чудесн": "Wonderful", "Великолепн": "Magnificent"}
DISH = {"каша с мясом": "Porridge with Meat", "каша с рыбой": "Porridge with Fish", "копченая рыба": "Smoked Fish",
        "мясная запеканка": "Meat Casserole", "рыба с гарниром": "Fish with a Side Dish", "рыбная запеканка": "Fish Casserole",
        "фаршированная рыба": "Stuffed Fish", "копченое мясо": "Smoked Meat", "мясо с гарниром": "Meat with a Side Dish",
        "фаршированное мясо": "Stuffed Meat", "блинчики с мясом": "Pancakes with Meat", "блинчики с рыбой": "Pancakes with Fish",
        "мясные биточки": "Meat Patties", "мясные рулетики": "Meat Rolls", "рыбные биточки": "Fish Patties",
        "рыбные рулетики": "Fish Rolls", "бутерброд с мясом": "Meat Sandwich", "бутерброд с рыбой": "Fish Sandwich",
        "кусочек мяса": "Piece of Meat", "кусочек рыбы": "Piece of Fish", "мясной пирог": "Meat Pie", "мясной салат": "Meat Salad",
        "мясной суп": "Meat Soup", "мясной шашлык": "Meat Shashlik", "рыбный пирог": "Fish Pie", "рыбный салат": "Fish Salad",
        "рыбный суп": "Fish Soup", "рыбный шашлык": "Fish Shashlik", "торт «⟨1⟩»": "Cake “⟨1⟩”",
        "мясная котлета": "Meat Cutlet", "мясная похлебка": "Meat Chowder", "рыбная котлета": "Fish Cutlet",
        "рыбная похлебка": "Fish Chowder", "бутерброд с паштетом": "Pâté Sandwich", "острый чили": "Spicy Chili",
        "рыбный стейк": "Fish Steak", "мясные рёбрышки": "Meat Ribs", "жареный стейк": "Fried Steak",
        "салат-микс": "Mixed Salad", "стейк под соусом": "Steak with Sauce", "стейк с кровью": "Rare Steak"}
RUNE_SIZE = {"Большая": "Large", "Малая": "Small", "Средняя": "Medium", "Великая": "Great", "Крошечная": "Tiny"}
RUNE_STONE = {"бирюзовая": "Turquoise", "лазуритовая": "Lapis", "малахитовая": "Malachite", "ониксовая": "Onyx",
              "родонитовая": "Rhodonite", "янтарная": "Amber"}
RUNE = {"Арг": "Arg", "Бер": "Ber", "Деур": "Deur", "Зод": "Zod", "Рат": "Rat", "Эрд": "Erd"}
MOD_SLOT = {"кирасы": "Cuirass", "наплечников": "Pauldron", "наруча": "Bracer", "оружия": "Weapon", "перчатки": "Glove",
            "поножей": "Greaves", "пояса": "Belt", "сапог": "Boots", "шлема": "Helmet", "амулета": "Amulet", "кольца": "Ring",
            "серьги": "Earring", "щита": "Shield"}
MOD_ADJ = {"": "", "Чудотворный ": "Miraculous ", "Безвредный ": "Harmless ", "Надежный ": "Reliable ", "Простой ": "Simple ", "Улучшенный ": "Improved "}
PLURAL_STEM = {}


def stem(s):
    """Rough case-insensitive stem of a Russian phrase, so dative and genitive plurals meet."""
    return " ".join(w[:max(3, len(w) - 3)] for w in re.split(r"[ -]+", s.lower().replace("ё", "е")))


def main():
    no = sys.argv[1].zfill(4)
    pairs = known_pairs()
    gl = Path(__file__).resolve().parent / "glossary.json"
    if gl.exists():   # names (often in the right grammatical case) — lowest priority
        for k, v in json.loads(gl.read_text(encoding="utf-8")).items():
            pairs.setdefault(k, v)
    for k, v in pairs.items():
        a = re.fullmatch(r"Кольцо «(.+)»\s*", k)
        bq = re.search(r"“(.+)”", v)
        if a and bq:
            RING_NAMES[a.group(1)] = bq.group(1)
    for k, v in pairs.items():
        m = re.fullmatch(r'Получить характеристику "Репутация (.*)" больше чем ⟨1⟩', k)
        n = re.fullmatch(r'Get the stat "(.*) reputation" above ⟨1⟩', v)
        if m and n:
            FACTION[m.group(1)] = n.group(1)
    plural = {k[len("Кровавая баня для "):]: v[len("Bloodbath for "):] for k, v in pairs.items()
              if k.startswith("Кровавая баня для ")}
    for k, v in plural.items():
        PLURAL_STEM.setdefault(stem(k), v)
    for k, v in pairs.items():
        for pre, ep in (("Некуда прятать трупы ", "Nowhere Left to Hide the Bodies of "),
                        ("Опытный охотник на ", "Experienced Hunter of "), ("По локоть в крови ", "Elbow-Deep in the Blood of "),
                        ("Хана всем ", "Curtains for All ")):
            if k.startswith(pre) and v.startswith(ep):
                PLURAL_STEM.setdefault(stem(k[len(pre):].rstrip("! ")), v[len(ep):].rstrip("! "))
    pe = W / "plural_extra.json"
    if pe.exists():
        for k, v in json.loads(pe.read_text(encoding="utf-8")).items():
            PLURAL_STEM.setdefault(stem(k), v)
    if gl.exists():   # glossary plurals last (only values that look plural)
        for k, v in json.loads(gl.read_text(encoding="utf-8")).items():
            if v.endswith("s") and stem(k) not in PLURAL_STEM:
                PLURAL_STEM[stem(k)] = v
    batch = rows(W / f"batch_{no}.txt")
    out = {}
    for n, ru in batch.items():
        en = fill(ru, plural, pairs)
        if en:
            out[n] = en
    (W / f"batch_{no}.auto.json").write_text(json.dumps(out, ensure_ascii=False, indent=0), encoding="utf-8")
    left = [f"{n}| {batch[n]}" for n in batch if n not in out]
    print(f"auto-filled {len(out)} of {len(batch)}; by hand:")
    print("\n".join(left))


if __name__ == "__main__":
    main()
