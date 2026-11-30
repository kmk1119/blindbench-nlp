"""Fit the two v12 logistic-regression scores and the v16 relation score."""
import argparse
import json
from pathlib import Path

import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

from base_core import Extractor as LocalExtractor
from core import Extractor, make_lexicon, scoped_model
from train_relation import fit_relation


def fit(rows, lexicon, extractor_type):
    extractor = extractor_type(lexicon)
    labels = []
    sample_weights = []

    def feature_rows():
        for row in rows:
            text = row["text"]
            gold = {
                (entity["start"], entity["end"], entity["type"])
                for entity in row["entities"]
                if entity["mask"]
            }
            candidates = extractor.candidates(text)
            weight = 40.0 if row["doc_id"].startswith(("TRAIN_V3", "VAL")) else 1.0  # v45: V3 and Validation weight 40 (v44: 20, v43: 10, v41: 3)
            for candidate in candidates:
                labels.append(int(candidate in gold))
                sample_weights.append(weight)
                yield extractor.features(text, candidate, candidates)

    vectorizer = DictVectorizer(dtype=np.float32)
    design = vectorizer.fit_transform(feature_rows()).tocsr()
    # liblinear needs 32-bit indices; newer scipy may produce 64-bit ones.
    design.indices = design.indices.astype(np.int32)
    design.indptr = design.indptr.astype(np.int32)
    classifier = LogisticRegression(
        C=0.5, solver="liblinear", max_iter=500, random_state=42
    )
    classifier.fit(design, labels, sample_weight=sample_weights)
    return {
        "lexicon": lexicon,
        "weights": dict(zip(vectorizer.get_feature_names_out(), map(float, classifier.coef_[0]))),
        "intercept": float(classifier.intercept_[0]),
        "threshold": 0.5,
        "C": 0.5,
        "v3_weight": 3.0,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("model.json"))
    parser.add_argument("--names", type=Path, nargs="*", default=[],
                        help="v33: extra annotated files (e.g. validation.jsonl) whose given names are known at inference only")
    options = parser.parse_args()
    with options.input.open(encoding="utf-8-sig") as source:
        rows = [json.loads(line) for line in source if line.strip()]
    lexicon = make_lexicon(rows)
    local = fit(rows, lexicon, LocalExtractor)
    ownership = fit(rows, lexicon, Extractor)
    model = scoped_model(local, ownership, fraction=0.5)
    model["relation"] = fit_relation(rows, lexicon, C=1.0, scale=0.5)
    # v33: given names seen only in the extra files; used at inference, not in training (weights unchanged).
    extra = set()
    for path in options.names:
        with path.open(encoding="utf-8-sig") as source:
            for line in source:
                if line.strip():
                    for e in json.loads(line)["entities"]:
                        if e["type"] == "PERSON" and len(e["text"]) == 3:
                            extra.add(e["text"][1:])
    model["relation"]["given_extra"] = sorted(extra - set(model["relation"]["given"]))
    options.output.write_text(json.dumps(model, ensure_ascii=False), encoding="utf-8")
    print(f"Trained on {len(rows)} documents. Model saved to {options.output}")


if __name__ == "__main__":
    main()
