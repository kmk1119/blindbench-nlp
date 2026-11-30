"""Group-holdout evaluation (the main development metric from v16 on).

Entity sentence frames are disjoint between Train V2 (2000 docs), Train V3 (300) and Validation (300).
This script retrains a model directory's train.py WITHOUT one family and tests on that family, which
estimates how the model behaves on sentence frames it has never seen.

Usage (from anywhere):  python work/holdout.py models/v16 [--save DIR]
Requires scikit-learn (training). Reads data/ and scripts/evaluate.py of the Student Pack."""
import argparse, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
from evaluate import evaluate


def load(path):
    with open(path, encoding='utf-8') as source:
        return [json.loads(line) for line in source if line.strip()]


def dump(rows, path):
    with open(path, 'w', encoding='utf-8') as out:
        for row in rows:
            out.write(json.dumps(row, ensure_ascii=False) + '\n')


def run(model_dir, train_rows, tests, work):
    copy = work / 'model'
    if copy.exists():
        shutil.rmtree(copy)
    shutil.copytree(model_dir, copy)
    dump(train_rows, work / 'train.jsonl')
    subprocess.run([sys.executable, 'train.py', str(work / 'train.jsonl'), '--output', str(copy / 'model.json')],
                   cwd=copy, check=True, capture_output=True)
    results = {}
    for name, rows in tests:
        dump(rows, work / 'test.jsonl')
        pred = work / (name + '.jsonl')
        subprocess.run([sys.executable, '-S', 'predict.py', str(work / 'test.jsonl'), str(pred)], cwd=copy, check=True)
        results[name] = (evaluate(rows, load(pred)), pred)
    return results


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('model_dir', type=Path)
    parser.add_argument('--save', type=Path)
    options = parser.parse_args()
    train = load(ROOT / 'data' / 'train.jsonl')
    validation = load(ROOT / 'data' / 'validation.jsonl')
    v2 = [row for row in train if not row['doc_id'].startswith('TRAIN_V3')]
    v3 = [row for row in train if row['doc_id'].startswith('TRAIN_V3')]
    # Validation documents get the same sample weight as Train V3 when used for training.
    as_v3 = [dict(row, doc_id='TRAIN_V3_' + row['doc_id']) for row in validation]
    work = Path(tempfile.mkdtemp())
    results = run(options.model_dir.resolve(), v2, [('V2_to_Val', validation), ('V2_to_V3', v3)], work)
    results.update(run(options.model_dir.resolve(), v2 + as_v3, [('V2_Val_to_V3', v3)], work))
    for name, (score, pred) in results.items():
        o, t = score['overall'], score['by_type']
        print(f"{name:13s} F1 {o['f1']:.4f} P {o['precision']:.4f} R {o['recall']:.4f} FP {o['fp']:3d} FN {o['fn']:3d}"
              f" | PERSON fp{t['PERSON']['fp']} fn{t['PERSON']['fn']} SCHOOL fp{t['SCHOOL']['fp']} fn{t['SCHOOL']['fn']}"
              f" | pair {score['pair_accuracy']}")
        if options.save:
            os.makedirs(options.save, exist_ok=True)
            shutil.copy(pred, options.save / (name + '.jsonl'))
    shutil.rmtree(work)
