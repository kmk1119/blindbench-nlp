"""Fit the v16 relation Logistic Regression on frame-independent features."""
import numpy as np
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression

from core import ScopedExtractor
from relation_features import relation_features


def fit_relation(rows, lexicon, C=1.0, scale=1.0):
    extractor = ScopedExtractor(lexicon)
    names = set(lexicon['PERSON']) | set(lexicon['SCHOOL'])
    proposals, counts = [], {}
    for row in rows:
        text = row['text']
        candidates = extractor.candidates(text)
        proposals.append(candidates)
        for a, b, _ in candidates:
            if text[a:b] not in names:
                counts[text[a:b]] = counts.get(text[a:b], 0) + 1
    # Words proposed as candidates at least twice but never annotated as a name.
    common = sorted(word for word, count in counts.items() if count >= 2)
    # v21: given names seen in training (the part after the surname of 3-character names).
    given = sorted({name[1:] for name in lexicon['PERSON'] if len(name) == 3})
    # Name dropout: while training, a fixed random quarter of the given names is treated as unseen, so the
    # model also sees real names whose given name is unknown and does not learn "unknown = not a name".
    # Inference uses every given name seen in training.
    rng = np.random.RandomState(42)
    dropped = set(rng.choice(given, size=len(given) // 4, replace=False)) if given else set()
    vocabulary = dict(extractor.lexsets, COMMON=set(common), GIVEN=set(given) - dropped)
    features, labels, sample_weights = [], [], []
    for row, candidates in zip(rows, proposals):
        text = row['text']
        gold = {(e['start'], e['end'], e['type']) for e in row['entities'] if e['mask']}
        weight = 3.0 if row['doc_id'].startswith('TRAIN_V3') else 1.0
        for candidate in candidates:
            features.append(relation_features(text, candidate, candidates, vocabulary))
            labels.append(int(candidate in gold))
            sample_weights.append(weight)
    vectorizer = DictVectorizer(dtype=np.float32)
    design = vectorizer.fit_transform(features).tocsr()
    design.indices = design.indices.astype(np.int32)
    design.indptr = design.indptr.astype(np.int32)
    classifier = LogisticRegression(C=C, solver='liblinear', max_iter=1000, random_state=42)
    classifier.fit(design, labels, sample_weight=sample_weights)
    return {
        'weights': dict(zip(vectorizer.get_feature_names_out(), map(float, classifier.coef_[0]))),
        'intercept': float(classifier.intercept_[0]),
        'scale': scale,
        'common': common,
        'given': given,
        'C': C,
    }
