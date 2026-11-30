"""Reference-inspired three-panel replay from immutable CAD and recorded Bench evidence.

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
BG='#080f1b';INK='#17283b';SUB='#617488';TEAL='#087f79';MINT='#e4f4ef';LINE='#dbe3eb'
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
FULL=(180,110,1040,715);AREA=(51,218,800,468)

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

# This body is assembled after the native-CAD helpers in build_demo_v3.py.
PANEL='#0c1727';BORDER='#234355';CYAN='#5ae1df';WHITE='#eaf3fb';MUTED='#8aa1b8';GREEN='#8ce0ac'
KEYS=['equipment_extraction_score','symbol_score','topology_score','layout_score']
LABELS=['Inventory F1','Symbol geometry','Matched topology','Local layout']
COLORS=['#78aaff','#5ae1df','#c3a0ff','#ffbd80']
EVENTS=[
 ('Process input','Load the Aspen process file. Preserve equipment identifiers and directed streams.','445 nodes  /  656 streams'),
 ('Equipment placement','Reveal native equipment symbols on PFD-114. Keep their geometry visible as connections develop.','PFD-114  /  native symbols'),
 ('Connection routing','Connect equipment ports with routed paths, then restore the original drawing labels.','Ports  >  paths  >  labels'),
 ('Local inspection','Follow S-030 from M-101 to SEP-101. Zoom in to inspect the path and its direction.','M-101  >  S-030  >  SEP-101'),
 ('Cross-sheet trace','Follow S-120 through the outgoing and incoming interface captions on two sheets.','PFD-104  >  S-120  >  PFD-114'),
 ('Independent CAD reading','Read the delivered CAD and freeze its candidate graph before task comparison.','10 page objects  /  9 page edges'),
 ('Four-dimension assessment','Compare the frozen candidate with the task. Display the four recorded A06 scores.','Recorded receipt: p0119 / r010')]

def panel(im,b,title,sub):
    d=ImageDraw.Draw(im);d.rectangle(b,fill=PANEL,outline=BORDER,width=1)
    x,y,x1,y1=b
    for px,py,sx,sy in [(x,y,1,1),(x1,y,-1,1),(x,y1,1,-1),(x1,y1,-1,-1)]:
        line(im,[(px+sx*16,py),(px,py),(px,py+sy*16)],'#3c8793',2)
    text(im,(x+19,y+15),title,23,CYAN,True)
    text(im,(x+19,y+48),sub,18,MUTED)
    line(im,[(x+1,y+82),(x1-1,y+82)],BORDER,1)

def code_lines(idx):
    if idx==0:
        return 'process.xml / source excerpt',[
         '<Plant', '  source_software="Aspen Plus">', '  <RUNID>', '    <Value>HARD_A06</Value>', '  </RUNID>', '  ...', '</Plant>', '', '// Source summary', 'equipment_nodes: 445', 'process_streams: 656', 'saved_sheets: 33']
    if idx in [1,2]:
        return 'drawing / geometry summary',[
         '// Native PDF vector geometry', 'sheet: "PFD-114"', 'geometry: "original export"', '', 'layers:', '  equipment_symbols', '  equipment_ports', '  routed_paths', '  direction_arrows', '  interface_captions', '', '// Animated reveal', '// Original geometry retained']
    if idx==3:
        return 'S-030 / drawing excerpt',[
         '// Coordinates in PDF points', 'stream: "S-030"', 'from: "M-101"', 'to: "SEP-101"', '', 'path: [', '  [424.16, 248.24],', '  [482.48, 248.24],', '  [482.48, 244.40],', '  [492.56, 244.40]', ']', '', '// Trace follows native path']
    if idx==4:
        return 'S-120 / interface captions',[
         '// Paired native captions', 'stream: "S-120"', '', 'outgoing:', '  sheet: "PFD-104"', '  caption:', '    "TO PFD-114 / S-120"', '', 'incoming:', '  sheet: "PFD-114"', '  caption:', '    "FROM PFD-104 / S-120"', '', '// One stream across two sheets']
    if idx==5:
        return 'reader-panel114.json / excerpt',[
         '// Independent CAD observations', 'panel: "114"', f'objects: {len(G["nodes"])}', f'within_page_edges: {len(G["edges"])}', '', 'equipment_types:', '  mixer', '  separator', '  reactor', '  heat_exchanger', '', 'graph_sha256:', '  "'+G['source_graph_sha256'][:20]+'..."', '', 'task_parsed_before_freeze:', '  false']
    return 'p0119 / recorded score fields',[
      '// HARD_A06 / frozen reader r010', 'scale: [0, 100]', 'scores:', *[f'  {k}:\n    {E["scores"][k]:.6f}' for k in KEYS], '', '// Candidate identity', 'sha256:', '  "'+E['candidate_sha256'][:20]+'..."']

def structured(im,idx,dt):
    title,raw=code_lines(idx);rows='\n'.join(raw).splitlines()
    text(im,(907,229),title,20,WHITE,True)
    line(im,[(908,268),(1343,268)],BORDER,1)
    count=min(len(rows),max(2,int(dt*5)+2))
    active=min(count-1,int(dt*2)%len(rows))
    for i,s in enumerate(rows[:count]):
        y=291+i*31
        if y>833:break
        if i==active:ImageDraw.Draw(im).rectangle((901,y-2,1350,y+29),fill='#15332f');line(im,[(901,y-2),(901,y+29)],GREEN,3)
        text(im,(911,y),f'{i+1:02}',18,'#4c667e',mono=True)
        c=MUTED if s.strip().startswith('//') else GREEN if any(ch.isdigit() for ch in s) else '#c7d5e6'
        text(im,(947,y),s,20,c,mono=True)
    text(im,(907,869),'Saved data  /  formatted for display',18,MUTED)

def actions(im,idx,dt):
    # Accumulating action cards are authored summaries, not model reasoning logs.
    start=idx if idx==6 else max(0,idx-2);y=228
    for j in range(start,idx+1):
        active=j==idx;c=CYAN if active else '#5c7e94'
        line(im,[(1406,y),(1406,y+151)],c,2)
        text(im,(1423,y-4),f'{START[j]:02d}s  '+EVENTS[j][0],23,c,True)
        msg=EVENTS[j][1]
        if active:msg=msg[:max(1,round(len(msg)*min(1,dt/1.5)))]
        wrap(im,(1423,y+35),msg,426,24,WHITE if active else '#8096ab',False,6)
        y+=194
    if idx<6:
        ImageDraw.Draw(im).rectangle((1404,836,1864,893),fill='#102b32',outline='#23505b')
        text(im,(1422,853),'PROCESS  >  CAD  >  BENCH',20,CYAN,True,mono=True)

def shell(idx,t,lang):
    im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
    for x in range(0,W,40):line(im,[(x,0),(x,970)],'#0c1623',1)
    for y in range(0,970,40):line(im,[(0,y),(W,y)],'#0c1623',1)
    text(im,(32,20),'PFD-AGENT / PFD-BENCH',20,CYAN,True,mono=True)
    text(im,(32,54),'From process data to evaluated CAD',35,WHITE,True)
    stages=['INPUT','GENERATE','READ','SCORE'];now=0 if idx==0 else 1 if idx<5 else 2 if idx==5 else 3
    for j,s in enumerate(stages):
        x=1005+j*182
        d.ellipse((x,57,x+13,70),fill=CYAN if j<=now else '#294358')
        text(im,(x+24,48),s,20,CYAN if j==now else MUTED,True,mono=True)
        if j<3:line(im,[(x+130,64),(x+164,64)],BORDER,2)
    text(im,(1773,24),'CASE A06',21,CYAN,True,mono=True)
    text(im,(1720,60),f'{int(t):02d}s / 70s',22,MUTED,mono=True)
    panel(im,(32,119,872,918),'CAD OUTPUT','Editable drawing / native geometry')
    panel(im,(890,119,1362,918),'STRUCTURED DATA','Source and saved artifact excerpts')
    panel(im,(1380,119,1888,918),'AGENT ACTIONS','Synchronized workflow summaries')
    d.rectangle((50,218,853,699),fill='white')
    structured(im,idx,t-START[idx]);actions(im,idx,t-START[idx])
    text(im,(52,723),EVENTS[idx][0].upper(),21,CYAN,True)
    wrap(im,(52,762),EVENTS[idx][2],775,25,WHITE,True,6)
    for j in range(7):
        x=54+j*111;line(im,[(x,854),(x+94,854)],CYAN if j<=idx else '#294055',4)
        text(im,(x,871),f'{START[j]:02d}s',18,CYAN if j==idx else MUTED,mono=True)
    text(im,(34,940),'RECORDED ARTIFACT REPLAY',18,MUTED,mono=True)
    text(im,(1081,940),'Native CAD  /  saved Bench scores  /  synthesized narration',18,MUTED)
    # Single-language subtitle, as in the supplied reference.
    cap=CAPS[idx][0 if lang=='en' else 1]
    n=31 if lang=='en' else 32;f=font(n,False,lang=='zh');tw=d.textlength(cap,font=f)
    text(im,((W-tw)/2,996),cap,n,WHITE,zh=lang=='zh')
    line(im,[(32,1064),(1888,1064)],BORDER,3)
    line(im,[(32,1064),(32+1856*t/DURATION,1064)],CYAN,3)
    return im

def render(t,lang='en'):
    idx=max(i for i,s in enumerate(START) if t>=s);dt=t-START[idx];p=dt/(END[idx]-START[idx]);im=shell(idx,t,lang)
    if idx==0:
        # Process summary replaces blank canvas before geometry appears.
        text(im,(84,251),'A06 / PROCESS INPUT',24,'#087f79',True)
        wrap(im,(84,300),'Ex situ catalytic fast pyrolysis',720,36,'#17283b',True,7)
        line(im,[(85,400),(818,400)],'#dce7ed',2)
        for x,number,label in [(86,'445','source nodes'),(333,'656','streams'),(578,'33','saved sheets')]:
            text(im,(x,432),number,60,'#087f79',True);text(im,(x,513),label,24,'#617488')
        text(im,(86,617),'Aspen XML  >  functional organization  >  CAD',23,'#617488')
    elif idx==1:
        paste_layer(im,'body',min(16,1+int(p*19)))
        cursor(im,160+570*ease(p),609-220*math.sin(p*math.pi))
    elif idx==2:
        paste_layer(im,'body',16);paste_layer(im,'routes',min(16,1+int(p*22)))
        if p>.70:
            complete=im.copy();camera(complete,'PFD-114',FULL,AREA);im=Image.blend(im,complete,ease((p-.70)/.18))
    elif idx==3:
        z=ease(min(1,dt/1.8));crop=tuple(mix(x,y,z) for x,y in zip(FULL,(330,201,545,307)))
        tr=camera(im,'PFD-114',crop,AREA)
        if dt>2:
            xy=trace(im,[tr(424.16,248.24),tr(482.48,248.24),tr(482.48,244.4),tr(492.56,244.4)],ease((dt-2)/3),c='#00a79b',w=5)
            cursor(im,xy[0]+16,xy[1]+10)
    elif idx==4:
        # Stack two enlarged CAD excerpts so labels are readable in a third-width viewport.
        line(im,[(65,454),(835,454)],'#cfdae2',2)
        text(im,(68,231),'PFD-104 / OUTGOING',20,'#087f79',True)
        text(im,(68,465),'PFD-114 / INCOMING',20,'#087f79',True)
        left=camera(im,'PFD-104',(408,320,564,378),(96,269,665,160))
        right=camera(im,'PFD-114',(203,581,395,682),(96,503,665,177))
        if dt>1:
            pts=[left(459.8,350.72),left(514.52,350.72),(820,left(514.52,350.72)[1]),(820,451),(60,451),(60,right(296.36,618.68)[1]),right(296.36,618.68),right(351.08,618.68)]
            trace(im,pts,ease((dt-1)/7.5),c='#00a79b',w=4)
    else:
        tr=camera(im,'PFD-114',FULL,AREA)
        if idx==5:
            unique=visible_symbol_regions()
            for b in unique[:min(len(unique),1+int(p*18))]:
                x0,y0=tr(b.x0,b.y0);x1,y1=tr(b.x1,b.y1)
                rr(im,(x0-5,y0-5,x1+5,y1+5),None,3,'#00a79b',2)
        else:
            # Keep all four scored dimensions in the right panel beside the CAD.
            ImageDraw.Draw(im).rectangle((1400,414,1874,901),fill=PANEL)
            text(im,(1418,426),'RECORDED BENCH SCORES',20,CYAN,True)
            for i,(label,key,c) in enumerate(zip(LABELS,KEYS,COLORS)):
                y=481+i*91;visible=dt>=i*.9;score=E['scores'][key]
                text(im,(1418,y),label,24,WHITE)
                text(im,(1760,y-3),f'{score:.2f}' if visible else '--',30,c,True)
                line(im,[(1418,y+49),(1851,y+49)],'#21364b',4)
                if visible:line(im,[(1418,y+49),(1418+433*score/100*ease((dt-i*.9)/.8),y+49)],c,4)
            text(im,(1418,870),'A06 package  /  scale 0–100',19,MUTED)
    return im

times=[3,11,22,33,42,52,66]
for t in times:
    render(t).save(WORK/f'frame-{t:02d}.png');print('STILL',t,flush=True)
render(42,'zh').save(WORK/'frame-42-zh.png')
story=Image.new('RGB',(1440,1620),BG)
for i,t in enumerate(times):fit(story,render(t),((i%2)*720,(i//2)*405,720,405))
story.save(WORK/'storyboard.jpg',quality=94)
render(42).save(OUT/'poster-v4.jpg',quality=94)
if a.stills:raise SystemExit()
if not a.reuse_audio:
    for lang in ['en','zh']:
        cmd=[a.ffmpeg,'-y','-loglevel','error','-filter_complex_threads','1'];filters=[]
        for i,s in enumerate(narr):
            wav=WORK/f'{lang}-{i}.wav'
            with wave.open(str(wav),'rb') as f:duration=f.getnframes()/f.getframerate()
            target=s['end']-s['start'];rate=max(1,duration/(target-.7));assert rate<1.5,(lang,i,duration,target)
            cmd+=['-i',str(wav)];filters.append(f'[{i}:a]atempo={rate:.6f},adelay=250,apad,atrim=duration={target},asetpts=PTS-STARTPTS[a{i}]')
        filters.append(''.join(f'[a{i}]' for i in range(len(narr)))+f'concat=n={len(narr)}:v=0:a=1,loudnorm=I=-18:TP=-2:LRA=8[out]')
        subprocess.run(cmd+['-filter_complex',';'.join(filters),'-map','[out]','-ar','48000',str(WORK/f'narration-{lang}.wav')],check=True)
SAMPLE_FPS=8
for lang in ['en','zh']:
    assert (WORK/f'narration-{lang}.wav').exists()
    target=OUT/f'pfd-workflow-demo-v4-{lang}.mp4'
    cmd=[a.ffmpeg,'-y','-loglevel','error','-f','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(SAMPLE_FPS),'-i','-','-i',str(WORK/f'narration-{lang}.wav'),'-filter_threads','1','-vf',f'framerate=fps={FPS}:interp_start=0:interp_end=255:scene=8','-frames:v',str(FPS*DURATION),'-c:v','libx264','-preset','veryfast','-tune','zerolatency','-crf','19','-threads','1','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-t',str(DURATION),'-movflags','+faststart',str(target)]
    with (WORK/f'encode-{lang}.log').open('wb') as log:
        proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=log)
        for n in range(SAMPLE_FPS*DURATION+1):
            proc.stdin.write(render(min(n/SAMPLE_FPS,DURATION-.001),lang).tobytes())
            if n%(SAMPLE_FPS*10)==0:print('ENCODING',lang,n//SAMPLE_FPS,'/',DURATION,flush=True)
        proc.stdin.close();assert proc.wait()==0
print('VIDEOS_READY',flush=True)
