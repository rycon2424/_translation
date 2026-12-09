"""Turn view.py templates into English by phrase replacement (for count/list lines).
    python3 auto_simple.py N  -> prints tr.py lines; lines still holding Cyrillic are printed to stderr."""
import re, subprocess, sys
from pathlib import Path
R = [
 ("<b>Новые образы в «Образы» в «Премиуме»:</b>", "<b>New looks in “Looks” in “Premium”:</b>"),
 ("<i>*в разработке</i>", "<i>*in development</i>"),
 ("<b>Дополнительные награды в разработке!</b>", "<b>Additional rewards in development!</b>"),
 ("<b>Заготовки редких доспехов.</b>", "<b>Rare armor blanks.</b>"),
 ("<b>Доступ к новым благословениям у {1}, которого можно найти возле {2} в Квартале ветров.</b>",
  "<b>Access to new blessings from {1}, who can be found near {2} in the Quarter of Winds.</b>"),
 ("В зависимости от уровня:", "Depending on level:"),
 ("<b>Об остальных наградах известно только самим членам этого тайного ордена.</b>", "<b>Only the members of this secret order themselves know about the other rewards.</b>"),
 (" или ", " or "),
]
out = subprocess.run([sys.executable, str(Path(__file__).resolve().parent / "view.py"), sys.argv[1]], capture_output=True, text=True).stdout.split("\n")[1:]
for line in out:
    if "|" not in line: continue
    k, t = line.split("|", 1)
    for a, b in R: t = t.replace(a, b)
    t = re.sub(r"(\d+|⟨\d⟩)( ?)шт(\.?)", lambda m: m.group(1) + m.group(2) + ("pc" if m.group(1) == "1" else "pcs") + m.group(3), t)
    if re.search("[А-Яа-яЁё]", t):
        print(f"{k}|{t}", file=sys.stderr)
    else:
        print(f"{k}|{t}")
