# shared phrase table for phr.py; batch pair files do: from common import *  (run with cwd = w)
SHARP = {"добротной":"fine","знаменитой":"famous","легендарной":"legendary","мастерской":"masterful","безграничной":"limitless","грубой":"crude","именной":"personal","адамантовой":"adamantine"}
CP = [
 ("<br><b>Можно дарить игрокам других серверов и фракций.</b>", "<br><b>Can be given to players of other servers and factions.</b>"),
 ("<b>Можно дарить игрокам других фракций.</b>", "<b>Can be given to players of other factions.</b>"),
 ("Можно дарить игрокам других фракций.", "Can be given to players of other factions."),
 ("<b>Такой подарок дарится целому клану и отображается в окне информации о клане!</b>", "<b>This gift is given to an entire clan and is displayed in the clan information window!</b>"),
 ("<b>Такой подарок можно приобрести только во время особых акций в Премиум-магазине!</b>", "<b>This gift can be bought only during special promotions in the Premium Shop!</b>"),
 ("<b>Такой подарок можно приобрести только на Большой бранендальской ярмарке!</b>", "<b>This gift can be bought only at the Great Branendal Fair!</b>"),
 ("<b>Такой подарок можно вручать исключительно членам своего клана!</b>", "<b>This gift can be presented only to members of your own clan!</b>"),
 ("<b>Такой подарок могут дарить только Жрецы любви!</b>", "<b>Only Priests of Love can give this gift!</b>"),
 ("<b>Такой подарок могут дарить только представители Инквизиции!</b>", "<b>Only representatives of the Inquisition can give this gift!</b>"),
 ("<b>Такую награду может вручить только Глава клана и исключительно членам своего клана!</b>", "<b>Only the Clan Head can present such an award, and only to members of their own clan!</b>"),
 ("<b>Можно приобрести за Щиты почета!</b>", "<b>Can be bought for Shields of Honor!</b>"),
 ("Анимированный подарок!", "Animated gift!"),
 ("Открыв сундук, вы обнаружите", "On opening the chest, you will find"),
 ("Открыв ларец, вы обнаружите", "On opening the casket, you will find"),
 ("Внутри сундука вы обнаружите", "Inside the chest you will find"),
 ("Внутри шкатулки вы обнаружите", "Inside the casket you will find"),
 ("Внутри ларца вы найдете", "Inside the casket you will find"),
 ("После открытия вы обнаружите в Рюкзаке", "After opening it, you will find in your Backpack"),
 ("Срок жизни предмета", "Item lifetime"),
 ("Срок жизни", "Lifetime"),
 ("Срок действия", "Duration"),
 ("Для покупки предмета необходимо иметь", "To buy the item you need"),
 ("Подробнее", "More"),
]
CRX = [
 (r"<b>(один|два|три|четыре|пять|шесть|семь) раза? в неделю</b>", lambda m: "<b>" + {"один":"once","два":"twice","три":"three times","четыре":"four times","пять":"five times","шесть":"six times","семь":"seven times"}[m[1]] + " a week</b>"),
 (r"Предмет (уже )?заточен ([А-Яа-яЁё]+) заточкой!", lambda m: "The item is " + ("already " if m[1] else "") + "sharpened with a" + ("n " if SHARP[m[2].lower()][0] in "aeiou" else " ") + SHARP[m[2].lower()] + " sharpening!"),
 (r"(⟨\d⟩) (дней|дня|день)\b", r"\1 days"),
 (r"(⟨\d⟩) (часов|часа|час)\b", r"\1 hours"),
 (r"(\d+|⟨\d⟩) маны\b", r"\1 mana"),
 (r"(\d+) ?шт\b\.?", lambda m: m.group(1) + (" pc." if m.group(1) == "1" else " pcs.")),
 (r"(\d+) дн(ей|я|ь)\b", lambda m: m.group(1) + (" day" if m.group(1) == "1" else " days")),
 (r"(\d+) час(а|ов)?\b", lambda m: m.group(1) + (" hour" if m.group(1) == "1" else " hours")),
 (r"(\d+) минут(ы|а)?\b", lambda m: m.group(1) + (" minute" if m.group(1) == "1" else " minutes")),
]

import json, os, runpy
_ACC = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'acc.json')
def build(own):
    """own pairs + all earlier saved pairs, longest Russian first, then CP."""
    acc = json.load(open(_ACC, encoding='utf-8')) if os.path.exists(_ACC) else []
    d = dict(acc); d.update(dict(own))
    return sorted(d.items(), key=lambda p: -len(p[0])) + CP
def save(own):
    acc = json.load(open(_ACC, encoding='utf-8')) if os.path.exists(_ACC) else []
    d = dict(acc); d.update(dict(own))
    json.dump(list(d.items()), open(_ACC, 'w', encoding='utf-8'), ensure_ascii=False)

# phantom idols (use: P = build(OWN + PHL); RX = PHRX + CRX)
PH = {'Гарпины':'Harpina','Глезгида':'Glezgid','Кабана':'Boar','Людоеда':'Man-Eater','Поганочника':'Toadstooler','Рыкара':'Rykar','Скельта':'Skelt','Воровки':'Thief','Гиблороса':'Gibloros','Головореза':'Cutthroat','Грызла':'Gryzl','Звергуна':'Zvergun','Зомби':'Zombie','Мародера':'Marauder','Разбойника':'Bandit','Стража':'Guardian','Убийцы':'Assassin','Хиссы':'Hissa','Кратча':'Kratch','Рогача':'Hornback','Креуса':'Chrevus','Чревуса':'Chrevus','Зверга':'Zverg','Хрока':'Khrok','Живоглота':'Gulper'}
KIND = {'Могучего':'Mighty ','Стойкого':'Steadfast ','Могучий':'Mighty ','Стойкий':'Steadfast ','Легендарного':'Legendary ','Легендарный':'Legendary ','Агрессивного':'Aggressive ','Агрессивный':'Aggressive '}
PHL = [
 (". Фантом будет самоотверженно сражаться на стороне призвавшего, но исчезнет, как только бой будет завершен.", " Phantom. The Phantom will fight selflessly on the side of the one who summoned it, but will vanish as soon as the battle is over."),
 (" Также этот идол можно приобрести в магазине \"Под дубом\".", " This idol can also be bought in the “Under the Oak” shop."),
 (" может быть призван только во время боя, для этого требуется ", " Phantom can be summoned only during battle; this requires "),
 (" может быть призван только во время боя. Для призвания требуется ", " Phantom can be summoned only during battle. Summoning requires "),
]
PHRX = [(r"(Особенно сильный|Наиболее могущественный|Простой|Сильный) колдовской идол, служащий для призвания из иной реальности (\S+ )?фантома (\S+?) Phantom\.", lambda m: {"Особенно сильный":"An especially strong","Наиболее могущественный":"The most powerful","Простой":"A simple","Сильный":"A strong"}[m[1]] + " sorcerous idol, serving to summon from another reality the " + (KIND[m[2].strip()] if m[2] else "") + PH[m[3]] + " Phantom."),
      (r"<b>(\S+ )?[Фф]антом (\S+) Phantom", lambda m: "<b>The " + (KIND[m[1].strip()] if m[1] else "") + PH[m[2]] + " Phantom"),
      (r" Приобрести такого идола могут только заслуженные воины, имеющие более (\d+) репутации Приморского фронта\.", r" Only distinguished warriors with more than \1 Seaside Front reputation can buy such an idol."),
      (r"Позволяет однократно призвать в бой (неистового|необычайно сильного|несокрушимого|неуловимого|сильного) (\S+ )?[Фф]антома (\S+?) Phantom\.", lambda m: "Allows you to summon into battle, once, the " + {"неистового":"frenzied","необычайно сильного":"extraordinarily strong","несокрушимого":"indestructible","неуловимого":"elusive","сильного":"strong"}[m[1]] + " " + (KIND[m[2].strip()] if m[2] else "") + PH[m[3]] + " Phantom."),
      (r"requires до ", "requires up to ")]

# --- clan recipes (Mage Tower) ---
import re as _re
_RADJ = {"Простой": "A simple", "Редкий": "A rare", "Обычный": "An ordinary", "Уникальный": "A unique", "Особый": "A special", "Ценный": "A valuable", "Древний": "An ancient", "Легендарный": "A legendary", "Эпический": "An epic"}
CLANRX = [(r"(" + "|".join(_RADJ) + r") клановый рецепт, позволяющий исследовать и использовать \{0\}\.<br>Доступен для изучения, если <b>вы состоите в клане</b>, и у вашего клана имеется клановое здание <b>Башня мага (\d)-го уровня</b> и выше\. Изученный рецепт вы найдете в клановой Башне мага\.<br><b>Такой рецепт можно получить(, собрав коллекцию «Сакральное знание клана»,)? из \{1\}\.</b>",
           lambda m: _RADJ[m[1]] + " clan recipe that allows you to research and use {0}.<br>Available to learn if <b>you are in a clan</b> and your clan has the clan building <b>Mage Tower of level " + m[2] + "</b> or higher. You will find the learned recipe in the clan Mage Tower.<br><b>Such a recipe can be obtained" + (" by completing the “Sacral Knowledge of the Clan” collection," if m[3] else "") + " from {1}.</b>")]
CRX = CLANRX + CRX

# --- Arkon "bright gift" upgrade texts ---
_R = r'<font color ="red">'
GIFTRX = [(_re.escape(a), b.replace('\\', '\\\\')) for a, b in [
  ("<br><b>Базовый эффект:</b>", "<br><b>Base effect:</b>"),
  ("<br><b>Улучшения:</b>", "<br><b>Upgrades:</b>"),
  ("<br><b>На персонаже может быть только 1 такой эффект одновременно.</b>", "<br><b>The character can have only 1 such effect at a time.</b>"),
  (" Шанс срабатывания эффекта увеличен до</font>", " Effect trigger chance increased to</font>"),
  ("Восстановления здоровье повышено до ", "Health restoration increased to "),
  ("Вероятность критического удара выросла до ", "Critical strike probability increased to "),
  ("Шанс критического удара вырос до ", "Critical strike chance increased to "),
  (" Дополнительно эффект критического удара накладывается на одного случайного союзника", " Additionally, the critical strike effect is applied to one random ally"),
  (" Дополнительно эффект накладывается на одного случайного союзника", " Additionally, the effect is applied to one random ally"),
]] + [
  (r"<b>Пауза между эффектами — (\d+) секунд\.</b>", r"<b>Pause between effects — \1 seconds.</b>"),
  (r"<br>С шансом <b>(\d+%)</b>, не более <b>(\d+)</b> раз за бой накладывает на владельца эффект, ", r"<br>With a <b>\1</b> chance, no more than <b>\2</b> times per battle, applies to the owner an effect "),
  (r"отражающий <b>(\d+%) физического урона</b> обратно в противника в течение <b>(\d+)</b> ходов\.", r"that reflects <b>\1 of physical damage</b> back at the opponent for <b>\2</b> turns."),
  (r"который (?:с вероятностью|with a) <b>(\d+%)</b> делает последующий удар <b>критическим</b>, а также на <b>(\d+%)</b> увеличивает силу удара\.", r"that with a <b>\1</b> probability makes the next strike <b>critical</b> and also increases strike power by <b>\2</b>."),
  (r" Число срабатываний эффекта повышено до" + _R + r" (\d+)</font> за бой", r" Number of effect triggers increased to" + _R + r" \1</font> per battle"),
  (r"Отражение (?:увеличено|повышено) до", "Reflection increased to"),
  (r"Отражение длится" + _R + r" (\d+)</font> хода", r"Reflection lasts" + _R + r" \1</font> turns"),
  (r"Шанс критического удара длится" + _R + r" (\d+)</font> хода", r"The critical strike chance lasts" + _R + r" \1</font> turns"),
  (r"Носитель дара при срабатывании эффекта дополнительно восстанавливает " + _R + r"(\d+%)</font> от максимального здоровья в бою", r"When the effect triggers, the bearer of the gift additionally restores " + _R + r"\1</font> of maximum health in battle"),
  (r"Удар усиливается на", "Strike power increased by"),
]
CRX = GIFTRX + CRX
GINTRO = [
 ("Светлый дар именитого военачальника арконов. Генерал Гродт не раз закрывал собой соратников  в битвах с Пожирателями, но при этом на нём не оставалось ни единой царапины. Его дар защитит вас от вражеских атак.", "The bright gift of a renowned Arkon commander. General Grodt shielded his comrades with his own body more than once in battles with the Devourers, yet was never left with a single scratch. His gift will protect you from enemy attacks."),
 ("Светлый дар легендарного арконского изобретателя. Отвергнув мирские искушения, Эмерто посвятил всю свою жизнь познанию тайн природы. Его дар удивительным образом усилит ваши удары.", "The bright gift of a legendary Arkon inventor. Rejecting worldly temptations, Emerto devoted his whole life to learning the secrets of nature. His gift will amazingly strengthen your strikes."),
 ("Светлый дар шамана из далёких земель. Говорят, Йото был вскормлен клыкарами, спал на снегу и исцелял прикосновением. Его дар наделит вас богатырским здоровьем закалённого уроженца Севера.", "The bright gift of a shaman from distant lands. They say Yoto was raised by fangars, slept on the snow and healed with a touch. His gift will grant you the mighty health of a hardened native of the North."),
]
GIFTRX2 = [
  (r"<br>С шансом <b>(\d+%)</b>, не более <b>(\d+)</b> раз за бой на <b>(\d+)</b> хода накладывает на владельца эффект, каждый ход восстанавливающий по <b>(\d+%) от максимального здоровья</b>\.", r"<br>With a <b>\1</b> chance, no more than <b>\2</b> times per battle, applies to the owner for <b>\3</b> turns an effect that restores <b>\4 of maximum health</b> every turn."),
  (r"Дополнительно Сила владельца дара на " + _R + r"(\d+)</font> хода повышается на " + _R + r"(\d+%)</font>", r"Additionally, the gift bearer's Strength is increased by " + _R + r"\2</font> for " + _R + r"\1</font> turns"),
  (r"Здоровье восстанавливается на протяжении " + _R + r" (\d+)</font> ходов", r"Health is restored over" + _R + r" \1</font> turns"),
  (r"Сила владельца дара дополнительно увеличивается на " + _R + r"(\d+)</font> ходов", r"The gift bearer's Strength bonus additionally lasts " + _R + r"\1</font> turns"),
  (r" Восстановление здоровья повышено до", " Health restoration increased to"),
  (r"Восстановление здоровья продолжается " + _R + r" (\d+)</font> хода", r"Health restoration lasts" + _R + r" \1</font> turns"),
  (r" Эффект восстановления здоровья также накладывается на одного случайного союзника", " The health restoration effect is also applied to one random ally"),
]
CRX = GIFTRX2 + CRX

# Companion set items: "Увеличивает здоровье X на N ... Собрав N вещи из COLOR комплекта ..."
_CN = {"Алисии":"Alisia","Алисия":"Alisia","Анфисы":"Anfisa","Анфиса":"Anfisa","Арианы":"Ariana","Ариана":"Ariana","Илеи":"Ileya","Илея":"Ileya","Каара":"Kaar","Каар":"Kaar","Князя":"the Prince","Князь":"the Prince","Ксаны":"Ksana","Ксана":"Ksana","Лисхет":"Liskhet","Миго-ри":"Migo-ri","Уны":"Una","Уна":"Una"}
_CS = {"магическую силу тьмы":"dark magic power","магической силы тьмы":"dark magic power","магическую силу льда":"ice magic power","магической силы льда":"ice magic power","магическую силу света":"light magic power","магической силы света":"light magic power","магическую силу огня":"fire magic power","магической силы огня":"fire magic power","магическую силу кислоты":"acid magic power","магической силы кислоты":"acid magic power","стойкость":"fortitude","стойкости":"fortitude"}
_CC = {"зеленого":"green","красного":"red","синего":"blue","фиолетового":"purple"}
_CN.update({v:v for v in list(_CN.values()) if not v.startswith("the ")})
_CS.update({"защиту, ловкость и неистовство":"defense, agility and frenzy","здоровье":"health","силу":"strength","сопротивление магии":"magic resistance"})
def _comp(m):
    g = m.groups(); n1 = _CN[g[1]]; n2 = _CN[g[10]]
    poss = (n1 + "'s") if not n1.startswith("the ") else "the Prince's"
    N2 = n2[0].upper() + n2[1:]
    return ("Increases <b>" + poss + "</b> <b>" + _CS[g[0]] + "</b> by <b>" + g[2] + "</b>, <b>" + _CS[g[3]] + "</b> by <b>" + g[4] + "</b>, and <b>" + _CS[g[5]] + "</b> by " + __import__("re").search(r"на (<b ?>?)" + __import__("re").escape(g[6]) + "</b><br>", m.group(0)).group(1) + g[6] + "</b><br><b>Item lifetime - " + g[7] + " days.</b><br>By collecting " + g[8] + " items of the " + _CC[g[9]] + " set, <b>" + N2 + "</b> will receive a bonus <b>" + g[11] + "</b> <b>" + _CS[g[12]] + "</b> and <b>" + g[13] + "</b><b> magic resistance</b>" + g[14])
_X = r"([^<]+)"
COMPRX = [(r"Увеличивает <b>(здоровье|силу)</b> <b>(" + "|".join(_CN) + r")</b> (?:на|н6) <b>" + _X + r"</b>, <b>(сопротивление магии|здоровье)</b> на <b>" + _X + r"</b>, а так же <b>(" + "|".join(_CS) + r")</b> на <b ?>?" + r"([^<>]+)" + r"</b><br><b>Время жизни предмета - " + _X + r" (?:дней|days)\.</b><br>Собрав " + _X + r" вещи из (" + "|".join(_CC) + r") комплекта <b>(" + "|".join(_CN) + r")</b> получит бонусные <b>" + _X + r"</b> <b>(" + "|".join(_CS) + r")</b> и <b>" + _X + r"</b><b>сопротивления магии</b>([.>]*)", _comp)]
CRX = COMPRX + CRX
def _comp2(m):
    g = m.groups(); n1 = _CN[g[0]]; n2 = _CN[g[10]]
    poss = (n1 + "'s") if not n1.startswith("the ") else "the Prince's"
    N1 = n1[0].upper() + n1[1:]; N2 = n2[0].upper() + n2[1:]
    return ("Increases <b>" + poss + "</b> <b>initiative</b> by <b>" + g[1] + "</b> and <b>" + _CS[g[2]] + "</b>" + g[3] + "by <b>" + g[4] + "</b>." + g[5] + "Also, <b>" + N1 + "</b> receives <b>" + g[6] + "% more experience and heroism</b> after each duel.<br><b>Item lifetime - " + g[7] + " days.</b>\\r\\n<br>By collecting " + g[8] + " items of the " + _CC[g[9]] + " set, <b>" + N2 + "</b> will receive a bonus <b>" + g[11] + "</b> <b>" + _CS[g[12]] + "</b> and <b>" + g[13] + "</b><b> magic resistance</b>" + g[14])
COMPRX2 = [(r"Увеличивает <b>инициативу</b> <b>(" + "|".join(_CN) + r")</b> на <b>" + _X + r"</b> и <b>(" + "|".join(_CS) + r")</b>(\s+)на <b>" + _X + r"</b>\.(\s+)Также <b>(?:она|он)</b> получает <b>на " + _X + r"% больше опыта и героизма</b> после каждого поединка\.<br><b>Время жизни предмета - " + _X + r" (?:дней|days)\.</b>\\r\\n<br>Собрав " + _X + r" вещи из (" + "|".join(_CC) + r") комплекта <b>(" + "|".join(_CN) + r")</b> получит бонусные <b>" + _X + r"</b> <b>(" + "|".join(_CS) + r")</b> и <b>" + _X + r"</b><b>сопротивления магии</b>(\.*)", _comp2)]
CRX = COMPRX2 + CRX
