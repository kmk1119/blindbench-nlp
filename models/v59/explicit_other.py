"""v52: remove a prediction only on explicit evidence in its own clause that it is not the applicant's.

Found by appending first-person trap sentences in new wording to Validation documents (runs/v51dev/make_trap_stress.py):
v50 marked as the applicant's the school in '제가 졸업한 곳은 A이지 B가 아닙니다' (36/36), the venue in '제가 참여한 해커톤은
B에서 열렸고' (38/38) and the namesake in '제 이름으로 검색하면 웹 개발자 X의 블로그' / '제 이름과 똑같은 X라는 사람' (63/63).
Three kinds of evidence, each checked on all 2,600 Train+Validation documents (own entities hit: 0):
  negated  - a negation attached to the entity before any other entity: 'B가 아닙니다', 'B 출신이 아니라', 'B에 입학하지 않았'
  venue    - a school directly followed by an event verb: 'B에서 열린', 'B가 주최한' (gold: 112 other, 0 own)
  namesake - namesake wording earlier in the clause ('동명이인', '같은 이름', '이름으로 검색') or '…라는 사람' after a name
             (gold: 328 other, 0 own)
Unlike v51 (which removed by default and lost 10 correct answers on Public) nothing is removed without such evidence."""
import re
# (a) negation attached to the entity: '{X}가 아닙니다', '{X} 출신이 아니라', '{X}에 입학하지 않았', '{X}에 다닌 적이 없'
NEG=re.compile(r'(?:이|가|은|는|을|를|에|에서|와|과|도)?\s*(?:출신|학생|졸업생|소속|재학생|동문)?(?:이|가|은|는)?\s*(?:아니|아닌|아닙)'
               r'|(?:을|를|에|에서)\s*(?:[가-힣]+\s*){0,2}?(?:[가-힣]*(?:하|다니|가|오|받)지\s*않|[가-힣]*\s*적(?:이|은)?\s*없)')
# (b) a school as the venue / organiser of an event
VENUE=re.compile(r'(?:에서|가|이|는|은)?\s*(?:열린|열렸|열리는|열릴|개최|주최|주관|진행된|진행한|운영하는|운영한)')
# (c) namesake wording before a name in the same clause / '…라는 사람'
NAMESAKE_LEFT=re.compile(r'동명이인|같은\s*이름|똑같은\s*이름|이름이\s*같|이름과\s*(?:같|똑같|동일)|이름으로\s*검색')
NAMESAKE_RIGHT=re.compile(r'(?:이)?라는\s*(?:사람|분|인물)')
CLAUSE=re.compile(r'[.!?,;]|지만|는데|으나|면서|이고|이며|했고|었고|였고|았고')
def reason(text,p,others):
    a,b,t=p['start'],p['end'],p['type']
    m=CLAUSE.search(text,b);hi=m.start() if m else len(text)
    right=text[b:hi]
    nxt=min([x for x,y,_ in others if x>=b],default=len(text))
    near=text[b:min(hi,nxt)]
    first=re.search(r'아니|아닌|아닙|않|없',near[:25])
    if NEG.match(near) and first:
        # a double negative affirms: 'A가 아닌 다른 곳에서 학위를 받은 적이 없습니다' (A is the applicant's)
        if not re.search(r'아니|아닌|아닙|않|없',right[first.end():]):return 'negated'
    if t=='SCHOOL' and VENUE.match(right):return 'venue'
    if t=='PERSON':
        lo=max([m.end() for m in CLAUSE.finditer(text,0,a)],default=0)
        if NAMESAKE_LEFT.search(text[lo:a]) or NAMESAKE_RIGHT.match(text,b):return 'namesake'
    return None


def drop_explicit_other(text, predictions):
    keys = [(p['start'], p['end'], p['type']) for p in predictions]
    return [p for p, k in zip(predictions, keys) if reason(text, p, [x for x in keys if x != k]) is None]
