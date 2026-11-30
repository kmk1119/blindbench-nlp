"""v46: one applicant full name per document.

Every one of the 2,600 Train and Validation documents names the applicant with at most one distinct full name
(3+ characters). When the final predictions hold two or more distinct full names:
- a 3-character span whose first two characters are the given name of another predicted full name is that alias with a
  particle ('하람으' from '하람으로'), so it is trimmed to the alias and does not compete;
- of the remaining full names only one is the applicant's: the one written most often in the text, then the one with the
  highest model score. Spans of the other full names are removed. Aliases are left as they are."""


def one_full_name(text, predictions, scores):
    full = lambda p: p['type'] == 'PERSON' and p['end'] - p['start'] >= 3
    names = {text[p['start']:p['end']] for p in predictions if full(p)}
    if len(names) < 2:
        return predictions
    givens = {n[1:] for n in names}
    out = []
    for p in predictions:
        s = text[p['start']:p['end']]
        if full(p) and len(s) == 3 and s[:2] in givens:
            p = dict(p, end=p['start'] + 2)
        out.append(p)
    best = {}
    for p in out:
        if full(p):
            name = text[p['start']:p['end']]
            s = scores.get((p['start'], p['end'], 'PERSON'))
            # v49: a mention without a model score (added by pairs or votes) is stored as None; comparing a later
            # score with that None raised TypeError in v46-v48. Keep the highest score among scored mentions.
            current = best.get(name)
            if s is not None and (current is None or s > current):
                best[name] = s
            best.setdefault(name, None)
    if len(best) < 2 or all(s is None for s in best.values()):
        return out
    keep = max(best, key=lambda n: (text.count(n), best[n] if best[n] is not None else float('-inf')))
    seen, res = set(), []
    for p in out:
        if full(p) and text[p['start']:p['end']] != keep:
            continue
        k = (p['start'], p['end'], p['type'])
        if k not in seen:
            seen.add(k); res.append(p)
    return res
