"""Build the sealed held-out probe (new sentence frames, multi-sentence docs).
Written BEFORE v17 training (frames differ from heldout_v16); evaluated once per stage, never used for design/training.
Frames were authored with AI assistance (allowed in the 야생 league). Names/schools reuse the public pools,
so this probe measures relation judgement on unseen sentence frames, not unseen names."""
import json,random,re,sys
random.seed(20261113)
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
 '참가 신청서의 이름 칸에는 {P:이라고/라고} 적었습니다.',
 '팀 명단 맨 아래에 제 이름 {P:이/가} 있습니다.',
 '발표 슬라이드 첫 장에는 발표자 {P}의 이름만 넣었습니다.',
 '메일 서명란에 {P:이라는/라는} 제 이름을 넣어 두었습니다.',
 '저는 {P}이고 데이터 분석 직무에 지원합니다.',
 '연구실 출입 기록에는 제 이름이 {P:으로/로} 남아 있습니다.',
 '수강 신청 내역을 보면 신청자는 {P:으로/로} 되어 있습니다.',
 '대회 참가 확인서에 적힌 참가자 이름은 제 이름인 {P}입니다.',
 '처음 뵙겠습니다. {P:이라고/라고} 합니다.',
 '보고서 맨 끝에 작성자 {P:이라고/라고} 서명했습니다.',
 '온라인 커뮤니티에서는 {A:이라는/라는} 아이디로 활동합니다.',
 '팀원들은 저를 줄여서 {A:이라고/라고} 불렀습니다.',
 '제 작품에는 {A:이라는/라는} 예명을 씁니다.',
 '동기들 사이에서 제 별명은 {A}입니다.',
 '이 연구를 지도한 분은 {O} 교수님입니다.',
 '함께 실험을 진행한 {O} 연구원이 결과를 검증했습니다.',
 '인터뷰를 진행한 {O} 기자는 질문을 미리 보내 주었습니다.',
 '수업 조교였던 {O:은/는} 채점 기준을 설명해 주었습니다.',
 '책의 서문은 {O} 작가가 썼습니다.',
 '프로젝트 매니저 {O:이/가} 일정을 공유했습니다.',
 '룸메이트인 {O:은/는} 경영학을 공부합니다.',
 '드라마 속 등장인물의 이름도 {O}입니다.',
 '고객 응대 기록에는 담당자 {O}의 이름이 남아 있습니다.',
 '학회에서 만난 {O} 박사님과 연락처를 주고받았습니다.',
 '이번 공모전 심사는 {O} 위원이 맡았습니다.',
 '저와 동명이인인 {H} 선수의 경기를 본 적이 있습니다.',
 '저는 {S}에서 경영학을 전공했습니다.',
 '{S:을/를} 수석으로 졸업했습니다.',
 '학부 4년 동안 {S}에서 기숙사 생활을 했습니다.',
 '석사 학위는 {S}에서 취득했습니다.',
 '졸업 증명서의 발급 학교는 {S}입니다.',
 '{S}에 다니던 시절 처음 코딩을 배웠습니다.',
 '고등학교를 마치고 {S:에/에} 입학했습니다.',
 '저는 지금 {S} 대학원에 재학하고 있습니다.',
 '제 학적은 아직 {S}에 남아 있습니다.',
 '교환학생을 다녀온 뒤 {S}에서 남은 학기를 마쳤습니다.',
 '제 출신 학교인 {S}의 동문회에 참석했습니다.',
 '동문들은 모교를 {SA:이라고/라고} 줄여 부릅니다.',
 '이력서 학력란에는 학교 이름을 {SA:으로/로} 줄여 적었습니다.',
 '해커톤은 {R:이/가} 후원했습니다.',
 '우리 팀이 사용한 데이터셋은 {R}에서 수집한 것입니다.',
 '겨울 캠프는 {R} 캠퍼스에서 진행되었습니다.',
 '멘토님은 {R:을/를} 졸업하셨습니다.',
 '사촌 형은 {R}에서 석사 과정을 밟고 있습니다.',
 '같은 팀 선배는 {R} 출신입니다.',
 '참고한 백서는 {R} 산학협력단이 발간했습니다.',
 '오픈소스 라이브러리는 {R} 연구실에서 관리합니다.',
 '뉴스에 나온 {O:은/는} {R:에서/에서} 학위를 받았다고 합니다.',
 '팀원 {O}의 출신 학교는 {R}입니다.',
 '취업 박람회는 {R}에서 열렸습니다.',
 '기조연설을 맡은 {O} 교수는 {R}에 재직 중입니다.',
 '저는 {R}에 입학한 적이 없지만 그곳 도서관을 이용했습니다.',
 '공동 저자 가운데 한 명은 {R} 소속입니다.',
 '이번 행사의 주관 대학은 {R:이었/였}습니다.',
 '추천사를 쓴 {O} 대표는 {R} 동문입니다.',
 '제 이름은 {P:이며/며} {S} 졸업 예정입니다.',
 '저는 {S:을/를} 다녔고, 지금은 {R}에서 진행하는 연구에 참여합니다.',
 '{P:이라고/라고} 합니다. 잘 부탁드립니다.',
 '제 졸업 작품은 {S} 전시관에 걸렸습니다.',
 '데이터 분석 강의는 {R} 교수진이 진행했습니다.',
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
    docs.append({'doc_id':f'HELDOUT17_{d:04d}','text':text,'entities':ents,'frames':fs})
with open(sys.argv[1],'w',encoding='utf-8') as f:
    for r in docs: f.write(json.dumps(r,ensure_ascii=False)+'\n')
print(len(docs),'docs',sum(e['mask'] for r in docs for e in r['entities']),'positive spans',sum(not e['mask'] for r in docs for e in r['entities']),'negatives')
