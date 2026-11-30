"""v34: two clause-level signs that a school is not the applicant's.

1. Unrelated: the clause says the school is mentioned regardless of the applicant's background
   ("출신과 무관하게 X에서 개최한 행사에 참석했습니다"): 무관하게/무관한/상관없이/관계없이.
2. Someone else's alumni: the school is followed by 졸업생/출신/동문/재학생 that describes another person
   ("X 졸업생인 동료의 이력서", "X 출신 선배", "X 졸업생의 이야기"); not when a first-person word follows.
Measured on Train, Validation and every development set: never fires on a gold entity."""
import re

from relation_features import CLASSES

BOUND = re.compile(r'[.!?\n]|[,;]|지만|는데|으나|면서|이고|이며|(?<=[교대원텍스우수리주래하서지유루해])가(?:고|며)|했고|었고|였고|았고|있고')
UNRELATED = re.compile(r'무관하게|무관한|상관없이|관계없이|관계없는|상관없는')
ALUMNI = re.compile(r'\s*(?:졸업생|출신|동문|재학생|졸업자)(?:인|이신|이었던|였던)?\s+(?:\S+\s+)?(?:' + CLASSES['role'] + r')'
                    r'|\s*(?:졸업생|출신|동문|재학생|졸업자)의\s+(?!학교|모교|학력)')
SELF = re.compile(r'(?<![가-힣])(?:제(?=\s)|제가|저의|저는|저도|본인)')


def other_school(text, candidate):
    a, b, kind = candidate
    if kind != 'SCHOOL':
        return False
    lo = max((m.end() for m in BOUND.finditer(text, 0, a)), default=0)
    m = BOUND.search(text, b)
    hi = m.start() if m else len(text)
    if UNRELATED.search(text[lo:hi]):
        return True
    return bool(ALUMNI.match(text, b)) and not SELF.search(text[b:hi][:12])
