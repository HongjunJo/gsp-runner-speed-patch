import csv,json,math,statistics as st,collections as co
from bisect import bisect_right
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import argparse
parser=argparse.ArgumentParser(description="Audit the takeoff-location shift for paired speed-patch cases.")
parser.add_argument("results", type=Path)
p=parser.parse_args().results
panels={}
for start in (40000,61000):
 runs={(r['seed'],r['speed']):r for r in map(json.loads,(p/f'episodes-{start}.jsonl').open())}
 groups=co.defaultdict(list); by=co.defaultdict(list)
 for row in csv.DictReader((p/f'obstacles-{start}.csv').open()):
  seed,i=int(row['seed']),int(row['obstacle'])-1
  a,b,c=[float(row[x+'_ms']) for x in 'ABC']
  js=[]
  for v in (7,8):
   r=runs[seed,v];o=r['course'][i];enter=(o['X']-.3)/v;ex=(o['X']+o['Width']+.3)/v;k=math.sqrt(81-50*o['Height'])
   ticks=[t*.02 for t in r['jumps']];j=ticks[bisect_right(ticks,enter)-1];js.append(j)
  jb=js[0]*7/8; jc=js[1];lo=ex-(9+k)/25;hi=enter-(9-k)/25
  typ=(b>a,c>a);groups[typ].append((8*(jc-jb),jb<(lo+hi)/2,jc<(lo+hi)/2,abs(b-a),abs(c-a)))
  by[seed].append(typ[0]!=typ[1])
 panels[start]=groups
 for typ,rr in sorted(groups.items()):
  ds=[r[0] for r in rr];print(start,typ,len(rr),'closer',sum(x>1e-7 for x in ds),'same',sum(abs(x)<=1e-7 for x in ds),'median x', round(st.median(ds),3),'B early',sum(r[1] for r in rr),'C early',sum(r[2] for r in rr),'abs actual',round(st.median(r[4] for r in rr),2))
 print('course min med max',min(map(sum,by.values())),st.median(map(sum,by.values())),max(map(sum,by.values())))

for ix,key in enumerate(((False,True),(True,False)),1):
 im=Image.new("RGB",(1200,740),"white");d=ImageDraw.Draw(im)
 font=ImageFont.truetype("arial.ttf",34);small=ImageFont.truetype("arial.ttf",29)
 colors=["#2046AE","#C24B00"]
 bins=[(-math.inf,-.55),(-.55,-.25),(-.25,-.05),(-.05,.05),(.05,.25),(.25,.55),(.55,math.inf)]
 labels=["<= -0.6","-0.5 to -0.3","-0.2 to -0.1","0","+0.1 to +0.2","+0.3 to +0.5",">= +0.6"]
 d.text((40,15),"Takeoff position shift (course units)",font=font,fill="#171B24")
 stats=[]
 for start in (40000,61000):
  values=[r[0] for r in panels[start][key]]
  stats.append([sum(lo<v<=hi for v in values)/len(values)*100 for lo,hi in bins])
 peak=max(max(ss) for ss in stats)
 for i,label in enumerate(labels):
  y=130+i*79;d.text((28,y),label,font=small,fill="#171B24")
  for j,ss in enumerate(stats):
   x=round(245+710*ss[i]/peak);top=y+j*27
   d.rectangle((245,top,x,top+18),fill=colors[j]);d.text((x+9,top-9),f"{ss[i]:.1f}%",font=small,fill=colors[j])
 for j,label in enumerate(["Original courses","Holdout courses"]):
  d.text((245+j*370,76),label,font=font,fill=colors[j])
 d.text((36,693),"Negative = earlier position along the course; positive = later.",font=small,fill="#171B24")
 im.save(p/f"takeoff-direction-{ix}.png")
