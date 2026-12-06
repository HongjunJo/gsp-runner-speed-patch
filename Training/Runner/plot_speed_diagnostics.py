"""Render additional speed-patch paper figures from analyze_speed_patch.py output (Windows/Pillow)."""
import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK = "#171B24"
BLUE = "#2046AE"
ORANGE = "#C24B00"
PALE = "#E2E2E2"
GRID = "#BDBDBD"


class Panel:
    def __init__(self, height):
        self.image = Image.new("RGB", (1100, height), "white")
        self.draw = ImageDraw.Draw(self.image)

    def label(self, x, y, text, size=33, color=INK, anchor="lm", bold=False):
        font = ImageFont.truetype("arialbd.ttf" if bold else "arial.ttf", size)
        self.draw.text((x, y), text, font=font, anchor=anchor, fill=color)

    def line(self, points, color=GRID, width=3):
        self.draw.line(points, fill=color, width=width)

    def save(self, root, name):
        self.image.save(root / (name + ".png"))


def render(root):
    with (root/"decomposition.csv").open() as stream:
        pairs = list(csv.DictReader(stream))
    with (root/"jumps.csv").open() as stream:
        jumps = {(int(r["seed"]), int(r["obstacle"]), int(r["speed"])):r for r in csv.DictReader(stream)
                 if r["tester"] == "policy"}
    bot = json.loads((root/"rule-speed.jsonl").open(encoding="utf-8-sig").readline())
    course = bot["course"]
    p = Panel(395)
    for y, last, lim in [(110,len(course),150),(275,3,30)]:
        x = lambda pos:100+pos/lim*920
        p.line([(x(0),y),(x(lim),y)],INK,4)
        for ob in course[:last]:
            left=x(ob["x"]); right=x(ob["x"]+ob["width"])
            p.draw.rectangle((left,y-ob["height"]*85,right,y), fill=BLUE)
        for tick in range(0,lim+1,lim//5):
            p.label(x(tick),y+13,str(tick),29,anchor="mt")
    p.label(100,30,f"Course {bot['seed']}  |  horizontal position",bold=True)
    p.label(100,205,"Detail: first three obstacles",bold=True)
    p.save(root,"course_profile")

    s,i=40055,16
    a=next(r for r in pairs if int(r["seed"])==s and int(r["obstacle"])==i)
    p=Panel(560); x=lambda v:280+(v+22)*6.45
    p.label(35,44,"Timing margin (ms)",bold=True)
    p.label(35,96,"Positive = clear     /     Negative = collision",29)
    for n,(lab,key,col) in enumerate([("A   Observed, v7","A_ms",INK),("B   Fixed x, v8","B_ms",ORANGE),("C   Observed, v8","C_ms",BLUE)]):
        y=185+110*n; val=float(a[key]);p.label(32,y,lab,30)
        p.line([(x(-18),y),(x(104),y)],PALE,3)
        p.line([(x(0),y),(x(val),y)],col,10)
        xx=x(val);p.draw.ellipse((xx-9,y-9,xx+9,y+9),fill=col)
        p.label(xx,y-21,f"{val:+.2f}",30,col,"mb",True)
    p.line([(x(0),149),(x(0),443)],"#81939B",2)
    for t in [0,25,50,75,100]:p.label(x(t),468,str(t),28,anchor="mt")
    p.label(35,529,"Seed 40055   /   obstacle 16",29)
    p.save(root,"abc_example")

    p=Panel(570); r=jumps[40124,8,8]; lo,hi,j=map(float,(r["early_s"],r["late_s"],r["jump_s"]))
    prev=float(jumps[40124,7,8]["jump_s"])+.72
    x=lambda t:85+(t-7.16)*1930
    p.label(35,44,"When can the agent jump?",bold=True)
    for y,lab in [(150,"Physical window"),(264,"Grounded"),(376,"Decision grid")]:p.label(35,y-55,lab,28)
    p.line([(x(lo),150),(x(hi),150)],BLUE,20);p.label(x(lo),180,f"{lo:.3f} s",26,anchor="mt");p.label(x(hi),180,f"{hi:.3f} s",26,anchor="mt")
    p.line([(x(prev),264),(x(7.64),264)],INK,15);p.label(x(prev),286,f"Landing {prev:.2f} s",26,anchor="mt")
    for k in range(72,77):
        t=k/10; xx=x(t); ok=lo<t<hi and t>=prev-1e-9;col=BLUE if ok else "#AAB8BF"
        p.draw.ellipse((xx-12,364,xx+12,388),fill=col if ok else "white",outline=col,width=3);p.label(xx,405,f"{t:.1f}",27,anchor="mt")
    p.label(55,477,f"Actual jump  {j:.2f} s",32,BLUE,bold=True)
    p.label(55,532,"Seed 40124   /   obstacle 8   /   speed 8",28)
    p.save(root,"input_timeline")

    counts=defaultdict(int)
    for r in pairs:
        v,b,c=map(float,(r["A_ms"],r["B_ms"],r["C_ms"]))
        counts[int(r["seed"])]+=int((b>v)!=(c>v))
    hist=Counter(counts.values());p=Panel(560)
    p.label(35,40,"Courses",33,bold=True);peak=max(hist.values())
    for k in range(2,12):
        xx=75+(k-2)*104;y=430-hist[k]/peak*285
        p.draw.rectangle((xx-32,y,xx+32,430),fill=BLUE);p.label(xx,y-12,str(hist[k]),28,anchor="mb");p.label(xx,448,str(k),29,anchor="mt")
    p.label(550,526,"Obstacles with opposite directions per course",32,anchor="mm")
    p.save(root,"course_disagreement")

    cross=Counter((int(r["opportunities"]),int(jumps[s,i,8]["opportunities"])) for (s,i,v),r in jumps.items() if v==7)
    p=Panel(560);p.label(35,44,"Feasible inputs at speed 8",34,bold=True)
    for j,k in enumerate(range(2,6)):p.label(350+j*192,108,str(k),32,anchor="mm",bold=True)
    for row,k in enumerate((3,4,5)):
        y=157+row*110;p.label(36,y+44,f"Speed 7: {k}",29)
        for j,l in enumerate(range(2,6)):
            n=cross[k,l]; xx=259+192*j;blend=(n/max(cross.values()))**.5
            fill=tuple(round(w+(v-w)*blend) for w,v in zip((249,249,249),(24,50,135)))
            p.draw.rectangle((xx,y,xx+181,y+93),fill=fill)
            p.label(xx+90,y+46,f"{n:,}",36,"white" if blend>.58 else INK,"mm",True)
    p.label(35,527,"Each cell counts the same obstacle at both speeds.",30)
    p.save(root,"input_transitions")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("analysis_dir",type=Path)
    render(parser.parse_args().analysis_dir)
