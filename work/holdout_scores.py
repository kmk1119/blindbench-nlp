"""Group holdout with score dumps: train on V2 (and V2+Val), predict + dump scores for Val / V3. Usage: holdout_scores.py models/vNN OUT"""
import json,shutil,subprocess,sys,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8') if l.strip()]
def dump(rows,p):
    with open(p,'w',encoding='utf-8') as o:
        for r in rows:o.write(json.dumps(r,ensure_ascii=False)+'\n')
md=Path(sys.argv[1]).resolve();out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
train=load(ROOT/'data/train.jsonl');val=load(ROOT/'data/validation.jsonl')
v2=[r for r in train if not r['doc_id'].startswith('TRAIN_V3')];v3=[r for r in train if r['doc_id'].startswith('TRAIN_V3')]
as_v3=[dict(r,doc_id='TRAIN_V3_'+r['doc_id']) for r in val]
work=Path(tempfile.mkdtemp())
for name,tr,tests in [('V2',v2,[('Val',val),('V3',v3)]),('V2Val',v2+as_v3,[('V3',v3)])]:
    copy=work/'m'
    if copy.exists():shutil.rmtree(copy)
    shutil.copytree(md,copy);dump(tr,work/'tr.jsonl')
    subprocess.run([sys.executable,'train.py',str(work/'tr.jsonl'),'--output',str(copy/'model.json')],cwd=copy,check=True,capture_output=True)
    shutil.copy(ROOT/'work/dump_scores.py',copy/'dump_scores.py')
    for tn,rows in tests:
        g=(out/f'{name}_to_{tn}_gold.jsonl').resolve();dump(rows,g)
        subprocess.run([sys.executable,'-S','predict.py',str(g),str((out/f'{name}_to_{tn}_pred.jsonl').resolve())],cwd=copy,check=True)
        subprocess.run([sys.executable,'-S','dump_scores.py',str(g),str((out/f'{name}_to_{tn}_scores.jsonl').resolve())],cwd=copy,check=True)
    print(name,'done',flush=True)
shutil.rmtree(work)
