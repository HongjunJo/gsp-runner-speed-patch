"""논문의 결과 그림(Fig. 4~8)을 공개 자료에서 다시 그린다.

사용법:  python Training/Runner/plot_paper_figures.py <결과 폴더>
필요한 패키지: matplotlib. 한글 글꼴은 Windows의 맑은 고딕을 쓰고, 없으면 Noto Sans CJK를 찾는다.
그리기 전에 자료에서 계산한 값이 논문 본문의 숫자와 같은지 assert로 확인한다.
"""
import csv,json,math,os,sys,statistics as st,collections as co
from bisect import bisect_right
from pathlib import Path
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
from matplotlib.patches import Rectangle
ROOT=Path(__file__).resolve().parents[2]
R=str(ROOT/'data')+os.sep
OUT=str(Path(sys.argv[1]).resolve())+os.sep if len(sys.argv)>1 else str(ROOT/'figures')+os.sep
os.makedirs(OUT,exist_ok=True)
_noto='/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc'
if os.path.exists(_noto):
    fm.fontManager.addfont(_noto); plt.rcParams['font.family']=fm.FontProperties(fname=_noto).get_name()
else:
    plt.rcParams['font.family']='Malgun Gothic'
plt.rcParams.update({'font.size':7.5,'axes.linewidth':0.6,'axes.unicode_minus':False,'xtick.major.width':0.6,'ytick.major.width':0.6,'xtick.major.size':2.5,'ytick.major.size':2.5})
INK='#171B24'; BLUE='#2046AE'; ORG='#C24B00'; GRAY='#8A929C'; PALE='#E6E8EC'; WARM='#F6D9C8'
W=6.62
def clean(ax,keep=('left','bottom')):
    for s in ax.spines: ax.spines[s].set_visible(s in keep)
def sub(ax,txt,y=None,x=None):
    b=ax.get_position(); ax.figure.text(x if x else (b.x0+b.x1)/2,0.075,txt,ha='center',va='top',fontsize=8)
def save(fig,name): fig.savefig(OUT+name,dpi=300); plt.close(fig); print('saved',name)

pairs=list(csv.DictReader(open(R+'reference/decomposition.csv',encoding='utf-8-sig')))
J=list(csv.DictReader(open(R+'reference/jumps.csv',encoding='utf-8-sig')))
pol={(int(r['seed']),int(r['obstacle']),int(r['speed'])):r for r in J if r['tester']=='policy'}
rule={(int(r['seed']),int(r['obstacle']),int(r['speed'])):r for r in J if r['tester']=='rule'}
def minmargin(d,v):
    m=co.defaultdict(list)
    for (s,i,sp),r in d.items():
        if sp==v: m[s].append(float(r['margin_ms']))
    return m
# completed courses at speed 6 for the fixed AI
tr=[t for f in ('6-8.json','6-7-original.json','6-7-replication.json') for t in json.load(open(R+f,encoding='utf-8-sig'))['trials'] if t['speed']==6.0]
done6={t['seed'] for t in tr if t['reason']=='Completed'}; fail6={t['seed'] for t in tr if t['reason']!='Completed'}
assert len(done6)==195 and fail6=={40015,40061,40105,40124,40197},(len(done6),fail6)

# ---------- Fig 4: (a) seed 40015 trajectory (b) scatter (c) hist
m7={s:min(v) for s,v in minmargin(pol,7).items()}; m8={s:min(v) for s,v in minmargin(pol,8).items()}
assert len(m7)==len(m8)==200
assert round(st.median(m7.values()),2)==69.06 and round(st.median(m8.values()),2)==68.72
diff=[m8[s]-m7[s] for s in m7]; up=sum(d>0 for d in diff); dn=sum(d<0 for d in diff)
assert (up,dn)==(91,109) and round(st.median(diff),2)==-4.30, (up,dn,st.median(diff))
bot={ (e['seed'],e['speed']):e for e in map(json.loads,open(R+'reference/rule-speed.jsonl',encoding='utf-8-sig'))}
ob=bot[40015,6]['course'][17]; print('40015#18',ob)
x6,x7=140.400,140.700
fig,axs=plt.subplots(1,3,figsize=(W,2.35)); fig.subplots_adjust(left=0.065,right=0.985,top=0.95,bottom=0.30,wspace=0.36)
ax=axs[0]
lo,hi=ob['x']-0.3,ob['x']+ob['width']+0.3
ax.add_patch(Rectangle((lo,0),hi-lo,ob['height'],fc=PALE,ec='none'))
ax.add_patch(Rectangle((ob['x'],0),ob['width'],ob['height'],fc=GRAY,ec='none'))
hit=None
for x0,v,c,lab in [(x6,6,BLUE,'속도 6'),(x7,7,ORG,'속도 7')]:
    ts=[k*0.0001 for k in range(0,7201)]; xs=[];ys=[]
    for t in ts:
        x=x0+v*t; y=9*t-12.5*t*t
        if v==6 and lo<=x<=hi and y<ob['height'] and hit is None: hit=(x,y)
        if hit and v==6 and x>hit[0]: break
        xs.append(x);ys.append(y)
    ax.plot(xs,ys,color=c,lw=1.3,label=lab)
assert hit, 'no collision found'
ax.plot(*hit,marker='x',color=INK,ms=6,mew=1.4,zorder=5); ax.annotate('충돌',hit,xytext=(hit[0]+0.25,hit[1]+0.32),fontsize=7.5,color=INK,arrowprops=dict(arrowstyle='-',lw=0.5,color=INK))
ax.text((lo+hi)/2,ob['height']/2,'장애물',ha='center',va='center',fontsize=7,color='white')
ax.set_xlim(140,146.2); ax.set_ylim(0,2.0); ax.set_xlabel('코스에서의 위치'); ax.set_ylabel('캐릭터 발의 높이'); ax.legend(frameon=False,loc='upper right',fontsize=7,handlelength=1.2,borderaxespad=0.1); clean(ax)
sub(ax,'(a) 시드 40015 코스의 18번째 장애물')
ax=axs[1]
ax.plot([0,125],[0,125],color=GRAY,lw=0.7); ax.scatter([m7[s] for s in m7],[m8[s] for s in m7],s=5,color=BLUE,lw=0)
ax.set_xlim(0,125);ax.set_ylim(0,125);ax.set_aspect('equal',adjustable='box'); ax.set_xticks(range(0,126,25));ax.set_yticks(range(0,126,25))
ax.set_xlabel('속도 7에서의 최소 점프 여유(밀리초)'); ax.set_ylabel('속도 8에서의 최소 점프 여유(밀리초)')
ax.text(3,120,'대각선 위: 속도 8에서 늘어남(91개)',fontsize=6.3,color=INK,va='center'); ax.text(3,111,'대각선 아래: 줄어듦(109개)',fontsize=6.3,color=INK,va='center'); clean(ax)
sub(ax,'(b) 코스별 최소 점프 여유 (점 하나가 코스 하나)')
ax=axs[2]
edges=list(range(-75,91,15)); ax.hist(diff,bins=edges,color=BLUE,ec='white',lw=0.5); ax.axvline(0,color=ORG,lw=1)
assert min(diff)>=-75 and max(diff)<=90,(min(diff),max(diff))
ax.set_xticks(range(-60,91,30)); ax.set_xlabel('변화량(속도 8 − 속도 7, 밀리초)'); ax.set_ylim(0,56); ax.set_ylabel('코스 수'); clean(ax)
ax.text(-5,55,'줄어듦 109개',ha='right',va='top',fontsize=7); ax.text(5,55,'늘어남 91개',ha='left',va='top',fontsize=7)
sub(ax,'(c) 같은 코스에서의 변화')
save(fig,'fig4.png')

# ---------- Fig 5: (a) matrix (b) per-course hist (c) A/B/C example
cnt=co.Counter(); per=co.Counter()
for r in pairs:
    a,b,c=(float(r[k]) for k in ('A_ms','B_ms','C_ms')); cnt[(b>a,c>a)]+=1; per[int(r['seed'])]+=int((b>a)!=(c>a))
assert (cnt[True,True],cnt[True,False],cnt[False,True],cnt[False,False])==(883,173,1070,1490)
hist=co.Counter(per.values()); assert [hist[k] for k in range(2,12)]==[2,8,23,36,51,33,29,10,4,4] and len(per)==200
fig,axs=plt.subplots(1,3,figsize=(W,2.35)); fig.subplots_adjust(left=0.115,right=0.985,top=0.80,bottom=0.30,wspace=0.50)
ax=axs[0]; ax.set_xlim(0,2);ax.set_ylim(0,2);ax.set_aspect('equal',adjustable='box'); ax.axis('off')
cells={(0,1):(883,'일치',False),(1,1):(173,'어긋남',True),(0,0):(1070,'어긋남',True),(1,0):(1490,'일치',False)}
for (cx,cy),(n,lab,mis) in cells.items():
    ax.add_patch(Rectangle((cx,cy),1,1,fc=WARM if mis else 'white',ec=INK,lw=0.6))
    ax.text(cx+.5,cy+.58,f'{n:,}개',ha='center',va='center',fontsize=10,color=ORG if mis else INK)
    ax.text(cx+.5,cy+.27,lab,ha='center',va='center',fontsize=7,color=ORG if mis else GRAY)
ax.text(1,2.42,'실제 여유 (C와 A 비교)',ha='center',fontsize=7.5); ax.text(.5,2.08,'늘어남',ha='center',fontsize=7.5); ax.text(1.5,2.08,'줄어듦',ha='center',fontsize=7.5)
ax.text(-0.08,1.5,'늘어남\n(1,056개)',ha='right',va='center',fontsize=7); ax.text(-0.08,.5,'줄어듦\n(2,560개)',ha='right',va='center',fontsize=7)
ax.text(-0.95,1,'계산한 여유 (B와 A 비교)',rotation=90,ha='center',va='center',fontsize=7.5)
sub(ax,'(a) 장애물 3,616개의 분류')
ax=axs[1]; ks=list(range(2,12)); bars=ax.bar(ks,[hist[k] for k in ks],color=BLUE,width=0.72)
for k in ks: ax.text(k,hist[k]+1,str(hist[k]),ha='center',fontsize=6.5)
ax.set_xticks(ks); ax.set_ylim(0,60); ax.set_xlabel('코스 하나에 있는 어긋난 장애물의 수'); ax.set_ylabel('코스 수'); clean(ax)
sub(ax,'(b) 코스별 개수 (전체 200개 코스)')
ax=axs[2]; r=next(r for r in pairs if int(r['seed'])==40055 and int(r['obstacle'])==16)
vals=[float(r[k]) for k in ('A_ms','B_ms','C_ms')]; assert [round(v,2) for v in vals]==[4.17,-8.98,91.02]
labs=['A: 속도 7에서\n실제로 뛴 자리','B: 같은 자리에서\n속도 8로 계산','C: 속도 8에서\n실제로 뛴 자리']; cols=[INK,ORG,BLUE]
for i,(v,l,c) in enumerate(zip(vals,labs,cols)):
    y=2-i; ax.barh(y,v,height=0.34,color=c); ax.text(max(v,0)+3,y,f'{v:+.2f}',va='center',ha='left',fontsize=7.5,color=c)
ax.axvline(0,color=INK,lw=0.7); ax.set_yticks([2,1,0]); ax.set_yticklabels(labs,fontsize=7); ax.set_xlim(-14,122); ax.set_ylim(-0.6,2.6); ax.set_xticks([0,25,50,75,100])
ax.set_xlabel('점프 여유(밀리초). 음수는 충돌'); clean(ax,('bottom',)); ax.tick_params(axis='y',length=0)
sub(ax,'(c) 시드 40055 코스의 16번째 장애물',x=0.85)
save(fig,'fig5.png')

# ---------- Fig 6: input opportunities
d7=co.Counter(int(r['opportunities']) for (s,i,v),r in pol.items() if v==7); d8=co.Counter(int(r['opportunities']) for (s,i,v),r in pol.items() if v==8)
assert (d7[3],d7[4],d7[5])==(1384,2199,33) and (d8[2],d8[3],d8[4],d8[5])==(1,990,2541,84)
cross=co.Counter((int(r['opportunities']),int(pol[s,i,8]['opportunities'])) for (s,i,v),r in pol.items() if v==7)
same=sum(n for (a,b),n in cross.items() if a==b); upn=sum(n for (a,b),n in cross.items() if b>a); dnn=sum(n for (a,b),n in cross.items() if b<a)
assert (same,upn,dnn)==(2134,962,520)
fig,axs=plt.subplots(1,3,figsize=(W,2.35)); fig.subplots_adjust(left=0.075,right=0.985,top=0.82,bottom=0.30,wspace=0.34)
ax=axs[0]; ks=[2,3,4,5]; w=0.38
for off,dd,c,lab in [(-w/2,d7,BLUE,'속도 7'),(w/2,d8,ORG,'속도 8')]:
    ax.bar([k+off for k in ks],[dd[k] for k in ks],width=w,color=c,label=lab)
    for k in ks: ax.text(k+off*1.25,dd[k]+40,f'{dd[k]:,}',ha='center',fontsize=5.8,color=c)
ax.set_xticks(ks); ax.set_xticklabels([f'{k}번' for k in ks]); ax.set_ylim(0,3100); ax.set_xlabel('장애물 하나의 입력 기회'); ax.set_ylabel('장애물 수'); ax.legend(frameon=False,loc='upper left',fontsize=7,handlelength=1); clean(ax)
sub(ax,'(a) 속도별 입력 기회의 분포')
ax=axs[1]; ax.set_xlim(0,4); ax.set_ylim(0,3); ax.axis('off'); mx=max(cross.values())
for ri,a in enumerate((3,4,5)):
    for ci,b in enumerate((2,3,4,5)):
        n=cross[a,b]; t=(n/mx)**.5; fc=tuple((w0+(v0-w0)*t)/255 for w0,v0 in zip((247,248,250),(32,70,174)))
        ax.add_patch(Rectangle((ci+.04,2-ri+.05),.92,.9,fc=fc,ec=ORG if a==b else 'none',lw=1.1 if a==b else 0))
        ax.text(ci+.5,2-ri+.5,f'{n:,}',ha='center',va='center',fontsize=8.5,color='white' if t>.58 else INK)
    ax.text(-0.08,2-ri+.5,f'{a}번',ha='right',va='center',fontsize=7.5)
for ci,b in enumerate((2,3,4,5)): ax.text(ci+.5,3.08,f'{b}번',ha='center',va='bottom',fontsize=7.5)
ax.text(2,3.42,'속도 8에서의 입력 기회',ha='center',va='bottom',fontsize=7.5); ax.text(-0.62,1.5,'속도 7에서의 입력 기회',rotation=90,ha='center',va='center',fontsize=7.5)
ax.text(2,-0.12,'테두리 칸은 변화 없음(2,134개). 그 오른쪽은\n늘어남(962개), 왼쪽은 줄어듦(520개)',ha='center',va='top',fontsize=6.5,color=INK)
sub(ax,'(b) 같은 장애물에서의 변화')
ax=axs[2]; r=pol[40124,8,8]; lo,hi,j=(float(r[k]) for k in ('early_s','late_s','jump_s')); prev=float(pol[40124,7,8]['jump_s'])+0.72
assert (round(lo,3),round(hi,3),round(j,2),round(prev,2),int(r['opportunities']),round(float(r['margin_ms']),2))==(7.238,7.600,7.50,7.32,2,99.66),(lo,hi,j,prev,r)
ax.set_xlim(7.12,7.69); ax.set_ylim(-1.0,3.4); ax.axis('off')
ax.text(7.13,3.1,'허용 구간',fontsize=7.5,va='center'); ax.plot([lo,hi],[2.62,2.62],color=BLUE,lw=6,solid_capstyle='butt'); ax.text(lo,2.36,f'{lo:.3f}초',ha='center',va='top',fontsize=6.5); ax.text(hi,2.36,f'{hi:.3f}초',ha='center',va='top',fontsize=6.5)
ax.text(7.13,1.72,'땅에 있는 시간(앞 점프의 착지 이후)',fontsize=7.5,va='center'); ax.plot([prev,7.66],[1.25,1.25],color=INK,lw=5,solid_capstyle='butt'); ax.text(prev,1.0,f'착지 {prev:.2f}초',ha='center',va='top',fontsize=6.5)
ax.text(7.13,0.35,'결정 시점',fontsize=7.5,va='center')
for k in range(72,77):
    t=k/10; ok=lo<t<hi and t>=prev-1e-9
    ax.plot(t,-0.2,'o',ms=6.5,mfc=BLUE if ok else 'white',mec=BLUE if ok else GRAY,mew=0.9); ax.text(t,-0.48,f'{t:.1f}',ha='center',va='top',fontsize=6.5)
ax.annotate('실제 점프',(j,-0.2),xytext=(j+0.10,0.42),fontsize=7,color=BLUE,ha='center',arrowprops=dict(arrowstyle='-',lw=0.5,color=BLUE))
sub(ax,'(c) 시드 40124 코스의 8번째 장애물')
save(fig,'fig6.png')

# ---------- Fig 7: rule bot vs fixed AI
med={}
for name,d in (('ai',pol),('rule',rule)):
    for v in (6,7,8):
        mm=minmargin(d,v); vals=[min(x) for s,x in mm.items() if not(name=='ai' and v==6 and s not in done6)]
        med[name,v]=st.median(vals)
print({k:round(v,2) for k,v in med.items()})
assert [round(med['ai',v],2) for v in (6,7,8)]==[35.32,69.06,68.72] and [round(med['rule',v],2) for v in (6,7,8)]==[3.40,3.29,4.90]
th=[5,10,25,50,75,100]
def below(d,v): mm=minmargin(d,v); return [sum(min(x)<t for x in mm.values()) for t in th]
A7,A8,R7,R8=below(pol,7),below(pol,8),below(rule,7),below(rule,8); print(A7,A8,R7,R8)
assert A7==[1,1,3,42,116,191] and A8==[0,0,7,46,124,186] and R7[:2]==[130,187] and R8[:2]==[100,160]
fig,axs=plt.subplots(1,3,figsize=(W,2.35)); fig.subplots_adjust(left=0.065,right=0.99,top=0.95,bottom=0.30,wspace=0.34)
ax=axs[0]; w=0.38
for off,nm,c,lab in [(-w/2,'ai',BLUE,'고정 AI'),(w/2,'rule',ORG,'규칙 봇')]:
    ax.bar([i+off for i in range(3)],[med[nm,v] for v in (6,7,8)],width=w,color=c,label=lab)
    for i,v in enumerate((6,7,8)): ax.text(i+off,med[nm,v]+1.5,f'{med[nm,v]:.2f}',ha='center',fontsize=6.3,color=c)
ax.set_xticks(range(3)); ax.set_xticklabels(['속도 6','속도 7','속도 8']); ax.set_ylim(0,85); ax.set_ylabel('최소 점프 여유의 중앙값(밀리초)'); ax.legend(frameon=False,loc='upper left',fontsize=7,handlelength=1); clean(ax)
sub(ax,'(a) 코스별 최소 점프 여유의 중앙값')
for ax,(a,b),ttl in ((axs[1],(A7,A8),'(b) 고정 AI: 기준값 미만인 코스 수'),(axs[2],(R7,R8),'(c) 규칙 봇: 기준값 미만인 코스 수')):
    for off,vals,c,lab in [(-w/2,a,BLUE,'속도 7'),(w/2,b,ORG,'속도 8')]:
        ax.bar([i+off for i in range(6)],vals,width=w,color=c,label=lab)
        for i,v in enumerate(vals): ax.text(i+off,v+5,str(v),ha='center',va='bottom',rotation=90,fontsize=5.8,color=c)
    ax.set_xticks(range(6)); ax.set_xticklabels([str(t) for t in th]); ax.set_ylim(0,275); ax.set_yticks([0,50,100,150,200]); ax.set_xlabel('기준값(밀리초)'); ax.set_ylabel('코스 수(전체 200개)'); ax.legend(frameon=False,loc='upper left',fontsize=7,handlelength=1,ncol=2,columnspacing=0.8); clean(ax); sub(ax,ttl)
save(fig,'fig7.png')

# ---------- Fig 8: jump position shift
panels={}
for start in (40000,61000):
    runs={(r['seed'],r['speed']):r for r in map(json.loads,open(R+f'replication/episodes-{start}.jsonl',encoding='utf-8-sig'))}
    g=co.defaultdict(list)
    for row in csv.DictReader(open(R+f'replication/obstacles-{start}.csv',encoding='utf-8-sig')):
        seed,i=int(row['seed']),int(row['obstacle'])-1; a,b,c=[float(row[x+'_ms']) for x in 'ABC']; js=[]
        for v in (7,8):
            r=runs[seed,v];o=r['course'][i];enter=(o['X']-.3)/v; ticks=[t*.02 for t in r['jumps']]; js.append(ticks[bisect_right(ticks,enter)-1])
        g[(b>a,c>a)].append(8*js[1]-7*js[0])
    panels[start]=g
far=lambda vs:sum(v<-1e-7 for v in vs); near=lambda vs:sum(v>1e-7 for v in vs)
k1,k2=(False,True),(True,False)
assert (len(panels[40000][k1]),len(panels[61000][k1]))==(1070,1143) and far(panels[40000][k1])==1070 and far(panels[61000][k1])==1143
assert (near(panels[40000][k2]),far(panels[40000][k2]),near(panels[61000][k2]),far(panels[61000][k2]))==(123,50,123,44)
assert round(st.median(panels[40000][k1]),1)==-0.4 and round(st.median(panels[61000][k1]),1)==-0.4
bins=[(-math.inf,-.55),(-.55,-.25),(-.25,-.05),(-.05,.05),(.05,.25),(.25,.55),(.55,math.inf)]
labs=['0.6\n이상','0.3~\n0.5','0.1~\n0.2','0','0.1~\n0.2','0.3~\n0.5','0.6\n이상']
fig,axs=plt.subplots(1,2,figsize=(W,2.5)); fig.subplots_adjust(left=0.06,right=0.99,top=0.92,bottom=0.36,wspace=0.16)
for ax,key,ttl in ((axs[0],k1,'(a) 계산으로는 여유가 줄어드는데 실제로는 늘어난 장애물'),(axs[1],k2,'(b) 계산으로는 여유가 늘어나는데 실제로는 줄어든 장애물')):
    for off,start,c,lab in [(-w/2,40000,BLUE,'기존 코스'),(w/2,61000,ORG,'새 코스')]:
        vs=panels[start][key]; pc=[sum(lo<v<=hi for v in vs)/len(vs)*100 for lo,hi in bins]
        ax.bar([i+off for i in range(7)],pc,width=w,color=c,label=f'{lab} ({len(vs):,}개)')
        for i,p in enumerate(pc):
            if p>0: ax.text(i+off*1.35,p+1.2,f'{p:.1f}',ha='center',fontsize=5.8,color=c)
    ax.axvline(3,color=GRAY,lw=0.5,ls=(0,(3,3)))
    ax.set_xticks(range(7)); ax.set_xticklabels(labs,fontsize=6.8); ax.set_ylim(0,80); ax.set_ylabel('비율(%)'); ax.legend(frameon=False,loc='upper center',fontsize=7,handlelength=1); clean(ax)
    ax.text(1,-0.27,'← 장애물에서 더 먼 곳으로',transform=ax.get_xaxis_transform(),ha='center',va='top',fontsize=7); ax.text(5,-0.27,'장애물에 더 가까운 곳으로 →',transform=ax.get_xaxis_transform(),ha='center',va='top',fontsize=7)
    sub(ax,ttl)
save(fig,'fig8.png')
