"""Recipe texts ("Для изготовления 1 X вам потребуется: ...") -> English t-file lines.
    python helpers/rec.py /path/vN.txt > tNr.txt
Lines it can't fully translate go to stderr with the leftover Russian; translate those by hand."""
import re, sys
sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")

PROF = {"Кузнеца": "Blacksmith", "Зельевара": "Potion Brewer", "Знаковеда": "Sign Reader",
        "Заклинателя": "Spellcaster", "Демонолога": "Demonologist", "демонолога": "Demonologist", "Ремесленника": "Craftsman", "Ювелира": "Jeweler",
        "Кожевника": "Leatherworker", "Портного": "Tailor", "Алхимика": "Alchemist",
        "Рудокопа": "Miner", "Травника": "Herbalist", "Рыбака": "Fisherman", "Повара": "Cook"}
REP = {"Радвея": "Radvey", "Осквернителя тотемов": "Totem Desecrator", "Храма луны": "Temple of the Moon",
       "охотника за древностями": "Antiquities Hunter"}

def pcs(n):
    return f"{n} pc." if n == "1" else f"{n} pcs."

EV = '"evil" '

def lv(s):
    return f"level {s}" if "-" not in s else f"levels {s}"

R = [
    (r"Для изготовления (\d+) (\{0\}) вам потребуется:", r"To make \1 \2 you will need:"),
    (r"Для изготовления 1 банки (\{0\}) вам потребуется:", r"To make 1 jar of \1 you will need:"),
    (r"Для изготовления 1 шт\. (\{0\}) вам потребуется:", r"To make 1 pc. of \1 you will need:"),
    (r"Для изготовления (\d+) шт\. (\{0\}) вам потребуется:", r"To make \1 pcs. of \2 you will need:"),
    (r"- (\{\d+\}) (\d+) шт\.? и (\{\d+\}) (\d+) шт\.", lambda m: f"- {m[1]} {pcs(m[2])} and {m[3]} {pcs(m[4])}"),
    (r"- (\{\d+\}) (\d+) шт\.", lambda m: f"- {m[1]} {pcs(m[2])}"),
    (r"- (\{\d+\}) (\d+) шт\b", lambda m: f"- {m[1]} {pcs(m[2])}"),
    (r"Для изучения рецепта необходимо <b>(\d+) мудрости</b> и ", r"To learn the recipe you need <b>\1 wisdom</b> and "),
    (r"Для изучения рецепта необходимо ", "To learn the recipe you need "),
    (r"Для изучения рецепта необходима <b>профессия (\w+)</b>\.", lambda m: f"To learn the recipe you need the <b>{PROF[m[1]]} profession</b>."),
    (r'Для изучения рецепта необходима <b>профессия <a ([^>]*)>(\w+)</a></b>\.', lambda m: f'To learn the recipe you need the <b><a {m[1]}>{PROF[m[2].strip()]}</a> profession</b>.'),
    (r"<b>(\d+) мастерства (\w+)\.</b>", lambda m: f"<b>{m[1]} {PROF[m[2].strip()]} mastery.</b>"),
    (r"<b>(\d+) мастерства (\w+)</b>", lambda m: f"<b>{m[1]} {PROF[m[2].strip()]} mastery</b>"),
    (r'<b>(\d+) мастерства <a ([^>]*)>(\w+)</a></b>', lambda m: f'<b>{m[1]} <a {m[2]}>{PROF[m[3]]}</a> mastery</b>'),
    (r'Такой рецепт(?: можно)?, с некоторым шансом, получить, ?убивая (\\?"злых\\?" )?чудовищ (\d+(?:-\d+)?) и выше уровней, или же приобрести на Аукционе\.',
     lambda m: f"This recipe can, with some chance, be obtained by killing {EV if m[1] else ''}monsters of level {m[2]} and above, or bought at the Auction."),
    (r'Такой рецепт(?: можно)?, с некоторым шансом, получить, ?убивая (\\?"злых\\?" )?чудовищ (\d+(?:-\d+)?) уровней, или же приобрести на Аукционе\.',
     lambda m: f"This recipe can, with some chance, be obtained by killing {EV if m[1] else ''}monsters of {lv(m[2])}, or bought at the Auction."),
    (r"Уникальный ветхий рецепт требует меньше ресурсов и времени, чем обычный!",
     "A unique tattered recipe requires fewer resources and less time than a regular one!"),
    (r"Такой рецепт можно приобрести на Перекрестке в Башне Таинств\.",
     "This recipe can be bought at the Crossroads in the Tower of Mysteries."),
    (r"Такой рецепт можно приобрести в магазине у Археолога в Пригороде Бранендаля\.",
     "This recipe can be bought in the Archaeologist's shop in the Branendal Outskirts."),
    (r"Такой рецепт можно приобрести в магазине (\{\d+\}) в Лазурной заводи или в (\{\d+\}) на Перекрестке\.",
     r"This recipe can be bought in the shop of \1 in the Azure Backwater or from \2 at the Crossroads."),
    (r"Для покупки необходимо иметь <b>(\d+) репутации (\w+)</b>\.", lambda m: f"To buy it you need <b>{m[1]} {REP[m[2].strip()]} reputation</b>."),
    (r"Для покупки рецепта необходимо <b>(\d+) репутации ([\w ]+?)</b>\.", lambda m: f"To buy the recipe you need <b>{m[1]} {REP[m[2].strip()]} reputation</b>."),
    (r"Для покупки предмета (?:необходимо иметь|требуется) <b>(\d+)</b> репутации <b>([\w ]+?)</b>\.",
     lambda m: f"To buy the item you need <b>{m[1]}</b> <b>{REP[m[2].strip()]}</b> reputation."),
 (r"Такой рецепт можно получить при ловле рыбы или за особые задания у (\{\d+\}) в Лазурной заводи\.",
     r"This recipe can be obtained while fishing or for special tasks from \1 in the Azure Backwater."),
    (r"Для превращения заготовки в (\{0\}) потребуются следующие ресурсы:", r"To turn the blank into \1, the following resources are required:"),
    (r"Для превращения заготовки в (\{0\}) вам понадобятся следующие ингредиенты:", r"To turn the blank into \1, you will need the following ingredients:"),
    (r"Для превращения заготовки в (\{0\}) закалите её в пламени следующих малых драконов:", r"To turn the blank into \1, temper it in the flames of the following small dragons:"),
    (r"• (\{\d+\}) (\d+) шт\.", lambda m: f"• {m[1]} {pcs(m[2])}"),
    (r"Изготовленный предмет будет непередаваемым!", "The crafted item will be non-transferable!"),
    (r"репутации <b>«Своего человека в Харадане»</b>", "<b>“Insider”</b> reputation"),
    (r"Для покупки предмета необходимо иметь <b>(\d+) суммарной репутации</b>", r"To buy the item you need <b>\1 total reputation</b>"),
    (r"Для покупки предмета необходимо иметь <b>(\d+)</b> <b>“Insider”</b>", r"To buy the item you need <b>\1</b> <b>“Insider”</b>"),
    (r"Для того, чтобы изготовить ?(\{0\}),? вам потребуется:", r"To make \1, you will need:"),
    (r"Для того, чтобы изготовить ?(\{0\}),? вам понадобятся следующие ингр[еи]диенты:", r"To make \1, you will need the following ingredients:"),
    (r"-(\{\d+\}) (\d+) шт\.", lambda m: f"-{m[1]} {pcs(m[2])}"),
    (r"<b>(\d+) мудрости</b> и <b>профессия (\w+)</b>", lambda m: f"<b>{m[1]} wisdom</b> and the <b>{PROF[m[2]]} profession</b>"),
    (r", а также (\d+) репутации ([\w ]+?)\.", lambda m: f", as well as {m[1]} {REP[m[2].strip()]} reputation."),
    (r"Вышел из употребления!", "No longer in use!"),
    (r"and <b>профессия (\w+)</b>", lambda m: f"and the <b>{PROF[m[1]]} profession</b>"),
    (r"<b>Выучите рецепт, нажав на него из Рюкзака!</b>", "<b>Learn the recipe by clicking it in your Backpack!</b>"),
    (r'Этот рецепт (?:откроет )?необходим для производства <b><a ([^>]*)>(\w+)</a></b>!', lambda m: f'This recipe unlocks production for the <b><a {m[1]}>{PROFD[m[2]]}</a></b>!'),
]
PROFD = {"Знаковеду": "Sign Reader", "Зельевару": "Potion Brewer", "Кузнецу": "Blacksmith", "Заклинателю": "Spellcaster",
         "Демонологу": "Demonologist", "Ремесленнику": "Craftsman"}

for line in open(sys.argv[1], encoding="utf-8").read().split("\n")[1:]:
    if "|" not in line:
        continue
    k, t = line.split("|", 1)
    if not t.startswith(("Для изготовления", "Для превращения заготовки", "Для того, чтобы изготовить")):
        continue
    for pat, rep in R:
        t = re.sub(pat, rep, t)
    if re.search("[А-Яа-яЁё]", t):
        print(f"{k}|{t}", file=sys.stderr)
    else:
        print(f"{k}|{t}")
