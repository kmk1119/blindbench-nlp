"""Sealed held-out probe for v22.

Written 2026-11-13 BEFORE any v22 design and BEFORE running any model on it.
Same document recipe as heldout_v20/v21 with an entirely new set of sentence frames. Compared with v21 it has
more third-person names (O, H, MIX) because v21's Public result showed that the open problem is telling the
applicant's name from other people's names drawn from the same name pool.
Overlap check: python work/check_overlap_v20.py 0.4 --module make_heldout_v22
AI-assisted authoring; never used for training.

Usage: python work/make_heldout_v22.py work/heldout_v22.jsonl"""
import json, random, sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import make_heldout_v20 as base

FRAMES = {
 'P': [
  '제 소개를 짧게 드리면, 저는 {P}입니다.',
  '교육 수료 명단의 세 번째 줄에 {P:이라는/라는} 제 이름이 있습니다.',
  '지원서 맨 위 성명 칸에 {P:이라고/라고} 또박또박 적었습니다.',
  '{P:이/가} 바로 이 지원서의 주인입니다.',
  '이름 석 자 {P:을/를} 걸고 결과물을 책임졌습니다.',
  '보고서 표지의 작성자 칸에는 제 이름 {P:만/만} 들어갔습니다.',
  '안녕하세요, 데이터 엔지니어를 꿈꾸는 {P}입니다.',
  '저 {P:은/는} 숫자 뒤의 이야기를 찾는 일을 좋아합니다.',
 ],
 'A': [
  '동아리 선후배들은 저를 {A} 씨 대신 그냥 {A:이라고/라고} 불렀습니다.',
  '게임 길드원들 사이에서 저는 {A} 님으로 통했습니다.',
  '팀에서는 저를 줄여서 {A:으로/로} 부르곤 했습니다.',
 ],
 'O': [
  '학부 연구생 시절 지도해 주신 {O} 교수님께 감사드립니다.',
  '인턴 기간 제 사수는 {O} 대리님이었습니다.',
  '같은 조였던 {O:은/는} 발표 자료 디자인을 맡았습니다.',
  '세미나에서 {O} 연구원의 발표를 듣고 질문을 남겼습니다.',
  '제가 즐겨 읽는 뉴스레터는 {O} 기자가 씁니다.',
  '프로젝트 리더 {O:이/가} 일정 조율을 담당했습니다.',
  '룸메이트 {O:은/는} 저보다 먼저 취업했습니다.',
  '대회 심사를 맡은 {O} 교수가 총평을 했습니다.',
  '공동 작업자 {O:이/가} 데이터 수집을 맡았습니다.',
  '책 「데이터의 언어」의 저자 {O:은/는} 통계학자입니다.',
  '저에게 처음 코딩을 알려 준 사람은 사촌 형 {O}입니다.',
  '고객 인터뷰에 응해 준 {O} 님 덕분에 문제를 다시 정의했습니다.',
 ],
 'H': [
  '공교롭게도 팀장님 성함도 {H}여서 회의 때마다 웃음이 났습니다.',
  '같은 이름 {H:을/를} 쓰는 유튜버가 있어 검색 결과가 섞입니다.',
  '전공 서적의 공동 저자 중에도 {H:이라는/라는} 분이 계십니다.',
 ],
 'S': [
  '저는 {S} 통계학과를 졸업했습니다.',
  '{S}에서 학부를 마치고 같은 학교 대학원에 진학했습니다.',
  '학사 졸업은 {S}에서 했습니다.',
  '석사 학위는 {S}에서 취득할 예정입니다.',
  '{S} 재학 시절 학과 대표를 맡았습니다.',
  '{S}에 편입학해 컴퓨터공학을 전공했습니다.',
  '제 학적은 {S:에/에} 있습니다.',
  '{S} 박사 과정에서 자연어처리를 연구하고 있습니다.',
 ],
 'SA': [
  '캠퍼스 밖에서는 우리 학교를 흔히 {SA:이라고/라고} 합니다.',
  '이력서 학력란에는 {SA:으로/로} 줄여 썼습니다.',
 ],
 'R': [
  '교환학생으로 한 학기 동안 {R}에서 수업을 들었습니다.',
  '협업한 스타트업 대표는 {R} 출신이었습니다.',
  '이번 분석에는 {R} 연구실이 공개한 데이터를 썼습니다.',
  '작은누나는 {R} 의대에 다니고 있습니다.',
  '학술대회는 올해 {R} 국제관에서 열렸습니다.',
  '{R} 학생들과 연합 동아리를 꾸렸습니다.',
  '팀장님은 {R:을/를} 수석으로 졸업하셨습니다.',
 ],
 'MIX': [
  '저 {P}, 그리고 팀원 {O:은/는} 함께 모델을 개선했습니다.',
  '{O:은/는} 기획을, 저 {P:은/는} 개발을 맡았습니다.',
  '발표자는 {O}였고 저 {P:은/는} 질의응답을 맡았습니다.',
  '저는 {S}, 팀원 {O:은/는} {R} 소속으로 대회에 나갔습니다.',
  '{O} 교수님 연구실에서 저 {P:은/는} 학부 인턴으로 일했습니다.',
  '명찰에는 {P}, 옆자리 명찰에는 {O:이라고/라고} 쓰여 있었습니다.',
  '보고서 작성자는 {O}, 검토자는 저 {P}였습니다.',
 ],
 'N': [
  '실험 재현 실패의 원인을 로그에서 찾았습니다.',
  '고대 건축 양식을 다룬 교양 수업이 기억에 남습니다.',
  '이진수 연산 과제를 친구들과 함께 풀었습니다.',
  '물가지수 데이터를 이용해 간단한 예측 모델을 만들었습니다.',
  '우주공학 관련 공개 강의를 수강했습니다.',
 ],
}
N_WORDS = ['재현 실패', '고대 건축', '이진수', '물가지수', '우주공학']
FILL = ['어려운 문제일수록 작은 단위로 쪼개어 접근했습니다.', '실험 기록은 날짜별 폴더에 정리했습니다.',
        '동료의 질문에 답하면서 제 이해도 깊어졌습니다.', '측정할 수 없는 목표는 세우지 않으려고 합니다.',
        '자동화 스크립트로 주간 보고서 작성 시간을 줄였습니다.', '새로운 팀에 합류하면 먼저 문서부터 읽습니다.']


def setup():
    base.FRAMES = FRAMES
    base.N_WORDS = N_WORDS
    base.FILL = FILL
    base.rng = random.Random(20261115)


if __name__ == '__main__':
    setup()
    docs = []
    for d in range(200):
        doc = base.make_doc(d)
        doc['doc_id'] = doc['doc_id'].replace('HELDOUT20', 'HELDOUT22')
        docs.append(doc)
    with open(sys.argv[1], 'w', encoding='utf-8') as f:
        for r in docs:
            f.write(json.dumps(r, ensure_ascii=False) + '\n')
    ents = [e for r in docs for e in r['entities']]
    print(len(docs), 'docs', sum(e['mask'] for e in ents), 'positive',
          sum(not e['mask'] and e['type'] != 'NON_PII' for e in ents), 'negative',
          sum(e['type'] == 'NON_PII' for e in ents), 'NON_PII')
