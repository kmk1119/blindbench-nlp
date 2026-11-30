"""Sealed held-out probe for v21.

Written 2026-11-13 BEFORE any v21 design and BEFORE running any model on it.
Same document recipe as heldout_v20 (pools, particles, joining, NON_PII traps) with an entirely new set of
sentence frames, checked against Train / Validation / heldout_v16-20 / augment_v18 / CLAUDE_HANDOFF testsets
with `python work/check_overlap_v20.py --module make_heldout_v21`. AI-assisted authoring; never used for training.

Usage: python work/make_heldout_v21.py work/heldout_v21.jsonl"""
import json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_heldout_v20 as base

FRAMES = {
 'P': [
  '면접 안내 문자를 받은 사람은 지원자 {P}였습니다.',
  '이 자기소개서의 작성자이자 지원자는 {P}입니다.',
  '가족관계증명서에 올라 있는 저의 이름도 {P}입니다.',
  '영상 포트폴리오 마지막 장면에 {P:이라는/라는} 자막을 띄웠습니다.',
  '저 {P:은/는} 오늘도 새로운 데이터를 기다립니다.',
  '팀 회고 문서의 마지막 줄은 제가 {P:으로/로} 서명했습니다.',
  '처음 뵙겠습니다, 신입 지원자 {P}입니다.',
  '수료증 이름 칸에는 {P:이/가} 또렷하게 인쇄되어 있었습니다.',
  '제 개인 블로그 주소에는 본명 {P:이/가} 그대로 들어가 있습니다.',
  '지금까지 읽어 주신 글은 {P:이/가} 썼습니다.',
  '사원증을 처음 받던 날 {P:이라는/라는} 제 이름이 낯설게 느껴졌습니다.',
  '{P:은/는} 문제를 끝까지 붙잡는 사람입니다.',
 ],
 'A': [
  '연구실 사람들은 저를 짧게 {A:이라고/라고}만 불렀습니다.',
  '팀 슬랙에서 제 표시 이름은 {A:이었/였}습니다.',
  '제 깃허브 아이디도 {A}에서 따왔습니다.',
  '중학교 때부터 친구들 사이에서 저는 {A:으로/로} 불렸습니다.',
 ],
 'O': [
  '졸업 논문을 심사하신 {O} 교수님은 질문이 날카로웠습니다.',
  '같은 연구실 박사과정 {O:은/는} 실험 장비를 다루는 법을 알려 주었습니다.',
  '제가 번역한 글의 원저자는 {O}입니다.',
  '해커톤에서 만난 디자이너 {O:은/는} 화면 설계를 맡았습니다.',
  '실습 조교였던 {O:이/가} 제 보고서에 의견을 달았습니다.',
  '이번 프로젝트의 발주처 담당자는 {O} 과장입니다.',
  '팟캐스트 진행자 {O:은/는} 매주 새로운 개발자를 초대합니다.',
  '제 첫 사수였던 {O:은/는} 테스트 코드를 중요하게 여겼습니다.',
  '{O} 작가의 칼럼을 읽고 블로그를 시작했습니다.',
  '함께 공모전에 나간 {O:은/는} 발표를 맡았습니다.',
 ],
 'H': [
  '제 이름으로 검색하면 축구 선수 {H:이/가} 먼저 나옵니다.',
  '입사 동기 중에도 {H:이라는/라는} 같은 이름이 있어 사번으로 구분했습니다.',
  '도서관에서 빌린 책의 저자 {H:은/는} 저와 동명이인입니다.',
 ],
 'S': [
  '{S}에서 학사 학위를 받았습니다.',
  '저는 {S} 경영학과 졸업 예정자입니다.',
  '석사 과정을 {S}에서 시작해 내년 봄에 마칩니다.',
  '{S:을/를} 다니던 시절 연구실 인턴을 했습니다.',
  '재수 끝에 {S} 신입생이 되었습니다.',
  '전문대를 졸업한 뒤 {S:으로/로} 편입했습니다.',
  '현재 {S} 대학원 박사 과정에 재학 중입니다.',
  '제 졸업 논문은 {S} 학술지에 실렸습니다.',
  '{S}에서 보낸 대학 생활 동안 동아리 회장을 맡았습니다.',
  '저는 {S}에서 데이터과학을 복수전공했습니다.',
 ],
 'SA': [
  '학교 사람들은 우리 학교를 보통 {SA:이라고/라고} 부릅니다.',
  '자기소개 첫 줄에는 학교를 {SA:으로/로} 짧게 적었습니다.',
  '제 학교 과잠에는 {SA:이라는/라는} 글자가 크게 박혀 있습니다.',
 ],
 'R': [
  '여름 계절학기는 {R}에서 들었지만 학점 교류일 뿐이었습니다.',
  '로봇 대회 결선 무대는 {R} 체육관이었습니다.',
  '사용한 공개 데이터셋은 {R} 연구소에서 만들었습니다.',
  '누나는 {R} 간호학과를 졸업했습니다.',
  '공동 저자 중 한 명은 {R} 소속 연구원입니다.',
  '{R:이/가} 주관한 캠프에 참가자로 다녀왔습니다.',
  '친구가 다니는 {R}의 축제에 놀러 간 적이 있습니다.',
  '{R} 출판부에서 나온 교재로 공부했습니다.',
  '저는 {R}에 원서를 냈지만 최종 합격하지는 못했습니다.',
 ],
 'MIX': [
  '저는 {S}, 제 짝꿍 {O:은/는} {R}에 다녔습니다.',
  '{R} 교수님의 강연을 들으러 저는 {S}에서 버스를 탔습니다.',
  '{O:이/가} 만든 라이브러리를 저 {P:이/가} 문서화했습니다.',
  '{P:이라는/라는} 제 이름 옆에는 늘 {O:이라는/라는} 팀장 이름이 함께 적혔습니다.',
  '제 모교는 {S}이고 동생의 학교는 {R}입니다.',
 ],
 'N': [
  '실험 결과의 재현성을 확인하려고 같은 조건으로 세 번 돌렸습니다.',
  '박물관의 고대 문헌 전시를 보고 기록 보존에 관심이 생겼습니다.',
  '노동 단체의 연대 활동을 다룬 기사를 요약했습니다.',
  '유리창 너머로 보이는 작업장 풍경을 사진으로 남겼습니다.',
  '지수함수로 증가하는 비용을 표로 정리했습니다.',
  '하늘빛 색상 팔레트로 대시보드를 꾸몄습니다.',
 ],
}
N_WORDS = ['재현성', '고대 문헌', '연대 활동', '연대', '유리창', '지수함수', '하늘빛']
FILL = ['회의가 끝나면 결정 사항을 한 줄로 요약했습니다.', '새 도구를 도입할 때는 작은 실험부터 했습니다.',
        '마감이 겹치면 팀원과 우선순위를 다시 맞췄습니다.', '오류 로그를 읽는 습관이 문제 해결 속도를 높였습니다.',
        '배운 내용은 주말마다 짧은 글로 정리했습니다.', '고객 문의를 분류해 자주 묻는 질문을 만들었습니다.']


def setup():
    """Point the v20 machinery at the v21 frames and a new seed."""
    base.FRAMES = FRAMES
    base.N_WORDS = N_WORDS
    base.FILL = FILL
    base.rng = random.Random(20261114)


if __name__ == '__main__':
    setup()
    docs = []
    for d in range(200):
        doc = base.make_doc(d)
        doc['doc_id'] = doc['doc_id'].replace('HELDOUT20', 'HELDOUT21')
        docs.append(doc)
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for r in docs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    ents = [e for r in docs for e in r['entities']]
    print(len(docs), 'docs', sum(e['mask'] for e in ents), 'positive',
          sum(not e['mask'] and e['type'] != 'NON_PII' for e in ents), 'negative',
          sum(e['type'] == 'NON_PII' for e in ents), 'NON_PII')
