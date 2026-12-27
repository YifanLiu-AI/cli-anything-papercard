"""Source collection for saved HTML/text and explicit original figures."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
from urllib.parse import urljoin, urlparse
from urllib.request import url2pathname
import requests
from bs4 import BeautifulSoup
from PIL import Image
from . import project

ID_RE = re.compile(r'^\d{4}\.\d{4,5}(?:v\d+)?$')

def paper_id(value):
    value = value.strip()
    if value.startswith(('https://arxiv.org/','https://www.arxiv.org/','https://www.alphaxiv.org/','https://alphaxiv.org/')):
        value = urlparse(value).path.rstrip('/').split('/')[-1].removesuffix('.pdf')
    if not ID_RE.fullmatch(value):raise ValueError('请使用 arXiv 编号或支持的 arXiv/alphaXiv 链接；本地文件需指定 --id。')
    return re.sub(r'v\d+$','',value)

def fetch(url):
    if urlparse(url).scheme not in ('http','https'):raise ValueError('仅支持 HTTP(S) URL。')
    try:
        r = requests.get(url,timeout=(20,90));r.raise_for_status()
        return r.content, r.url
    except requests.RequestException as exc:
        raise ValueError('来源下载失败：'+type(exc).__name__) from None

def inspect_html(text, base=''):
    soup = BeautifulSoup(text,'html.parser')
    article = soup.find('article') or soup
    title = article.find('h1') or soup.find('title')
    figures=[];tables={};sections=[];equations={}
    for fig in article.select('figure'):
        cap = fig.find('figcaption')
        caption = cap.get_text(' ',strip=True) if cap else ''
        tag = fig.find(class_='ltx_tag')
        label = tag.get_text(' ',strip=True).rstrip(': ') if tag else fig.get('id','')
        if 'ltx_table' in fig.get('class',[]):
            tables[label]=caption;continue
        for img in fig.select('img[src]'):
            figures.append({'number':len(figures)+1,'label':label,'url':urljoin(base,img['src']),'caption':caption})
    for h in article.select('h2,h3'):sections.append(h.get_text(' ',strip=True))
    for eq in article.select('.ltx_equation'):
        tag=eq.find(class_='ltx_tag');label=tag.get_text(' ',strip=True) if tag else eq.get('id','')
        equations[label]=eq.get_text(' ',strip=True)
    return {'title':title.get_text(' ',strip=True) if title else '',
            'text':article.get_text(' ',strip=True),'figures':figures,
            'inventory':{'sections':sections,'figures':{f['label'] or str(f['number']):f['caption'] for f in figures},'tables':tables,'equations':equations,
                         'status':'structural inventory only; argumentative role and factual verification require reading original source'}}

def figure_png(source):
    if source.startswith(('https://','http://')):raw,_=fetch(source)
    else:raw=Path(source).expanduser().read_bytes()
    try:
        with Image.open(BytesIO(raw)) as im:
            out=BytesIO();im.convert('RGB').save(out,format='PNG');return out.getvalue()
    except Exception:raise ValueError('原图必须是可读取的 PNG/JPEG/WebP 等位图；不支持 SVG。') from None

def add(root, source, ident=None, name=None, tag='论文精读', figure=None, figure_index=None, dry_run=False, version=None):
    local = Path(source).expanduser()
    if not local.is_file():
        key=paper_id(source);url='https://arxiv.org/html/'+(source if ID_RE.fullmatch(source) else key)
        if dry_run:return {'dry_run':True,'fetch':url,'figure':figure,'figure_index':figure_index}
        raw,url=fetch(url);html=raw.decode('utf-8');key=paper_id(ident or key)
    else:
        key=paper_id(ident or '')
        if local.suffix.lower() not in ('.html','.htm','.txt','.md'):
            raise ValueError('仅接收 HTML/文本；PDF 请先使用 nature-paper-card 原装 prepare_paper.py，再准备可靠正文与原图。')
        url=local.resolve().as_uri();html=local.read_text()
    parsed=inspect_html(html,url) if '<html' in html.lower() or '<article' in html.lower() else {'title':name or key,'text':html,'figures':[],'inventory':{}}
    if not parsed['text'].strip():raise ValueError('正文为空。')
    if figure and figure_index:raise ValueError('--figure 与 --figure-index 只能选一个。')
    if figure_index:
        matches=[f for f in parsed['figures'] if f['number']==figure_index]
        if not matches:raise ValueError('原图序号不存在；先运行 source inspect 查看原图列表。')
        caption = matches[0]['caption']
        figure=matches[0]['url']
        if figure.startswith('file:'):
            figure=url2pathname(urlparse(figure).path)
    else:
        def same_image(url):
            if not figure or not url.startswith('file:'):
                return url == figure
            local_image = Path(url2pathname(urlparse(url).path)).resolve()
            return local_image == Path(figure).expanduser().resolve()
        caption = next((f['caption'] for f in parsed['figures'] if same_image(f['url'])), '')
    if not figure:raise ValueError('必须显式指定 --figure 原图路径/URL 或 --figure-index。')
    item={'id':key,'name':name or parsed['title'] or key,'version':(re.search(re.escape(key)+r'(v\d+)',parsed['text']) or [None,'v1'])[1]+' · 来源导入',
          'tag':tag,'source_url':url,'figure_url':figure if figure.startswith('http') else '','source_kind':'html' if parsed['figures'] or '<html' in html.lower() else 'text'}
    if version:item['version']=version
    with project.locked(root) as data:
        if any(x['id']==key for x in data['papers']):raise ValueError('论文已存在；先移除或复用现有项。')
        if dry_run:return {'dry_run':True,'paper':item,'source_characters':len(parsed['text'])}
        png=figure_png(figure);dest=Path(root)/'sources'/key;dest.mkdir(parents=True,exist_ok=True)
        (dest/'original.html' if item['source_kind']=='html' else dest/'original.txt').write_text(html)
        (dest/'paper.txt').write_text(parsed['text']);(dest/'figure.png').write_bytes(png)
        project.dump(dest/'inventory.json',parsed['inventory'])
        project.dump(dest/'figure.json',{'url':item['figure_url'],'caption':caption})
        before=deepcopy(data);data['papers'].append(item);project.save(root,data,before,'paper add '+key)
    return {'paper':item,'source_characters':len(parsed['text'])}

def import_baseline(root, baseline):
    baseline=Path(baseline).expanduser().resolve()
    identities=json.loads((baseline/'sonnet55/input/previous-card-schema.json').read_text())
    inv=json.loads((baseline/'evidence/inventory.json').read_text())['papers']
    assets=json.loads((baseline/'assets.json').read_text())
    with project.locked(root) as data:
        if data['papers']:raise ValueError('基线只能导入空项目。')
        before=deepcopy(data)
        for old in identities:
            key=paper_id(old['id']);item={k:old[k] for k in ['id','name','version','tag','project'] if k in old}
            item.update(source_url='https://arxiv.org/html/'+key+item['version'].split(' · ')[0],source_kind='html',figure_url=assets[key]['url'])
            dest=Path(root)/'sources'/key;dest.mkdir(parents=True,exist_ok=True)
            for src,target in [(baseline/(key+'.txt'),'paper.txt'),(baseline/(key+'.html'),'original.html'),(baseline/(key+'.png'),'figure.png')]:shutil.copy2(src,dest/target)
            project.dump(dest/'inventory.json',inv[key]);project.dump(dest/'figure.json',assets[key])
            response=Path(root)/'responses';response.mkdir(exist_ok=True)
            shutil.copy2(baseline/'sonnet55/api-output'/(key+'.json'),response/(key+'.json'))
            original_meta=json.loads((baseline/'sonnet55/api-output'/(key+'.meta.json')).read_text())
            project.dump(response/(key+'.meta.json'),{'origin':'accepted-baseline','source_project':str(baseline),'original_calls':original_meta})
            data['papers'].append(item)
        project.save(root,data,before,'import accepted baseline')
    # Attach current-source reuse metadata without pretending to make a new call.
    from .generation import stamp
    for item in data['papers']:stamp(root,item)
    return {'imported':len(identities),'source':str(baseline)}
