"""Sentence-frame majority vote across the documents of one input file (v35).

The data are generated from sentence frames: a fixed sentence with name / school slots. In Train and Validation
every frame decides the label of its slots (234 frames, none with mixed PERSON/SCHOOL labels), and one input
file repeats each frame many times (Validation: 1,199 entity sentences from 40 frames). So the model's
predictions for one slot of one frame should agree across its instances; when most instances are predicted and a
few are not (an unknown name, a lower score), the few are added.

Frame of a sentence: the sentence with every slot (prediction or candidate) replaced by a placeholder and the
particle right after it normalised ('이/가', '은/는', '이라고/라고' ...), so names with and without a final
consonant fall into the same frame. A slot is added only when the frame occurs at least MIN_COUNT times and at least
MIN_SHARE of its instances are predicted. Only the texts are used. Nothing is written anywhere except the predictions."""
import re
from collections import Counter, defaultdict

MIN_COUNT = 3
MIN_SHARE = 0.6     # added when at least 60% of the frame's instances are predicted (43 right, 0 wrong)
SENTENCE = re.compile(r'[^.!?\n]*[.!?\n]|[^.!?\n]+$')
PARTICLES = [(re.compile(p), r) for p, r in [
    (r'^(?:이라고|라고)', '라고'), (r'^(?:이라는|라는)', '라는'), (r'^(?:이었|였)', '였'), (r'^(?:으로|로)', '로'),
    (r'^(?:이며|며)', '며'), (r'^(?:이고|고)(?=\s)', '고'), (r'^(?:이|가)(?=[\s,.]|$)', '가'), (r'^(?:은|는)', '는'),
    (r'^(?:을|를)', '를'), (r'^(?:과|와)', '와'), (r'^(?:이에요|예요)', '예요'), (r'^(?:이나|나)(?=\s)', '나')]]


def slots(predictions, candidates):
    """Non-overlapping slots: longest first among predictions and candidates."""
    chosen = []
    for a, b, k in sorted(set(candidates) | set(predictions), key=lambda c: (-(c[1] - c[0]), c[0])):
        if not any(a < y and x < b for x, y, _ in chosen):
            chosen.append((a, b, k))
    return sorted(chosen)


def frames(text, slot_list):
    out = []
    for m in SENTENCE.finditer(text):
        a, b = m.span()
        inside = [s for s in slot_list if a <= s[0] and s[1] <= b]
        if not inside:
            continue
        key, last = '', a
        for x, y, _ in inside:
            key += text[last:x] + '\x00'
            last = y
            for rx, r in PARTICLES:
                mm = rx.match(text[y:b])
                if mm:
                    key += r
                    last = y + mm.end()
                    break
        key += text[last:b]
        out.append((key.strip(), inside))
    return out


def frame_vote(docs, predictions, candidates):
    """docs: [(doc_id, text)]; predictions: {doc_id: [{start,end,type}]}; candidates(doc_id) -> [(start,end,type)]."""
    groups = defaultdict(list)
    current = {d: {(e['start'], e['end'], e['type']) for e in predictions[d]} for d, _ in docs}
    for d, text in docs:
        for key, inside in frames(text, slots(current[d], candidates(d))):
            groups[key].append((d, [(s, [p for p in current[d] if p[0] == s[0] and p[1] == s[1]]) for s in inside]))
    log = Counter()
    for key, instances in groups.items():
        n = len(instances)
        if n < MIN_COUNT:
            continue
        for j in range(len(instances[0][1])):
            hits = [bool(inst[1][j][1]) for inst in instances]
            votes = sum(hits)
            # Only missing instances are added: removing a minority was right only half the time on the
            # development sets (a frame the model finds hard is mostly missed, so its few hits are the correct ones).
            if votes < n and votes >= MIN_SHARE * n:
                kind = Counter(p[2] for inst in instances for p in inst[1][j][1]).most_common(1)[0][0]
                for d, inside in instances:
                    s = inside[j][0]
                    if not inside[j][1] and not any(s[0] < y and x < s[1] for x, y, _ in current[d]):
                        current[d].add((s[0], s[1], kind))
                        log['added'] += 1
    out = {d: [{'start': a, 'end': b, 'type': k} for a, b, k in sorted(current[d])] for d, _ in docs}
    return out, log
