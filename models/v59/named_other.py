"""v59: a full name in an 'X(이)라는 이름' frame is someone else's when the frame says so.
In Train / Validation / v3style_dev all 83 names in this frame are the applicant's, always with '이름을 적었습니다 /
이름으로 활동했습니다 / 이름이 적혀 있습니다'. Removed only on explicit evidence:
  - '이름의 N' (someone / something bearing the name: '윤민준이라는 이름의 가수')
  - '이름을 (처음) 듣다 / 보다 / 알게 되다 / 기억하다' (encountering a name)
  - the clause subject right before the name is another person ('심사위원은 X라는 이름을 썼습니다') and the clause
    has no first person after the subject."""
import re
from relation_features import CLASSES
FRAME=re.compile(r'(?:이)?라는\s*(?:이름|성명|본명)')
BEARER=re.compile(r'(?:이)?라는\s*(?:이름|성명|본명)의\s*[가-힣]')
HEARD=re.compile(r'(?:이)?라는\s*(?:이름|성명|본명)을\s*(?:처음\s*|우연히\s*|종종\s*|자주\s*)?(?:듣|들었|들은|들어|보았|봤|본\s|보고|알게|알았|기억|떠올|접했|접하)')
ROLE=re.compile(CLASSES['role']+r'|사촌|조카|삼촌|이모|고모|룸메이트|짝꿍|파트너|배우자|남편|아내|자녀|아들|딸|분(?![가-힣])|사람|가수|선수|캐릭터|손님|고객|면접관|위원')
FIRST=re.compile(r'(?<![가-힣])(?:저는|제가|저도|저와|저를|저의)(?![가-힣])')
CLAUSE=re.compile(r'[.!?,;]|지만|는데|으나|면서|이고|이며')
def reason(text,p):
    if p['type']!='PERSON' or p['end']-p['start']!=3 or not FRAME.match(text,p['end']):return None
    if BEARER.match(text,p['end']):return 'name_bearer'
    if HEARD.match(text,p['end']):return 'name_heard'
    lo=max([m.end() for m in CLAUSE.finditer(text,0,p['start'])],default=0);L=text[lo:p['start']]
    # the nearest topic / subject word before the name; first person only counts after it
    # ('제가 만난 심사위원은 X라는 이름을 썼습니다' is the judge's name)
    subs=list(re.finditer(r'([가-힣]+?)(?:은|는|이|가)(?=\s)',L))
    if subs:
        sub=subs[-1]
        if ROLE.search(sub.group(1)) and not re.fullmatch(r'저|나|제',sub.group(1)) and not FIRST.search(L,sub.end()):
            return 'other_subject'
    return None
def drop_named_other(text,preds):
    return [p for p in preds if not reason(text,p)]
