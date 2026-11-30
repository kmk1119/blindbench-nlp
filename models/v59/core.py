"""v12 scoring plus a frame-independent relation score (v16)."""
import re

from v11_core import ScopedExtractor as OriginalExtractor, scoped_model
from v11_core import predict as original_predict, Extractor, make_lexicon
from previous import quote_spans
from relation_features import relation_features, word_class
from attribute import other_attribute, other_possession
from alias_anchor import alias_without_anchor
from other_agent import other_agent
from school_context import other_school

# v23: threshold shift for name-like PERSON candidates (log-odds). Chosen on development data only:
# 0.5 / 1.0 / 1.5 all improved; 2.0 added 28 false positives on Validation, so 1.0 keeps a margin.
NAME_OFFSET = 1.0

NAME_RULES = (
    r'(?:이름|성명|본명)(?:은|는|이|가|:)?\s+[“"「]?([가-힣]{2,4}?)(?=입니다|이라고|이라는|라는|[을를이가]\s|[”"」])',
    r'(?<![가-힣])저는\s+([가-힣]{2,4}?)(?=입니다|이라고|이라는|라는|[이고며]\s)',
    r'(?:별명|필명|별칭|활동명|닉네임)(?:은|는|이|가)?\s+[“"「]?([가-힣]{1,6}?)(?=입니다|이라고|라는|라고|이었습니다|였습니다|[”"」])',
    r'(?<![가-힣])저를\s+([가-힣]{1,6}?)(?=이라고\s*불|라고\s*불)',
)

class ScopedExtractor(OriginalExtractor):
    expand_names = True
    quote_context = True
    relation = None

    def __init__(self, lex):
        super().__init__(lex)
        self.lexsets = {kind: set(names) for kind, names in lex.items()}

    def vocabulary(self, model):
        if 'COMMON' not in self.lexsets:
            self.lexsets['COMMON'] = set(model.get('common', ()))
            if 'given' in model:
                self.lexsets['GIVEN'] = set(model['given']) | set(model.get('given_extra', ()))
        return self.lexsets

    def relation_score(self, text, candidate, candidates):
        model = self.relation
        weights = model['weights']
        return model['intercept'] + sum(
            weights.get(key, 0.) * value
            for key, value in relation_features(text, candidate, candidates, self.vocabulary(model)).items())

    def adjust_score(self, text, candidate, candidates, score):
        if not self.relation:
            return score
        score = score + self.relation['scale'] * self.relation_score(text, candidate, candidates)
        # v23: a PERSON candidate that looks like a real name (a known name, or a given-name part / alias seen in
        # training) gets a lower decision threshold. Name-like ordinary words (최종적, 마지막) keep the old one.
        if candidate[2] == 'PERSON' and self.looks_like_name(text[candidate[0]:candidate[1]]):
            score += NAME_OFFSET
        # v24: stated as another person's attribute ("○○○의 학적은 X", "외부 저자 이름은 X") -> not the applicant's.
        # v33: another person is recognised by name shape (known surname + two syllables) as well, so the rules
        # also work for names whose given part never appeared in training.
        if (other_attribute(text, candidate, candidates, self.person_shape)
                or other_possession(text, candidate, candidates, self.person_shape)  # v25
                or alias_without_anchor(text, candidate)  # v26
                or other_agent(text, candidate)  # v27
                # v34: a school marked as unrelated / someone else's, and anything nested in it ('가람' in '가람대학교')
                or any(x <= candidate[0] and candidate[1] <= y and other_school(text, (x, y, t))
                       for x, y, t in candidates if t == 'SCHOOL')):
            score = min(score, -20.0)
        return score

    def looks_like_name(self, surface):
        given = self.relation.get('given')
        if given is None:
            return False
        if not hasattr(self, '_given'):
            # v33: given names seen only in Validation are known at inference (relation.given_extra).
            self._given = set(given) | set(self.relation.get('given_extra', ()))
        if surface in self.lexsets.get('PERSON', ()):
            return True
        return (len(surface) == 3 and surface[1:] in self._given) or (len(surface) == 2 and surface in self._given)

    def person_shape(self, surface):
        """v33: a known name, or three Hangul syllables starting with a surname seen in training."""
        if self.looks_like_name(surface):
            return True
        if not hasattr(self, '_surnames'):
            self._surnames = {n[0] for n in self.lexsets.get('PERSON', ()) if len(n) == 3}
        if not (len(surface) == 3 and surface[0] in self._surnames and all('가' <= c <= '힣' for c in surface)):
            return False
        # Ordinary words that start with a surname syllable ('신청서', '이력서') are not people: drop words seen in
        # training only as ordinary words, and words in any relation word class (record, role, education ...).
        if surface in self.relation.get('common', ()) or word_class(surface) != 'plain':
            return False
        return True

    def propose(self, text):
        found = set(super().propose(text))
        if self.expand_names:
            for pattern in NAME_RULES:
                for match in re.finditer(pattern, text):
                    start, end = match.span(1)
                    cuts = list(re.finditer(r'[.!?;\n]', text[:start]))
                    boundary = cuts[-1].end() if cuts else 0
                    left = text[boundary:start]
                    own = list(re.finditer(r'저는|제가|저의|저를|(?<![가-힣])제\s', left))
                    other = list(re.finditer(r'동료|친구|팀원|저자|교수|연구자|강연자', left))
                    own_position = own[-1].start() if own else -1
                    other_position = other[-1].start() if other else -1
                    personal = own_position > other_position
                    record = bool(re.search(r'지원서|신청서|성명란',left)) and not other
                    school_alias = re.search(r'(?:학교|모교|학력|대학).*?(?:줄|약칭|이름)',left)
                    if (personal or record) and not school_alias:
                        found.add((start, end, 'PERSON'))
        return sorted(found)


def quote_role(text, start, end):
    left = text[max(0, start-120):start]
    right = text[end+1:end+121]
    sentence_break = list(re.finditer(r'[.!?\n]', left))
    if sentence_break:
        left = left[sentence_break[-1].end():]
    next_break = re.search(r'[.!?\n]', right)
    if next_break:
        right = right[:next_break.start()]
    external_before = re.search(
        r'(?:소설|책|인터뷰|자료집|작품|영화|드라마)[^“”"「」.!?]{0,45}(?:에는|에서|속|대사|발언)\s*$', left)
    external_after = re.search(
        r'^(?:라는|이라는|라고|는|은)?[^.!?]{0,25}'
        r'(?:주인공|등장인물|책\s*속\s*인물|소설\s*속\s*인물|교수|저자)'
        r'[^.!?]{0,15}(?:말|발언|대사|인용)', right)
    if external_before or external_after:
        return 'other'
    own_before = (
        re.search(r'(?:제가|저는|저의|제\s)', left)
        and re.search(r'자기소개|지원서|소개문|소개|신청서|서명', left)
        and re.search(r'작성|쓴|썼|보낸|남긴|적은|정리', left)
    )
    own_after = re.search(
        r'^(?:라고|이라고|라며|라면서|는|은)?\s*(?:제가|저는)'
        r'[^.!?]{0,20}(?:자기소개|답변|대답|소개했|말했)', right)
    if own_before or own_after:
        return 'self'
    return None


def predict(text, extractor, weights, intercept, threshold):
    spans = original_predict(text, extractor, weights, intercept, threshold)
    if not extractor.quote_context:
        return spans
    covered = []
    for start, end in sorted(quote_spans(text), key=lambda pair:(pair[0],-pair[1])):
        if any(a <= start and end <= b for a,b in covered):
            continue
        role = quote_role(text,start,end)
        if role is None:
            continue
        covered.append((start,end))
        if role == 'other':
            spans = [span for span in spans
                     if not (start < span['start'] and span['end'] <= end)]
        if role == 'self':
            local = type(extractor)(extractor.lex)
            local.expand_names = extractor.expand_names
            local.quote_context = False
            local.relation = extractor.relation
            body = text[start+1:end]
            predictions = original_predict(body,local,weights,intercept,threshold)
            for span in predictions:
                shifted = dict(span,start=span['start']+start+1,
                               end=span['end']+start+1)
                if not any(shifted['start'] < old['end']
                           and old['start'] < shifted['end'] for old in spans):
                    spans.append(shifted)
    return sorted(spans,key=lambda span:(span['start'],span['end'],span['type']))
