"""Train/Validation-style probe (v3 style), written 2026-11-14.

The heldout_v20-v24 probes were far less familiar than Public (recall .36-.55 vs Public .98) and never put the
applicant's own school into a reference sentence in the same document, which 38-42% of Train V3 / Validation
documents do ("제가 졸업한 대학은 X입니다. ... 데이터셋 배포 기관은 X였습니다."). This probe copies the document
statistics of Train V3 / Validation with NEW sentence frames:
  - 4-7 sentences, about 220 characters, long work-ethic filler sentences, no sentence joining
  - the applicant's school reused as a reference school in about 40% of documents
  - the applicant's name reused as a namesake third person in about 15% of documents
  - about 17% of documents with no applicant entity at all
  - quotations (the applicant's own and other people's)
Output: two halves with different seeds.
  work/v3style_dev.jsonl    (150 docs) development: may be inspected to design changes
  work/v3style_sealed.jsonl (150 docs) sealed: compare counts only, never read the sentences
Overlap check: python work/check_overlap_v20.py 0.4 --module make_v3style
AI-assisted authoring; never used for training."""
import json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_heldout_v20 as base

FRAMES = {
 'P': [
  '지원서 첫 장의 성명란에 적은 이름은 {P}입니다.',
  '세미나 참가 확인서에 기재된 참가자 이름 {P:이/가} 바로 저입니다.',
  '실습 보고서의 작성자 칸에는 제 이름인 {P:이/가} 들어가 있습니다.',
  '제가 운영하는 기술 블로그의 필자 소개란에는 {P:이라는/라는} 이름이 적혀 있습니다.',
  '공모전 수상자 명단에 올라간 {P:은/는} 저를 가리킵니다.',
  '제가 작성한 신청서의 서명란에는 {P:이라고/라고} 적었습니다.',
  '동아리 활동 증명서에 기재된 회원 이름 {P:은/는} 제 본명입니다.',
  '제 자기소개 영상의 첫 자막은 “{P}입니다”였습니다.',
  '제가 받은 추천서에는 “{P} 학생은 맡은 일을 끝까지 해냅니다”라는 문장이 있습니다.',
 ],
 'A': [
  '스터디 단체방에서 쓰던 제 대화명은 {A:이었/였}습니다.',
  '팀원들이 회의록에 적던 제 호칭은 {A:이었/였}습니다.',
  '제 코드 저장소의 사용자명은 {A}에서 따왔습니다.',
 ],
 'O': [
  '토론회에서 반론을 제기한 패널은 {O:이었/였}습니다.',
  '제가 요약한 보도자료에는 담당 연구원 {O}의 이름이 있었습니다.',
  '번역 과제에서 다룬 원문의 지은이는 {O}입니다.',
  '협업 툴의 관리자 계정은 선임 {O:이/가} 만들었습니다.',
  '워크숍 진행을 맡은 강사 {O:은/는} 실습 중심으로 수업했습니다.',
  '제가 참고한 튜토리얼의 작성자는 개발자 {O}입니다.',
  '인터뷰 영상 속 패널 {O:은/는} “저는 {O}입니다”라고 자신을 소개했습니다.',
  '공동 발표를 함께 준비한 팀원 {O:이/가} 질의응답을 맡았습니다.',
 ],
 'H': [
  '검색 결과에 나온 기고문의 필자 {H:은/는} 저와 동명이인입니다.',
  '학회 명단에 있던 {H:은/는} 이름만 같은 다른 연구자였습니다.',
  '제가 인용한 칼럼의 저자 이름도 {H:이었/였}지만 저는 아닙니다.',
 ],
 'S': [
  '제 졸업증명서에 발급 기관으로 찍힌 곳은 {S}입니다.',
  '제가 학부 과정을 이수한 학교는 {S}입니다.',
  '석사 학위 논문을 제출한 대학은 {S}입니다.',
  '제 학생증 뒷면에는 {S} 로고가 인쇄되어 있습니다.',
  '제 학적부상 소속 대학은 {S}입니다.',
  '편입 전에는 다른 학교에 있었지만 졸업은 {S}에서 했습니다.',
  '제가 4년 동안 등록금을 낸 학교는 {S:이었/였}습니다.',
  '지원서 학력란 첫 줄에 {S:을/를} 적었습니다.',
 ],
 'SA': [
  '학력란이 좁아 출신 학교를 {SA:으로/로} 줄여 썼습니다.',
  '졸업한 학교를 친구들 사이에서는 {SA:이라고/라고} 줄여 부릅니다.',
 ],
 'R': [
  '수요 예측 실습의 원천 자료는 {R} 통계실에서 받았습니다.',
  '제가 수강한 온라인 강좌의 개설 기관은 {R}입니다.',
  '참고한 백서의 발간처는 {R} 연구원이었습니다.',
  '대회 예선 장소는 {R} 공학관이었습니다.',
  '실습에 쓴 오픈 데이터셋의 관리 주체는 {R}입니다.',
  '제가 구독하는 뉴스레터는 {R} 대학원생들이 만듭니다.',
  '공동 연구 협약을 맺은 상대 기관은 {R:이었/였}습니다.',
  '인턴 동기의 학위 증명서에는 {R:이/가} 찍혀 있었습니다.',
  '강의 자료를 공유해 준 곳은 {R} 교수학습센터였습니다.',
  '초청 강연자의 소속은 {R:으로/로} 소개되었습니다.',
 ],
 'MIX': [
  '{O} 교수의 신간 강의록은 {R} 평생교육원이 펴냈습니다.',
  '동명이인 {H}의 이력에는 {R} 졸업이라고 적혀 있었습니다.',
  '친구가 보여 준 기사에서 {O:은/는} “{R}에서 학위를 받았습니다”라고 말했습니다.',
 ],
 'N': [
  '모델의 재현율이 낮게 나온 원인을 데이터 불균형에서 찾았습니다.',
  '고대 유적 사진을 분류하는 과제에서 전처리를 맡았습니다.',
  '이진수 연산을 설명하는 슬라이드를 만들었습니다.',
 ],
}
N_WORDS = ['재현율', '고대 유적', '이진수']
FILL = ['새로운 데이터를 받으면 결측값과 이상치의 분포부터 그려 보는 습관을 들였습니다.',
        '실험 결과를 공유할 때에는 성공한 설정과 실패한 설정을 같은 형식으로 정리했습니다.',
        '같은 오류가 반복되지 않도록 원인과 해결 과정을 팀 문서에 남겼습니다.',
        '모델의 수치가 좋아져도 실제 사용자에게 의미가 있는지 다시 확인했습니다.',
        '일정이 촉박할수록 검증 단계를 줄이지 않으려고 노력했습니다.',
        '처음 접하는 분야의 자료는 용어 정리부터 시작해 흐름을 잡았습니다.']


def make_doc(rng, doc_id):
    given = rng.choice(base.GIV)
    p = rng.choice(base.SUR) + given
    while True:
        o = rng.choice(base.SUR) + rng.choice(base.GIV)
        if o != p and o[1:] != given:
            break
    own = rng.choice(base.SCH)
    # About 40% of documents reuse the applicant's school as a reference school.
    other = own if rng.random() < .4 else rng.choice([s for s in base.SCH if s != own])
    sa = rng.choice(base.ALIAS[own]) if own in base.ALIAS else None
    v = {'P': p, 'A': given, 'O': o, 'S': own, 'SA': sa, 'R': other}
    chosen = []
    if rng.random() < .83:                       # about 17% of documents mention no applicant entity
        chosen.append(rng.choice(FRAMES['P']))
        if rng.random() < .75: chosen.append(rng.choice(FRAMES['S']))
        if sa and rng.random() < .25: chosen.append(rng.choice(FRAMES['SA']))
        if rng.random() < .25: chosen.append(rng.choice(FRAMES['A']))
    for k in ('R', 'R', 'O', 'MIX'):
        if rng.random() < (.75 if k == 'R' else .55 if k == 'O' else .25):
            chosen.append(rng.choice(FRAMES[k]))
    if rng.random() < .15: chosen.append(rng.choice(FRAMES['H']))   # namesake third person
    if rng.random() < .2: chosen.append(rng.choice(FRAMES['N']))
    parts = [base.render(f, v) for f in chosen] + [(x, []) for x in rng.sample(FILL, rng.randint(1, 3))]
    rng.shuffle(parts)
    text, ents = '', []
    for seg, es in parts:
        if text:
            text += ' '
        ents += [dict(e, start=e['start'] + len(text), end=e['end'] + len(text)) for e in es]
        text += seg
    for e in ents:
        assert text[e['start']:e['end']] == e['text'], (text, e)
    return {'doc_id': doc_id, 'text': text, 'entities': ents}


def setup():
    base.FRAMES = FRAMES
    base.N_WORDS = N_WORDS
    base.FILL = FILL


if __name__ == '__main__':
    setup()
    out = Path(__file__).resolve().parent
    for name, seed, prefix in (('v3style_dev', 20261118, 'V3STYLE_DEV'), ('v3style_sealed', 20261119, 'V3STYLE_SEALED')):
        rng = random.Random(seed)
        docs = [make_doc(rng, f'{prefix}_{d:04d}') for d in range(150)]
        with open(out / (name + '.jsonl'), 'w', encoding='utf-8') as f:
            for r in docs:
                f.write(json.dumps(r, ensure_ascii=False) + '\n')
        ents = [e for r in docs for e in r['entities']]
        print(name, len(docs), 'docs', sum(e['mask'] for e in ents), 'positive',
              sum(not e['mask'] and e['type'] != 'NON_PII' for e in ents), 'negative')
