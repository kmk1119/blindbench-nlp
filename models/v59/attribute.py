"""v24: a name or school stated as somebody else's attribute is not the applicant's.

"해설을 맡은 ○○○의 학적은 X에 있었다", "외부 저자 이름은 X입니다": the candidate X directly follows
'<another person> (의) <attribute noun> (은/는/이/가)', so X belongs to that person.
<another person> is a role noun (교수, 저자, 동료, ... from relation_features.CLASSES['role']) or another
name candidate that looks like a real name (known name, or a known given-name part).
Not applied when a first-person word appears earlier in the sentence ("제 발표 자료에 쓰인 발표자 성명은 X").
Measured on Train, Validation and every development set: it never fires on a gold entity."""
import re

from relation_features import CLASSES

# v38: role nouns outside the feature lexicon, used by the rules only (the model features are unchanged).
EXTRA_ROLE = (r'(?<!지원 )(?<!지원)동기(?!부여)|동창|룸메이트|선임|후임|사수|조교|사촌|삼촌|이모|고모|할머니|할아버지|'
              r'매니저|코치|튜터|연사|패널|사회자|진행자|면접관|은사|상관|의뢰인')
ROLE = CLASSES['role'] + '|' + EXTRA_ROLE

ATTR = r'(?:이름|성명|본명|학적|학력|모교|출신\s*학교|출신\s*대학|최종\s*학력|학위\s*기관|졸업\s*학교)'
PATTERN = re.compile(r'(?:(' + ROLE + r')(?:들)?|(\S+?))\s*(?:의)?\s*' + ATTR +
                     r'(?:란에는|란은|은|는|이|가|에는)?\s*[“"]?$')
SELF = re.compile(r'(?<![가-힣])(?:제(?=\s)|제가|저의|저는|저를|저와|본인|지원자)')


def other_attribute(text, candidate, candidates, is_name):
    a = candidate[0]
    lo = max((m.end() for m in re.finditer(r'[.!?\n]', text[:a])), default=0)
    left = text[lo:a]
    m = PATTERN.search(left)
    if not m:
        return False
    if m.group(2):
        start = lo + m.start(2)
        word = m.group(2)[:-1] if m.group(2).endswith('의') else m.group(2)
        # The name candidate must cover the whole word ('지원' inside '지원자' does not count).
        if not any(x == start and y - x == len(word) and t == 'PERSON' and (x, y) != candidate[:2]
                   and is_name(text[x:y]) for x, y, t in candidates):
            return False
    return not SELF.search(left[:m.start()])


# v25: the same idea when a short noun phrase sits between the explicit possessive and the candidate:
# "○○○의 자기소개에는 X에서 공부했다", "동료의 졸업증명서는 X에서", "동료의 이력서 성명은 X".
# The possessive '의' is explicit, so an earlier first-person word ("제가 읽은 ○○○의 ...") does not make it the
# applicant's; a first-person word inside the phrase ("친구의 추천으로 저는 X") does.
CHAIN = re.compile(r'(?:(' + ROLE + r')(?:들)?|(\S+?))의\s+((?:\S+\s+){0,2}\S+?'
                   r'(?:은|는|이|가|에는|란에는|란은))\s*[“"]?$')


def other_possession(text, candidate, candidates, is_name):
    a = candidate[0]
    lo = max((m.end() for m in re.finditer(r'[.!?\n]', text[:a])), default=0)
    m = CHAIN.search(text[lo:a])
    if not m or SELF.search(m.group(3)):
        return False
    if m.group(2):
        start, word = lo + m.start(2), m.group(2)
        return any(x == start and y - x == len(word) and t == 'PERSON' and (x, y) != candidate[:2]
                   and is_name(text[x:y]) for x, y, t in candidates)
    return True
