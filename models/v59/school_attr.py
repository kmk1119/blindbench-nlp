"""v53: a school or name-shaped word that the clause explicitly ties to someone else (explicit evidence only, like v52).

Found by rewriting the remaining generator trap families in new wording (runs/v51dev/make_trap3.py):
  school_of_other_person - 'S 출신인 선임의', 'S 교수의', 'S 졸업생인 디자이너' : the school describes another noun
                           (not 저/제, not a time noun 시절/때/당시, and not '저는 S 출신인 개발자입니다' describing the applicant)
                           Train+Val gold: 92 other, 0 own.
  affiliation_of_other   - '원저자 소속은 S', '연구자의 대학 시절 소속은 S' : a role noun owns the 소속 (gold: 21 other, 0 own;
                           '제 대학 시절의 소속은 S' stays the applicant's)
  subject_is_other       - 'S 학부생입니다' whose clause subject is a role noun and no 저는/제가 (gold: 0 either way)
  word_after_school      - a 3-syllable 'name' with an unknown given name right after a school name ('경희대학교 연구실');
                           gold never has a name right after a school name.
v52 marked these as the applicant's: 41 + 41 + 14 in the design set, 65 in a fresh set; nothing is removed without evidence."""
import re
from relation_features import CLASSES
ROLE=re.compile(CLASSES['role'])
PN=r'(?:출신|졸업생|학생|학부생|대학원생|재학생|동문|교수|연구원|직원)'
ATTR_OF_OTHER=re.compile(r'\s*'+PN+r'(?:인|이던|이었던|의)\s+(?!(?:저|제)(?:[는의가를]|\s)|(?:시절|때|당시|무렵|시기|기간|중)(?![가-힣]))([가-힣]+)')
SCHOOL_END=re.compile(r'[가-힣]+(?:대학교|대학원|대학|기술원|대)\s$')
def reason(text,p,given):
    a,b,t=p['start'],p['end'],p['type']
    lo=max([m.end() for m in re.finditer(r'[.!?,;]|지만|는데|으나',text[:a])],default=0);L=text[lo:a]
    if t=='SCHOOL':
        m2=ATTR_OF_OTHER.match(text,b)
        if m2:
            # 'S 출신인 개발자입니다' describes the clause subject: the applicant's when the subject is 저/제가
            noun_end=m2.start(1)+len(re.match(r'[가-힣]+?(?=입니다|이었습니다|였습니다|이고|이며|이다|$)',m2.group(1)).group(0))
            pred=re.match(r'(?:입니다|이었습니다|였습니다|이고|이며|이다)',text[noun_end:])
            if not (pred and re.search(r'(?<![가-힣])(?:저는|제가|저도)',L)):return 'school_of_other_person'
        m=re.search(r'((?:[가-힣]+\s+){1,3})소속(?:은|이)\s*$',L)
        if m:
            words=[w[:-1] if w.endswith('의') else w for w in m.group(1).split()]
            if any(ROLE.search(w) for w in words) and not any(w in('제','저') for w in words):return 'affiliation_of_other'
        # 'S 학부생입니다' whose clause subject is a role noun ('제 실험 파트너는 S 학부생입니다')
        if re.match(r'\s*'+PN+r'(?:입니다|이었습니다|였습니다|이다|이고|이며|이었고|였고)',text[b:]):
            sub=re.match(r'\s*(?:제\s+|저의\s+)?(?:[가-힣]+\s+){0,3}?([가-힣]+)(?:은|는|이|가)\s',L)
            if sub and ROLE.search(sub.group(1)) and not re.search(r'(?<![가-힣])(?:저는|제가)',L):return 'subject_is_other'
    if t=='PERSON' and b-a==3 and text[a+1:b] not in given and SCHOOL_END.search(text[max(0,a-20):a]):
        return 'word_after_school'
    return None


def drop_school_attr(text, predictions, given):
    return [p for p in predictions if reason(text, p, given) is None]
