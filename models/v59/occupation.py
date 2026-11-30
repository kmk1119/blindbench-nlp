"""v47: a name written right after an occupation noun is another person's ("축구 선수 황우주가", "가수 노수빈이",
"작가 X"), even when it is the applicant's own name (a namesake).

In Train and Validation the namesake mentions follow 작가 / 연구자 / 음악가 / 평론가 / 사진가 / 기자 / 강사 / 저자;
no applicant name in Train, Validation or any development set follows one of the nouns below."""
import re

OCC = set('''작가 연구자 음악가 평론가 사진가 기자 강사 저자 가수 선수 배우 유튜버 감독 화가 소설가 시인 교수 박사 개그맨
코미디언 아나운서 앵커 모델 스트리머 크리에이터 디자이너 정치인 의사 변호사 성우 작곡가 피아니스트 바이올리니스트 요리사
셰프 웹툰작가 만화가 기업인 사업가 운동선수 래퍼 아이돌 연예인 방송인 해설가 칼럼니스트 번역가 일러스트레이터 탤런트
감독님 교수님 선생님 박사님 작가님 기자님'''.split())
PREV = re.compile(r'(\S+) $')


def drop_occupation_names(text, predictions):
    out = []
    for p in predictions:
        if p['type'] == 'PERSON':
            m = PREV.search(text, max(0, p['start'] - 20), p['start'])
            if m and m.group(1) in OCC:
                continue
        out.append(p)
    return out
