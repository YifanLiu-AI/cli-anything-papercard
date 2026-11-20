"""Sonnet as a text-only Messages API. Never launches an agent."""
import json
import os
from pathlib import Path
import sqlite3
import time
import requests
from bs4 import BeautifulSoup
from . import project

RES=Path(__file__).resolve().parents[1]/'resources'
FIELDS=['id','name','version','tag','short','title','claim','problem','example','method','headers','rows','evidence','takeaway','limits','figure','sections','update','signal','asset']

def validate(obj, item):
    if not isinstance(obj,dict) or not isinstance(obj.get('card'),dict) or not isinstance(obj.get('full'),dict):raise ValueError('响应必须包含 card 和 full 对象。')
    c=obj['card'];f=obj['full']
    for k in ['id','name','version']:
        if c.get(k)!=item[k]:raise ValueError('响应身份不匹配：'+k)
    for k in FIELDS:
        if k not in c or c[k] in (None,'',[]):raise ValueError('响应缺少字段：'+k)
    for k in ['id','name','version','tag','short','title','claim','problem','example','evidence','takeaway','limits','figure','sections','update','signal','asset']:
        if not isinstance(c[k],str):raise ValueError('响应字段类型不正确：'+k)
    if not isinstance(c['method'],list) or len(c['method'])!=3 or any(not isinstance(r,list) or len(r)!=2 or any(not isinstance(x,str) or not x for x in r) for r in c['method']):raise ValueError('method 必须为三组模块和解释。')
    if not isinstance(c['headers'],list) or not c['headers'] or any(not isinstance(x,str) for x in c['headers']):raise ValueError('表头不正确。')
    if not isinstance(c['rows'],list) or not c['rows'] or any(not isinstance(r,list) or len(r)!=len(c['headers']) or any(not isinstance(x,str) for x in r) for r in c['rows']):raise ValueError('表格列数或类型不正确。')
    emphasis=c.get('emphasis')
    if emphasis is not None:
        if not isinstance(emphasis,dict):raise ValueError('emphasis 必须为对象。')
        methods=emphasis.get('method',[]);takeaway=emphasis.get('takeaway',[])
        if not isinstance(methods,list) or len(methods)!=3:raise ValueError('emphasis.method 必须对应三个方法段。')
        for i,phrases in enumerate(methods):
            if not isinstance(phrases,list) or len(phrases)>3 or any(not isinstance(v,str) or not v.strip() or v not in c['method'][i][1] or len(v)>=len(c['method'][i][1]) for v in phrases):raise ValueError('强调短语必须逐字来自对应方法段，且不能是整段。')
        if not isinstance(takeaway,list) or len(takeaway)>2 or any(not isinstance(v,str) or not v.strip() or v not in c['takeaway'] or len(v)>=len(c['takeaway']) for v in takeaway):raise ValueError('强调短语必须逐字来自贡献解读，且不能是整段。')
    sections=f.get('sections',[])
    if not isinstance(sections,list) or len(sections)!=16:raise ValueError('精读记录必须为16节。')
    for i,s in enumerate(sections,1):
        if not isinstance(s,dict) or s.get('number')!=f'{i:02d}' or not s.get('title') or not isinstance(s.get('markdown'),str) or not s['markdown'].strip():raise ValueError('精读章节编号或正文不正确。')
        soup=BeautifulSoup(s['markdown'],'html.parser')
        if soup.find(['script','iframe','object','style']):raise ValueError('模型文案包含可执行HTML。')
    # The accepted Sonnet output uses explanatory Chinese lens names; preserve them.
    if not isinstance(f.get('primary'),str) or not f['primary'].strip():raise ValueError('primary 类型不正确。')
    return obj

def system_prompt():
    skill=RES/'nature-paper-card'
    paths=['static/core/principles.md','static/core/output-contract.md','references/card-schema.md','references/evidence-and-provenance.md','references/research-idea-gates.md']
    return (RES/'prompt.md').read_text()+'\n\n'+'\n\n'.join((skill/p).read_text() for p in paths)

def signature(root, item):
    src=Path(root)/'sources'/item['id']
    files=['paper.txt','figure.png','inventory.json','figure.json']
    return {'identity':item,'files':{n:[(src/n).stat().st_size,(src/n).stat().st_mtime_ns] for n in files},'prompt':system_prompt(),'model':'claude-sonnet-5-5'}

def stamp(root, item):
    project.dump(Path(root)/'responses'/(item['id']+'.inputs.json'),signature(root,item))

def reusable(root,item):
    dest=Path(root)/'responses'
    try:
        validate(json.loads((dest/(item['id']+'.json')).read_text()),item)
        return json.loads((dest/(item['id']+'.inputs.json')).read_text())==signature(root,item)
    except (OSError,ValueError,TypeError):return False

def credentials(channel):
    # Explicit environment credential store is portable; never put keys into a project.
    url=os.environ.get('PAPERCARD_'+channel+'_BASE_URL');key=os.environ.get('PAPERCARD_'+channel+'_API_KEY')
    if url and key:return url.rstrip('/'),key
    db=Path(os.environ.get('PAPERCARD_CREDENTIAL_DB',str(Path.home()/'.cc-switch/cc-switch.db')))
    if not db.exists():raise ValueError('找不到授权渠道配置；设置 PAPERCARD_'+channel+'_BASE_URL / API_KEY，或配置 CC Switch。')
    try:
        con=sqlite3.connect(db.resolve().as_uri()+'?mode=ro',uri=True)
        try:row=con.execute('select settings_config from providers where app_type=? and name=?',('claude',channel)).fetchone()
        finally:con.close()
        env=json.loads(row[0])['env'] if row else {}
        return env['ANTHROPIC_BASE_URL'].rstrip('/'),env['ANTHROPIC_AUTH_TOKEN']
    except (sqlite3.Error,KeyError,TypeError,ValueError):raise ValueError('授权存储中缺少有效的 '+channel+' 配置。') from None

def request_payload(root,item,config):
    src=Path(root)/'sources'/item['id']
    body={'identity':{k:item[k] for k in ['id','name','version','tag','project'] if k in item},
          'expected_card_fields':FIELDS+['emphasis'],'method_figure':json.loads((src/'figure.json').read_text()),
          'evidence_inventory':json.loads((src/'inventory.json').read_text()),
          'source_scope':item['source_kind']+' source; structure-grounded; paper-only; no independent external history verification',
          'paper_text':(src/'paper.txt').read_text()}
    return {'model':config['model'],'max_tokens':config['max_tokens'],'stream':True,'system':system_prompt(),
            'messages':[{'role':'user','content':json.dumps(body,ensure_ascii=False)}]}

def parse_stream(lines):
    chunks=[];ended=False;meta={'usage':{}}
    for line in lines:
        if not line.startswith(b'data:'):continue
        raw=line[5:].strip()
        if not raw or raw==b'[DONE]':continue
        event=json.loads(raw);typ=event.get('type')
        if typ=='message_start':
            msg=event.get('message',{});meta['response_model']=msg.get('model');meta['usage'].update(msg.get('usage',{}))
        elif typ=='content_block_delta' and event.get('delta',{}).get('type')=='text_delta':chunks.append(event['delta'].get('text',''))
        elif typ=='message_delta':
            meta['stop_reason']=event.get('delta',{}).get('stop_reason');meta['usage'].update(event.get('usage',{}))
        elif typ=='message_stop':ended=True
        elif typ=='error':raise ValueError('upstream_stream_error')
    if not ended:raise ValueError('incomplete_stream')
    raw=''.join(chunks)
    if meta.get('stop_reason')=='max_tokens':raise ValueError('output_truncated')
    if not raw.strip():raise ValueError('empty_model_text')
    clean=raw.strip()
    if clean.startswith('```'):clean=clean.split('\n',1)[1].rsplit('```',1)[0].strip()
    return json.loads(clean),raw,meta

def generate(root, ids=(), force=False, dry_run=False):
    with project.locked(root) as data:
        plans=[];failed=[]
        for item in project.select(data,ids):
            key=item['id'];reuse=reusable(root,item)
            # signature validates that required sources/figure exist before any call.
            signature(root,item)
            if (Path(root)/'responses'/(key+'.json')).exists() and not reuse and not force:
                raise ValueError('已有响应与输入/提示词不匹配或格式无效：'+key+'；核对后显式使用 --force，不自动付费重发。')
            plan={'id':key,'name':item['name'],'action':'reuse' if reuse and not force else 'call',
                  'model':data['config']['model'],'channels':data['config']['channels'],
                  'source_characters':len((Path(root)/'sources'/key/'paper.txt').read_text()),'dry_run':dry_run}
            if dry_run or plan['action']=='reuse':plans.append(plan);continue
            payload=request_payload(root,item,data['config']);dest=Path(root)/'responses';dest.mkdir(exist_ok=True)
            logs=[];complete=False
            for channel in data['config']['channels']:
                meta={'channel':channel,'requested_model':data['config']['model'],'mode':'direct-messages-api','tools_sent':False,'agent':False,'started_at':project.now()}
                start=time.monotonic()
                try:
                    base,key_value=credentials(channel)
                    with requests.post(base+'/v1/messages',headers={'Authorization':'Bearer '+key_value,'anthropic-version':'2023-06-01','Content-Type':'application/json'},json=payload,stream=True,timeout=(25,180)) as response:
                        meta['http_status']=response.status_code
                        if response.status_code!=200:raise ValueError('upstream_http_'+str(response.status_code))
                        obj,raw,response_meta=parse_stream(response.iter_lines())
                    validate(obj,item)
                    meta.update(response_meta,status='complete',seconds=round(time.monotonic()-start,2))
                    logs.append(meta)
                    # Raw is model text only; request headers and exceptions are never serialized.
                    (dest/(key+'.raw.txt')).write_text(raw)
                    project.dump(dest/(key+'.json'),obj)
                    project.dump(dest/(key+'.meta.json'),{'origin':'direct-api','attempts':logs})
                    stamp(root,item);complete=True;plan['channel']=channel;break
                except Exception as exc:
                    # Preserve known protocol errors, suppress arbitrary exception text.
                    known=str(exc) if isinstance(exc,ValueError) and str(exc) in ['incomplete_stream','output_truncated','empty_model_text','upstream_stream_error'] else type(exc).__name__
                    if 'http_status' in meta:known='http_'+str(meta['http_status']) if meta['http_status']!=200 else known
                    logs.append(dict(meta,status='failed',error=known,seconds=round(time.monotonic()-start,2)))
            if not complete:
                project.dump(dest/(key+'.failure.json'),{'at':project.now(),'attempts':logs})
                failed.append(key);plan['action']='failed'
            plans.append(plan)
        return {'papers':plans,'failed':failed,'dry_run':dry_run}

def import_response(root,ident,file,dry_run=False):
    with project.locked(root) as data:
        item=project.select(data,[ident])[0];obj=json.loads(Path(file).expanduser().read_text());validate(obj,item)
        if not dry_run:
            dest=Path(root)/'responses';dest.mkdir(exist_ok=True)
            if (dest/(ident+'.json')).exists():raise ValueError('已有响应；为避免覆盖请使用新的项目或先保留已有记录。')
            project.dump(dest/(ident+'.json'),obj)
            project.dump(dest/(ident+'.meta.json'),{'origin':'imported-json','model_identity':'not independently verified','at':project.now()})
            stamp(root,item)
        return {'id':ident,'imported':not dry_run,'dry_run':dry_run}
