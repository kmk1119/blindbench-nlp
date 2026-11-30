"""v56: a three-syllable 'name' whose given-name part is not a known given name needs naming evidence.

Any three-syllable word that starts with a surname syllable and takes a particle is a PERSON candidate. Ordinary words
never seen in training ('정리법', '기획안', '성실함', '도서관', '금요일') in first-person filler sentences ('제가 가장
신경 쓴 것은 정리법입니다', '저는 기획안을 높이기 위해') were predicted as the applicant's name in 39 of 590 sentences.
Such a candidate is kept only with naming evidence: an identity noun before it in the clause (이름·성명·지원자·서명·
작성자·명의 …), a naming verb after it (라고·이라는·으로 적/기재/표시/불), or '… X입니다/이고' whose topic is not a thing
noun (것·점·부분·목표·강점·방법 … : '신경 쓴 것은 X입니다' is a word, '간단히 소개하면 X입니다' is a name).
Train+Val gold with the real given-name list: 0 own names affected; even treating every given name as unknown only 4 of
1,787 own full-name mentions would lack such evidence."""
import re
ID_NOUN=re.compile(r'(?:이름|성명|본명|실명|지원자|서명|작성자|명의|신청자|제출자|발표자\s*성명|사용자명|계정명|주인|관리자|담당자\s*이름)'
                   r'(?:은|는|이|가|란|칸|에는|으로|도|:)?\s*(?:[가-힣]+\s+){0,3}?[“"「]?$')
NAMING=re.compile(r'(?:이라고|라고|이라는|라는|이란|란)|(?:으로|로)\s*(?:적|기재|서명|불|통|표시|등록|기록)')
SELF_INTRO_L=re.compile(r'(?<![가-힣])(?:저는|제가|저)\s*$')
SELF_INTRO_R=re.compile(r'(?:입니다|이고|이며|였습니다|이었습니다|이라고\s*합니다|라고\s*합니다|가고|가며)')
THING_TOPIC=re.compile(r'(?:것|점|부분|목표|강점|약점|방법|과제|주제|내용|분야|습관|가치|기준|요소|결과|문제|원칙|비결|무기|자산)(?:은|는|이|가)\s*$')
def reason(text,p,given):
    if p['type']!='PERSON' or p['end']-p['start']!=3:return None
    s=text[p['start']:p['end']]
    if s[1:] in given:return None
    lo=max([m.end() for m in re.finditer(r'[.!?,]',text[:p['start']])],default=0);L=text[lo:p['start']]
    if ID_NOUN.search(L) or NAMING.match(text,p['end']):return None
    if SELF_INTRO_R.match(text,p['end']) and not THING_TOPIC.search(L):return None
    return 'unknown_given_no_naming'


def drop_word_names(text, predictions, given):
    return [p for p in predictions if reason(text, p, given) is None]
