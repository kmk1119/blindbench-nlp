"""Sealed held-out probe for v23.

Written 2026-11-13 BEFORE any v23 design and BEFORE running any model on it.
Same document recipe as heldout_v20-v22 with an entirely new set of sentence frames.
Overlap check: python work/check_overlap_v20.py 0.4 --module make_heldout_v23
AI-assisted authoring; never used for training.

Usage: python work/make_heldout_v23.py work/heldout_v23.jsonl"""
import json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_heldout_v20 as base

FRAMES = {
 'P': [
  '이번 공고에 지원하는 {P}의 이야기를 시작하겠습니다.',
  '합격 통지를 받는다면 {P:이라는/라는} 이름으로 첫 출근을 하고 싶습니다.',
  '제 여권 영문 이름 위에는 한글로 {P:이/가} 적혀 있습니다.',
  '프로필 사진 아래에는 늘 {P:이라고/라고}만 적어 둡니다.',
  '{P}, 올해 스물여섯 살의 신입 개발자입니다.',
  '이 글을 끝까지 읽어 주신 분께 {P:이/가} 감사 인사를 드립니다.',
  '오늘의 지원자 {P:은/는} 꼼꼼함을 가장 큰 장점으로 꼽습니다.',
  '제 도장에 새겨진 글자는 {P}입니다.',
  '출입증에 인쇄된 {P:이라는/라는} 이름을 보며 책임감을 느꼈습니다.',
  '전화를 받을 때면 늘 "{P}입니다"라고 먼저 말합니다.',
 ],
 'A': [
  '사람들은 저를 성 없이 {A:이라고/라고} 부르는 편입니다.',
  '팀 단톡방 프로필 이름은 그냥 {A}입니다.',
  '어학연수 시절 홈스테이 가족은 저를 {A:이라고/라고} 불러 주었습니다.',
 ],
 'O': [
  '논문 지도를 맡아 주신 {O} 교수님께 많은 것을 배웠습니다.',
  '함께 밤을 새운 동기 {O:은/는} 지금 스타트업을 운영합니다.',
  '제가 참고한 강의는 {O} 강사의 무료 강좌입니다.',
  '옆 팀의 {O} 선배가 배포 과정을 도와주었습니다.',
  '처음 만난 멘토 {O:은/는} 질문하는 습관을 강조했습니다.',
  '인터뷰 기사의 주인공 {O:은/는} 오픈소스 메인테이너입니다.',
  '우리 팀 디자이너 {O:이/가} 사용자 흐름을 다시 그렸습니다.',
  '경진대회 심사위원장은 {O} 교수였습니다.',
  '함께 일한 {O} 매니저님은 데이터를 근거로 결정했습니다.',
  '제 동생 {O:은/는} 요즘 디자인 공부에 빠져 있습니다.',
 ],
 'H': [
  '고등학교 때 같은 반에 저와 똑같은 이름 {H:을/를} 가진 친구가 있었습니다.',
  '드라마 속 형사의 이름도 {H}여서 놀란 적이 있습니다.',
 ],
 'S': [
  '{S} 산업공학과에서 4년을 보냈습니다.',
  '저는 일곱 학기 만에 {S} 학부를 마쳤습니다.',
  '{S}에서 석사 논문을 쓰며 텍스트 마이닝을 공부했습니다.',
  '졸업 앨범 표지에는 {S} 로고가 박혀 있습니다.',
  '군 복무를 마치고 {S}에 복학했습니다.',
  '{S} 학부 시절 수업 조교로 일했습니다.',
  '내년 2월 {S} 박사 학위 수여가 예정되어 있습니다.',
  '전공 공부는 {S}에서 시작했습니다.',
 ],
 'SA': [
  '줄임말로는 우리 학교를 {SA:이라고/라고} 씁니다.',
  '이력 요약 한 줄에 학교는 {SA:으로/로}만 남겼습니다.',
 ],
 'R': [
  '여름방학에는 {R} 계절학기 수업을 청강만 했습니다.',
  '해커톤 장소를 제공한 곳은 {R}였습니다.',
  '외삼촌은 {R} 공대 출신입니다.',
  '비교 실험에는 {R} 연구팀의 기준 모델을 썼습니다.',
  '제가 본 다큐멘터리는 {R} 방송반이 만든 것입니다.',
  '동아리 연합 공연은 {R} 소극장에서 열렸습니다.',
  '고향 친구 하나는 {R} 약학과에 붙었습니다.',
 ],
 'MIX': [
  '저 {P:은/는} {S}, 친구 {O:은/는} {R} 출신입니다.',
  '이 보고서는 {O:이/가} 초안을 쓰고 저 {P:이/가} 다듬었습니다.',
  '{O} 선배 추천으로 저 {P:은/는} 이 직무에 관심을 가졌습니다.',
  '출석부에는 {P}, 바로 아래에 {O:이/가} 있었습니다.',
  '{R} 교수님의 특강을 듣고 저는 {S} 대학원 진학을 결심했습니다.',
 ],
 'N': [
  '실험의 재현 가능성을 높이려고 난수 시드를 고정했습니다.',
  '고대 유물 사진을 분류하는 공모전에 참가했습니다.',
  '학생회 연대 사업으로 헌혈 캠페인을 열었습니다.',
  '하늘색 차트가 가독성이 좋다는 피드백을 받았습니다.',
  '십진수와 이진수 변환 퀴즈를 만들어 스터디원과 풀었습니다.',
 ],
}
N_WORDS = ['재현 가능성', '고대 유물', '연대 사업', '하늘색', '십진수', '이진수']
FILL = ['일정이 늦어질 조짐이 보이면 바로 공유했습니다.', '처음 보는 라이브러리는 예제부터 따라 했습니다.',
        '사용자 불편을 숫자로 바꾸는 연습을 했습니다.', '실수한 내용은 체크리스트에 추가했습니다.',
        '코드보다 문제 정의에 시간을 더 썼습니다.', '작업이 끝나면 회고를 짧게라도 남겼습니다.']


def setup():
    base.FRAMES = FRAMES
    base.N_WORDS = N_WORDS
    base.FILL = FILL
    base.rng = random.Random(20261116)


if __name__ == '__main__':
    setup()
    docs = []
    for d in range(200):
        doc = base.make_doc(d)
        doc['doc_id'] = doc['doc_id'].replace('HELDOUT20', 'HELDOUT23')
        docs.append(doc)
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for r in docs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    ents = [e for r in docs for e in r['entities']]
    print(len(docs), 'docs', sum(e['mask'] for e in ents), 'positive',
          sum(not e['mask'] and e['type'] != 'NON_PII' for e in ents), 'negative',
          sum(e['type'] == 'NON_PII' for e in ents), 'NON_PII')
