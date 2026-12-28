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


def _reference(value):
    """Keep the requested revision during retrieval, even though the catalog groups by ID."""
    value = value.strip()
    if value.startswith(('https://arxiv.org/', 'https://www.arxiv.org/',
                         'https://www.alphaxiv.org/', 'https://alphaxiv.org/')):
        value = urlparse(value).path.rstrip('/').split('/')[-1].removesuffix('.pdf')
    if not ID_RE.fullmatch(value):
        raise ValueError('请使用 arXiv 编号或支持的 arXiv/alphaXiv 链接；本地文件需指定 --id。')
    return value


def paper_id(value):
    return re.sub(r'v\d+$', '', _reference(value))


def _source_version(key, reference, text, url=''):
    """Use a requested revision, a resolved download URL, or unambiguous paper text."""
    address = urlparse(url)
    match = re.search(r'(v\d+)$', reference)
    if not match and address.scheme in ('https', 'http'):
        filename = address.path.rstrip('/').split('/')[-1].removesuffix('.pdf')
        match = re.fullmatch(re.escape(key) + r'(v\d+)', filename)
    if match:
        revision = match[1]
    else:
        versions = set(re.findall(r'(?<![\d.])' + re.escape(key) + r'(v\d+)(?![a-zA-Z0-9])', text))
        revision = versions.pop() if len(versions) == 1 else '版本未知'
    return revision + ' · 来源导入'


def fetch(url):
    if urlparse(url).scheme not in ('http', 'https'):
        raise ValueError('仅支持 HTTP(S) URL。')
    try:
        r = requests.get(url, timeout=(20, 90))
        r.raise_for_status()
        return r.content, r.url
    except requests.RequestException as exc:
        raise ValueError('来源下载失败：' + type(exc).__name__) from None


def _label(element):
    tag = element.find(class_='ltx_tag')
    return tag.get_text(' ', strip=True).rstrip(': ') if tag else element.get('id', '')


def _tables(article):
    """Keep captions compatible with existing inventories and retain cell boundaries."""
    captions, records = {}, {}
    for node in article.select('figure.ltx_table, table'):
        if 'ltx_equation' in node.get('class', []) or 'ltx_equationgroup' in node.get('class', []):
            continue
        if node.find_parent('table') or node.find_parent('figure', class_='ltx_table'):
            continue
        caption = node.find(['figcaption', 'caption'])
        label = _label(node) or f'table-{len(captions) + 1}'
        key = label
        suffix = 1
        while key in captions:
            suffix += 1
            key = f'{label} ({suffix})'
        captions[key] = caption.get_text(' ', strip=True) if caption else ''
        rows = []
        for row in node.select('tr'):
            cells = row.find_all(['th', 'td'], recursive=False)
            if cells:
                rows.append([cell.get_text(' ', strip=True) for cell in cells])
        if rows:
            records[key] = rows
    return captions, records


def inspect_html(text, base=''):
    soup = BeautifulSoup(text, 'html.parser')
    declared_base = soup.find('base', href=True)
    if declared_base:
        base = urljoin(base, declared_base['href'].strip())
    article = soup.find('article') or soup
    title = article.find('h1') or soup.find('title')
    figures = []
    for fig in article.select('figure'):
        if 'ltx_table' in fig.get('class', []):
            continue
        cap = fig.find('figcaption')
        caption = cap.get_text(' ', strip=True) if cap else ''
        label = _label(fig)
        for img in fig.select('img[src]'):
            figures.append({'number': len(figures) + 1, 'label': label,
                            'url': urljoin(base, img['src'].strip()), 'caption': caption})
    tables, table_rows = _tables(article)
    inventory = {
        'sections': [h.get_text(' ', strip=True) for h in article.select('h2,h3')],
        'figures': {f['label'] or str(f['number']): f['caption'] for f in figures},
        'tables': tables,
        'equations': {},
        'status': 'structural inventory only; argumentative role and factual verification require reading original source',
    }
    if table_rows:
        inventory['table_rows'] = table_rows
    for eq in article.select('.ltx_equation'):
        tag = eq.find(class_='ltx_tag')
        label = tag.get_text(' ', strip=True) if tag else eq.get('id', '')
        inventory['equations'][label] = eq.get_text(' ', strip=True)
    return {
        'title': title.get_text(' ', strip=True) if title else '',
        'text': article.get_text(' ', strip=True),
        'figures': figures,
        'inventory': inventory,
    }


def _select_figure(figures, figure, index):
    if figure and index is not None:
        raise ValueError('--figure 与 --figure-index 只能选一个。')
    if index is not None:
        if not 1 <= index <= len(figures):
            raise ValueError('原图序号不存在；先运行 source inspect 查看原图列表。')
        match = figures[index - 1]
        path = match['url']
        if path.startswith('file:'):
            path = url2pathname(urlparse(path).path)
        return path, match['caption']
    if not figure:
        raise ValueError('必须显式指定 --figure 原图路径/URL 或 --figure-index。')
    for candidate in figures:
        path = candidate['url']
        if path.startswith('file:'):
            same = Path(url2pathname(urlparse(path).path)).resolve() == Path(figure).expanduser().resolve()
        else:
            same = path == figure
        if same:
            return figure, candidate['caption']
    return figure, ''


def figure_png(source):
    if source.startswith(('https://', 'http://')):
        raw, _ = fetch(source)
    else:
        raw = Path(source).expanduser().read_bytes()
    try:
        with Image.open(BytesIO(raw)) as im:
            out = BytesIO()
            im.convert('RGB').save(out, format='PNG')
            return out.getvalue()
    except Exception:
        raise ValueError('原图必须是可读取的 PNG/JPEG/WebP 等位图；不支持 SVG。') from None


def add(root, source, ident=None, name=None, tag='论文精读', figure=None, figure_index=None, dry_run=False, version=None):
    local = Path(source).expanduser()
    if local.is_file():
        reference = _reference(ident or '')
        if local.suffix.lower() not in ('.html', '.htm', '.txt', '.md'):
            raise ValueError('仅接收 HTML/文本；PDF 请先使用 nature-paper-card 原装 prepare_paper.py，再准备可靠正文与原图。')
        url = local.resolve().as_uri()
        text = local.read_text(encoding='utf-8')
        is_html = local.suffix.lower() in ('.html', '.htm') or '<html' in text.lower() or '<article' in text.lower()
    else:
        reference = _reference(source)
        url = 'https://arxiv.org/html/' + reference
        if dry_run:
            return {'dry_run': True, 'fetch': url, 'figure': figure, 'figure_index': figure_index}
        raw, url = fetch(url)
        text = raw.decode('utf-8')
        is_html = True
    key = paper_id(ident or reference)
    if is_html:
        parsed = inspect_html(text, url)
    else:
        parsed = {'title': name or key, 'text': text, 'figures': [], 'inventory': {}}
    if not parsed['text'].strip():
        raise ValueError('正文为空。')
    figure, caption = _select_figure(parsed['figures'], figure, figure_index)
    item = {
        'id': key, 'name': name or parsed['title'] or key,
        'version': version or _source_version(key, reference, parsed['text'], url),
        'tag': tag, 'source_url': url, 'figure_url': figure if figure.startswith('http') else '',
        'source_kind': 'html' if is_html else 'text',
    }
    with project.locked(root) as data:
        if any(x['id'] == key for x in data['papers']):
            raise ValueError('论文已存在；先移除或复用现有项。')
        if dry_run:
            return {'dry_run': True, 'paper': item, 'source_characters': len(parsed['text'])}
        png = figure_png(figure)
        dest = Path(root) / 'sources' / key
        dest.mkdir(parents=True, exist_ok=True)
        (dest / ('original.html' if is_html else 'original.txt')).write_text(text, encoding='utf-8')
        (dest / 'paper.txt').write_text(parsed['text'], encoding='utf-8')
        (dest / 'figure.png').write_bytes(png)
        project.dump(dest / 'inventory.json', parsed['inventory'])
        project.dump(dest / 'figure.json', {'url': item['figure_url'], 'caption': caption})
        before = deepcopy(data)
        data['papers'].append(item)
        project.save(root, data, before, 'paper add ' + key)
    return {'paper': item, 'source_characters': len(parsed['text'])}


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
            revision = item['version'].split(' · ')[0].strip()
            if not re.fullmatch(r'v\d+', revision):
                revision = ''
            item.update(source_url='https://arxiv.org/html/'+key+revision,source_kind='html',figure_url=assets[key]['url'])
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
