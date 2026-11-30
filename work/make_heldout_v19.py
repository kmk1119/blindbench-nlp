"""Sealed held-out probe for v19: compound sentences.

Written BEFORE v19 design. New frames (none shared with Train/Validation/heldout_v16-18/augment_v18).
Each frame is a full sentence; most documents then join neighbouring sentences into one with a
connective ending (했습니다. -> 했고, / 입니다. -> 이고, / ... -> 였지만,) so that one sentence holds
several relations with different owners. AI-assisted authoring (야생 league)."""
import json,random,re,sys
rng=random.Random(20261119)
SUR=list('김이박최정강조윤장임한오서신권황안송전홍유고문양손배백허남심노')
GIV=['민준','서윤','도윤','지우','하린','수빈','지민','은우','태현','가온','나래','유진','재현','서준','하늘','보람','다온','지수','유리','소망','진수','사랑','우주','해솔','지현','정현']
ALIAS={'서울대학교':'서울대','고려대학교':'고려대','연세대학교':'연세대','한양대학교':'한양대','성균관대학교':'성균관대','경희대학교':'경희대','중앙대학교':'중앙대','부산대학교':'부산대','경북대학교':'경북대','서강대학교':'서강대','아주대학교':'아주대','인하대학교':'인하대','한국외국어대학교':'한국외대'}
F=[
 '이번 지원서는 제가 직접 썼고 작성자는 {P}입니다.', '저는 {P:이라는/라는} 이름으로 여러 대회에 나갔습니다.',
 '팀 위키의 작성자 칸에는 제 이름 {P:이/가} 남아 있습니다.', '사내 메신저에서 저는 {P:으로/로} 표시되었습니다.',
 '제 소개를 하자면 {P:이라고/라고} 합니다.', '증빙 서류의 성명은 모두 {P:으로/로} 통일했습니다.',
 '저는 {P}이고 품질 데이터를 분석해 왔습니다.', '세미나 발표자 명단 첫 줄에 제 이름 {P:이/가} 있었습니다.',
 '평소 친구들은 저를 {A:이라고/라고} 불렀습니다.', '개발 커뮤니티에서는 {A:이라는/라는} 닉네임을 썼습니다.',
 '수업을 맡은 {O} 교수님이 과제 방향을 잡아 주셨습니다.', '저와 같은 조였던 {O:이/가} 발표 자료를 만들었습니다.',
 '책을 쓴 {O} 작가의 관점은 저와 달랐습니다.', '인터뷰에 응한 {O} 연구원이 실험 과정을 설명했습니다.',
 '선배인 {O:은/는} 매주 코드 리뷰를 해 주었습니다.', '저와 이름이 같은 {H} 배우의 기사를 읽은 적이 있습니다.',
 '고객사 담당자 {O:은/는} 일정 변경을 요청했습니다.', '논문의 교신저자는 {O}입니다.',
 '저는 {S}에서 산업공학을 전공했습니다.', '{S:을/를} 졸업한 뒤 바로 취업했습니다.',
 '학부 시절 {S} 학생회에서 활동했습니다.', '석사 과정은 {S}에서 마쳤습니다.',
 '학사 학위를 {S}에서 취득했습니다.', '{S}에 다니면서 처음 프로그래밍을 배웠습니다.',
 '저는 {S} 졸업생으로 이 분야에 들어왔습니다.', '제가 마지막으로 다닌 학교는 {S}입니다.',
 '모교는 흔히 {SA:이라고/라고} 줄여 불렸습니다.', '이력서에는 학교 이름을 {SA:으로/로} 적었습니다.',
 '이번 대회는 {R:이/가} 주최했습니다.', '분석에 쓴 데이터는 {R} 연구팀이 공개했습니다.',
 '여름 워크숍은 {R}에서 열렸습니다.', '제 사촌은 {R:을/를} 졸업했습니다.',
 '팀 동료는 {R}에서 학위를 받았습니다.', '참고한 교재는 {R} 출판부에서 나왔습니다.',
 '그 기사 속 {O:은/는} {R} 출신이었습니다.', '저는 {R}에 다닌 적이 없습니다.',
 '초청 강연자인 {O:은/는} {R}에 재직 중입니다.', '공동 연구는 {R}와 함께 진행했습니다.',
]
FILL=['마감 직전에는 우선순위를 다시 정리했습니다.','실패한 실험도 기록으로 남겼습니다.','회의 내용은 바로 공유했습니다.','작은 개선을 꾸준히 쌓았습니다.','피드백을 받으면 이유부터 물었습니다.','문서화가 협업 비용을 줄였습니다.']
ROLE={'P':('PERSON','SELF',True),'A':('PERSON','SELF_ALIAS',True),'O':('PERSON','OTHER',False),'H':('PERSON','OTHER',False),'S':('SCHOOL','SELF',True),'SA':('SCHOOL','SELF_ALIAS',True),'R':('SCHOOL','REFERENCE',False)}
def bat(w): return (ord(w[-1])-0xAC00)%28!=0
def josa(w,pair):
    a,b=pair.split('/')
    if pair=='으로/로': return b if (not bat(w) or (ord(w[-1])-0xAC00)%28==8) else a
    return a if bat(w) else b
def render(frame,v):
    out,ents,pos='',[],0
    for m in re.finditer(r'\{(\w+)(?::([^}]+))?\}',frame):
        out+=frame[pos:m.start()];k=m.group(1);w=v['P'] if k=='H' else v[k]
        s=len(out);out+=w;t,role,mask=ROLE[k];ents.append({'start':s,'end':len(out),'text':w,'type':t,'role':role,'mask':mask})
        if m.group(2): out+=josa(w,m.group(2))
        pos=m.end()
    return out+frame[pos:],ents
def connect(sentence):
    """Turn a final '...습니다.' / '...입니다.' into a connective clause."""
    choice=rng.random()
    if sentence.endswith('입니다.'): return sentence[:-4]+('이고,' if choice<.7 else '이며,')
    if sentence.endswith('습니다.'):
        stem=sentence[:-4]
        return stem+('고,' if choice<.6 else '지만,' if choice<.8 else '는데,')
    return sentence
docs=[]
for d in range(180):
    own=rng.choice(list(ALIAS));other=rng.choice([s for s in ALIAS if s!=own]);g=rng.choice(GIV);p=rng.choice(SUR)+g
    while True:
        o=rng.choice(SUR)+rng.choice(GIV)
        if o!=p and o[1:]!=g: break
    v={'P':p,'A':g,'O':o,'S':own,'SA':ALIAS[own],'R':other}
    parts=[render(f,v) for f in rng.sample(F,rng.randint(2,4))]+[(x,[]) for x in rng.sample(FILL,rng.randint(0,2))]
    rng.shuffle(parts)
    join_rate=rng.choice([0.0,0.5,0.8,1.0])
    text,ents='',[]
    for i,(seg,es) in enumerate(parts):
        if i<len(parts)-1 and rng.random()<join_rate: seg2=connect(seg)
        else: seg2=seg
        if text: text+=' '
        ents+=[dict(e,start=e['start']+len(text),end=e['end']+len(text)) for e in es];text+=seg2
    for e in ents: assert text[e['start']:e['end']]==e['text'],(text,e)
    docs.append({'doc_id':f'HELDOUT19_{d:04d}','text':text,'entities':ents,'join_rate':join_rate})
with open(sys.argv[1],'w',encoding='utf-8') as f:
    for r in docs: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print(len(docs),'docs',sum(e['mask'] for r in docs for e in r['entities']),'positive',sum(not e['mask'] for r in docs for e in r['entities']),'negative')
