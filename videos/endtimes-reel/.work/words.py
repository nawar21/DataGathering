"""Word-level timings from YouTube auto-caption VTT; find phrases."""
import re, sys
sys.path.insert(0, '/Users/nawarsgier/DataGathering/scripts')
from build_corpus import norm

def ts(s):
    h, m, r = s.split(':'); return int(h) * 3600 + int(m) * 60 + float(r)

def words(path):
    out = []
    for cue in open(path, encoding='utf-8').read().split('\n\n'):
        m = re.search(r'(\d\d:\d\d:\d\d\.\d+) --> (\d\d:\d\d:\d\d\.\d+)', cue)
        if not m: continue
        for ln in cue.split('\n')[1:]:
            if '<c>' not in ln: continue
            first = re.match(r'^([^<]+)<', ln)
            if first and first.group(1).strip():
                out.append((ts(m[1]), first.group(1).strip()))
            for t, w in re.findall(r'<(\d\d:\d\d:\d\d\.\d+)><c>\s*([^<]+?)\s*</c>', ln):
                out.append((ts(t), w))
    return out

def find(path, phrase, after=0, span=40):
    W = [(t, w) for t, w in words(path) if t >= after]
    toks = norm(phrase).split()
    nw = [norm(w) for _, w in W]
    for i in range(len(W) - len(toks) + 1):
        if all(nw[i + k] == toks[k] for k in range(len(toks))):
            j = i + len(toks)
            return W[i][0], (W[j][0] if j < len(W) else W[-1][0] + 0.6), ' '.join(w for _, w in W[max(0, i - 12): i + span])
    return None
