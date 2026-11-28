"""Product-style split-screen replay from immutable CAD and recorded Bench evidence.

The UI is an explanatory visualization, not a capture of live Agent tool calls.
Symbol/path reveal order is editorial; final geometry and scores are unchanged.
"""
from pathlib import Path
from functools import lru_cache
import argparse, json, math, hashlib, subprocess, wave
import fitz
from PIL import Image, ImageDraw, ImageFont

ap=argparse.ArgumentParser()
ap.add_argument('--case-dir',required=True);ap.add_argument('--work',required=True)
ap.add_argument('--ffmpeg',required=True);ap.add_argument('--stills',action='store_true')
ap.add_argument('--reuse-audio',action='store_true',help='Reuse current work-directory narration WAVs without regenerating them.')
a=ap.parse_args();C=Path(a.case_dir);WORK=Path(a.work)
OUT=Path(__file__).resolve().parents[1]/'assets/demo';WORK.mkdir(parents=True,exist_ok=True)
E=json.loads((OUT/'evidence.json').read_text(encoding='utf8'))
G=json.loads((OUT/'reader-panel114.json').read_text(encoding='utf8'))
sha=lambda p:hashlib.sha256(Path(p).read_bytes()).hexdigest()
for n,h in E['source_files'].items():assert sha(C/n)==h,n
assert len(G['nodes'])==10 and len(G['edges'])==9
assert G['source_graph_sha256']==E['candidate_reading_freeze']['candidate_graph_sha256']

W,H,FPS,DURATION=1920,1080,24,70
BG='#e9eef3';INK='#17283b';SUB='#617488';TEAL='#087f79';MINT='#e4f4ef';LINE='#dbe3eb'
BLUE='#2563eb';PURPLE='#7c55c4';ORANGE='#d07b32'
START=[0,7,17,28,36,47,56];END=[7,17,28,36,47,56,70]
STAGES=['Read process data','Place equipment','Route connections','Inspect a connection','Trace across sheets','Read and freeze CAD','Assess the drawing']
MSGS=[
 "I will turn this process into editable drawings, then pass the CAD to Bench for independent assessment.",
 "Start with the equipment on PFD-114. Their native symbol geometry appears in the drawing canvas.",
 "Connect the equipment ports. Follow the routed paths as they appear between the symbols.",
 "Inspect S-030 between M-101 and SEP-101. The local view exposes the path and its direction.",
 "S-120 continues across two sheets. Compare the outgoing and incoming interface captions.",
 "Bench reads the delivered CAD independently. It freezes the candidate graph before task comparison.",
 "The four scores measure different properties. Here are the recorded results for this A06 package."
]
CAPS=[
 ('Start with the process data.','从工艺数据开始。'),
 ('Equipment takes its place in the drawing.','设备逐步落位，形成图纸骨架。'),
 ('Watch the connections take shape.','连接管线逐步展开。'),
 ('Zoom in. Follow a directed connection.','放大局部，追踪有向连接。'),
 ('The same stream continues on another sheet.','同一条物流，在另一张图纸上继续。'),
 ('Read the delivered CAD. Freeze its candidate graph.','独立读取交付图纸，再冻结候选结构。'),
 ('Four dimensions. One traceable score record.','四个评价维度，对应同一份评分记录。')]
NARR=[
 ('A process file is the starting point. The drawing stays on the left; Agent actions appear on the right.', '从工艺文件开始。左侧是图纸，右侧同步展示 Agent 的操作。'),
 ('First, place the equipment. This replay reveals the original symbol geometry, with the drawing kept in one continuous workspace.', '首先放置设备。回放逐步展开原始符号几何，图纸始终保留在同一个工作区中。'),
 ('Next, connect the ports. Routed paths appear between equipment, followed by the original drawing labels.', '接下来连接端口。设备之间逐步出现管线，然后补齐原始图纸中的标注。'),
 ('Zoom in on this connection. Stream S thirty links M one oh one to S E P one oh one. The arrow shows its direction.', '放大这条连接。S 三零连接这两台设备，箭头显示物流方向。'),
 ('Now follow a stream across pages. S one twenty leaves sheet one oh four and continues on sheet one fourteen. The interface captions identify both ends.', '再追踪一条跨页物流。S 一二零从一零四号图纸离开，在一一四号图纸继续。两端的接口标注相互对应。'),
 ('Bench reads the delivered CAD independently. The saved page reading contains ten objects and nine connections. The candidate is frozen before task comparison.', 'Bench 独立读取 CAD，得到十个对象和九条连接。先冻结候选结构，再与任务比较。'),
 ('Finally, four recorded scores summarize inventory, symbols, matched topology, and local layout. The drawing and its assessment remain visible together.', '最后，四项真实记录分别衡量设备、符号、匹配范围内的拓扑和局部布局。图纸与评分并排呈现，可以直接对照。')]
narr=[dict(start=x,end=y,en=en,zh=zh) for x,y,(en,zh) in zip(START,END,NARR)]
(WORK/'narration.json').write_text(json.dumps(narr,ensure_ascii=False,indent=2),encoding='utf8')

@lru_cache(None)
def font(n,bold=False,zh=False,mono=False):
    name='consola.ttf' if mono else ('msyhbd.ttc' if bold else 'msyh.ttc') if zh else ('seguisb.ttf' if bold else 'segoeui.ttf')
    return ImageFont.truetype('C:/Windows/Fonts/'+name,n)
def text(im,xy,s,n=25,c=INK,bold=False,zh=False,mono=False):ImageDraw.Draw(im).text(xy,s,font=font(n,bold,zh,mono),fill=c)
def rr(im,b,c='white',r=14,outline=None,w=1):ImageDraw.Draw(im).rounded_rectangle(b,r,fill=c,outline=outline,width=w)
def line(im,p,c=LINE,w=2):ImageDraw.Draw(im).line(p,fill=c,width=w,joint='curve')
def ease(p):p=max(0,min(1,p));return p*p*(3-2*p)
def mix(a,b,p):return a+(b-a)*p
def fit(im,pic,box):
    x,y,w,h=box;s=min(w/pic.width,h/pic.height);size=(round(pic.width*s),round(pic.height*s))
    cp=pic.resize(size,Image.Resampling.LANCZOS);pos=(round(x+(w-size[0])/2),round(y+(h-size[1])/2))
    im.paste(cp,pos,cp if cp.mode=='RGBA' else None);return pos,s
def wrap(im,xy,s,width,n=26,c=INK,bold=False,spacing=9):
    d=ImageDraw.Draw(im);words=s.split();rows=[];current=''
    for word in words:
        candidate=(current+' '+word).strip()
        if current and d.textlength(candidate,font=font(n,bold))>width:rows.append(current);current=word
        else:current=candidate
    if current:rows.append(current)
    x,y=xy
    for row in rows:text(im,(x,y),row,n,c,bold);y+=n+spacing
    return y
def tag(im,xy,label,c=TEAL,bg=MINT,n=20):
    x,y=xy;w=ImageDraw.Draw(im).textlength(label,font=font(n,True))+24
    rr(im,(x,y,x+w,y+n+20),bg,8);text(im,(x+12,y+6),label,n,c,True)
def check(im,xy,c=TEAL):
    x,y=xy;line(im,[(x,y+6),(x+6,y+12),(x+17,y-1)],c,3)
def cursor(im,x,y):
    d=ImageDraw.Draw(im);d.polygon([(x,y),(x+1,y+30),(x+9,y+22),(x+17,y+37),(x+23,y+34),(x+15,y+19),(x+28,y+18)],fill='#18283b',outline='white',width=2)

@lru_cache(8)
def native(name):
    with fitz.open(C/'PDF'/f'{name}.pdf') as doc:
        pix=doc[0].get_pixmap(matrix=fitz.Matrix(2,2),alpha=False)
    return Image.frombytes('RGB',(pix.width,pix.height),pix.samples)
def camera(im,name,crop,box):
    src=native(name);part=src.crop(tuple(round(v*2) for v in crop));pos,s=fit(im,part,box)
    return lambda x,y:(pos[0]+(x-crop[0])*2*s,pos[1]+(y-crop[1])*2*s)
FULL=(180,110,1040,715);AREA=(70,214,1180,672)

@lru_cache(6)
def layer(kind,step):
    with fitz.open(C/'PDF/PFD-114.pdf') as source:
        page=source[0];items=[d for d in page.get_drawings() if ((d.get('color')==(0.,0.,1.))==(kind=='routes'))]
        items.sort(key=lambda d:(round(d['rect'].y0/40),d['rect'].x0))
        items=items[:round(len(items)*step/16)]
        out=fitz.open();q=out.new_page(width=page.rect.width,height=page.rect.height);sh=q.new_shape()
        for d in items:
            for op,*v in d['items']:
                if op=='l':sh.draw_line(*v)
                elif op=='c':sh.draw_bezier(*v)
                elif op=='re':sh.draw_rect(v[0])
                elif op=='qu':sh.draw_quad(v[0])
            sh.finish(width=d.get('width') or 1,color=d.get('color'),fill=d.get('fill'),even_odd=d.get('even_odd',False),closePath=d.get('closePath',False),fill_opacity=d.get('fill_opacity') if d.get('fill_opacity') is not None else 1,stroke_opacity=d.get('stroke_opacity') if d.get('stroke_opacity') is not None else 1,lineCap=max(d.get('lineCap') or (0,0,0)),lineJoin=d.get('lineJoin') or 0,dashes=d.get('dashes'))
        sh.commit();pix=q.get_pixmap(matrix=fitz.Matrix(2,2),clip=fitz.Rect(FULL),alpha=True)
        img=Image.frombytes('RGBA',(pix.width,pix.height),pix.samples);out.close()
    # Cache in final screen dimensions to keep the video render light.
    s=min(AREA[2]/img.width,AREA[3]/img.height)
    return img.resize((round(img.width*s),round(img.height*s)),Image.Resampling.LANCZOS)
def paste_layer(im,kind,step):
    pic=layer(kind,max(0,min(16,step)));x=round(AREA[0]+(AREA[2]-pic.width)/2);y=round(AREA[1]+(AREA[3]-pic.height)/2);im.paste(pic,(x,y),pic)

@lru_cache(1)
def visible_symbol_regions():
    with fitz.open(C/'PDF/PFD-114.pdf') as src:
        paths=src[0].get_drawings()
    cyan=[d['rect'] for d in paths if d.get('color')==(0.,1.,1.) and d['rect'].width>3 and d['rect'].height>3 and fitz.Rect(FULL).contains(d['rect'])]
    unique=[]
    for b in sorted(cyan,key=lambda b:(b.y0,b.x0)):
        if not any(abs(b.x0-x.x0)<12 and abs(b.y0-x.y0)<12 for x in unique):unique.append(b)
    return unique

def trace(im,pts,p,c=TEAL,w=5):
    lengths=[math.dist(x,y) for x,y in zip(pts,pts[1:])];remaining=sum(lengths)*max(0,min(1,p));vis=[pts[0]]
    for x,y,dist in zip(pts,pts[1:],lengths):
        if dist==0:continue
        frac=min(1,remaining/dist);vis.append((mix(x[0],y[0],frac),mix(x[1],y[1],frac)))
        remaining-=dist
        if remaining<=0:break
    line(im,vis,c,w);x,y=vis[-1];ImageDraw.Draw(im).ellipse((x-7,y-7,x+7,y+7),fill=c)
    return x,y

def shell(idx,t):
    im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,82),fill='#102238')
    rr(im,(28,21,68,61),'#3cc2a3',10);text(im,(38,26),'P',24,'#102238',True)
    text(im,(87,23),'PFD Workspace',28,'white',True)
    text(im,(359,31),'A06 / Process-to-CAD',20,'#a9bbcc')
    tag(im,(1675,22),'ARTIFACT REPLAY','#bbd5e5','#263b50',18)
    rr(im,(26,108,1289,943),'white',16,LINE)
    rr(im,(1310,108,1894,943),'white',16,LINE)
    # Drawing tabs are stable for the entire replay.
    for i,(label,x) in enumerate([('process.xml',50),('PFD-114',267),('PFD-104',455)]):
        active=(i==0 and idx==0) or (i==1 and idx not in [0,4]) or (i==2 and idx==4)
        if active:rr(im,(x,122,x+(195 if i==0 else 163),168),MINT,8)
        text(im,(x+13,131),label,22,TEAL if active else SUB,active)
    text(im,(1040,134),'Drawing canvas',20,SUB)
    line(im,[(27,181),(1288,181)],LINE,1)
    text(im,(1350,129),'PFD-Agent',27,INK,True)
    text(im,(1350,168),'Action summaries',19,SUB)
    line(im,[(1311,207),(1893,207)],LINE,1)
    tag(im,(1350,230),'process.xml  ·  A06',INK,'#f0f3f7',20)
    wrap(im,(1350,285),'Generate editable PFDs and assess the delivered CAD.',480,24,INK,True,7)
    line(im,[(1350,370),(1853,370)],LINE,1)
    # Animated response changes in place instead of cutting to a new slide.
    rr(im,(1350,395,1386,431),MINT,9);text(im,(1359,399),'A',22,TEAL,True)
    text(im,(1400,399),'PFD-Agent' if idx<5 else 'PFD-Bench',22,TEAL,True)
    dt=t-START[idx];portion=min(1,max(.08,dt/1.25))
    message=MSGS[idx][:round(len(MSGS[idx])*portion)]
    wrap(im,(1350,451),message,491,25,INK,False,9)
    if idx<6:
        rr(im,(1349,637,1854,740),'#f5f8fa',12,LINE)
        text(im,(1371,655),STAGES[idx],24,TEAL,True)
        details=['445 nodes  /  656 streams','PFD-114  /  native symbols','Equipment ports  /  routed paths','M-101  /  S-030  /  SEP-101','PFD-104  /  S-120  /  PFD-114','10 page objects  /  9 page edges'][idx]
        text(im,(1371,699),details,20,SUB)
        for j,label in enumerate(['Process data','Drawing geometry','Independent assessment']):
            y=781+j*44;done=(j==0 and idx>=1) or (j==1 and idx>=5)
            if done:check(im,(1355,y+8))
            else:d.ellipse((1352,y+7,1365,y+20),fill=TEAL if j==(0 if idx==0 else 1 if idx<5 else 2) else '#c5d0da')
            text(im,(1384,y),label,21,INK if done else SUB)
    else:
        keys=['equipment_extraction_score','symbol_score','topology_score','layout_score']
        for i,(label,key,c) in enumerate(zip(['Inventory F1','Symbol geometry','Matched topology','Local layout'],keys,[BLUE,TEAL,PURPLE,ORANGE])):
            y=612+i*66;shown=dt>=i*1.5
            text(im,(1350,y),label,23,INK)
            text(im,(1763,y-4),f'{E["scores"][key]:.2f}' if shown else '—',29,c,True)
            line(im,[(1350,y+43),(1850,y+43)],'#e9eef3',4)
            if shown:line(im,[(1350,y+43),(1350+500*E['scores'][key]/100*ease((dt-i*1.5)/.8),y+43)],c,4)
        text(im,(1350,887),'A06 package  ·  0–100  ·  recorded r010',19,SUB)
    # Compact canvas status and persistent replay label.
    line(im,[(27,900),(1288,900)],LINE,1)
    text(im,(50,913),['Process input','Native CAD geometry','Native CAD geometry','S-030 / local connection','S-120 / cross-sheet interfaces','Recorded candidate observations','Native CAD + recorded Bench scores'][idx],19,SUB)
    text(im,(1070,913),f'{int(t):02d}s / {DURATION}s',19,SUB,mono=True)
    text(im,(31,963),CAPS[idx][0],30,INK,True)
    text(im,(33,1012),CAPS[idx][1],24,SUB,zh=True)
    text(im,(1351,980),'Saved CAD + recorded scores',22,TEAL,True)
    text(im,(1351,1018),'Animated replay · synthesized narration',18,SUB)
    line(im,[(28,1062),(1892,1062)],'#d1dbe4',4)
    line(im,[(28,1062),(28+1864*t/DURATION,1062)],TEAL,4)
    return im

def render(t):
    idx=max(i for i,s in enumerate(START) if t>=s);dt=t-START[idx];p=dt/(END[idx]-START[idx]);im=shell(idx,t)
    if idx==0:
        text(im,(77,229),'Process input',36,INK,True)
        text(im,(79,289),'Ex situ catalytic fast pyrolysis',25,SUB)
        rr(im,(77,360,1224,649),'#f5f8fb',12,LINE)
        lines=['<Plant source_software="Aspen Plus">','  <RUNID>','    <Value>HARD_A06</Value>','  </RUNID>','  …','</Plant>']
        # Source excerpt: root attributes / RUNID are shortened for screen display.
        count=min(len(lines),1+int(dt*1.8))
        for i,s in enumerate(lines[:count]):text(im,(108,388+i*37),s,24,BLUE if i in [0,2,5] else SUB,mono=True)
        text(im,(82,687),'Input summary',20,SUB,True)
        for x,number,label in [(81,'445','source nodes'),(445,'656','process streams'),(831,'33','saved drawing sheets')]:
            text(im,(x,735),number,53,TEAL,True);text(im,(x,803),label,24,SUB)
    elif idx==1:
        paste_layer(im,'body',min(16,1+int(p*19)))
        tag(im,(79,205),'PFD-114 · equipment placement')
        cursor(im,250+800*ease(p),765-260*math.sin(p*math.pi))
    elif idx==2:
        paste_layer(im,'body',16);paste_layer(im,'routes',min(16,1+int(p*22)))
        if p>.70:
            complete=im.copy();camera(complete,'PFD-114',FULL,AREA);im=Image.blend(im,complete,ease((p-.70)/.18))
        tag(im,(79,205),'PFD-114 · routes and labels')
    elif idx==3:
        zoom=ease(min(1,dt/2.0));crop=tuple(mix(x,y,zoom) for x,y in zip(FULL,(330,182,545,307)))
        tr=camera(im,'PFD-114',crop,AREA)
        tag(im,(79,205),'S-030 · M-101 to SEP-101')
        if dt>2.2:
            xy=trace(im,[tr(424.16,248.24),tr(482.48,248.24),tr(482.48,244.4),tr(492.56,244.4)],ease((dt-2.2)/3.1))
            cursor(im,xy[0]+16,xy[1]+10)
    elif idx==4:
        text(im,(78,224),'One stream, two drawing sheets',30,INK,True)
        rr(im,(64,307,638,843),'#fbfcfe',12,LINE);rr(im,(682,307,1256,843),'#fbfcfe',12,LINE)
        tag(im,(85,329),'PFD-104 · outgoing')
        tag(im,(704,329),'PFD-114 · incoming')
        left=camera(im,'PFD-104',(408,320,564,378),(89,429,523,231))
        right=camera(im,'PFD-114',(203,581,395,682),(705,411,525,318))
        tag(im,(87,761),'TO PFD-114 / S-120',BLUE,'#ebf1ff',19)
        tag(im,(705,761),'FROM PFD-104 / S-120',BLUE,'#ebf1ff',19)
        if dt>1.2:
            pts=[left(459.8,350.72),left(514.52,350.72),(660,left(514.52,350.72)[1]),(660,right(296.36,618.68)[1]),right(296.36,618.68),right(351.08,618.68)]
            xy=trace(im,pts,ease((dt-1.2)/7.1));cursor(im,xy[0]+10,xy[1]+12)
    else:
        tr=camera(im,'PFD-114',FULL,AREA)
        if idx==5:
            # Display highlights are computed from visible native path clusters;
            # they are presentation overlays, not new extraction measurements.
            unique=visible_symbol_regions()
            for b in unique[:min(len(unique),1+int(p*18))]:
                x0,y0=tr(b.x0,b.y0);x1,y1=tr(b.x1,b.y1)
                rr(im,(x0-6,y0-6,x1+6,y1+6),None,5,TEAL,3)
            tag(im,(79,205),'Bench · independent CAD reading')
            if p>.67:tag(im,(79,839),'Candidate graph frozen before comparison',TEAL,MINT,21)
        else:
            tag(im,(79,205),'PFD-114 · exported CAD')
            tag(im,(79,839),'10 recorded page objects · 9 within-page edges',TEAL,MINT,21)
    return im

times=[3,11,22,33,42,52,66]
for t in times:
    render(t).save(WORK/f'frame-{t:02d}.png');print('STILL',t,flush=True)
story=Image.new('RGB',(1440,1080),BG)
for i,t in enumerate(times):fit(story,render(t),((i%2)*720,(i//2)*270,720,270))
story.save(WORK/'storyboard.jpg',quality=94)
render(42).save(OUT/'poster-v3.jpg',quality=94)
if a.stills:raise SystemExit()

for lang in ['en','zh']:
    if a.reuse_audio:
        assert (WORK/f'narration-{lang}.wav').exists()
        continue
    cmd=[a.ffmpeg,'-y','-loglevel','error','-filter_complex_threads','1'];filters=[]
    for i,s in enumerate(narr):
        wav=WORK/f'{lang}-{i}.wav'
        with wave.open(str(wav),'rb') as f:duration=f.getnframes()/f.getframerate()
        target=s['end']-s['start'];rate=max(1,duration/(target-.7));assert rate<1.5,(lang,i,duration,target)
        cmd+=['-i',str(wav)];filters.append(f'[{i}:a]atempo={rate:.6f},adelay=250,apad,atrim=duration={target},asetpts=PTS-STARTPTS[a{i}]')
    filters.append(''.join(f'[a{i}]' for i in range(len(narr)))+f'concat=n={len(narr)}:v=0:a=1,loudnorm=I=-18:TP=-2:LRA=8[out]')
    subprocess.run(cmd+['-filter_complex',';'.join(filters),'-map','[out]','-ar','48000',str(WORK/f'narration-{lang}.wav')],check=True)
silent=WORK/'visuals-v3.mp4'
# Geometry is revealed in discrete edits; interpolate UI motion between 6 Hz
# presentation samples and export a conventional 24 fps stream.
SAMPLE_FPS=6
cmd=[a.ffmpeg,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(SAMPLE_FPS),'-i','-','-an','-filter_threads','1','-vf',f'framerate=fps={FPS}:interp_start=0:interp_end=255:scene=8','-frames:v',str(FPS*DURATION),'-c:v','libx264','-preset','veryfast','-tune','zerolatency','-crf','19','-threads','1','-pix_fmt','yuv420p','-movflags','+faststart',str(silent)]
with (WORK/'encode.log').open('wb') as log:
    proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
    for n in range(SAMPLE_FPS*DURATION+1):
        proc.stdin.write(render(min(n/SAMPLE_FPS,DURATION-.001)).tobytes())
        if n%(SAMPLE_FPS*10)==0:print('ENCODING',n//SAMPLE_FPS,'/',DURATION,flush=True)
    proc.stdin.close();assert proc.wait()==0
for lang in ['en','zh']:
    subprocess.run([a.ffmpeg,'-y','-loglevel','error','-i',str(silent),'-i',str(WORK/f'narration-{lang}.wav'),'-c:v','copy','-c:a','aac','-b:a','160k','-movflags','+faststart','-t',str(DURATION),str(OUT/f'pfd-workflow-demo-v3-{lang}.mp4')],check=True)
print('VIDEOS_READY',flush=True)
