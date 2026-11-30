"""Discovery pass over the local corpus DB: passages that tie Salah or Khatib to a broadcast appearance.

Looks for the subject's name within ~200 characters of interview-with-outlet wording (radio, TV, phone-in,
'in an interview with', 'told'). Prints candidates as TSV for review; hits are leads, not appearances.
Usage: python scripts/find_local.py 2016 2021 > /tmp/leads.tsv
"""
import re
import sqlite3
import sys

from build_corpus import DB, norm

FRM, TO = sys.argv[1], sys.argv[2]
NAME = {"S": re.compile(norm(r"رائد صلاح")), "K": re.compile(norm(r"كمال (ال)?خطيب"))}
CUE = re.compile(norm(
    r"(في|خلال) (حديث|مقابل[ةه]|لقاء|حوار|مداخل[ةه])[^.]{0,40}(ل|مع) ?(اذاع[ةه]|اذاعه|راديو|اذاعات|قنا[ةه]|تلفزيون|فضائي[ةه]|برنامج|موقع)"
    r"|(اذاع[ةه]|راديو) (الشمس|مكان|كان|الناس|حيفا|صوت|اجيال|البلد|فلسطين|الاقصى|1)"
    r"|لـ?(اذاع[ةه]|قنا[ةه]) |برنامج (يوم جديد|حديث الساع[ةه]|بلا حدود|ما وراء الخبر|ضيف)"
    r"|مداخل[ةه] (هاتفي[ةه]|عبر)|(قال|اكد|اوضح|اعتبر) [^.]{0,30}(لاذاع[ةه]|لقنا[ةه]|لبرنامج)"))
con = sqlite3.connect(DB)
q = "SELECT i.file, i.date, i.source, i.title, f.body FROM items i JOIN fts f ON f.file=i.file WHERE substr(i.date,1,4) BETWEEN ? AND ?"
for file, date, src, title, body in con.execute(q, (FRM, TO)):
    t = norm(body or "")
    for m in CUE.finditer(t):
        win = t[max(0, m.start() - 220): m.end() + 220]
        who = "".join(k for k, rx in NAME.items() if rx.search(win))
        if who:
            print("\t".join([date, who, src, (title or "")[:90].replace("\t", " "), file, m.group(0),
                             win.replace("\n", " ").replace("\t", " ")]))
            break
