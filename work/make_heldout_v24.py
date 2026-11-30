"""Sealed held-out probe for v24 (precision focus).

Written 2026-11-13 BEFORE any v24 design and BEFORE running any model on it.
Same rendering as heldout_v20-v23 (make_heldout_v20.render / connect) with an entirely new set of frames,
and a document recipe with more third-person names and other people's / source schools, because after v23
most Public errors are false positives (776 correct, 40 false positives, 14 misses).
Overlap check: python work/check_overlap_v20.py 0.4 --module make_heldout_v24
AI-assisted authoring; never used for training.

Usage: python work/make_heldout_v24.py work/heldout_v24.jsonl"""
import json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_heldout_v20 as base

FRAMES = {
 'P': [
  '면접관님께 제 이름 {P:을/를} 기억해 주십사 부탁드립니다.',
  '서류 번호 옆에 적힌 이름은 지원자 본인인 {P}입니다.',
  '저 {P:은/는} 새벽 시간을 공부에 씁니다.',
  '제 학생증 사진 옆에는 {P:이라는/라는} 이름이 찍혀 있습니다.',
  '지금부터 {P}의 성장 과정을 말씀드리겠습니다.',
  '처음 뵙는 자리에서는 늘 "{P}라고 합니다"로 인사를 시작합니다.',
 ],
 'A': [
  '야구 동호회에서는 등번호 대신 {A:이라고/라고} 불렸습니다.',
  '저를 아는 사람들은 대부분 {A:이라고/라고} 줄여 부릅니다.',
 ],
 'O': [
  '대학원 선배 {O:은/는} 실험 노트 쓰는 법을 알려 주었습니다.',
  '책 한 권을 꼽으라면 {O} 작가의 소설을 꼽겠습니다.',
  '수업 시간에 {O} 교수님이 소개한 논문을 찾아 읽었습니다.',
  '협력사 실무자 {O:이/가} 요구 사항을 정리해 보냈습니다.',
  '팀 회의는 늘 {O} 팀장님의 질문으로 시작했습니다.',
  '토론 상대였던 {O:은/는} 반대 의견을 논리적으로 펼쳤습니다.',
  '기사에 인용된 전문가 {O:은/는} 데이터 편향을 경고했습니다.',
  '제 블로그에 처음 댓글을 단 사람은 {O}였습니다.',
  '{O:이/가} 쓴 리뷰 덕분에 그 도구를 알게 되었습니다.',
  '외부 강연자로 온 {O} 박사의 이야기가 인상 깊었습니다.',
  '같은 학원에 다닌 {O:은/는} 지금 의사가 되었습니다.',
  '공모전 팀장 {O:이/가} 마감 직전까지 발표 자료를 고쳤습니다.',
 ],
 'H': [
  '제 이름과 한 글자도 다르지 않은 {H} 선수가 올림픽에 나갔습니다.',
  '인터넷에서 {H:을/를} 검색하면 요리 유튜버가 먼저 나옵니다.',
  '거래처에 근무하는 {H} 과장님은 저와 이름이 같습니다.',
 ],
 'S': [
  '정보통계학을 전공해 {S} 학사모를 썼습니다.',
  '저는 {S:을/를} 졸업하고 바로 대학원에 진학했습니다.',
  '석사 과정은 {S} 일반대학원에서 마쳤습니다.',
  '{S} 3학년 때 처음 연구실 문을 두드렸습니다.',
  '현재 {S}에 재학 중이며 졸업을 한 학기 앞두고 있습니다.',
  '편입 후에는 {S}에서 남은 학점을 채웠습니다.',
 ],
 'SA': [
  '학교 사람들끼리는 모교를 {SA:이라고/라고} 짧게 부릅니다.',
  '학력 요약란에는 {SA} 졸업이라고만 적었습니다.',
 ],
 'R': [
  '여름 인턴은 {R} 산학협력단에서 했습니다.',
  '데이터셋 출처는 {R} 언어연구소입니다.',
  '아버지의 모교는 {R}로, 저와는 다른 학교입니다.',
  '학회 발표는 {R} 컨벤션홀에서 진행되었습니다.',
  '함께 일한 동료 대부분이 {R} 출신이었습니다.',
  '{R} 학생회가 주최한 토론 대회에 나갔습니다.',
  '제가 읽은 보고서는 {R} 경제연구원이 펴냈습니다.',
  '사촌 동생이 올해 {R}에 입학했습니다.',
  '{R} 교수진이 만든 공개 강의로 선형대수를 복습했습니다.',
  '{R} 도서관 홈페이지의 무료 전자책을 즐겨 봅니다.',
 ],
 'MIX': [
  '멘토 {O:은/는} {R} 학부를, 저 {P:은/는} {S} 학부를 나왔습니다.',
  '{O} 교수님은 {R}에서, 저는 {S}에서 각각 발표했습니다.',
  '보고서 1부는 {O:이/가}, 2부는 저 {P:이/가} 썼습니다.',
  '{O:은/는} {R}에 다니고 저는 {S}에 다닙니다.',
  '제 옆자리 동료 {O:은/는} 저 {P:을/를} 늘 도와주었습니다.',
  '{R} 출신 선배 {O:이/가} 제게 연구실을 소개해 주었습니다.',
 ],
 'N': [
  '재현율과 정밀도의 균형을 맞추는 실험을 했습니다.',
  '고대 문명 다큐멘터리를 보며 영어 듣기를 연습했습니다.',
  '사회적 연대에 관한 책을 읽고 서평을 썼습니다.',
  '유리수와 무리수를 설명하는 교구를 만들었습니다.',
  '우주 탐사 뉴스를 요약하는 스터디를 운영했습니다.',
 ],
}
N_WORDS = ['재현율', '고대 문명', '연대', '유리수', '우주 탐사']
FILL = ['결과가 기대와 다르면 가정부터 다시 확인했습니다.', '팀 문서는 누구나 고칠 수 있게 열어 두었습니다.',
        '작은 실험을 여러 번 하는 편이 효율적이었습니다.', '마감 전날에는 반드시 전체 흐름을 점검했습니다.',
        '데이터를 볼 때는 분포부터 그려 보았습니다.', '모르는 것을 모른다고 말하는 연습을 했습니다.']

rng = random.Random(20261117)


def make_doc(d):
    """Like make_heldout_v20.make_doc, but with more third-person and source-school sentences."""
    given = rng.choice(base.GIV)
    p = rng.choice(base.SUR) + given
    while True:
        o = rng.choice(base.SUR) + rng.choice(base.GIV)
        if o != p and o[1:] != given:
            break
    own = rng.choice(base.SCH)
    other = rng.choice([s for s in base.SCH if s != own])
    sa = rng.choice(base.ALIAS[own]) if own in base.ALIAS else None
    v = {'P': p, 'A': given, 'O': o, 'S': own, 'SA': sa, 'R': other}
    chosen = []
    if rng.random() < .8: chosen.append(rng.choice(FRAMES['P']))
    if rng.random() < .7: chosen.append(rng.choice(FRAMES['S']))
    pool = ['A', 'O', 'O', 'O', 'H', 'R', 'R', 'R', 'MIX', 'MIX', 'N'] + (['SA'] if sa else [])
    for k in rng.sample(pool, rng.randint(2, 4)):
        chosen.append(rng.choice(FRAMES[k]))
    parts = [base.render(f, v) for f in chosen] + [(x, []) for x in rng.sample(FILL, rng.randint(0, 2))]
    rng.shuffle(parts)
    join_rate = rng.choice([0.0, 0.0, 0.0, 0.5, 1.0])
    text, ents = '', []
    for i, (seg, es) in enumerate(parts):
        if i < len(parts) - 1 and rng.random() < join_rate:
            seg = base.connect(seg)
        if text:
            text += ' '
        ents += [dict(e, start=e['start'] + len(text), end=e['end'] + len(text)) for e in es]
        text += seg
    for e in ents:
        assert text[e['start']:e['end']] == e['text'], (text, e)
    return {'doc_id': f'HELDOUT24_{d:04d}', 'text': text, 'entities': ents, 'join_rate': join_rate}


def setup():
    base.FRAMES = FRAMES
    base.N_WORDS = N_WORDS
    base.FILL = FILL
    base.rng = rng


if __name__ == '__main__':
    setup()
    docs = [make_doc(d) for d in range(200)]
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for r in docs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    ents = [e for r in docs for e in r['entities']]
    print(len(docs), 'docs', sum(e['mask'] for e in ents), 'positive',
          sum(not e['mask'] and e['type'] != 'NON_PII' for e in ents), 'negative',
          sum(e['type'] == 'NON_PII' for e in ents), 'NON_PII')
