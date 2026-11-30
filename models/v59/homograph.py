"""v48: school abbreviations that are also ordinary words need their full school name.

'연대' (solidarity) and '고대' (ancient) are ordinary words as well as abbreviations of 연세대학교 and 고려대학교.
In all 2,600 Train and Validation documents, every applicant's '연대' (71) and '고대' (74) comes with the full name
of the same school annotated as the applicant's in the same document. A predicted '연대' / '고대' with no predicted
연세... / 고려... school in the document is the ordinary word ('학생회 연대 사업', '고대 유적') and is removed, unless an education word
follows it directly ('연대 졸업')."""

import re

FULL = {'연대': '연세', '고대': '고려'}
# Kept without the full name when an education word follows directly ('연대 졸업이라고만 적었습니다').
EDUCATION_AFTER = re.compile(r'\s*(?:졸업|출신|재학|입학|편입|학번|동문)')


def drop_homograph_abbreviations(text, predictions):
    schools = [text[p['start']:p['end']] for p in predictions if p['type'] == 'SCHOOL']
    out = []
    for p in predictions:
        s = text[p['start']:p['end']]
        if (p['type'] == 'SCHOOL' and s in FULL
                and not any(x.startswith(FULL[s]) and len(x) > 2 for x in schools)
                and not EDUCATION_AFTER.match(text, p['end'])):
            continue
        out.append(p)
    return out
