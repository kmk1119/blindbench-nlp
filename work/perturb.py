"""Label-preserving perturbations of a gold file (offsets rebuilt)."""
import json,re,random,sys



def apply(r,edit):
    t=r['text'];ents=sorted(r['entities'],key=lambda e:e['start'])
    out='';cur=0;ne=[]
    for e in ents:
        if e['start']<cur: continue
        out+=edit(t[cur:e['start']]);s=len(out);out+=t[e['start']:e['end']];ne.append(dict(e,start=s,end=len(out)));cur=e['end']
    out+=edit(t[cur:])
    return dict(r,text=out,entities=ne)
MODES={
 'no_period': lambda s: re.sub(r'\.\s+',' ',s),             # sentences run together
 'comma_join': lambda s: re.sub(r'습니다\.\s+','고, ',s),       # 했습니다. -> 했고,
 'newline': lambda s: re.sub(r'\.\s+','.\n',s),
 'no_space_after_period': lambda s: re.sub(r'\.\s+','.',s),
}
if __name__=='__main__':
    src,mode,dst=sys.argv[1:4]
    rows=[apply(json.loads(l),MODES[mode]) for l in open(src)]
    for r in rows:
        for e in r['entities']: assert r['text'][e['start']:e['end']]==e['text']
    with open(dst,'w') as f:
        for r in rows: f.write(json.dumps(r,ensure_ascii=False)+'\n')
