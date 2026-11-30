"""v42 training augmentation: new sentence frames in the Train V3 / Validation style.

Why: v41 (Train + Validation) was the first Public change since v30 — new sentence frames moved the model score where
eleven rule versions did not. This adds more frames, mainly frames whose subject or possessor decides the owner, in
both versions (the applicant's and another person's), as the real data does with counterfactual pairs.

Lessons kept from v18: every name in the data is annotated (OTHER / REFERENCE with mask false), so no real name lands in
the 'common word' list; documents mix frames with filler sentences and about a third of the sentence boundaries are
joined into run-on sentences.

Frames must stay disjoint from work/v3style_dev.jsonl and work/v3style_sealed.jsonl (evaluation sets).
Output: work/aug_v42.jsonl (doc_id prefix AUG_V42)."""
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_heldout_v20 as base

SELF_SUBJ, OTHER_SUBJ = '제가', ['팀원이', '선배가', '동기가', '친구가', '룸메이트가', '멘토가', '동생이', '언니가', '사촌이', '조교가']
SELF_POSS, OTHER_POSS = '제', ['팀원의', '선배의', '동기의', '친구의', '멘토의', '동생의', '사촌의', '이웃의', '조교의', '팀장님의']

# {W} = subject (제가 / 팀원이 ...), {Q} = possessor (제 / 팀원의 ...); X = school slot, N = name slot.
SWAP_SCHOOL = [
    '{W} 학사 학위를 받은 대학은 {X}입니다.',
    '{W} 석사 과정을 밟은 곳은 {X:이었/였}습니다.',
    '{W} 4년간 다닌 학교는 {X}입니다.',
    '{W} 졸업장을 받은 학교는 {X:이었/였}습니다.',
    '{W} 편입해서 마친 대학은 {X}입니다.',
    '{W} 박사 학위를 취득한 곳은 {X}입니다.',
    '{Q} 졸업 증서에 적힌 학교는 {X}입니다.',
    '{Q} 최종 학력은 {X} 졸업입니다.',
    '{Q} 출신 대학은 {X:이었/였}습니다.',
    '{Q} 학적이 남아 있는 학교는 {X}입니다.',
]
SWAP_NAME = [
    '{Q} 이름은 {N}입니다.',
    '{W} 서류에 서명한 이름은 {N:이었/였}습니다.',
    '{Q} 명함에 인쇄된 이름은 {N}입니다.',
    '{Q} 수료증에 기재된 성명은 {N}입니다.',
    '{W} 발표자로 등록한 이름은 {N}입니다.',
    '{Q} 여권에 적힌 한글 이름은 {N}입니다.',
]
SELF_ONLY = [
    '이 지원서의 작성자는 {P}입니다.',
    '지원서 하단의 서명은 {P}입니다.',
    '학부 졸업 논문의 제출 기관은 {S}입니다.',
    '동아리 방에서는 저를 {A:이라고/라고} 불렀습니다.',
]
REF_ONLY = [
    '해커톤 장소를 빌려준 곳은 {R:이었/였}습니다.',
    '{R}에서 주최한 경진대회에 참가했습니다.',
    '협력 기관인 {R}의 연구원과 회의했습니다.',
    '{R} 소속 연구팀이 공개한 데이터를 썼습니다.',
    '멘토링을 해 준 분은 {R} 박사 과정생이었습니다.',
    '{R}에서 열린 학술대회의 포스터 세션을 관람했습니다.',
    '교류 프로그램의 상대 학교는 {R:이었/였}습니다.',
]
OTHER_ONLY = [
    '{O} 연구원이 만든 라이브러리를 사용했습니다.',
    '인턴 시절 사수였던 {O:은/는} 꼼꼼한 분이었습니다.',
    '책의 공동 저자인 {O:은/는} 데이터 시각화를 다뤘습니다.',
    '추천서를 써 주신 분은 {O} 교수님입니다.',
    '저와 같은 조였던 {O:이/가} 발표를 맡았습니다.',
    '세미나 사회자 {O:은/는} 질문을 잘 정리해 주었습니다.',
]
FILL = ['데이터 품질을 먼저 확인하는 습관을 들였습니다.', '회의 내용은 바로 문서로 남겼습니다.',
        '어려운 문제는 작은 단위로 나누어 풀었습니다.', '실험 조건을 바꿀 때마다 기록을 남겼습니다.',
        '팀의 일정 관리를 맡아 마감을 지켰습니다.', '사용자의 불편을 직접 듣고 기능을 고쳤습니다.']
ROLE = {'P': ('PERSON', 'SELF', True), 'A': ('PERSON', 'SELF_ALIAS', True), 'O': ('PERSON', 'OTHER', False),
        'S': ('SCHOOL', 'SELF', True), 'R': ('SCHOOL', 'REFERENCE', False)}


def render(frame, v, owner_self):
    """{X} / {N} become the applicant's (S / P) or someone else's (R / O) entity depending on owner_self."""
    frame = frame.replace('{W}', SELF_SUBJ if owner_self else v['subj']).replace('{Q}', SELF_POSS if owner_self else v['poss'])
    out, ents, pos = '', [], 0
    for m in re.finditer(r'\{(\w+)(?::([^}]+))?\}', frame):
        out += frame[pos:m.start()]
        k = m.group(1)
        if k == 'X':
            k = 'S' if owner_self else 'R'
        elif k == 'N':
            k = 'P' if owner_self else 'O'
        w = v[k]
        s = len(out)
        out += w
        t, role, mask = ROLE[k]
        ents.append({'start': s, 'end': len(out), 'text': w, 'type': t, 'role': role, 'mask': mask})
        if m.group(2):
            out += base.josa(w, m.group(2))
        pos = m.end()
    return out + frame[pos:], ents


def join(a, rng):
    """Turn a sentence into the first clause of a run-on sentence."""
    if a.endswith('입니다.'):
        return a[:-4] + ('이고,' if rng.random() < .7 else '이며,')
    if a.endswith('습니다.'):
        return a[:-4] + ('고,' if rng.random() < .7 else '는데,')
    return a


def make_doc(rng, doc_id):
    given = rng.choice(base.GIV)
    p = rng.choice(base.SUR) + given
    while True:
        o = rng.choice(base.SUR) + rng.choice(base.GIV)
        if o != p and o[1:] != given:
            break
    own = rng.choice(base.SCH)
    other = own if rng.random() < .4 else rng.choice([s for s in base.SCH if s != own])
    v = {'P': p, 'A': given, 'O': o, 'S': own, 'R': other,
         'subj': rng.choice(OTHER_SUBJ), 'poss': rng.choice(OTHER_POSS)}
    parts = []
    if rng.random() < .85:
        parts.append(render(rng.choice(SWAP_NAME + SELF_ONLY[:2]), v, True))
        for _ in range(rng.choice([0, 1, 1, 2])):
            parts.append(render(rng.choice(SWAP_SCHOOL + SELF_ONLY[2:3]), v, True))
        if rng.random() < .2:
            parts.append(render(SELF_ONLY[3], v, True))
    for _ in range(rng.choice([1, 1, 2, 2, 3])):
        parts.append(render(rng.choice(SWAP_SCHOOL + SWAP_NAME), v, False))
    for pool, rate in ((REF_ONLY, .6), (OTHER_ONLY, .5)):
        if rng.random() < rate:
            parts.append(render(rng.choice(pool), v, False))
    parts += [(x, []) for x in rng.sample(FILL, rng.randint(1, 3))]
    rng.shuffle(parts)
    text, ents = '', []
    for i, (seg, es) in enumerate(parts):
        if text:
            text += ' '
        if i + 1 < len(parts) and rng.random() < .3:
            seg = join(seg, rng)
        ents += [dict(e, start=e['start'] + len(text), end=e['end'] + len(text)) for e in es]
        text += seg
    for e in ents:
        assert text[e['start']:e['end']] == e['text'], (text, e)
    return {'doc_id': doc_id, 'text': text, 'entities': ents}


if __name__ == '__main__':
    rng = random.Random(20261119042)
    docs = [make_doc(rng, f'AUG_V42_{d:04d}') for d in range(600)]
    out = Path(__file__).resolve().parent / 'aug_v42.jsonl'
    with open(out, 'w', encoding='utf-8') as f:
        for r in docs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    ents = [e for r in docs for e in r['entities']]
    print(out.name, len(docs), 'docs', sum(e['mask'] for e in ents), 'positive', sum(not e['mask'] for e in ents), 'negative')
