"""Document-level K-fold over Train V3 + Validation (Train V2 always in training; pair groups stay in one fold).
Unlike holdout.py (unseen sentence frames), this estimates errors on NEW documents from the SAME generator,
which is closer to how Public was made. Usage: python work/cv.py models/vNN OUT_DIR [K]"""
import json,shutil,subprocess,sys,tempfile,random
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
def dump(rows,p):
    with open(p,'w',encoding='utf-8') as o:
        for r in rows:o.write(json.dumps(r,ensure_ascii=False)+'\n')
model_dir=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]);K=int(sys.argv[3]) if len(sys.argv)>3 else 5
out.mkdir(parents=True,exist_ok=True)
train=load(ROOT/'data/train.jsonl');val=load(ROOT/'data/validation.jsonl')
v2=[r for r in train if not r['doc_id'].startswith('TRAIN_V3')]
pool=[r for r in train if r['doc_id'].startswith('TRAIN_V3')]+[dict(r,doc_id='TRAIN_V3_'+r['doc_id']) for r in val]
groups={}
for r in pool:groups.setdefault(r.get('pair_id') or r['doc_id'],[]).append(r)
keys=sorted(groups);random.Random(7).shuffle(keys)
fold={k:i%K for i,k in enumerate(keys)}
work=Path(tempfile.mkdtemp());allp=[]
for f in range(K):
    tr=v2+[r for k in keys if fold[k]!=f for r in groups[k]];te=[r for k in keys if fold[k]==f for r in groups[k]]
    copy=work/'model'
    if copy.exists():shutil.rmtree(copy)
    shutil.copytree(model_dir,copy);dump(tr,work/'tr.jsonl');dump(te,out/f'test_{f}.jsonl')
    subprocess.run([sys.executable,'train.py',str(work/'tr.jsonl'),'--output',str(copy/'model.json'),'--names',str(ROOT/'data/validation.jsonl')],cwd=copy,check=True,capture_output=True)
    subprocess.run([sys.executable,'-S','predict.py',str((out/f'test_{f}.jsonl').resolve()),str((out/f'pred_{f}.jsonl').resolve())],cwd=copy,check=True)
    shutil.copy(ROOT/'work/dump_scores.py',copy/'dump_scores.py')
    subprocess.run([sys.executable,'-S','dump_scores.py',str((out/f'test_{f}.jsonl').resolve()),str((out/f'scores_{f}.jsonl').resolve())],cwd=copy,check=True)
    print('fold',f,'done',len(te),flush=True)
dump([r for f in range(K) for r in load(out/f'test_{f}.jsonl')],out/'gold.jsonl')
dump([r for f in range(K) for r in load(out/f'pred_{f}.jsonl')],out/'pred.jsonl')
dump([r for f in range(K) for r in load(out/f'scores_{f}.jsonl')],out/'scores.jsonl')
shutil.rmtree(work)
