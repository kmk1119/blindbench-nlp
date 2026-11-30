"""Sealed held-out probe for v20.

Written 2026-11-13 BEFORE any v20 design and BEFORE running any model on it.
New sentence frames, checked against Train / Validation / heldout_v16-19 / augment_v18 / CLAUDE_HANDOFF testsets
with work/check_overlap_v20.py. AI-assisted authoring (야생 league); never used for training.

Differences from heldout_v19:
- Mostly clean documents (v19's Public = v16 suggests Public is mostly one relation per sentence);
  join_rate is drawn from [0, 0, 0, 0.5, 1.0] and stored per document so results can be split.
- Uses the full public pools: 31 surnames x 52 given names, 49 schools incl. fictional ones and aliases
  such as 고대 / 연대 / 카이스트 / 포스텍.
- Includes same-name third persons ({H}), sentences holding several owners (MIX), and NON_PII traps
  (words that overlap given names or school aliases), which are annotated as NON_PII (never masked).

Usage: python work/make_heldout_v20.py work/heldout_v20.jsonl"""
import json, random, re, sys

rng = random.Random(20261113)
SUR = list('강고권김남노문박배백서손송신심안양오유윤이임장전정조최한허홍황')
GIV = ('가람 가온 나래 나윤 다빈 다온 다현 도윤 도하 마루 민서 민준 보람 사랑 서연 서원 서윤 서준 서하 소망 수빈 '
       '수연 승현 시우 예린 예지 온유 우주 유리 유진 은별 은우 은하 이든 재현 정현 지민 지수 지우 지원 지현 진수 '
       '태현 하늘 하람 하린 하준 한결 해솔 현서 현우').split()
SCH = ('연세대학교 고려대학교 성균관대학교 중앙대학교 인하대학교 숭실대학교 강원대학교 한양대학교 서강대학교 부산대학교 '
       '동국대학교 광운대학교 한국외국어대학교 서울대학교 경북대학교 충남대학교 단국대학교 경희대학교 홍익대학교 아주대학교 '
       '건국대학교 제주대학교 숙명여자대학교 전남대학교 국민대학교 서울시립대학교 푸른대학교 포항공과대학교 새봄대학교 '
       '미래대학교 한빛대학교 한국과학기술원').split()
ALIAS = {'서울대학교': ['서울대'], '고려대학교': ['고려대', '고대'], '연세대학교': ['연세대', '연대'],
         '한양대학교': ['한양대'], '성균관대학교': ['성균관대'], '경희대학교': ['경희대'], '중앙대학교': ['중앙대'],
         '부산대학교': ['부산대'], '경북대학교': ['경북대'], '서강대학교': ['서강대'], '아주대학교': ['아주대'],
         '인하대학교': ['인하대'], '한국외국어대학교': ['한국외대'], '포항공과대학교': ['포스텍'], '한국과학기술원': ['카이스트']}

FRAMES = {
 'P': [
  '부모님께서 지어 주신 이름 {P}에는 할아버지의 뜻이 담겨 있습니다.',
  '학생증과 여권에 적힌 제 이름은 똑같이 {P}입니다.',
  '이번 서류는 지원자 {P:이/가} 직접 준비했습니다.',
  '출석부에서 제 이름 {P:은/는} 늘 앞쪽에 있었습니다.',
  '프로젝트 저장소의 커밋 기록에는 {P:이라는/라는} 제 이름이 남아 있습니다.',
  '저 {P:은/는} 데이터 품질 문제를 해결하는 일을 좋아합니다.',
  '제가 받은 장학 증서에는 {P:이라는/라는} 이름이 새겨져 있습니다.',
  '이상으로 {P}의 자기소개를 마칩니다.',
  '연락처 옆에 제 이름 {P:을/를} 다시 한번 적어 둡니다.',
  '{P:이/가} 이 글을 쓴 지원자 본인입니다.',
  '자격증 원본에도 성명은 {P:으로/로} 기재되어 있습니다.',
  '발표 첫 화면에 저는 {P:이라는/라는} 이름만 크게 띄웠습니다.',
 ],
 'A': [
  '가족들은 저를 줄여서 {A:이라고/라고} 부릅니다.',
  '온라인 스터디에서 제 대화명은 {A:이었/였}습니다.',
  '선배들 사이에서 저는 그냥 {A:으로/로} 통했습니다.',
  '제 작업물 하단에는 항상 {A:이라는/라는} 짧은 서명이 붙습니다.',
  '어릴 때부터 제 애칭은 {A:이었/였}습니다.',
 ],
 'O': [
  '지도교수이신 {O} 교수님은 실험 설계를 강조하셨습니다.',
  '함께 인턴을 한 {O:은/는} 지금 다른 회사에서 일합니다.',
  '제가 감명 깊게 읽은 책은 {O} 작가의 에세이입니다.',
  '동아리 회장이었던 {O:이/가} 저를 처음 프로젝트에 초대했습니다.',
  '프로젝트 매니저 {O:은/는} 일정표를 매일 갱신했습니다.',
  '참고한 보고서는 {O} 박사가 정리한 것입니다.',
  '옆자리 동기 {O:은/는} 디버깅 실력이 뛰어났습니다.',
  '세미나 연사로 온 {O:은/는} 오픈소스 기여 경험을 나눴습니다.',
  '저를 추천해 주신 분은 {O} 부장님입니다.',
  '인터넷 강의를 진행한 {O} 강사의 설명은 명쾌했습니다.',
 ],
 'H': [
  '검색창에 제 이름을 넣으면 가수 {H:이/가} 먼저 나옵니다.',
  '같은 학과에 동명이인 {H:이/가} 있어 우편물이 자주 바뀌었습니다.',
  '{H:이라는/라는} 이름의 소설 속 인물은 저와 아무 관련이 없습니다.',
  '제가 인용한 기사를 쓴 {H} 기자는 저와 이름만 같습니다.',
 ],
 'S': [
  '학부는 {S} 컴퓨터공학과를 다녔습니다.',
  '{S:으로/로} 편입해 남은 학기를 마쳤습니다.',
  '박사 학위는 {S}에서 받을 예정입니다.',
  '석사 논문은 {S}에서 심사를 통과했습니다.',
  '학위 수여식은 {S} 대강당에서 치렀습니다.',
  '{S} 재학 중에 교환학생을 다녀왔습니다.',
  '졸업장에 찍힌 학교 이름은 {S}입니다.',
  '저는 {S}에서 통계학을 공부하며 분석의 기초를 익혔습니다.',
  '대학원은 {S}에 진학해 석사를 마쳤습니다.',
  '{S} 공과대학을 졸업했습니다.',
  '졸업 프로젝트는 {S} 4학년 때 완성했습니다.',
 ],
 'SA': [
  '동기들끼리는 학교를 {SA:이라고/라고}만 불렀습니다.',
  '제 모교는 보통 줄여서 {SA:이라고/라고} 부릅니다.',
  '이력 요약에는 출신 학교를 {SA:으로/로} 줄여 적었습니다.',
  '제 학교 점퍼 등판에는 {SA:이라고/라고} 크게 쓰여 있었습니다.',
 ],
 'R': [
  '해커톤은 {R} 캠퍼스에서 열렸습니다.',
  '실험에 쓴 말뭉치는 {R:이/가} 배포한 것입니다.',
  '형은 {R:을/를} 나와 공무원이 되었습니다.',
  '제 친구는 {R} 대학원에 합격했습니다.',
  '협력 기관인 {R}의 연구실과 데이터를 주고받았습니다.',
  '심사위원 중 한 분은 {R} 소속이었습니다.',
  '{R} 도서관이 공개한 자료집을 참고했습니다.',
  '팀원 대부분은 {R} 출신이었습니다.',
  '저는 {R}에 지원했지만 합격하지 못했습니다.',
 ],
 'MIX': [
  '저는 {S}에서, 동생은 {R}에서 공부했습니다.',
  '{O} 교수님은 {R} 출신이지만 저는 {S:을/를} 졸업했습니다.',
  '{R}에서 열린 학회에서 저는 {S} 대표로 발표했습니다.',
  '저 {P:은/는} {S} 출신이고 같은 팀 {O:은/는} {R} 출신입니다.',
  '{O:이/가} 공개한 코드를 저 {P:이/가} 개선했습니다.',
  '멘토 {O:은/는} 저를 {A:이라고/라고} 불렀습니다.',
 ],
 'N': [
  '모델의 재현율을 0.8 이상으로 끌어올렸습니다.',
  '주말에는 고대 유적 발굴 다큐멘터리를 즐겨 봅니다.',
  '지역 단체와 연대해 환경 캠페인을 열었습니다.',
  '봉사 활동을 마치고 큰 보람을 느꼈습니다.',
  '이진수를 십진수로 바꾸는 함수를 직접 작성했습니다.',
  '발표 자료의 배경은 하늘색으로 통일했습니다.',
  '우주 산업 관련 기사를 꾸준히 스크랩했습니다.',
 ],
}
N_WORDS = ['재현율', '고대 유적', '연대', '보람', '이진수', '십진수', '하늘색', '우주 산업']
FILL = ['일정이 밀리면 원인을 표로 정리했습니다.', '모르는 개념은 그날 바로 찾아봤습니다.',
        '코드 리뷰에서 받은 지적은 목록으로 관리했습니다.', '작은 자동화로 반복 업무를 줄였습니다.',
        '사용자 인터뷰에서 문제를 다시 정의했습니다.', '실패 원인을 공유하는 문화를 만들고 싶습니다.']
ROLE = {'P': ('PERSON', 'SELF', True), 'A': ('PERSON', 'SELF_ALIAS', True), 'O': ('PERSON', 'OTHER', False),
        'H': ('PERSON', 'OTHER', False), 'S': ('SCHOOL', 'SELF', True), 'SA': ('SCHOOL', 'SELF_ALIAS', True),
        'R': ('SCHOOL', 'REFERENCE', False)}


def batchim(w):
    return (ord(w[-1]) - 0xAC00) % 28 if '가' <= w[-1] <= '힣' else 0


def josa(w, pair):
    a, b = pair.split('/')
    if pair == '으로/로':
        return b if batchim(w) in (0, 8) else a
    return a if batchim(w) else b


def render(frame, v):
    out, ents, pos = '', [], 0
    for m in re.finditer(r'\{(\w+)(?::([^}]+))?\}', frame):
        out += frame[pos:m.start()]
        k = m.group(1)
        w = v['P'] if k == 'H' else v[k]
        s = len(out)
        out += w
        t, role, mask = ROLE[k]
        ents.append({'start': s, 'end': len(out), 'text': w, 'type': t, 'role': role, 'mask': mask})
        if m.group(2):
            out += josa(w, m.group(2))
        pos = m.end()
    out += frame[pos:]
    for word in N_WORDS:
        for m in re.finditer(re.escape(word), out):
            if not any(e['start'] < m.end() and m.start() < e['end'] for e in ents):
                role = 'NON_SCHOOL_WORD' if word in ('고대 유적', '연대') else 'TECHNICAL_TERM'
                ents.append({'start': m.start(), 'end': m.end(), 'text': word, 'type': 'NON_PII', 'role': role, 'mask': False})
    return out, sorted(ents, key=lambda e: e['start'])


def connect(sentence):
    r = rng.random()
    if sentence.endswith('입니다.'):
        return sentence[:-4] + ('이고,' if r < .7 else '이며,')
    if sentence.endswith('습니다.'):
        return sentence[:-4] + ('고,' if r < .6 else '지만,' if r < .8 else '는데,')
    return sentence


def make_doc(d):
    given = rng.choice(GIV)
    p = rng.choice(SUR) + given
    while True:
        o = rng.choice(SUR) + rng.choice(GIV)
        if o != p and o[1:] != given:
            break
    own = rng.choice(SCH)
    other = rng.choice([s for s in SCH if s != own])
    sa = rng.choice(ALIAS[own]) if own in ALIAS else None
    v = {'P': p, 'A': given, 'O': o, 'S': own, 'SA': sa, 'R': other}
    chosen = []
    if rng.random() < .85: chosen.append(('P', rng.choice(FRAMES['P'])))
    if rng.random() < .8: chosen.append(('S', rng.choice(FRAMES['S'])))
    pool = ['A', 'O', 'O', 'H', 'R', 'R', 'MIX', 'N'] + (['SA'] if sa else [])
    for k in rng.sample(pool, rng.randint(1, 3)):
        chosen.append((k, rng.choice(FRAMES[k])))
    parts = [render(f, v) for _, f in chosen] + [(x, []) for x in rng.sample(FILL, rng.randint(0, 2))]
    rng.shuffle(parts)
    join_rate = rng.choice([0.0, 0.0, 0.0, 0.5, 1.0])
    text, ents = '', []
    for i, (seg, es) in enumerate(parts):
        if i < len(parts) - 1 and rng.random() < join_rate:
            seg = connect(seg)
        if text:
            text += ' '
        ents += [dict(e, start=e['start'] + len(text), end=e['end'] + len(text)) for e in es]
        text += seg
    for e in ents:
        assert text[e['start']:e['end']] == e['text'], (text, e)
    return {'doc_id': f'HELDOUT20_{d:04d}', 'text': text, 'entities': ents, 'join_rate': join_rate}


if __name__ == '__main__':
    docs = [make_doc(d) for d in range(200)]
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for r in docs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    ents = [e for r in docs for e in r['entities']]
    print(len(docs), 'docs', sum(e['mask'] for e in ents), 'positive',
          sum(not e['mask'] and e['type'] != 'NON_PII' for e in ents), 'negative',
          sum(e['type'] == 'NON_PII' for e in ents), 'NON_PII')
