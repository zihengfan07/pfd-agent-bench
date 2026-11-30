from pathlib import Path
import sys,json,asyncio,subprocess,wave,hashlib,shutil,datetime,argparse
ap=argparse.ArgumentParser();ap.add_argument('--site-dir',required=True);ap.add_argument('--work',required=True);ap.add_argument('--ffmpeg',required=True);ap.add_argument('--proxy');args=ap.parse_args();R=Path(args.work);R.mkdir(parents=True,exist_ok=True)
sys.path.insert(0,str(R/'deps'))
import edge_tts
D=Path(args.site_dir);M=D/'assets/demo'
FF=args.ffmpeg
PROXY=args.proxy
VOICE={'en':'en-US-JennyNeural','zh':'zh-CN-XiaoxiaoNeural'}
RATE={'en':'-4%','zh':'-8%'}
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
def save(p,obj):p.write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf8')
narr=json.loads((M/'narration-v4.json').read_text(encoding='utf8'))
texts=[
('Start with the process data. The drawing and Agent actions stay visible together.','从工艺数据开始，让图纸与操作说明同步呈现。'),
('First, place the equipment. The original CAD symbols appear in one continuous workspace.','首先放置设备。原始 CAD 符号逐步出现，形成图纸的骨架。'),
('Next, connect the ports. Routed paths link the equipment, followed by the original drawing labels.','接下来连接端口。管线连接起各台设备，再补齐原始图纸中的标注。'),
('Follow S thirty from the mixer to the separator. The arrow shows the flow direction.','沿着 S 三零，从混合器走向分离器。箭头标出了物流的方向。'),
('S one twenty leaves sheet one oh four and continues on sheet one fourteen. The captions identify both ends.','S 一二零从一零四号图纸离开，在一一四号图纸继续。两端的接口标注，相互对应。'),
('Bench reads ten objects and nine connections on this page. It freezes the candidate before task comparison.','Bench 独立读取本页的十个对象和九条连接。先冻结候选结构，再与任务比较。'),
('The four recorded scores describe inventory, symbols, matched topology, and local layout. The drawing and its assessment remain side by side.','最后，四项记录分别衡量设备清单、符号、匹配范围内的拓扑和局部布局。图纸与评分并排呈现，方便直接对照。')]
for s,(en,zh) in zip(narr,texts):s.update(en=en,zh=zh)
previous_narr=json.loads((R/'narration.json').read_text(encoding='utf8')) if (R/'narration.json').exists() else []
save(R/'narration.json',narr)
async def generate():
    voices=await edge_tts.list_voices(proxy=PROXY)
    chosen=[v for v in voices if v['ShortName'] in VOICE.values()];assert len(chosen)==2
    save(R/'voices.json',{'edge_tts_version':edge_tts.__version__,'voices':chosen,'rate':RATE,'pitch':'-2Hz','source':'Microsoft Edge online neural speech','public_text_only':True})
    config={'voice':VOICE,'rate':RATE,'pitch':'-2Hz'}
    old_config=json.loads((R/'voice-cache.json').read_text(encoding='utf8')) if (R/'voice-cache.json').exists() else None
    sem=asyncio.Semaphore(2)
    async def one(lang,i,s):
        target=R/f'{lang}-{i}.mp3'
        if target.exists() and target.stat().st_size>1000 and old_config==config and len(previous_narr)==len(narr) and previous_narr[i][lang]==s[lang]:return
        async with sem:
            await edge_tts.Communicate(s[lang],VOICE[lang],rate=RATE[lang],pitch='-2Hz',proxy=PROXY,connect_timeout=15,receive_timeout=45,max_retries=1).save(str(target))
            print('GENERATED',lang,i,flush=True)
    await asyncio.gather(*(one(lang,i,s) for lang in ['en','zh'] for i,s in enumerate(narr)))
    save(R/'voice-cache.json',config)
asyncio.run(generate())
report=[]
for lang in ['en','zh']:
    cmd=[FF,'-y','-loglevel','error','-filter_complex_threads','1'];filters=[]
    for i,s in enumerate(narr):
        wav=R/f'{lang}-{i}.wav'
        subprocess.run([FF,'-y','-loglevel','error','-i',str(R/f'{lang}-{i}.mp3'),'-ar','48000','-ac','1',str(wav)],check=True)
        with wave.open(str(wav),'rb') as f:seconds=f.getnframes()/f.getframerate()
        slot=s['end']-s['start']
        report.append({'lang':lang,'segment':i,'seconds':seconds,'slot':slot})
        assert seconds<=slot-.25,('Speech exceeds chapter; shorten text instead of speeding up',lang,i,seconds,slot)
        cmd+=['-i',str(wav)]
        filters.append(f'[{i}:a]adelay=150,apad,atrim=duration={slot},asetpts=PTS-STARTPTS[a{i}]')
    # Gentle brightness reduction and light leveling; no pitch shift or speed-up in post.
    filters.append(''.join(f'[a{i}]' for i in range(len(narr)))+f'concat=n={len(narr)}:v=0:a=1,highpass=f=65,highshelf=f=4200:g=-2.5,acompressor=threshold=0.18:ratio=1.6:attack=25:release=180,loudnorm=I=-19:TP=-3:LRA=9[out]')
    subprocess.run(cmd+['-filter_complex',';'.join(filters),'-map','[out]','-ar','48000',str(R/f'narration-{lang}.wav')],check=True)
    subprocess.run([FF,'-y','-loglevel','error','-i',str(M/f'pfd-workflow-demo-v4-{lang}.mp4'),'-i',str(R/f'narration-{lang}.wav'),'-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','160k','-t','70','-movflags','+faststart',str(M/f'pfd-workflow-demo-v5-{lang}.mp4')],check=True)
    subprocess.run([FF,'-y','-loglevel','error','-ss','7','-i',str(R/f'narration-{lang}.wav'),'-t','21','-c:a','libmp3lame','-q:a','2',str(R/f'voice-preview-{lang}.mp3')],check=True)
    print('REMUXED',lang,flush=True)
save(R/'alignment.json',{'status':'PASS','segments':report,'duration_seconds':70,'post_time_stretch':False,'video_stream_copy':True,'processing':'highpass 65 Hz; high shelf -2.5 dB at 4200 Hz; gentle compressor 1.6; -19 LUFS; -3 dBTP'})
