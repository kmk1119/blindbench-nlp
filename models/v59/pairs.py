"""Counterfactual pair resolution across the documents of one input file (v28).

The task specification (3.2) says the data contains pairs: two documents built from similar sentences in which
only the context changes so that the answer differs. In the data these pairs differ in exactly one sentence, and
in that sentence a first-person word of one document ("제", "제가", "저의") is replaced by another person in the
other ("외부 저자", "팀원이", "같이 일한 연구자의"). pair_id is not given, but the two texts are both in the input.

For every two documents whose sentences are identical except one at the same position:
  - the differing region is what lies between their common prefix and common suffix (extended to whole words);
  - if exactly one side's differing region contains a first-person word, that side is the applicant's and the other
    side names someone else;
  - predictions in the other side's differing sentence outside the differing region are removed, and the span at the
    same place in the applicant's sentence is added with the same type when nothing overlaps it there.
Only the texts are used. Nothing is written anywhere except the predictions."""
import re

try:
    from relation_features import CLASSES
except ImportError:                                   # development copy in work/
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'models' / 'v28'))
    from relation_features import CLASSES

SELF = re.compile(r'(?<![가-힣])(?:제(?=\s)|제가|저의|저는|저를|저와|저도|저에게|본인|지원자|저(?=입니다|였|이었))')
ROLE = re.compile(CLASSES['role'])
POSSESSIVE = re.compile(r'(?<![가-힣])(?!저의)[가-힣]+의(?=\s|$)')
NEGATION = re.compile(r'아니|아닌|아닙|않|없')
SENTENCE = re.compile(r'[^.!?]*[.!?]|[^.!?]+$')
MAX_DIFF = 40
MAX_GROUP = 12   # v54: largest group of near-identical documents resolved pairwise
DOC_ANCHOR = 30      # v32: documents compared as whole texts must share their first or last 30 characters
MAX_BUCKET = 40
MIN_MARGIN = 0.3     # v37: score gap required to decide an undecided pair by scores
MIN_SHARED = 8       # v32: identical characters required in the differing sentence (document-level pairs)
# v32: a sentence-final '…니다' without a period also ends a clause (text written without periods).
CLAUSE = re.compile(r'[,;\n]|지만|는데|으나|면서|이고|이며|(?<=[교대원텍스우수리주래하서지유루해])가(?:고|며)|했고|었고|였고|았고|있고|니다(?=\s)')


def sentences(text):
    out = []
    for m in SENTENCE.finditer(text):
        a, b = m.span()
        while a < b and text[a].isspace():
            a += 1
        while b > a and text[b - 1].isspace():
            b -= 1
        if a < b:
            out.append((a, b))
    return out


def region(x, p, s):
    """Differing region of sentence x with common prefix p and suffix s, widened to whole words (+1 char)."""
    start = x.rfind(' ', 0, p) + 1
    end = min(len(x), len(x) - s + 1)
    return x[start:end]


def decide(rx, ry):
    """Which differing region belongs to the applicant: 'x', 'y' or None (undecided).
    1. a first-person word on one side only;
    2. otherwise (both or neither side first-person) the side with something marking another person is the
       other side: a role noun, a possessive '…의' (not 저의), or a negation (아니/않/없)."""
    def asym(pattern, mark_self):
        a, b = bool(pattern.search(' ' + rx)), bool(pattern.search(' ' + ry))
        if a == b:
            return None
        return ('x' if a else 'y') if mark_self else ('y' if a else 'x')
    for pattern, mark_self in ((SELF, True), (ROLE, False), (POSSESSIVE, False), (NEGATION, False)):
        side = asym(pattern, mark_self)
        if side:
            return side
    return None


def pair_adjust(docs, predictions, candidates=None, acceptable=None, scores=None):
    """docs: list of (doc_id, text); predictions: {doc_id: [ {start,end,type}, ... ]} -> (new predictions, log).
    v30: with candidates(doc_id) -> [(start, end, type)] and acceptable(surface, type) -> bool, a candidate in the
    applicant's differing clause that also appears at the same place in the other document is added to the
    applicant's side when nothing overlaps it (the counterfactual entity the model missed on both sides)."""
    info = {d: (t, sentences(t)) for d, t in docs}
    index = {}
    for d, (t, ss) in info.items():
        sent = [t[a:b] for a, b in ss]
        for i in range(len(sent)):
            key = (len(sent), i, tuple(sent[:i]), tuple(sent[i + 1:]))
            index.setdefault(key, []).append(d)
    log = {'pairs': 0, 'decided': 0, 'removed': 0, 'added': 0, 'filled': 0}
    out = {d: list(p) for d, p in predictions.items()}
    seen = set()
    handled = set()

    def handle(da, a0, a1, db, b0, b1, strict=False):
        """Resolve one pair whose differing parts are ta[a0:a1] and tb[b0:b1]; True when a side was decided."""
        ta, tb = info[da][0], info[db][0]
        x, y = ta[a0:a1], tb[b0:b1]
        if x == y:
            return False
        log['pairs'] += 1
        p = 0
        while p < min(len(x), len(y)) and x[p] == y[p]:
            p += 1
        s = 0
        while s < min(len(x), len(y)) - p and x[-1 - s] == y[-1 - s]:
            s += 1
        if len(x) - s - p > MAX_DIFF or len(y) - s - p > MAX_DIFF:
            return False
        rx, ry = region(x, p, s), region(y, p, s)
        if strict:
            # v54: inside a group of 3+ near-identical documents only a first-person word on exactly one side decides
            # (two other-person variants must not be told apart by role / possessive / negation / scores).
            # A first-person word that only owns another person ('제 인턴 동기의') does not make a side the applicant's.
            def own(r):
                return bool(SELF.search(' ' + r)) and not ROLE.search(r) and not POSSESSIVE.search(' ' + r)
            # judge on the differing region plus the next two words ('제 인|턴 동기의' must see '동기의')
            def widen(z):
                start = z.rfind(' ', 0, p) + 1
                tail = z[len(z) - s:].split(' ')
                return z[start:len(z) - s] + ' '.join(tail[:3])
            a_self, b_self = own(widen(x)), own(widen(y))
            side = ('x' if a_self else 'y') if a_self != b_self else None
        else:
            side = decide(rx, ry)
        if side is None and scores is not None and not strict:
            side = score_side(da, a0, db, b0, len(x), len(y), p, s)
            if side:
                log['score_decided'] = log.get('score_decided', 0) + 1
        if side is None:
            return False
        fx = side == 'x'
        log['decided'] += 1
        (sd, so0, so1, odd, oo0, oo1) = (da, a0, a1, db, b0, b1) if fx else (db, b0, b1, da, a0, a1)
        other_len, self_len = oo1 - oo0, so1 - so0
        # Only the clause that holds the differing region is affected (a run-on sentence can hold other clauses
        # with their own owners, e.g. "제 발표자 이름에는 X가 적혀 있고, ... 외부 저자 이름은 X입니다").
        other_text = info[odd][0][oo0:oo1]
        lo = max((m.end() for m in CLAUSE.finditer(other_text, 0, p)), default=0)
        m = CLAUSE.search(other_text, other_len - s)
        hi = m.start() if m else other_len
        keep, moved = [], []
        for e in out[odd]:
            if oo0 + lo <= e['start'] and e['end'] <= oo0 + hi:
                rel_s, rel_e = e['start'] - oo0, e['end'] - oo0
                if rel_e <= p or rel_s >= other_len - s:
                    # outside the differing region: shift to the applicant's sentence
                    shift = 0 if rel_e <= p else self_len - other_len
                    moved.append({'start': so0 + rel_s + shift, 'end': so0 + rel_e + shift, 'type': e['type']})
                    log['removed'] += 1
                    continue
            keep.append(e)
        out[odd] = keep
        for e in moved:
            if not any(e['start'] < f['end'] and f['start'] < e['end'] for f in out[sd]):
                out[sd].append(e)
                log['added'] += 1
        if candidates is not None:
            # v30: fill the applicant's side from candidates present at the same place in both documents.
            st, ot = info[sd][0], info[odd][0]
            other_cands = {(a - oo0, b - oo0, k) for a, b, k in candidates(odd) if oo0 <= a and b <= oo1}
            self_text = st[so0:so1]
            slo = max((m2.end() for m2 in CLAUSE.finditer(self_text, 0, p)), default=0)
            m2 = CLAUSE.search(self_text, self_len - s)
            shi = m2.start() if m2 else self_len
            for a, b, k in candidates(sd):
                ra, rb = a - so0, b - so0
                if not (slo <= ra and rb <= shi):
                    continue
                if rb <= p:
                    oa, ob = ra, rb
                elif ra >= self_len - s:
                    oa, ob = ra + other_len - self_len, rb + other_len - self_len
                else:
                    continue                                  # inside the differing region
                if (oa, ob, k) not in other_cands or ot[oo0 + oa:oo0 + ob] != st[a:b]:
                    continue
                if acceptable is not None and not acceptable(st, a, b, k):   # v31: full text and span
                    continue
                # A role noun between the differing region and the candidate ("제 동생 X") names someone else.
                between = self_text[rb:p] if rb <= p else self_text[self_len - s:ra]
                if rb > p and ROLE.search(self_text[p:ra]) or rb <= p and ROLE.search(self_text[ra:p]):
                    continue
                if ROLE.search(between):
                    continue
                # "X 대리님", "X 교수": a title right after the name marks a third person.
                following = st[b:b + 12].split()
                if following and st[b:b + 1].isspace() and ('님' in following[0] or ROLE.search(following[0])):
                    continue
                if any(a < f['end'] and f['start'] < b for f in out[sd]):
                    continue
                out[sd].append({'start': a, 'end': b, 'type': k})
                log['filled'] += 1
        out[sd].sort(key=lambda e: (e['start'], e['end'], e['type']))
        handled.update((da, db))
        return True

    def score_side(da, a0, db, b0, xlen, ylen, p, s):
        """v37: an undecided pair whose two sides predict the same span at the same place (outside the differing
        region) has one wrong side for sure (the answers of a counterfactual pair differ). The side whose
        aligned predictions all score higher, each by at least MIN_MARGIN, is the applicant's."""
        sa, sb = scores(da), scores(db)
        diffs = []
        for e in out[da]:
            rs, re_ = e['start'] - a0, e['end'] - a0
            if not (0 <= rs and re_ <= xlen):
                continue
            if re_ <= p:
                shift = 0
            elif rs >= xlen - s:
                shift = ylen - xlen
            else:
                continue
            key_b = (b0 + rs + shift, b0 + re_ + shift, e['type'])
            if not any((f['start'], f['end'], f['type']) == key_b for f in out[db]):
                continue
            va, vb = sa.get((e['start'], e['end'], e['type'])), sb.get(key_b)
            if va is None or vb is None:
                return None
            diffs.append(va - vb)
        if not diffs:
            return None
        if all(v >= MIN_MARGIN for v in diffs):
            return 'x'
        if all(v <= -MIN_MARGIN for v in diffs):
            return 'y'
        return None

    # Pass 1 (v28): same number of sentences, exactly one sentence differs.
    for key, ds in index.items():
        if len(ds) != 2:
            continue
        da, db = ds
        if (da, db) in seen:
            continue
        seen.add((da, db))
        i = key[1]
        (a0, a1), (b0, b1) = info[da][1][i], info[db][1][i]
        handle(da, a0, a1, db, b0, b1)

    # Pass 1b (v54): a group of 3+ documents identical except one sentence at the same position (a counterfactual
    # pair plus a copy, or several variants of one frame). v28-v53 skipped such groups. Every two documents whose
    # sentence differs are resolved, by a first-person word on exactly one side only.
    for key, ds in index.items():
        if len(ds) < 3 or len(ds) > MAX_GROUP:
            continue
        i = key[1]
        for u, da in enumerate(ds):
            for db in ds[u + 1:]:
                if (da, db) in seen:
                    continue
                seen.add((da, db))
                (a0, a1), (b0, b1) = info[da][1][i], info[db][1][i]
                handle(da, a0, a1, db, b0, b1, strict=True)

    # Pass 2 (v32): documents not paired above are compared as whole texts, so pairs whose sentence split differs
    # (a sentence joined with a comma, a period inside a quotation or a number) are found too. Two documents form a
    # pair only when everything but a short region (<= MAX_DIFF characters on each side) is identical.
    rest = [d for d, _ in docs if d not in handled]
    buckets = {}
    for d in rest:
        t = info[d][0]
        if len(t) < 2 * DOC_ANCHOR:
            continue
        buckets.setdefault(('head', t[:DOC_ANCHOR]), []).append(d)
        buckets.setdefault(('tail', t[-DOC_ANCHOR:]), []).append(d)
    tried = set()
    for group in buckets.values():
        if not 2 <= len(group) <= MAX_BUCKET:
            continue
        for i, da in enumerate(group):
            for db in group[i + 1:]:
                if (da, db) in tried or da in handled or db in handled:
                    continue
                tried.add((da, db))
                ta, tb = info[da][0], info[db][0]
                p = 0
                while p < min(len(ta), len(tb)) and ta[p] == tb[p]:
                    p += 1
                s = 0
                while s < min(len(ta), len(tb)) - p and ta[-1 - s] == tb[-1 - s]:
                    s += 1
                if len(ta) - p - s > MAX_DIFF or len(tb) - p - s > MAX_DIFF:
                    continue
                # A counterfactual pair substitutes words inside one sentence: both differing regions must be
                # non-empty and must not cross a sentence end (one document merely having an extra sentence is
                # not a pair).
                da_diff, db_diff = ta[p:len(ta) - s], tb[p:len(tb) - s]
                if not da_diff.strip() or not db_diff.strip():
                    continue
                if re.search(r'[.!?]\s', da_diff) or re.search(r'[.!?]\s', db_diff):
                    continue
                # Work on the sentence span that contains the differing region in each document.
                def span(t, lo, hi):
                    a = max((m.end() for m in re.finditer(r'[.!?](?=\s)', t[:lo])), default=0)
                    while a < lo and t[a].isspace():
                        a += 1
                    m = re.search(r'[.!?](?=\s|$)', t[hi:])
                    return a, (hi + m.end()) if m else len(t)
                a0, a1 = span(ta, p, len(ta) - s)
                b0, b1 = span(tb, p, len(tb) - s)
                # Words are substituted inside a sentence that otherwise stays the same: require at least
                # MIN_SHARED identical characters in that sentence (a whole sentence swapped for another is not a pair).
                if (p - a0) + (a1 - (len(ta) - s)) < MIN_SHARED:
                    continue
                if handle(da, a0, a1, db, b0, b1):
                    log['doc_pairs'] = log.get('doc_pairs', 0) + 1
    return out, log
