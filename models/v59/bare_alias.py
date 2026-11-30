"""v58: a 2-syllable PERSON (given-name alias or surname + one-syllable name) needs an alias / identity cue or a
self-introduction frame, even when it equals the given part of the applicant's full name (v57 exempted that case).
All 504 gold two-syllable aliases in Train / Validation / v3style_dev carry such a cue."""
import re
from word_name import ID_NOUN,NAMING,SELF_INTRO_R,THING_TOPIC
LEFT=re.compile(r'별칭|별명|닉네임|필명|활동명|대화명|사용자명|계정명|아이디|호칭|애칭|예명|가명|이름|성명|본명|실명|표기|부를|부르|불러|불렀|불리|줄여|약칭|저를|저에게|제게')
RIGHT=re.compile(r'\s*(?:(?:이)?라고|(?:이)?라는|(?:이)?란|(?:으로|로)\s*(?:부르|불|통|적|표기|서명|쓰|썼|사용|기재|등록)|에서\s*따|\s*표기)')
def reason(text,p,preds):
    if p['type']!='PERSON' or p['end']-p['start']!=2:return None
    s=text[p['start']:p['end']]
    lo=max([m.end() for m in re.finditer(r'[.!?]',text[:p['start']])],default=0);L=text[lo:p['start']]
    if LEFT.search(L) or RIGHT.match(text,p['end']) or ID_NOUN.search(L) or NAMING.match(text,p['end']):return None
    if SELF_INTRO_R.match(text,p['end']) and not THING_TOPIC.search(L):return None
    return 'alias_without_full_or_cue'
def drop_bare_aliases(text,preds):
    return [p for p in preds if not reason(text,p,preds)]
