# A second reading of the stored messages that shares no reading code with client.py, word error rates, languages and lost turns.
# Word error rates and languages were not planned in PROTOCOL.md.   python -X utf8 streaming/check.py
import sys,json,collections
import pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import measure as M
from reader import long_numbers as ln, score
from santral.normalization import align, normalize_pair
refs,h=score.load(); text={r['segment_id']:r for r in refs}
S={a:M.load_arm(M.DATA/f'streaming/full/{a}.jsonl',a) for a in('nova','flux','flux16')}
diff=collections.Counter(); langs={}; opens={}; wait=collections.Counter(); segs={}
for a in S:
    lc=collections.Counter(); oc=[]
    for l in open(M.DATA/f'streaming/full/{a}.jsonl',encoding='utf-8'):
        r=json.loads(l); ms=[m for _,m in r['messages']]; i=r['segment_id']; oc.append(r['opens'])
        if a=='nova':
            p=[m['channel']['alternatives'][0]['transcript'] for m in ms if m['type']=='Results' and m['is_final']]
            segs[i]=[x for x in p if x]
        else:
            p=[m['transcript'] for m in ms if m.get('event')=='EndOfTurn']
            ls={x for m in ms if m.get('event')=='EndOfTurn' for x in m['languages']}
            lc['only tr' if ls=={'tr'} else 'none' if not ls else 'other or mixed']+=1
        if ' '.join(' '.join(p).split())!=S[a][i]['whole']: diff[a]+=1; ex=(a,i,p,S[a][i]['whole']); print('  differs',ex) if diff[a]<=4 else 0
    langs[a]=dict(lc); opens[a]=(sum(o>1 for o in oc),max(oc))
print('turns where the plain join differs from the client:',dict(diff)); print('languages',langs); print('turns that needed a new connection, max opens',opens)
def wer(get,sel=lambda r:True):
    e=n=0
    for r in refs:
        if sel(r):
            x,y=normalize_pair(r['text'],get(r['segment_id'])); e+=sum(align(x.split(),y.split())) if x else len(y.split()); n+=len(x.split())
    return round(100*e/n,2)
print('WER file nova',wer(lambda i:h['deepgram'].get(i,'')),{a:wer(lambda i:S[a][i]['whole']) for a in S})
for c in('standard','challenging'): print(c,'file',wer(lambda i:h['deepgram'].get(i,''),lambda r:r['condition']==c),{a:wer(lambda i:S[a][i]['whole'],lambda r:r['condition']==c) for a in S})
print('\nempty whole:',{a:sum(not v['whole'] for v in S[a].values()) for a in S},'file',sum(not h['deepgram'].get(r['segment_id'],'') for r in refs))
print('\n### NOVA differ')
for r in refs:
    i=r['segment_id'];R=score.runs(r['text']);L=[n for n in R if len(n)>=5]
    if L:
        f,w=ln(h['deepgram'][i],R),ln(S['nova'][i]['whole'],R)
        if (f==L)!=(w==L): print(i,L,'file',f,'stream',w,r['condition'],'\n   ',' | '.join(segs[i]))
print('\n### NOVA cuts: condition',collections.Counter(text[i]['condition'] for i in S['nova'] if (R:=score.runs(text[i]['text'])) and [n for n in R if len(n)>=5] and ln(S['nova'][i]['first'],R)!=ln(S['nova'][i]['whole'],R)))
L={i:[n for n in score.runs(text[i]['text']) if len(n)>=5] for i in text}
T=[i for i in L if L[i]]
bad=[i for i in T if ln(S['nova'][i]['first'],score.runs(text[i]['text']))!=L[i]]
print('nova first right',len(T)-len(bad),'| whole right',sum(ln(S['nova'][i]['whole'],score.runs(text[i]['text']))==L[i] for i in T))
