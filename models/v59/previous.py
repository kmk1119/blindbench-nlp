"""v3 with two isolated context repairs: contrast clauses and fictional quotes.
The learned candidate model and its features are unchanged. No broad safe-filter
or synthetic corpus is used. Only quoted mentions explicitly attributed to a
fictional character outside the quote are excluded.
"""
import re
from base_core import Extractor, make_lexicon, predict as baseline_predict

ATTRIBUTION = re.compile(
    r'^\s*(?:(?:이?라는|라는|라는\s말|라고\s한|는|은|이라는)\s*)?'
    r'(?:(?:책|소설|작품|영화|드라마|극)\s*(?:속|중)(?:의)?\s*)'
    r'(?:등장인물|주인공|인물)(?:의|이|가)\s*'
    r'(?:발언|대사|말|한\s말|말한|한\s발언|자기소개|소개)'
)

def quote_spans(text):
    """Balanced straight/curly/corner quote pairs, including nested pairs."""
    stack=[];pairs=[];opening={'“':'”','「':'」','『':'』','"':'"'}
    for i,ch in enumerate(text):
        if stack and ch==stack[-1][1]:
            start,_=stack.pop();pairs.append((start,i))
        elif ch in opening:stack.append((i,opening[ch]))
    return pairs

def fictional_quote_reason(text,span):
    a,b=span['start'],span['end']
    for start,end in quote_spans(text):
        if start<a and b<=end:
            # Require immediate grammatical attribution AFTER this exact quote.
            tail=text[end+1:]
            stop=re.search(r'[.!?\n]',tail)
            tail=tail[:stop.start()] if stop else tail
            match=ATTRIBUTION.match(tail)
            if match:
                # Do not interpret a negated attribution as positive evidence.
                remainder=tail[match.end():]
                if re.search(r'아니|않|없',remainder):continue
                return 'explicit_fictional_speaker'
    return None


class ClauseContext:
    """Apply the original feature builder to a bounded contrastive context.

    Training still uses original v3 documents and features. This is an explicit
    inference context-view rule, not a second fitted model or an extra veto.
    Quoted sentences preserve their original attribution context.
    """
    def __init__(self,base):self.base=base
    def candidates(self,text):return self.base.candidates(text)
    def features(self,text,candidate,all_candidates):
        a,b,kind=candidate
        bounds=[m.end() for m in re.finditer(r'[.!?\n]',text[:a])]
        lo=bounds[-1] if bounds else 0
        m=re.search(r'[.!?\n]',text[b:]);hi=b+m.start() if m else len(text)
        sentence=text[lo:hi]
        if any(ch in sentence for ch in '“”"「」『』'):
            return self.base.features(text,candidate,all_candidates)
        cuts=list(re.finditer(r'지만|반면|으나',sentence))
        left=[lo+m.end() for m in cuts if lo+m.end()<=a]
        right=[lo+m.start() for m in cuts if lo+m.start()>=b]
        start=max(left) if left else lo;end=min(right) if right else hi
        if start==lo and end==hi:
            return self.base.features(text,candidate,all_candidates)
        local=[(x-start,y-start,t) for x,y,t in all_candidates if start<=x and y<=end]
        return self.base.features(text[start:end],(a-start,b-start,kind),local)

def predict(text,extractor,weights,intercept,threshold):
    spans=baseline_predict(text,ClauseContext(extractor),weights,intercept,threshold)
    return [p for p in spans if fictional_quote_reason(text,p) is None]
