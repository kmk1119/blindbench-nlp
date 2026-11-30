"""Development copy of the v28 pair logic: apply it to an existing prediction file and report the change.

Usage: python work/pairs_probe.py GOLD.jsonl PRED.jsonl [OUT.jsonl]
The pair logic itself only reads the texts in GOLD.jsonl (as the server would pass them); gold labels are used
only to report the effect."""
import json, re, sys, collections
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from pairs import pair_adjust          # noqa: E402

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from evaluate import evaluate          # noqa: E402

if __name__ == '__main__':
    gold = [json.loads(l) for l in open(sys.argv[1], encoding='utf-8')]
    pred = {json.loads(l)['doc_id']: json.loads(l)['predictions'] for l in open(sys.argv[2], encoding='utf-8')}
    docs = [(r['doc_id'], r['text']) for r in gold]
    new, log = pair_adjust(docs, {k: list(v) for k, v in pred.items()})
    rows_old = [{'doc_id': d, 'predictions': pred[d]} for d, _ in docs]
    rows_new = [{'doc_id': d, 'predictions': new[d]} for d, _ in docs]
    a, b = evaluate(gold, rows_old)['overall'], evaluate(gold, rows_new)['overall']
    print(f"pairs found {log['pairs']} (self side decided {log['decided']}) | removed {log['removed']} added {log['added']}")
    print(f"  before F1 {a['f1']:.4f} tp {a['tp']} fp {a['fp']} fn {a['fn']}  ->  after F1 {b['f1']:.4f} tp {b['tp']} fp {b['fp']} fn {b['fn']}")
    if len(sys.argv) > 3:
        with open(sys.argv[3], 'w', encoding='utf-8') as out:
            for r in rows_new:
                out.write(json.dumps(r, ensure_ascii=False) + '\n')
