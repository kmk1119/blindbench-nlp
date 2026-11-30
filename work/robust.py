"""Run-on robustness suite (required check from v19 on).

Usage: python work/robust.py models/vXX TAG
Builds label-preserving variants of Validation and the held-out probes in which sentences are joined
("~했습니다. " -> "~했고, ") or written without periods, then reports precision/recall per set.
A model must not lose recall here compared with the current baseline."""
import sys,json,subprocess,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'scripts'))
from evaluate import evaluate
import perturb
M=str(Path(sys.argv[1]).resolve());tag=sys.argv[2]
WORK=ROOT/'work'/'robust'
os.makedirs(WORK,exist_ok=True)
SRC={'validation':ROOT/'data'/'validation.jsonl','heldout_v16':ROOT/'work'/'heldout_v16.jsonl','heldout_v17':ROOT/'work'/'heldout_v17.jsonl','heldout_v18':ROOT/'work'/'heldout_v18.jsonl'}
for name,src in SRC.items():
    for mode in ('comma_join','no_period'):
        rows=[perturb.apply(json.loads(l),perturb.MODES[mode]) for l in open(src,encoding='utf-8')]
        with open(WORK/f'{name}_{mode}.jsonl','w',encoding='utf-8') as f:
            for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
SETS=['validation_comma_join','validation_no_period','heldout_v16_comma_join','heldout_v16_no_period','heldout_v17_comma_join','heldout_v17_no_period','heldout_v18_comma_join','heldout_v18_no_period']
load=lambda p:[json.loads(l) for l in open(p,encoding='utf-8')]
tot=[0,0,0]
for s in SETS:
    out=str(WORK/f'p{tag}_{s}.jsonl')
    subprocess.run([sys.executable,'-S',M+'/predict.py',str(WORK/f'{s}.jsonl'),out],check=True)
    o=evaluate(load(WORK/f'{s}.jsonl'),load(out))['overall']
    tot[0]+=o['tp'];tot[1]+=o['fp'];tot[2]+=o['fn']
    print(f'{s:26s} F1 {o["f1"]:.3f} P {o["precision"]:.3f} R {o["recall"]:.3f}')
tp,fp,fn=tot;print(f'{"TOTAL":26s} F1 {2*tp/(2*tp+fp+fn):.3f} P {tp/(tp+fp):.3f} R {tp/(tp+fn):.3f}  (tp {tp} fp {fp} fn {fn})')
