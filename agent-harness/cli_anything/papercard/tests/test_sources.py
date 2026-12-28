"""Exercise the installed source, generation planning and upstream audit code offline."""
import json
from pathlib import Path
import re

from click.testing import CliRunner
from PIL import Image
import pytest

from cli_anything.papercard.core import generation, pipeline, project, sources
from cli_anything.papercard.papercard_cli import cli


def invoke(*args, code=0):
    result = CliRunner().invoke(cli, ['--json', *map(str, args)])
    assert result.exit_code == code, result.output
    return json.loads(result.output)


def no_network(*args, **kwargs):
    pytest.fail("Local imports, dry runs and saved responses must work without a network")


@pytest.fixture(autouse=True)
def offline(monkeypatch):
    monkeypatch.setattr(sources.requests, 'get', no_network)
    monkeypatch.setattr(generation.requests, 'post', no_network)
    monkeypatch.setattr(generation, 'credentials', no_network)


@pytest.mark.parametrize('ref', [
    '0000.00001v3',
    'https://arxiv.org/pdf/0000.00001v3.pdf',
    'https://alphaxiv.org/abs/0000.00001v3?lang=zh',
])
def test_revision_is_kept_in_download_plan(tmp_path, ref):
    plan = invoke('-p', tmp_path, '--dry-run', 'paper', 'add', ref, '--figure-index', '1')
    assert plan['fetch'] == 'https://arxiv.org/html/0000.00001v3'
    assert sources.paper_id(ref) == '0000.00001'
    assert not any(tmp_path.iterdir())


@pytest.mark.parametrize('requested, resolved, body, expected', [
    ('v3', 'v3', 'See 0000.00001v1', 'v3'),
    ('', 'v5', 'See 0000.00001v1', 'v5'),
    ('', '', 'arXiv:0000.00001v4', 'v4'),
    ('', '', 'No version here', '版本未知'),
    ('', '', '0000.00001v1 and 0000.00001v2', '版本未知'),
])
def test_download_revision_from_final_address_or_text(tmp_path, monkeypatch, requested, resolved, body, expected):
    key = '0000.00001'
    url = 'https://arxiv.org/html/' + key
    final = url + resolved + '/?lang=en'

    def download(address):
        assert address == url + requested
        return f'<article>{body}</article>'.encode(), final

    monkeypatch.setattr(sources, 'fetch', download)
    root = tmp_path / 'cards'
    image = tmp_path / 'method.png'
    Image.new('RGB', (3, 4), 'white').save(image)
    invoke('project', 'init', root)
    item = invoke('-p', root, 'paper', 'add', key + requested, '--figure', image)['paper']
    assert item['version'] == expected + ' · 来源导入'
    assert item['source_url'] == final
    assert project.load(root)['papers'][0] == item


@pytest.mark.parametrize('select_by_index', [True, False])
def test_relative_base_keeps_the_right_image_and_caption(tmp_path, select_by_index):
    root = tmp_path / 'cards'
    source = tmp_path / 'paper.html'
    source.write_text('''<html><head><base href="figures/"><base href="other/"></head>
    <article><h1>Example</h1><figure><img src="method%20A.png">
    <figcaption>Method A</figcaption></figure></article></html>''')
    figure = tmp_path / 'figures' / 'method A.png'
    figure.parent.mkdir()
    Image.new('RGB', (4, 6), 'green').save(figure)
    Image.new('RGB', (8, 9), 'red').save(tmp_path / figure.name)
    inspection = invoke('source', 'inspect', source)
    assert inspection['figures'][0]['url'] == figure.as_uri()
    invoke('project', 'init', root)
    selection = ['--figure-index', 1] if select_by_index else ['--figure', figure]
    item = invoke('-p', root, 'paper', 'add', source, '--id', '0000.00001v4',
                  '--version', 'author copy', *selection)['paper']
    assert item['version'] == 'author copy'
    saved = root / 'sources' / item['id']
    assert json.loads((saved / 'figure.json').read_text()) == {'url': '', 'caption': 'Method A'}
    with Image.open(saved / 'figure.png') as image:
        assert image.size == (4, 6)


def test_web_base_and_absolute_figure_urls():
    html = ('<base href="/html/0000.00001v2/"><figure><img src="a.png">'
            '<img src="https://example.org/b.png"></figure>')
    figures = sources.inspect_html(html, 'https://arxiv.org/html/0000.00001v2')['figures']
    assert [fig['url'] for fig in figures] == [
        'https://arxiv.org/html/0000.00001v2/a.png', 'https://example.org/b.png',
    ]


@pytest.mark.parametrize('name', ['README.md', 'README_EN.md'])
def test_bundled_skill_documentation_links(name):
    directory = generation.RES / 'nature-paper-card'
    text = (directory / name).read_text(encoding='utf-8')
    targets = re.findall(r'\]\(([^)#\s]+)', text)
    assert 'SKILL.md' in targets
    for link in targets:
        if not link.startswith(('https:', 'http:')):
            assert (directory / link).is_file(), link


def test_saved_html_fragment_gets_the_same_evidence_at_inspection_and_import(tmp_path):
    # An exported fragment can lack both an html and an article wrapper.
    source = tmp_path / '演示 paper.html'
    text = """<h1>合成输入</h1><h2>方法</h2><h3>结构</h3>
    <figure id="method"><img src="method%20figure.png"><figcaption>测试原图</figcaption></figure>
    <figure class="ltx_table"><figcaption><span class="ltx_tag">Table 2:</span> 样例</figcaption>
    <table><tr><th>项目</th><th>标记</th></tr><tr><td>A</td><td>✓</td></tr></table></figure>
    <table id="other"><caption>附表</caption><tr><td>测试</td><td></td></tr></table>
    <table class="ltx_equation" id="eq1"><tr><td>x = y</td></tr></table>"""
    source.write_text(text, encoding='utf-8')
    Image.new('RGB', (18, 7), 'blue').save(tmp_path / 'method figure.png')
    inspection = invoke('source', 'inspect', source)
    inventory = inspection['inventory']
    assert inventory['sections'] == ['方法', '结构']
    assert inventory['tables'] == {'Table 2': 'Table 2: 样例', 'other': '附表'}
    assert inventory['table_rows'] == {
        'Table 2': [['项目', '标记'], ['A', '✓']], 'other': [['测试', '']],
    }
    assert inventory['equations'] == {'eq1': 'x = y'}
    assert inventory['figures'] == {'method': '测试原图'}
    root = tmp_path / 'cards'
    invoke('project', 'init', root)
    item = invoke('-p', root, 'paper', 'add', source, '--id', '0000.00001v2', '--figure-index', 1)['paper']
    assert item['version'].startswith('v2 ')
    assert item['source_kind'] == 'html'
    folder = root / 'sources' / '0000.00001'
    assert (folder / 'original.html').read_text(encoding='utf-8') == text
    assert json.loads((folder / 'inventory.json').read_text()) == inventory
    with Image.open(folder / 'figure.png') as image:
        assert image.size == (18, 7)
    payload = generation.request_payload(root, item, project.load(root)['config'])
    body = json.loads(payload['messages'][0]['content'])
    assert body['evidence_inventory'] == inventory
    assert body['method_figure']['caption'] == '测试原图'
    assert body['paper_text'] == (folder / 'paper.txt').read_text()
    assert 'tools' not in payload


def test_plain_text_needs_an_explicit_image(tmp_path):
    root = tmp_path / 'cards'
    source = tmp_path / 'paper.md'
    source.write_text('# 本地合成输入 0000.00001v2', encoding='utf-8')
    invoke('project', 'init', root)
    args = ['-p', root, 'paper', 'add', source, '--id', '0000.00001']
    assert '--figure' in invoke(*args, code=1)['error']
    assert not (root / 'sources').exists()
    image = tmp_path / 'image.png'
    Image.new('RGB', (4, 3), 'white').save(image)
    item = invoke(*args, '--figure', image)['paper']
    assert item['source_kind'] == 'text'
    assert item['version'].startswith('v2 ')
    assert (root / 'sources' / item['id'] / 'paper.txt').read_bytes() == source.read_bytes()


def test_import_response_reuse_audit_and_markdown_with_real_resources(tmp_path):
    root = tmp_path / 'cards'
    source = tmp_path / 'paper.html'
    source.write_text('<article><h1>Software fixture</h1><p>Synthetic text.</p></article>')
    figure = tmp_path / 'test.png'
    Image.new('RGB', (8, 8), 'white').save(figure)
    invoke('project', 'init', root)
    key = '0000.00001'
    item = invoke('-p', root, 'paper', 'add', source, '--id', key, '--figure', figure,
                  '--version', 'v4')['paper']
    assert item['version'] == 'v4'
    assert invoke('-p', root, '--dry-run', 'run')['generate']['papers'][0]['action'] == 'call'
    assert not (root / 'responses').exists()

    card = {field: 'Synthetic test text; not a scientific claim.' for field in generation.FIELDS}
    card.update({field: item[field] for field in ('id', 'name', 'version', 'tag')})
    card.update(method=[[part, 'Synthetic text.'] for part in ('Input', 'Process', 'Output')],
                headers=['Fixture', 'Status'], rows=[['Not an experiment', 'Synthetic']])
    sections = [{
        'number': f'{i:02d}', 'title': 'Synthetic fixture',
        'markdown': '[Paper: User-provided excerpt] Explicitly synthetic fixture. [Analysis] No scientific result. '
                    '[Hypothesis] innovation status: unverified; validation: software-only; failure mode: malformed input.',
    } for i in range(1, 17)]
    sections[0]['markdown'] += '\n\n| Part | State |\n| --- | --- |\n| Sample | Offline |'
    response = tmp_path / 'response.json'
    response.write_text(json.dumps({'card': card, 'full': {'primary': 'methods', 'sections': sections}}))
    invoke('-p', root, 'response', 'import', key, response)
    assert invoke('-p', root, '--dry-run', 'run')['generate']['papers'][0]['action'] == 'reuse'
    assert invoke('-p', root, 'generate')['papers'][0]['action'] == 'reuse'
    assert invoke('-p', root, 'audit')['errors'] == 0
    assert (root / 'audits' / (key + '.json')).is_file()
    dest = tmp_path / 'export'
    pipeline.assemble(root, project.load(root), dest)
    assert (dest / 'src' / 'paper-links.mjs').is_file()
    full = json.loads((dest / 'src' / 'full-cards.json').read_text())
    table = full[key]['sections'][0]['html']
    assert 'role="region" aria-label="精读表格" tabindex="0"><table>' in table
    assert '<td>Offline</td>' in table
    assert json.loads((dest / 'assets.json').read_text())[key]['url'] == key + '.png'
    assert (dest / (key + '.png')).read_bytes() == (root / 'sources' / key / 'figure.png').read_bytes()
    md = (dest / '论文卡片.md').read_text()
    assert md.count('## ') == 16
    assert md.index('## 07') < md.index(f'](./{key}.png)') < md.index('## 08')
    assert f'](../{key}.png)' in (dest / 'cards' / (key + '.md')).read_text()
    (root / 'sources' / key / 'paper.txt').write_text('Changed source')
    assert '--force' in invoke('-p', root, '--dry-run', 'run', code=1)['error']
    forced = invoke('-p', root, '--dry-run', 'generate', '--id', key, '--force')
    assert forced['papers'][0]['action'] == 'call'
