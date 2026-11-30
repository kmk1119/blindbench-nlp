"""Build the sealed held-out probe (new sentence frames, multi-sentence docs).
Written BEFORE v16 feature design; evaluated once per stage, never used for design/training.
Frames were authored with AI assistance (allowed in the 야생 league). Names/schools reuse the public pools,
so this probe measures relation judgement on unseen sentence frames, not unseen names."""
import json,random,re,sys
random.seed(20261112)
SUR=list('김이박최정강조윤장임한오서신권황안송전홍')
GIV=['민준','서윤','도윤','지우','하린','수빈','지민','은우','태현','가온','나래','유진','재현','서준','하늘','보람','다온','지수','유리','소망']
SCH=['서울대학교','고려대학교','연세대학교','한양대학교','성균관대학교','경희대학교','중앙대학교','부산대학교','경북대학교','서강대학교','아주대학교','인하대학교','건국대학교','동국대학교','홍익대학교','숭실대학교','국민대학교','광운대학교','전남대학교','충남대학교']
ALIAS={'서울대학교':'서울대','고려대학교':'고려대','연세대학교':'연세대','한양대학교':'한양대','성균관대학교':'성균관대','경희대학교':'경희대','중앙대학교':'중앙대','부산대학교':'부산대','경북대학교':'경북대','서강대학교':'서강대','아주대학교':'아주대','인하대학교':'인하대'}
def bat(w): return (ord(w[-1])-0xAC00)%28!=0
def josa(w,pair):
    a,b=pair.split('/')
    if pair=='으로/로': return b if (not bat(w) or (ord(w[-1])-0xAC00)%28==8) else a
    return a if bat(w) else b
# (frame, labels) : {P}=self name {A}=self alias {O}=other person {H}=other person with SAME name as self
# {S}=own school {SA}=own school alias {R}=reference school ; {X:은/는} attaches a particle
F=[
 '지원서 맨 위에 적은 제 성명은 {P}입니다.',
 '저는 {P:이라는/라는} 이름으로 이 과정에 지원했습니다.',
 '수료증에는 제 이름인 {P:이/가} 새겨져 있습니다.',
 '출석부에서 제 이름은 {P:으로/로} 표기됩니다.',
 '안녕하세요, 이번에 지원하게 된 {P}입니다.',
 '사원증에 인쇄된 제 본명은 {P}입니다.',
 '면접 명단에서 {P:이라는/라는} 제 이름을 찾았습니다.',
 '과제 표지의 제출자 칸에 {P:이라고/라고} 썼습니다.',
 '자기소개를 드리면, 제 이름은 {P}입니다.',
 '수상자 명단에는 제 이름 {P:이/가} 올라 있습니다.',
 '게임 대회에 나갈 때 쓰던 제 닉네임은 {A}입니다.',
 '가까운 사람들은 저를 {A:이라고/라고} 부릅니다.',
 '제 블로그에는 {A:이라는/라는} 필명으로 글을 올렸습니다.',
 '스터디 모임에서 제 별명은 {A:이었/였}습니다.',
 '수업을 담당한 {O} 교수님께 질문을 드렸습니다.',
 '이 기사를 쓴 {O} 기자에게 정정 요청을 보냈습니다.',
 '제가 참고한 교재의 저자는 {O}입니다.',
 '멘토였던 {O} 선배의 조언을 따랐습니다.',
 '세미나 발표자인 {O:은/는} 다른 접근을 제안했습니다.',
 '옆자리 동료의 이름은 {O}입니다.',
 '소설 속 화자는 자신을 {O:이라고/라고} 소개합니다.',
 '번역서에는 옮긴이 {O}의 해설이 실려 있습니다.',
 '팀장을 맡았던 친구 {O:이/가} 일정을 조율했습니다.',
 '논문 심사위원 명단에 {O:이라는/라는} 이름이 있었습니다.',
 '추천서를 써 준 사람은 지도교수인 {O}입니다.',
 '저와 이름이 같은 {H} 작가의 책을 읽었습니다.',
 '저는 {S}에서 학사 과정을 마쳤습니다.',
 '제 최종 학력은 {S} 졸업입니다.',
 '{S:을/를} 다니는 동안 동아리 활동을 병행했습니다.',
 '대학원은 {S}에서 석사 과정을 밟았습니다.',
 '제 학생증은 {S}에서 발급된 것입니다.',
 '{S} 재학 중에 처음으로 팀 프로젝트를 이끌었습니다.',
 '입학한 곳은 다른 학교였지만 {S:으로/로} 편입했습니다.',
 '성적증명서를 떼러 모교인 {S}에 다녀왔습니다.',
 '저는 현재 {S} 4학년에 재학 중입니다.',
 '박사 과정은 {S}에서 밟고 있습니다.',
 '저의 출신 대학은 {S}입니다.',
 '우리 학교는 흔히 {SA:이라고/라고} 줄여 부릅니다.',
 '제 모교는 보통 {SA:으로/로} 불립니다.',
 '이번 경진대회는 {R:이/가} 주관했습니다.',
 '실습에 쓴 말뭉치는 {R} 연구팀이 공개한 것입니다.',
 '여름 학회는 {R} 강당에서 열렸습니다.',
 '지도교수님은 {R}에서 박사 학위를 받으셨습니다.',
 '제 동생은 {R}에 다니고 있습니다.',
 '공동 연구를 한 팀원은 {R} 출신입니다.',
 '그 교재는 {R} 출판부에서 펴냈습니다.',
 '벤치마크 결과는 {R}의 공개 저장소에서 가져왔습니다.',
 '기사에 따르면 {O:은/는} {R:을/를} 졸업했다고 합니다.',
 '친구 {O}의 모교는 {R}입니다.',
 '교환학생 설명회는 {R}에서 주최했습니다.',
 '초청 강연을 한 {O} 박사는 {R} 소속입니다.',
 '저는 {R} 학생이 아니지만 그곳의 공개 강의를 들었습니다.',
 '논문의 교신저자는 {R}에 재직 중입니다.',
 '해당 워크숍의 운영 기관은 {R:이었/였}습니다.',
 '심사평을 쓴 {O} 위원은 {R} 교수입니다.',
 '제 이름은 {P:이고/고} {S:을/를} 졸업했습니다.',
 '제가 다닌 학교는 {S:이고/고}, 데이터는 {R}에서 받았습니다.',
 '{P}입니다. 이번 공고를 보고 지원합니다.',
 '졸업 논문은 {S} 도서관에 보관되어 있습니다.',
 '수강한 온라인 강좌는 {R} 교수진이 만들었습니다.',
]
FILL=['마감이 가까워질수록 우선순위를 다시 나누는 일이 중요했습니다.','처음 세운 가설이 틀렸다는 것을 인정하는 데 시간이 걸렸습니다.','회의가 끝나면 결정된 내용을 바로 기록으로 남겼습니다.','작은 실수라도 반복되지 않도록 점검표를 만들었습니다.','결과를 설명할 때는 숫자보다 근거를 먼저 제시하려고 했습니다.','혼자 해결하기 어려운 문제는 일찍 공유하는 편이 낫다고 배웠습니다.','도구를 바꾸기 전에 기존 방식의 한계를 먼저 정리했습니다.','피드백을 받으면 바로 고치기보다 이유를 먼저 물었습니다.']
ROLE={'P':('PERSON','SELF',True),'A':('PERSON','SELF_ALIAS',True),'O':('PERSON','OTHER',False),'H':('PERSON','OTHER',False),'S':('SCHOOL','SELF',True),'SA':('SCHOOL','SELF_ALIAS',True),'R':('SCHOOL','REFERENCE',False)}
def render(frame,v):
    out='';ents=[];pos=0
    for m in re.finditer(r'\{(\w+)(?::([^}]+))?\}',frame):
        out+=frame[pos:m.start()];key=m.group(1);w=v[key] if key!='H' else v['P']
        s=len(out);out+=w;t,role,mask=ROLE[key]
        ents.append({'start':s,'end':len(out),'text':w,'type':t,'role':role,'mask':mask})
        if m.group(2): out+=josa(w,m.group(2))
        pos=m.end()
    return out+frame[pos:],ents
docs=[];slots=[i for i in range(len(F)) for _ in range(6)];random.shuffle(slots)
for d in range(len(slots)//2):
    s=random.choice(ALIAS and list(ALIAS));r=random.choice([x for x in SCH if x!=s])
    gp=random.choice(GIV);p=random.choice(SUR)+gp
    while True:
        o=random.choice(SUR)+random.choice(GIV)
        if o!=p and o[1:]!=gp: break
    v={'P':p,'A':gp,'O':o,'S':s,'SA':ALIAS[s],'R':r}
    parts=[random.choice(FILL)];fs=[slots[2*d],slots[2*d+1]]
    parts.insert(random.randint(0,1),F[fs[0]]);parts.append(random.choice(FILL)) if random.random()<.6 else None
    parts.insert(random.randint(0,len(parts)),F[fs[1]])
    text='';ents=[]
    for part in parts:
        if part in FILL: seg,es=part,[]
        else: seg,es=render(part,v)
        if text: text+=' '
        ents+=[dict(e,start=e['start']+len(text),end=e['end']+len(text)) for e in es];text+=seg
    for e in ents: assert text[e['start']:e['end']]==e['text']
    docs.append({'doc_id':f'HELDOUT16_{d:04d}','text':text,'entities':ents,'frames':fs})
with open(sys.argv[1],'w',encoding='utf-8') as f:
    for r in docs: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print(len(docs),'docs',sum(e['mask'] for r in docs for e in r['entities']),'positive spans',sum(not e['mask'] for r in docs for e in r['entities']),'negatives')
