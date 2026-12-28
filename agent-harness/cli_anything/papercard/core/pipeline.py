"""Model-authored Markdown → original auditor → frozen React/Typeset renderer."""
from copy import deepcopy
import json
from pathlib import Path
import re
import shutil
import tempfile
from markdown_it import MarkdownIt
from . import project
from .generation import RES,reusable,validate
from ..utils import papercard_backend as backend

def remove(root,ident,dry_run=False):
    with project.locked(root) as data:
        project.select(data,[ident]);before=deepcopy(data)
        data['papers']=[p for p in data['papers'] if p['id']!=ident]
        if not dry_run:project.save(root,data,before,'paper remove '+ident)
        return {'removed_from_catalog':ident,'files_retained':True,'dry_run':dry_run}

def assemble(root,data,dest):
    """Formatting only. All scientific prose remains the exact model return."""
    dest=Path(dest);(dest/'src').mkdir(parents=True,exist_ok=True);(dest/'cards').mkdir(exist_ok=True)
    markdown=MarkdownIt('commonmark',{'html':False}).enable('table')
    brief=[];full={};assets={};merged=[]
    for item in project.select(data):
        key=item['id']
        if not reusable(root,item):raise ValueError('响应不存在或输入已改变：'+key+'；先运行 generate。')
        obj=json.loads((Path(root)/'responses'/(key+'.json')).read_text());validate(obj,item)
        p=obj['card'];f=obj['full'];brief.append(p)
        source=Path(root)/'sources'/key
        shutil.copy2(source/'figure.png',dest/(key+'.png'))
        figure=json.loads((source/'figure.json').read_text())
        # Keep the exported asset path or source URL. HTML zoom uses the embedded PNG.
        assets[key]={'url':figure.get('url') or key+'.png','caption':figure.get('caption','')}
        header='# '+p['name']+'｜论文精读卡\n\n'+'\n'.join([
            '> Source coverage: '+('HTML full source as supplied' if item['source_kind']=='html' else 'Supplied text; layout and completeness unverified'),
            '> Extraction confidence: Mixed', '> Locator mode: structure-grounded',
            '> Primary analytical lens: '+f['primary'],'> Secondary analytical lens: '+str(f.get('secondary','None')),
            '> Context verification: paper-only','> Card completeness: Relative to supplied source; requires factual review',
        ])+'\n\n'
        parts=[];sections=[]
        for s in f['sections']:
            text=s['markdown'];part='## '+s['number']+' '+s['title']+'\n\n'+text
            if s['number']=='07':part+='\n\n!['+p['name']+' 方法原图](../'+key+'.png)\n\n'+p['figure']
            parts.append(part)
            rendered=markdown.render(text).replace('<table>','<div class="deep-table" role="region" aria-label="精读表格" tabindex="0"><table>').replace('</table>','</table></div>')
            sections.append({'number':s['number'],'title':s['title'],'html':rendered})
        card=header+'\n\n'.join(parts)+'\n'
        (dest/'cards'/(key+'.md')).write_text(card)
        merged.append(card.replace('](../','](./'))
        full[key]={'primary':f['primary'],'secondary':f.get('secondary','None') or 'None','sections':sections}
    for n,v in [('papers.json',brief),('full-cards.json',full)]:project.dump(dest/'src'/n,v)
    project.dump(dest/'assets.json',assets)
    (dest/'论文卡片.md').write_text('\n\n---\n\n'.join(merged))
    for n in ['cards.tsx','paper-links.mjs','cards.css','density.css','emphasis.json']:shutil.copy2(RES/n,dest/'src'/n)
    return brief

def audit(root,dry_run=False):
    with project.locked(root) as data:
        items=project.select(data)
        if dry_run:return {'dry_run':True,'papers':[p['id'] for p in items],'script':str(RES/'nature-paper-card/scripts/audit_paper_card.py')}
        reports=[]
        with tempfile.TemporaryDirectory(prefix='papercard-audit-') as work:
            assemble(root,data,Path(work))
            for p in items:
                key=p['id'];report=Path(work)/(key+'.report.json')
                result=backend.audit_file(Path(work)/'cards'/(key+'.md'),report)
                # Record the exact response being audited without inventing PDF bundle coverage.
                result['response_stat']=response_stat(root,key)
                project.dump(Path(root)/'audits'/(key+'.json'),result)
                reports.append({'id':key,**result['summary'],'report':str(Path(root)/'audits'/(key+'.json'))})
        return {'reports':reports,'errors':sum(x['errors'] for x in reports),
                'scope':'structure/provenance only; factual correctness and scientific image choice still require review'}

def response_stat(root,key):
    s=(Path(root)/'responses'/(key+'.json')).stat();return [s.st_size,s.st_mtime_ns]

def build(root,dry_run=False):
    with project.locked(root) as data:
        items=project.select(data)
        if dry_run:return {'dry_run':True,'papers':[p['id'] for p in items],'output':str(Path(root)/'output'),'font_px':14,'original_figures':'visible'}
        for p in items:
            report=Path(root)/'audits'/(p['id']+'.json')
            if not report.exists():raise ValueError('缺少审计：'+p['id'])
            r=json.loads(report.read_text())
            if r['summary']['errors'] or r.get('response_stat')!=response_stat(root,p['id']):raise ValueError('审计有错误或已过期：'+p['id'])
        # Render to an isolated staging dir. Existing output survives failed builds.
        with tempfile.TemporaryDirectory(prefix='.paper-card-build-',dir=root) as work:
            stage=Path(work);assemble(root,data,stage);backend.build_ui(stage,data)
            project.dump(stage/'provenance.json',{'generated_at':project.now(),'font_px':14,'template':'approved-20261120',
                    'papers':[{'id':p['id'],'meta':json.loads((Path(root)/'responses'/(p['id']+'.meta.json')).read_text())} for p in items]})
            output=Path(root)/'output';backup=Path(root)/'.output-previous'
            if backup.exists():shutil.rmtree(backup)
            if output.exists():output.rename(backup)
            try:stage.rename(output)
            except Exception:
                if backup.exists():backup.rename(output)
                raise
        # No expensive original files or model calls are changed by export.
        return {'html':str(output/'论文卡片.html'),'inline':str(output/'inline.html'),
                'markdown':str(output/'论文卡片.md'),'papers':len(items),'font_px':14}
