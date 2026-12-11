import sys,re,json
# usage: lst.py viewfile keys extra.json  -> prints k|text ; extra = list of [ru,en] applied first
subs=[('<I>Внутри мешочка вы обнаружите <STRONG>один из</STRONG> предметов из списка: </I>','<I>Inside the pouch you will find <STRONG>one of</STRONG> the items from the list: </I>'),
('<I>Открыв коробку, вы обнаружите один из предметов:</I>','<I>On opening the box, you will find one of the items:</I>'),
('<I>Открыв шкатулку, вы обнаружите:</I>','<I>On opening the casket, you will find:</I>'),
('<b><i>Внутри сундука вы обнаружите:</i></b>','<b><i>Inside the chest you will find:</i></b>'),
('<b>Предмет не имеет срока жизни!</b>','<b>The item has no lifetime limit!</b>'),
('После открытия вы обнаружите в Рюкзаке:','After opening, you will find in your Backpack:'),
('А также боеприпасы, вид которых напрямую зависит от времени года!','And also ammunition whose type depends directly on the season!'),
('А также награды, вид которых напрямую зависит от времени года!','And also rewards whose type depends directly on the season!'),
('Поспешите открыть сундук, ведь его срок жизни - 3 дня!','Hurry to open the chest, because its lifetime is 3 days!'),
('Поспешите открыть коробку, её срок жизни - 24 часа!','Hurry to open the box, its lifetime is 24 hours!'),('Поспешите открыть сундук, ведь его срок жизни - 24 часа!','Hurry to open the chest, because its lifetime is 24 hours!'),('<br>Лето:','<br>Summer:'),('<br>Осень:','<br>Autumn:'),('<br>Зима:','<br>Winter:'),('<br>Весна:','<br>Spring:')]
keys=set()
for p in sys.argv[2].split(','):
    if '-' in p: a,b=p.split('-'); keys|=set(range(int(a),int(b)+1))
    else: keys.add(int(p))
extra=json.load(open(sys.argv[3])) if len(sys.argv)>3 else []
D={'дня':'days','дней':'days','день':'day','часа':'hours','часов':'hours'}
for line in open(sys.argv[1]):
    if '|' not in line: continue
    k,t=line.rstrip('\n').split('|',1)
    if int(re.split('[-,]',k)[0]) not in keys: continue
    for a,b in extra+subs: t=t.replace(a,b)
    t=re.sub(r'<b>х(\d)',r'<b>x\1',t)
    t=re.sub(r'\(для (\d+-\d+) уровней\)',r'(for levels \1)',t)
    t=re.sub(r'<b>Срок жизни (сундука|шкатулки|коробки) — (\d+) (\w+)\.</b>',lambda m:'<b>%s lifetime: %s %s.</b>'%({'сундука':'Chest','шкатулки':'Casket','коробки':'Box'}[m[1]],m[2],D.get(m[3],m[3])),t)
    t=re.sub(r'(?<![\d.])1 ?шт\.','1 pc.',t); t=re.sub(r'(\d)шт\.',r'\1 pcs.',t); t=t.replace(' шт.',' pcs.')
    if re.search('[А-Яа-яЁё]',t): sys.stderr.write('LEFT '+k+': '+re.sub('[^А-Яа-яЁё ]','',t)[:200]+'\n')
    print(f'{k}|{t}')
