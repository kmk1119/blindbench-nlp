"""v42: carry a counterfactual-pair decision to every instance of the same sentence frame.

A sentence frame decides the label of its slots (Train / Validation: no frame with mixed labels). When pair_adjust
decides a pair and removes the prediction on the other person's side, that frame slot is someone else's, so the
same slot is someone else's in every document of the input, including documents without a pair partner.
A frame slot whose pair evidence is mixed (a prediction was also added or moved into it by a pair) is left alone.
Only the texts and predictions are used."""
from collections import Counter

from votes import frames, slots


def _keys(docs, preds, candidates):
    out = {}
    for d, text in docs:
        for key, inside in frames(text, slots(preds[d], candidates(d))):
            for j, s in enumerate(inside):
                out[(d, s[0], s[1])] = (key, j)
    return out


def pair_frame_remove(docs, before, after, final, candidates):
    """before/after: predictions around pair_adjust; final: current predictions -> (new predictions, log)."""
    as_set = lambda p: {d: {(e['start'], e['end'], e['type']) for e in p[d]} for d, _ in docs}
    b, a, f = as_set(before), as_set(after), as_set(final)
    kb, ka = _keys(docs, b, candidates), _keys(docs, a, candidates)
    neg, pos = Counter(), set()
    for d, _ in docs:
        for s in b[d] - a[d]:
            if not any(x[:2] == s[:2] for x in a[d]):
                k = kb.get((d, s[0], s[1]))
                if k:
                    neg[k] += 1
        for s in a[d] - b[d]:
            k = ka.get((d, s[0], s[1]))
            if k:
                pos.add(k)
    bad = {k for k in neg if k not in pos}
    kf = _keys(docs, f, candidates)
    log = Counter()
    out = {}
    for d, _ in docs:
        keep = []
        for e in final[d]:
            if kf.get((d, e['start'], e['end'])) in bad:
                log['removed'] += 1
                continue
            keep.append(e)
        out[d] = keep
    log['frames'] = len(bad)
    return out, log
