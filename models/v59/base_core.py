"""Candidate extraction and text-only relation features for logistic regression."""
import re
import math

def make_lexicon(rows):
    lex = {'PERSON': set(), 'SCHOOL': set()}
    for row in rows:
        for e in row['entities']:
            if e['type'] in lex:
                lex[e['type']].add(e['text'])
    return {k: sorted(v, key=lambda s: (-len(s), s)) for k,v in lex.items()}

class Extractor:
    def __init__(self, lex):
        self.lex = lex
        self.patterns = {k: re.compile('|'.join(map(re.escape,v))) for k,v in lex.items()}

    def candidates(self, text):
        found = set()
        for kind, pattern in self.patterns.items():
            for m in pattern.finditer(text):
                # Avoid matching aliases in the middle of longer Korean words.
                if m.start() and re.match('[가-힣A-Za-z]',text[m.start()-1]):
                    continue
                found.add((m.start(),m.end(),kind))
        for m in re.finditer(r'[가-힣A-Za-z]+대(?:학교|학)(?!원)',text):
            if len(m.group()) >= 4:
                found.add((m.start(),m.end(),'SCHOOL'))
        # Unseen Korean names, with a word boundary and plausible following syntax.
        for m in re.finditer(r'(?<![가-힣])[김이박최정강조윤장임한오서신권황안송전홍유고문양손배백허남심노하곽성차주우구민진지엄채원천방공현함변염여추도소석선설마길연위표명기반왕금옥육인맹제모탁국어은편용](?:[가-힣]{2})(?=\s|[은는이가을를의와과]|으로|로|입니다|이라고|라는|[”".,])',text):
            if m.group() not in {'이력서'}:
                found.add((m.start(),m.end(),'PERSON'))
        for m in re.finditer(r'(?:별명|필명|활동명|닉네임|별칭|호칭)(?:은|는|이|을|를)?\s*[“"]?([가-힣]{2,6}?)(?=입니다|이었습니다|였습니다|이라고|라고|이라는|라는|[을를이가은는]\s|[”"])',text):
            found.add((m.start(1),m.end(1),'PERSON'))
        for m in re.finditer(r'(?<![가-힣])[가-힣]{2,10}대(?=\s|입니다|였습니다|이었습니다|[은는이가을를의로])',text):
            found.add((m.start(),m.end(),'SCHOOL'))
        # Resolve competing type proposals from the generic 3-character name rule.
        for a,b,t in list(found):
            if t=='PERSON' and (a,b,'SCHOOL') in found and text[a:b] in self.lex['SCHOOL'] and text[a:b] not in self.lex['PERSON']:
                found.remove((a,b,t))
        return sorted(found)

    def features(self,text,candidate,all_candidates):
        a,b,kind=candidate
        bounds=[m.end() for m in re.finditer(r'[.!?\n]',text[:a])]
        lo=bounds[-1] if bounds else 0
        m=re.search(r'[.!?\n]',text[b:]); hi=b+m.start() if m else len(text)
        # Replace identities with their category, preserving contextual words.
        def masked(start,end):
            chunks=[]; cursor=start
            for x,y,t in all_candidates:
                if start<=x and y<=end and x>=cursor:
                    chunks.extend([text[cursor:x],'<'+t+'>']);cursor=y
            chunks.append(text[cursor:end]);return ''.join(chunks)
        left=masked(lo,a);right=masked(b,hi)
        sentence=text[lo:hi]
        f={'kind='+kind:1.0}
        alias=r'별명|필명|별칭|활동명|닉네임|호칭'
        other=r'친구|동료|팀원|연구자|교수|저자|강사|기자|강연자|발표자|대상자|등장인물|주인공'
        # Semantic categories share evidence across synonymous unseen wording.
        for side,s in [('L',left),('R',right)]:
            for name,pattern in [('alias',alias),('identity',r'이름|성명|본명|서명'),
                                 ('education',r'학부|학위|학적|재학|졸업|편입|모교|출신'),
                                 ('own',r'(?<![가-힣])제(?:가|\s)|저의|저는|제가'),
                                 ('other',other),('school_alias',r'학교.*약칭|대학.*약칭|모교|학력.*줄여|학교.*줄여'),
                                 ('record',r'이력서|지원서|신청서|졸업장|졸업증명서|학적부')]:
                if re.search(pattern,s):f[kind+':semantic:'+side+':'+name]=1.
        own_alias=bool(re.search(r'(?:제\s|저의\s|제가).*?(?:'+alias+r')',left))
        if own_alias:f[kind+':own_alias']=1.
        if kind=='SCHOOL' and re.search(r'이력서|학력|모교|졸업.*대학|학위.*기관',left) and re.search(r'약칭|줄여',left) and not re.search(other,left):
            f['explicit_own_school_alias']=1.
        if re.search(r'학부|학위|재학|졸업|모교',left) and not re.search(other,left):
            f[kind+':personal_academic_context']=1.
        # A first-person expression inside somebody else's quote is not self.
        opens=list(re.finditer('[“"「]',text[lo:a]))
        closes=list(re.finditer('[”"」]',text[b:hi]))
        if opens and closes:
            outside=text[lo:lo+opens[-1].start()]+' '+text[b+closes[0].end():hi]
            if re.search(other+r'|외부|다큐멘터리|소설|인터뷰|자료집|서평',outside):
                f[kind+':external_quote']=1.
            if re.search(r'제가.*(?:작성|쓴|보낸|남긴)|제\s.*(?:지원서|신청서|자기소개|서명)',outside):
                f[kind+':own_quote']=1.
        def normalize(s):
            s=re.sub(alias,'별명',s)
            s=re.sub(r'성명|본명','이름',s)
            return s
        left=normalize(left);right=normalize(right)
        for side,s in [('L',left[-40:]),('R',right[:40])]:
            for n in range(2,5):
                for j in range(len(s)-n+1):
                    key=kind+':'+side+str(n)+'='+s[j:j+n]
                    f[key]=1.0
            for n in range(1,min(10,len(s))+1):
                f[kind+':edge'+side+str(n)+'='+(s[-n:] if side=='L' else s[:n])]=1.0
        # Closer clause cues are separate from cues elsewhere in the sentence.
        ll=re.split(r'[,;]|지만|반면|으나|는데',left)[-1]
        rr=re.split(r'[,;]|지만|반면|으나|는데',right)[0]
        cues=['제','제가','저는','저의','본인','지원자','학부','졸업','재학','학위','학교',
              '이름','성명','별명','필명','활동명','닉네임','서명','학적','모교',
              '친구','동료','교수','연구자','저자','강사','기자','발표자','강연자',
              '주최','개최','배포','제공','참고','인용','논문','자료','저입니다','제가','자신']
        for side,s in [('CL',ll),('CR',rr)]:
            for cue in cues:
                if cue in s:f[kind+':'+side+':'+cue]=1.0
        f[kind+':short']=float(b-a<=2)
        return f

def predict(text,extractor,weights,intercept,threshold):
    candidates=extractor.candidates(text); scored=[]
    for c in candidates:
        f=extractor.features(text,c,candidates)
        score=intercept+sum(weights.get(k,0.)*v for k,v in f.items())
        adjust=getattr(extractor,'adjust_score',None)
        if adjust:score=adjust(text,c,candidates,score)
        kind=c[2]
        if f.get(kind+':external_quote') and not f.get(kind+':own_quote'):
            continue
        if f.get('explicit_own_school_alias'):
            score=max(score,8.)
        if score>=math.log(threshold/(1-threshold)):
            scored.append((score,c))
    selected=[]
    for score,c in sorted(scored,reverse=True):
        if not any(c[0]<d[1] and d[0]<c[1] for d in selected):selected.append(c)
    return [{'start':a,'end':b,'type':t} for a,b,t in sorted(selected)]
