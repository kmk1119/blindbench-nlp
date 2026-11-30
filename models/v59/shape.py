"""v39: surface-shape filter on the final predictions.

Gold PERSON spans never end with a particle or verb ending (Train, Validation and every development set: the last
syllable is one of 33 name syllables). Spans such as '위에는', '편이고', '주십사', '표기를', '똑같' come from
name-like positions ("제 이름은 똑같이 X", "제 이름 X를 기억해 주십사") and are removed.
'X도' right after an alias cue ("제 별칭 하린도 적혀") is trimmed to the name part when that part is the given name
of a full name predicted in the same document.
SCHOOL spans that are a college or school type rather than a school name ('공과대학', '전문대') are removed.
Only the texts and predictions are used."""
import re

BAD_LAST = set('는를고며사같에')
GENERIC_SCHOOL = re.compile(r'^(?:공과|인문|사범|자연과학|사회과학|경영|경상|의과|약학|법과|예술|미술|음악|간호|공학|'
                            r'생활과학|농업생명과학|정보과학|전문|단과|일반)대(?:학)?$')


def shape_filter(text, predictions):
    full = [text[e['start']:e['end']] for e in predictions if e['type'] == 'PERSON' and e['end'] - e['start'] == 3]
    given = {n[1:] for n in full}
    out = []
    for e in predictions:
        s = text[e['start']:e['end']]
        if e['type'] == 'PERSON':
            if s[-1] in BAD_LAST:
                continue
            if s.endswith('도') and len(s) >= 3 and s[:-1] in given:
                e = {'start': e['start'], 'end': e['end'] - 1, 'type': 'PERSON'}
        elif GENERIC_SCHOOL.match(s):
            continue
        out.append(e)
    return out
