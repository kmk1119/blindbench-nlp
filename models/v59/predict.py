"""python predict.py INPUT.jsonl OUTPUT.jsonl -- fully offline inference."""
import json
import re
import sys
from pathlib import Path
from core import ScopedExtractor, predict
from clauses import clause_view
from pairs import pair_adjust
from votes import frame_vote
from conflict import remove_conflicting_frames
from shape import shape_filter
from pair_frames import pair_frame_remove
from one_name import one_full_name
from homograph import drop_homograph_abbreviations
from explicit_other import drop_explicit_other
from school_attr import drop_school_attr
from school_role import drop_school_role
from bare_alias import drop_bare_aliases
from named_other import drop_named_other
from word_name import drop_word_names
from occupation import drop_occupation_names

# v31: helpers for filling the applicant's side of counterfactual pairs.
NAME_SHAPE=re.compile(r'(?<![가-힣])([가-힣]{2,3}?)(?=이었|였|이라고|라고|이라는|라는|으로|로|이|가|은|는|을|를|만|의|도|[\s.,”"’])')
VERB_AFTER=re.compile(r'(?:하|합|했|한|해|할|함)')
NAMING_AFTER=re.compile(r'(?:이라고|라고|이라는|라는|이었|였|으로\s*불|로\s*불)')
ALIAS_CUE=re.compile(r'별명|필명|별칭|활동명|닉네임|호칭|애칭|대화명|아이디|사용자명|표시\s*이름|부르|부릅|불렀|불리|불립|불렸|통했')
BOUND=re.compile(r'[.!?\n]|[,;]|지만|는데|으나|면서|이고|이며|(?<=[교대원텍스우수리주래하서지유루해])가(?:고|며)|했고|었고|였고|았고|있고')

class Predictor:
    def __init__(self):
        model=json.loads(Path(__file__).with_name('model.json').read_text(encoding='utf-8'))
        self.extractor=ScopedExtractor(model['lexicon']);self.model=model
        self.extractor.relation=model.get('relation')
    def predict(self,text):
        m=self.model
        # v37: remember the decision score of every candidate (after adjust_score) for undecided pairs.
        ex=self.extractor
        if not hasattr(self,'scores'):
            self.scores={};base=ex.adjust_score
            def recorded(t,c,cs,score):
                value=base(t,c,cs,score);self.current[c]=value;return value
            ex.adjust_score=recorded
        self.current={}
        # v19: features are computed on the clause view (same length, same offsets).
        out=predict(clause_view(text),ex,m['weights'],m['intercept'],m['threshold'])
        self.last_scores=self.current
        return out

if __name__=='__main__':
    if len(sys.argv)!=3:raise SystemExit(__doc__)
    model=Predictor()
    with open(sys.argv[1],encoding='utf-8') as f:
        rows=[json.loads(line) for line in f if line.strip()]
    docs=[(r['doc_id'],r['text']) for r in rows]
    preds={};scores={}
    import os
    for d,t in docs:
        # v50: a document whose scoring raises gets no predictions instead of failing the whole input.
        try:
            preds[d]=model.predict(t);scores[d]=model.last_scores
        except Exception:
            if os.environ.get('BB_STRICT')=='1': raise
            preds[d]=[];scores[d]={}
    # v28: resolve counterfactual pairs across the documents of this input (pairs.py). Uses only the texts.
    # v30: also fill the applicant's side from candidates found at the same place in both documents.
    texts=dict(docs)
    ex=model.extractor
    def candidates(d):
        found=set(ex.candidates(clause_view(texts[d])))
        # v31: name-shaped words the candidate rules miss ("서하였습니다", "양예지라고", "송하준만"); used only for
        # filling the applicant's side of a decided pair, never for ordinary prediction.
        for m in NAME_SHAPE.finditer(texts[d]):
            found.add((m.start(1),m.end(1),'PERSON'))
        return sorted(found)
    def acceptable(text,a,b,kind):
        surface=text[a:b]
        if kind=='PERSON':
            if len(surface)>=3:
                return ex.looks_like_name(surface)
            # v31: a 2-character alias needs a known given name, no verb right after it ('지원합니다'),
            # and an alias cue in its clause or a naming particle right after it.
            if surface not in ex.relation.get('given',()) or VERB_AFTER.match(text,b):
                return False
            lo=max((m.end() for m in BOUND.finditer(text,0,a)),default=0)
            m=BOUND.search(text,b); hi=m.start() if m else len(text)
            return bool(ALIAS_CUE.search(text[lo:hi]) or NAMING_AFTER.match(text,b))
        return bool(re.search(r'(?:대학교|대학|기술원)$',surface)) or surface in ex.lexsets.get('SCHOOL',())
    # v49: every post-processing stage falls back to the predictions before it if it raises (crash safety).
    # v50: BB_STRICT=1 (local checks only) re-raises instead of falling back, so a fallback cannot hide a defect.
    # Nothing is logged or written in the default mode: the server output is never seen, and writing files there
    # could itself fail.
    import os
    STRICT=os.environ.get('BB_STRICT')=='1'
    def safe(stage,current):
        try:
            return stage()
        except Exception:
            if STRICT: raise
            return current
    def per_doc(stage,current):
        out={}
        for d in current:
            try:
                out[d]=stage(d)
            except Exception:
                if STRICT: raise
                out[d]=current[d]
        return out
    before_pairs=preds
    preds=safe(lambda:pair_adjust(docs,preds,candidates,acceptable,scores=lambda d:scores[d])[0],preds)  # v37: score fallback
    after_pairs=preds
    # v35: majority vote over repeated sentence frames of this input (votes.py). Uses only the texts.
    preds=safe(lambda:frame_vote(docs,preds,lambda d:ex.candidates(clause_view(texts[d])))[0],preds)
    # v36: a frame whose full names often conflict with another full name in the same document names someone else.
    preds=safe(lambda:remove_conflicting_frames(docs,preds,lambda d:ex.candidates(clause_view(texts[d])),ex.person_shape)[0],preds)
    # v42: a frame slot decided as someone else's by a pair is someone else's in every document (pair_frames.py).
    preds=safe(lambda:pair_frame_remove(docs,before_pairs,after_pairs,preds,lambda d:ex.candidates(clause_view(texts[d])))[0],preds)
    # v39: drop spans whose shape is not a name or a school name (shape.py).
    preds=per_doc(lambda d:shape_filter(texts[d],preds[d]),preds)
    # v47: a name right after an occupation noun is another person's, even a namesake (occupation.py).
    preds=per_doc(lambda d:drop_occupation_names(texts[d],preds[d]),preds)
    # v46: one applicant full name per document; keep the highest-scoring one (one_name.py).
    preds=per_doc(lambda d:one_full_name(texts[d],preds[d],scores[d]),preds)
    # v48: '연대' / '고대' without a predicted 연세… / 고려… school are ordinary words (homograph.py).
    preds=per_doc(lambda d:drop_homograph_abbreviations(texts[d],preds[d]),preds)
    # v52: negation attached to the entity, a school as event venue, namesake wording -> not the applicant's (explicit_other.py).
    preds=per_doc(lambda d:drop_explicit_other(texts[d],preds[d]),preds)
    # v53: a school or name-shaped word the clause ties to someone else (school_attr.py).
    given=set(ex.relation.get('given',()))|set(ex.relation.get('given_extra',()))
    preds=per_doc(lambda d:drop_school_attr(texts[d],preds[d],given),preds)
    # v55: applied but not admitted / another person as the subject of the school (school_role.py).
    preds=per_doc(lambda d:drop_school_role(texts[d],preds[d]),preds)
    # v56: a three-syllable 'name' with an unknown given part needs naming evidence (word_name.py).
    preds=per_doc(lambda d:drop_word_names(texts[d],preds[d],given),preds)
    # v57/v58: a two-syllable 'name' needs an alias cue or a self-introduction (bare_alias.py; v58 drops the full-name exemption).
    preds=per_doc(lambda d:drop_bare_aliases(texts[d],preds[d]),preds)
    # v59: a full name in an 'X(이)라는 이름' frame that the frame gives to someone else (named_other.py).
    preds=per_doc(lambda d:drop_named_other(texts[d],preds[d]),preds)
    with open(sys.argv[2],'w',encoding='utf-8') as out:
        for d,_t in docs:
            out.write(json.dumps({'doc_id':d,'predictions':preds[d]},ensure_ascii=False)+'\n')
