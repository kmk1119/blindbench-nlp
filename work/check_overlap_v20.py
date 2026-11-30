"""Check that heldout_v20 frames share no sentence frame with any existing data.

Every entity span (PERSON/SCHOOL) in the sources is replaced by '#', the particle right after it is dropped,
and spaces/punctuation are removed. A v20 frame is rejected if its normalized form equals any source
frame, and reported for review if its character-trigram Jaccard similarity to one is >= THRESHOLD.
Usage: python work/check_overlap_v20.py [THRESHOLD] [--module make_heldout_v21]
(the module's own output file, heldout_vNN.jsonl, is excluded from the sources)"""
import json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'work'))
import importlib
args = [a for a in sys.argv[1:] if not a.startswith('--')]
MOD = sys.argv[sys.argv.index('--module') + 1] if '--module' in sys.argv else 'make_heldout_v20'
if MOD in args: args.remove(MOD)
M = importlib.import_module(MOD)
if hasattr(M, 'setup'): M.setup()
OWN = MOD.replace('make_', '') + '.jsonl'
TH = float(args[0]) if args else 0.5
JOSA = r'(?:이라는|라는|이라고|라고|으로|로|이었|였|은|는|이|가|을|를|의|에서|에|와|과)?'
SOURCES = [ROOT / 'data/train.jsonl', ROOT / 'data/validation.jsonl', ROOT / 'models/v18/augment_v18.jsonl'] + \
          [p for p in sorted((ROOT / 'work').glob('heldout_v*.jsonl')) if p.name != OWN] + sorted((ROOT / 'CLAUDE_HANDOFF/testsets').glob('*.jsonl'))


def norm(s):
    s = re.sub('#' + JOSA, '#', s)
    return re.sub(r'[\s.,!?“”"‘’\'·]', '', s)


def source_frames():
    out = {}
    for path in SOURCES:
        for line in open(path, encoding='utf-8'):
            r = json.loads(line)
            t = list(r['text'])
            for e in sorted(r.get('entities', []), key=lambda e: -e['start']):
                if e['type'] in ('PERSON', 'SCHOOL'):
                    t[e['start']:e['end']] = ['#']
            for sent in re.split(r'(?<=[.!?])\s+|,\s+', ''.join(t)):
                if sent.strip():
                    out.setdefault(norm(sent), (path.name, sent))
    return out


def grams(s):
    return {s[i:i + 3] for i in range(len(s) - 2)}


src = source_frames()
src_grams = [(k, grams(k)) for k in src]
exact, near = 0, 0
for kind, frames in M.FRAMES.items():  # noqa
    for f in frames:
        n = norm(re.sub(r'\{\w+(?::[^}]+)?\}', '#', f))
        if n in src:
            exact += 1
            print('EXACT', kind, f, '<=', src[n])
            continue
        g = grams(n)
        best = max(((len(g & h) / len(g | h), k) for k, h in src_grams), default=(0, ''))
        if best[0] >= TH:
            near += 1
            print(f'NEAR {best[0]:.2f}', kind, f, '<=', src[best[1]])
for f in M.FILL:
    n = norm(f)
    if n in src:
        exact += 1; print('EXACT FILL', f, '<=', src[n])
print(f'{len(src)} source frames | exact {exact} | near(>={TH}) {near}')
