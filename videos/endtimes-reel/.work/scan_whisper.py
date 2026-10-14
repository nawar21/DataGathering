"""Scan Whisper transcripts (archive/text/whisper) for end-times terms; print hits with word timestamps."""
import glob, json, re, sys
sys.path.insert(0, '/Users/nawarsgier/DataGathering/scripts')
from build_corpus import norm
TERMS = ['الدجال','نزول عيسي','عيسي عليه السلام','المسيح عليه السلام','المهدي','علامات الساعه','اشراط الساعه','اخر الزمان',
         'لا تقوم الساعه','وعد الاخره','منهاج النبوه','عوده الخلافه','الخلافه الراشده','بين يدي الساعه','ياجوج','الملحمه',
         'زوال الاحتلال','زوال اسرائيل','الي زوال','العلو الكبير','علوا كبيرا','الطائفه المنصوره','اكناف بيت المقدس','النصر الموعود','وعد الله']
VIOL = re.compile(norm('الغرقد|يقاتل|يقتل|اقتل|قتال|يهودي خلفي|خلفي يهودي|الحجر والشجر'))
for f in sorted(glob.glob('/Users/nawarsgier/DataGathering/archive/text/whisper/*.json')):
    r = json.load(open(f, encoding='utf-8'))
    W = r['words']
    toks = [norm(w.get('text', w.get('word', ''))).strip(' .،,؟?!') for w in W]
    text = ' '.join(toks)
    # map char offset -> word index
    offs, pos = [], 0
    for t in toks: offs.append(pos); pos += len(t) + 1
    hits = []
    for term in TERMS:
        for m in re.finditer(re.escape(term), text):
            wi = max(i for i, o in enumerate(offs) if o <= m.start())
            a, b = max(0, wi - 18), min(len(W), wi + 22)
            ctx = ' '.join(toks[a:b])
            hits.append((W[wi]['start'], term, 'VIOLENCE-FLAG' if VIOL.search(ctx) else '', ctx))
    print(f"== {r['who']} {r['date']} {r['id']} words={len(W)} hits={len(hits)} :: {r['title'][:70]}")
    for h in sorted(hits)[:10]:
        print(f"   t={h[0]:.1f} [{h[1]}] {h[2]}\n     {h[3]}")
