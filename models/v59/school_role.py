"""v55: a school the sentence explicitly gives to someone else or denies to the applicant (explicit evidence only).

Found in the remaining v54 false positives on local first-person sentences:
  applied_not_admitted - '저는 S에 지원했지만 합격하지 못했습니다', 'S에 원서를 냈지만 최종 합격하지는 못했습니다': applying to S
                         followed by a completed failure (합격하지 못·불합격·떨어졌·붙지 못) and no later 합격했/입학했
                         ('떨어질까 걱정했지만 결국 합격했습니다' stays the applicant's). Never occurs in Train+Val.
  subject_other_person - another person is the subject right before the school: '제 사촌은 S를 졸업했습니다',
                         '사촌 형은 S에서', '제 룸메이트가 S에 편입했습니다' (role nouns of relation_features + kinship words),
                         with no 저는/제가/저와 in the clause ('제 동생과 저는 모두 S를 졸업했습니다' stays).
                         Train+Val gold: 47 other, 0 own.
v54 marked these as the applicant's: 147 local, 194 in a fresh set; no correct answer lost in either."""
import re
from relation_features import CLASSES
ROLE=re.compile(CLASSES['role']+r'|사촌|사수|형(?![가-힣])|조카|삼촌|이모|고모|외삼촌|룸메이트|짝꿍|동기|파트너|배우자|남편|아내|자녀|아들|딸')
CLAUSE=re.compile(r'[,;]|지만|는데|으나|면서|이고|이며|했고|었고|였고|았고|있고|(?<=[교대원])가고')
SENT_END=re.compile(r'[.!?]')
APPLY=re.compile(r'\s*(?:에|을|를)\s*(?:지원|원서|응시|입학\s*원서|시험)')
FAIL=re.compile(r'합격하지(?:는|도)?\s*못|불합격|떨어졌|떨어지고|낙방|붙지(?:는|도)?\s*못')
PASS=re.compile(r'합격했|붙었|입학했|진학했|들어갔')
def bounds(text,a,b):
    lo=max([m.end() for m in SENT_END.finditer(text,0,a)],default=0)
    m=SENT_END.search(text,b);hi=m.start() if m else len(text)
    clo=max([m.end() for m in CLAUSE.finditer(text,lo,a)],default=lo)
    m=CLAUSE.search(text,b,hi);chi=m.start() if m else hi
    return lo,hi,clo,chi
def reason(text,p):
    if p['type']!='SCHOOL':return None
    a,b=p['start'],p['end'];lo,hi,clo,chi=bounds(text,a,b)
    # applied to S but was not admitted (failure may sit in the next clause: '지원했지만 합격하지 못했습니다')
    f=FAIL.search(text,b,hi) if APPLY.match(text,b) else None
    if f and not PASS.search(text,f.end(),hi):return 'applied_not_admitted'
    # another person is the subject right before the school: '제 사촌은 S를', '사촌 형은 S에서', '제 동생은 S에'
    sub=re.search(r'(?<![가-힣])((?:[가-힣]+\s+)?[가-힣]+?)(?:은|는|이|가)\s+$',text[max(clo,a-16):a])
    if sub and ROLE.search(sub.group(1)) and not re.search(r'(?<![가-힣])(?:저|나)(?![가-힣])',sub.group(1)):
        if not re.search(r'(?<![가-힣])(?:저는|제가|저도|저와|저를)|(?:와|과)\s*저',text[clo:a]):
            return 'subject_other_person'
    return None


def drop_school_role(text, predictions):
    return [p for p in predictions if reason(text, p) is None]
