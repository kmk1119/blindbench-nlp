"""Candidate ownership features based on local and document context."""
import re
from base_core import Extractor as BaseExtractor, make_lexicon, predict as score_candidates
from previous import ClauseContext, fictional_quote_reason, quote_spans

BOUNDARY = re.compile(r'[.!?;\n]|지만|으나|반면')
SELF = re.compile(r'(?<![가-힣])(?:저는|제가|저의|저를|저에게|제(?=\s)|본인(?:의)?|지원자(?:의)?)')
OTHER = re.compile(r'외부|타인|동료|친구|팀원|저자|교수|기자|연구자|강연자|발표자|인물')
RELATIONS = {
    'identity': re.compile(r'이름|성명|본명|서명|작성자|명의'),
    'alias': re.compile(r'별명|필명|별칭|활동명|닉네임|호칭|약칭|부르|불렸|줄여'),
    'education': re.compile(r'졸업|학위|학부|학력|재학|입학|출신|모교|편입|전공'),
    'reference': re.compile(r'참고|인용|제공|배포|주최|주관|개최|소속|발행|논문|서평|공개강좌|자료|공동'),
    'negation': re.compile(r'아니|않|없|무관|다른'),
}

class Extractor(BaseExtractor):
    def propose(self, text):
        return super().candidates(text)

    def candidates(self, text):
        candidates = self.propose(text)
        self.context = {}
        quotes = quote_spans(text)
        cuts = list(BOUNDARY.finditer(text))
        for start, end, kind in candidates:
            left_edge = max((m.end() for m in cuts if m.end() <= start), default=0)
            right_edge = min((m.start() for m in cuts if m.start() >= end), default=len(text))
            left = text[max(left_edge, start-48):start]
            right = text[end:min(right_edge,end+48)]
            quoted = any(a < start and end <= b for a,b in quotes)
            self.context[start,end,kind] = left, right, quoted
        self.anchors = {}
        for candidate, (left, right, quoted) in self.context.items():
            a,b,kind = candidate
            if quoted:
                continue
            explicit = (
                re.search(r'(?:제|저의)\s+(?:이름|성명|본명|별명|필명|출신\s*학교|모교)\S*\s*$', left)
                or (kind == 'PERSON' and re.search(r'저는\s*$', left)
                    and re.match(r'(?:입니다|이고|이며|이라고)', right))
                or (kind == 'SCHOOL' and re.match(r'(?:를|을|에서|에)\s*(?:졸업|재학|입학|편입|학위를)', right)
                    and not OTHER.search(left + right))
            )
            if explicit:
                self.anchors.setdefault((text[a:b],kind), []).append(candidate)
        return candidates

    def features(self, text, candidate, all_candidates):
        return self.context_features(text,candidate,all_candidates,BaseExtractor.features)

    def context_features(self, text, candidate, all_candidates, local_builder):
        f = local_builder(self,text,candidate,all_candidates)
        left,right,quoted = self.context[candidate]
        start,end,kind = candidate
        surface = text[start:end]
        prefix = kind + ':ownership:'
        def emit(name):
            f[prefix + name] = 1.0
        if quoted:
            emit('quoted')
        for side, context in (('left',left),('right',right)):
            for label, pattern in {'self':SELF,'other':OTHER,**RELATIONS}.items():
                distances = [len(context)-m.end() if side=='left' else m.start() for m in pattern.finditer(context)]
                if distances:
                    emit(side+':'+label)
                    if min(distances)<=12:
                        emit(side+':near:'+label)
        for owner,pattern in (('self',SELF),('other',OTHER)):
            matches=list(pattern.finditer(left))
            if matches:
                tail=left[matches[-1].end():]
                for label in ('identity','alias','education','reference'):
                    if RELATIONS[label].search(tail):
                        emit(owner+':'+label)
        # Same spelling elsewhere provides evidence only when the local role agrees.
        exact=any(c!=candidate for c in self.anchors.get((surface,kind),()))
        alias=any(t==kind and (s.endswith(surface) if kind=='PERSON' else s.startswith(surface))
                  and len(s)>len(surface)>=2 for s,t in self.anchors)
        for label, present in (('repeat',exact),('alias_link',alias)):
            if present:
                emit(label)
                for role,pattern in {'self':SELF,'other':OTHER,**RELATIONS}.items():
                    if pattern.search(left+right):
                        emit(label+':'+role)
        if re.search(r'(?<![가-힣])(?:제|저의)\s+(?:[가-힣]+\s+){0,2}(?:이름|성명|본명|서명)(?:에는|은|이|란에|으로)?\s*$', left):
            emit('explicit_owned_name')
        return f

def predict(text,extractor,weights,intercept,threshold):
    spans = score_candidates(text,extractor,weights,intercept,threshold)
    return [span for span in spans if fictional_quote_reason(text,span) is None]
class MixedExtractor(Extractor):
    def __init__(self, lex):
        super().__init__(lex)
        self.clause = ClauseContext(BaseExtractor(lex))

    def features(self, text, candidate, all_candidates):
        def local(_, text, candidate, all_candidates):
            return self.clause.features(text,candidate,all_candidates)
        return self.context_features(text,candidate,all_candidates,local)
class ScopedExtractor(MixedExtractor):
    """Use additional ownership evidence at candidates with a role or link signal."""
    scales = {'explicit': 1, 'linked': 2, 'repeat_external': 1, 'repeat': 1}
    direct_bonus = 3
    record_bonus = 1
    external_link_scale = 2
    attribution_penalty = 1

    def self_identity_evidence(self, left, right, quoted, features, kind):
        if kind != 'PERSON':
            return None
        if quoted and not features.get(kind + ':own_quote'):
            return None
        if re.search(r'아니|아닌|아닐|아님|아닙|않|없|무관|다른', left + ' ' + right):
            return None
        if self.external_attribution(kind, left, right):
            return None
        # Right-side self-reference supplies the identity after the mention.
        if re.match(r'(?:이|가|은|는)?\s*저(?:입니다|였|라고|이고)', right):
            return 'direct'
        own_tail = re.search(r'(?:저는|저의|저를|저에게|제\s)([^,;]{0,32})$', left)
        if own_tail:
            tail = own_tail.group(1)
            if (not OTHER.search(tail) and not RELATIONS['reference'].search(tail)
                    and not RELATIONS['negation'].search(tail)):
                if re.search(r'이름|성명|본명|서명|별명|별칭|필명|닉네임|활동명',tail):
                    if re.search(r'(?:이름|성명|본명|서명|별명|별칭|필명|닉네임|활동명)(?:은|는|이|가|도|을|를|으로|에는|란에|역시)?\s*[“"「]?$', tail):
                        return 'direct'
                    return None
                if re.search(r'부를|부르|불리|불렀',tail):
                    return 'direct'
                if own_tail.group(0).startswith('저는') and not tail.strip() and re.match(r'(?:입니다|이고|이며|이라는?\s*이름|라는\s*이름)',right):
                    return 'direct'
        # An identity field in a personal record is weaker than explicit self.
        if (not OTHER.search(left) and not RELATIONS['reference'].search(left)
                and re.search(r'성명란|본명|서명란', left)
                and re.match(r'(?:이라는|라는|을|를|이|가|은|는)?\s*(?:이름|기재|적|기록|작성)', right)):
            return 'record'
        return None

    def external_attribution(self, kind, left, right):
        # Limit attribution to the nearest unquoted clause and to possessive syntax.
        owner = re.search(
            r'(?:친구|동료|팀원|교수|저자|연구자|강연자|발표자|등장인물)'
            r'(?:의|가|는|이)\s*([^,;]{0,24})$', left)
        if owner and not SELF.search(owner.group(1)):
            if kind == 'PERSON' and RELATIONS['identity'].search(owner.group(1)):
                return True
            if kind == 'SCHOOL' and RELATIONS['education'].search(owner.group(1)):
                return True
        if kind == 'PERSON':
            return bool(re.match(r'\s*(?:교수|기자|연구자|저자)(?:님|의|가|는|이|\s)',right)
                        or re.match(r'의\s*(?:논문|저서|저작|견해|발언|강연)',right))
        return bool(re.match(r'(?:의\s*)?(?:연구팀|출판부|데이터|자료)(?:이|가|는|를|에서|의|\s)',right))


    def candidates(self, text):
        candidates = super().candidates(text)
        self.sentences = {}
        for i, match in enumerate(re.finditer(r'[^.!?\n]*[.!?\n]|[^.!?\n]+$', text)):
            for candidate in candidates:
                if match.start() <= candidate[0] < match.end():
                    self.sentences[candidate] = i
        self.mentions = {}
        for a,b,kind in candidates:
            self.mentions.setdefault((text[a:b],kind), []).append((a,b,kind))
        return candidates

    def features(self, text, candidate, all_candidates):
        augmented = super().features(text,candidate,all_candidates)
        a,b,kind = candidate
        prefix = kind + ':ownership:'
        base = self.clause.features(text,candidate,all_candidates)
        surface = text[a:b]
        current_sentence = self.sentences.get(candidate)
        def across(mentions):
            return any(self.sentences.get(other) != current_sentence for other in mentions)
        linked = across(self.anchors.get((surface,kind),()))
        if augmented.get(prefix+'alias_link'):
            linked |= any(
                t == kind and len(s) > len(surface) >= 2
                and (s.endswith(surface) if kind == 'PERSON' else s.startswith(surface))
                and across(mentions)
                for (s,t),mentions in self.anchors.items()
            )
        repeated = across(self.mentions.get((surface,kind),()))
        explicit = augmented.get(prefix+'explicit_owned_name')
        left, right, quoted = self.context[candidate]
        external = bool(quoted or OTHER.search(left + ' ' + right)
                        or RELATIONS['reference'].search(left + ' ' + right)
                        or RELATIONS['negation'].search(left + ' ' + right))
        evidence = ('explicit' if explicit else 'linked' if linked else
                    'repeat_external' if repeated and external else
                    'repeat' if repeated else 'none')
        if evidence != 'none':
            scale = self.scales[evidence]
            if evidence == 'linked' and external:
                scale = self.external_link_scale
            if scale:
                base.update(('delta:'+key,value*scale) for key,value in augmented.items())
                base['delta:intercept'] = scale
        if (self.attribution_penalty and not explicit and not quoted
                and self.external_attribution(kind, left, right)):
            base['attribution_penalty'] = self.attribution_penalty
        identity = self.self_identity_evidence(left, right, quoted, base, kind)
        if identity == 'direct':
            base['self_identity_bonus'] = self.direct_bonus
        elif identity == 'record':
            base['self_identity_bonus'] = self.record_bonus
        return base

def scoped_model(base, model, fraction):
    bw,mw=base['weights'],model['weights']
    assert base['lexicon']==model['lexicon']
    delta={'delta:'+k:fraction*(mw.get(k,0)-bw.get(k,0)) for k in sorted(bw.keys()|mw.keys())}
    delta['delta:intercept']=fraction*(model['intercept']-base['intercept'])
    return {**base,'weights':{**bw,**delta,'attribution_penalty':-1.0,'self_identity_bonus':1.0},'fraction':fraction}
