"""Name conflicts across the instances of a sentence frame (v36).

A document has one applicant, so it has one full name (Train / Validation: no document with two different
applicant names). A frame that names someone else ("제가 참고한 튜토리얼의 작성자는 개발자 X입니다") and that the
model wrongly accepts for the applicant gives, in many documents, a second full name next to the applicant's real
one (Validation: 46% of other people's names differ from the applicant's name in the same document). A true
applicant frame conflicts only where some other frame is wrong.

For every frame slot (votes.frames) predicted as a full PERSON name (three syllables, person-shaped) in at least
MIN_COUNT documents of this input, the conflict rate is the share of those instances whose document holds another
predicted full name with a different surface outside the same sentence. The slot with the highest rate is removed
from all its instances when the rate is at least MIN_RATE; rates are recomputed and this repeats.
Names only: an applicant may hold several schools (bachelor / master), so schools conflict legitimately.
Only the texts are used. Nothing is written anywhere except the predictions."""
from collections import defaultdict

from votes import frames, slots

MIN_COUNT = 3
MIN_RATE = 0.25


def remove_conflicting_frames(docs, predictions, candidates, person_shape):
    texts = dict(docs)
    alive = {d: {(e['start'], e['end'], e['type']) for e in predictions[d]} for d, _ in docs}

    def full(d, p):
        return p[2] == 'PERSON' and p[1] - p[0] == 3 and person_shape(texts[d][p[0]:p[1]])

    instances = defaultdict(list)
    sentence = {}
    for d, text in docs:
        for i, (key, inside) in enumerate(frames(text, slots(alive[d], candidates(d)))):
            for j, s in enumerate(inside):
                for p in alive[d]:
                    if p[:2] == s[:2] and full(d, p):
                        instances[(key, j)].append((d, p))
                        sentence[(d, p)] = i
    removed = 0
    while True:
        best = None
        for slot, members in instances.items():
            live = [(d, p) for d, p in members if p in alive[d]]
            if len(live) < MIN_COUNT:
                continue
            conflicts = 0
            for d, p in live:
                name = texts[d][p[0]:p[1]]
                conflicts += any(q != p and full(d, q) and texts[d][q[0]:q[1]] != name
                                 and sentence.get((d, q)) != sentence[(d, p)] for q in alive[d])
            rate = conflicts / len(live)
            if rate >= MIN_RATE and (best is None or (rate, len(live)) > best[0]):
                best = ((rate, len(live)), live)
        if best is None:
            break
        for d, p in best[1]:
            alive[d].discard(p)
            removed += 1
    out = {d: [{'start': a, 'end': b, 'type': k} for a, b, k in sorted(alive[d])] for d, _ in docs}
    return out, removed
