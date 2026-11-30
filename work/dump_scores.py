"""Run from inside a model directory: python dump_scores.py IN.jsonl OUT.jsonl -> per-doc LR scores of all scored candidates."""
import json,sys
sys.path.insert(0,'.')
from predict import Predictor
p=Predictor()
with open(sys.argv[2],'w',encoding='utf-8') as o:
    for l in open(sys.argv[1],encoding='utf-8'):
        r=json.loads(l)
        try:p.predict(r['text']);s=p.last_scores
        except Exception:s={}
        o.write(json.dumps({'doc_id':r['doc_id'],'scores':[[a,b,t,v] for (a,b,t),v in s.items()]},ensure_ascii=False)+'\n')
