"""v27: the counterfactual 'other' sentence of a self statement.

The data contains counterfactual pairs: a self sentence and the same sentence with the first-person word replaced
by another person ("제가 석사학위를 받은 대학은 X" / "팀원이 석사학위를 받은 대학은 X", "제가 맡은 ... 책임자는 X" /
"동료가 맡은 ... 책임자는 X", "제가 사용한 활동명은 X" / "친구가 사용한 활동명은 X"). The rest of the document is
identical, so the same name or school also appears as the applicant's elsewhere and pulls the 'other' version up.

Rule: within the candidate's clause, a role noun followed by 의/이/가/은/는 (an other-person possessor or subject)
appears before the candidate, no first-person word does, the candidate is not inside a quotation, and no word that
implies the applicant (모교, 본명) appears. Measured on Train, Validation and every development set: no gold hit."""
import re

from relation_features import CLASSES

# v38: role nouns outside the feature lexicon, used by the rules only (the model features are unchanged).
EXTRA_ROLE = (r'(?<!지원 )(?<!지원)동기(?!부여)|동창|룸메이트|선임|후임|사수|조교|사촌|삼촌|이모|고모|할머니|할아버지|'
              r'매니저|코치|튜터|연사|패널|사회자|진행자|면접관|은사|상관|의뢰인')
ROLE = CLASSES['role'] + '|' + EXTRA_ROLE

SELF = re.compile(r'(?<![가-힣])(?:제(?=\s)|제가|저의|저는|저를|저와|저도|저에게|본인|지원자|우리)|모교|본명')
OTHER_NP = re.compile(r'(?:' + ROLE + r')(?:들)?(?:의|이|가|은|는)(?=\s)')
BOUND = re.compile(r'[.!?\n]|[,;]|지만|는데|으나|면서|이고|이며|(?<=[교대원텍스우수리주래하서지유루해])가(?:고|며)|했고|었고|였고|았고')


def other_agent(text, candidate):
    a = candidate[0]
    lo = max((m.end() for m in BOUND.finditer(text, 0, a)), default=0)
    left = text[lo:a]
    if left.rfind('“') > left.rfind('”'):
        return False
    return bool(OTHER_NP.search(left)) and not SELF.search(left)
