"""Build the sealed held-out probe (new sentence frames, multi-sentence docs).
Written BEFORE v18 design (frames differ from heldout_v16/v17); evaluated once per stage, never used for design/training.
Frames were authored with AI assistance (allowed in the 야생 league). Names/schools reuse the public pools,
so this probe measures relation judgement on unseen sentence frames, not unseen names."""
import json,random,re,sys
random.seed(20261114)
SUR=list('김이박최정강조윤장임한오서신권황안송전홍')
GIV=['민준','서윤','도윤','지우','하린','수빈','지민','은우','태현','가온','나래','유진','재현','서준','하늘','보람','다온','지수','유리','소망']
SCH=['서울대학교','고려대학교','연세대학교','한양대학교','성균관대학교','경희대학교','중앙대학교','부산대학교','경북대학교','서강대학교','아주대학교','인하대학교','건국대학교','동국대학교','홍익대학교','숭실대학교','국민대학교','광운대학교','전남대학교','충남대학교']
ALIAS={'서울대학교':'서울대','고려대학교':'고려대','연세대학교':'연세대','한양대학교':'한양대','성균관대학교':'성균관대','경희대학교':'경희대','중앙대학교':'중앙대','부산대학교':'부산대','경북대학교':'경북대','서강대학교':'서강대','아주대학교':'아주대','인하대학교':'인하대'}
def bat(w): return (ord(w[-1])-0xAC00)%28!=0
def josa(w,pair):
    a,b=pair.split('/')
    if a==b: return a
    if pair=='으로/로': return b if (not bat(w) or (ord(w[-1])-0xAC00)%28==8) else a
    return a if bat(w) else b
# (frame, labels) : {P}=self name {A}=self alias {O}=other person {H}=other person with SAME name as self
# {S}=own school {SA}=own school alias {R}=reference school ; {X:은/는} attaches a particle
F=[
 '포트폴리오 표지에 작성자로 {P:이라는/라는} 이름을 넣었습니다.',
 '연구 계획서의 책임자 항목에는 제 이름 {P:이/가} 적혀 있습니다.',
 '자격증에 기재된 성명은 {P}입니다.',
 '설문 응답자 명단에서 {P:이라는/라는} 제 이름을 확인했습니다.',
 '저는 {P}이고 백엔드 개발을 주로 했습니다.',
 '코드 리뷰 기록에 제 이름이 {P:으로/로} 찍혀 있습니다.',
 '봉사활동 확인서의 성명란에 {P:을/를} 적어 냈습니다.',
 '수료 명단에서 제 이름인 {P:을/를} 찾을 수 있습니다.',
 '반갑습니다, 지원자 {P}입니다.',
 '제가 제출한 과제의 작성자는 {P:으로/로} 표시됩니다.',
 '오픈소스 기여 기록에는 {A:이라는/라는} 제 닉네임이 남아 있습니다.',
 '선배들은 저를 {A:이라고/라고} 부르곤 했습니다.',
 '사진 작업에는 {A:이라는/라는} 활동명을 사용합니다.',
 '동아리에서 제 호칭은 {A:이었/였}습니다.',
 '이 과목을 가르친 {O} 강사님께 피드백을 받았습니다.',
 '실험을 설계한 {O} 연구원의 보고서를 읽었습니다.',
 '칼럼을 쓴 {O} 기자의 주장에 반박했습니다.',
 '인턴 시절 사수였던 {O:은/는} 꼼꼼하게 코드를 검토했습니다.',
 '팟캐스트 진행자 {O:이/가} 소개한 책을 읽었습니다.',
 '프로젝트를 함께한 디자이너 {O:은/는} 일정을 맞춰 주었습니다.',
 '사촌 동생 {O:은/는} 올해 대학에 입학했습니다.',
 '영화 속 주인공의 이름은 {O}입니다.',
 '회의록의 작성자는 동료 {O}입니다.',
 '컨퍼런스에서 발표한 {O} 엔지니어의 자료를 참고했습니다.',
 '서류 심사는 {O} 팀장님이 맡았습니다.',
 '저와 이름이 같은 가수 {H}의 노래를 좋아합니다.',
 '저는 {S}에서 컴퓨터공학을 공부했습니다.',
 '{S:을/를} 조기 졸업했습니다.',
 '휴학 후 {S:으로/로} 복학해 학업을 마쳤습니다.',
 '석사 과정을 {S}에서 마쳤습니다.',
 '제 학위 증명서에는 {S:이/가} 발급 기관으로 적혀 있습니다.',
 '{S} 학생 시절 학생회 활동을 했습니다.',
 '재수 끝에 {S:에/에} 합격해 입학했습니다.',
 '저는 {S} 3학년을 마치고 휴학 중입니다.',
 '학부는 {S:이고/고} 전공은 통계학입니다.',
 '편입 후 {S}에서 졸업 논문을 썼습니다.',
 '제가 졸업한 {S:은/는} 산학 협력 프로그램이 활발했습니다.',
 '학교 친구들은 모교를 {SA:이라고/라고} 불렀습니다.',
 '제 출신 학교는 줄여서 {SA}입니다.',
 '이번 공모전은 {R:이/가} 주최했습니다.',
 '분석에 사용한 설문 데이터는 {R}에서 배포했습니다.',
 '여름 인턴십 설명회가 {R}에서 열렸습니다.',
 '제 사수는 {R:을/를} 졸업했습니다.',
 '언니는 {R}에서 박사 과정을 밟고 있습니다.',
 '팀 동료 중 한 명은 {R} 출신입니다.',
 '참고한 정책 보고서는 {R} 부설 연구소가 냈습니다.',
 '실습 도구는 {R} 연구팀이 무료로 공개했습니다.',
 '기사에 소개된 {O:은/는} {R:을/를} 졸업한 창업가입니다.',
 '동료 {O}의 최종 학력은 {R}입니다.',
 '창업 경진대회 본선은 {R}에서 치러졌습니다.',
 '자문을 맡은 {O} 교수는 {R}에서 강의합니다.',
 '저는 {R} 출신이 아니지만 그 학교의 공개 강좌를 수강했습니다.',
 '공동 연구 기관은 {R}입니다.',
 '이 데이터의 저작권은 {R:이/가} 가지고 있습니다.',
 '추천서를 써 준 {O} 교수님은 {R} 동문입니다.',
 '제 이름은 {P:이고/고} 학부는 {S:을/를} 나왔습니다.',
 '저는 {S}에서 공부했고, 지금은 {R}의 공개 데이터를 분석합니다.',
 '{P}입니다. 아래에 경력 사항을 정리했습니다.',
 '제 졸업 사진은 {S} 정문 앞에서 찍었습니다.',
 '온라인 강의는 {R} 교수진이 제작했습니다.',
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
    docs.append({'doc_id':f'HELDOUT18_{d:04d}','text':text,'entities':ents,'frames':fs})
with open(sys.argv[1],'w',encoding='utf-8') as f:
    for r in docs: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print(len(docs),'docs',sum(e['mask'] for r in docs for e in r['entities']),'positive spans',sum(not e['mask'] for r in docs for e in r['entities']),'negatives')
