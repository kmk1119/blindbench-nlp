"""Usage: python compare_runs.py GOLD.jsonl BASE_PRED.jsonl NEW_PRED.jsonl -- recovered TP / new FP / lost TP / removed FP."""
import json,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
from evaluate import evaluate
def load(p): return [json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
gold,base,new=map(load,sys.argv[1:4])
g={r['doc_id']:r for r in gold}
b={r['doc_id']:{(e['start'],e['end'],e['type']) for e in r['predictions']} for r in base}
n={r['doc_id']:{(e['start'],e['end'],e['type']) for e in r['predictions']} for r in new}
cat={'recovered_TP':[],'new_FP':[],'lost_TP':[],'removed_FP':[]}
for d,r in g.items():
    y={(e['start'],e['end'],e['type']) for e in r['entities'] if e['mask']}
    for s in n[d]-b[d]: cat['recovered_TP' if s in y else 'new_FP'].append((d,s,r['text'][s[0]:s[1]]))
    for s in b[d]-n[d]: cat['lost_TP' if s in y else 'removed_FP'].append((d,s,r['text'][s[0]:s[1]]))
eb,en=evaluate(gold,base)['overall'],evaluate(gold,new)['overall']
print(f"base F1 {eb['f1']:.6f} FP{eb['fp']} FN{eb['fn']} -> new F1 {en['f1']:.6f} FP{en['fp']} FN{en['fn']} | "+' '.join(f"{k}={len(v)}" for k,v in cat.items()))
for k,v in cat.items():
    for x in v: print('   ',k,x)
