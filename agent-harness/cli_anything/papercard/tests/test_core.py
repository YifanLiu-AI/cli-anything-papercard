import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import pytest
from cli_anything.papercard.core import generation, project, sources


def _resolve_cli():
    path = shutil.which('cli-anything-papercard')
    if path:
        return [path]
    if os.environ.get('CLI_ANYTHING_FORCE_INSTALLED') == '1':
        raise RuntimeError('Install cli-anything-papercard first')
    return [sys.executable, '-m', 'cli_anything.papercard']


def invoke(*args, success=True):
    result = subprocess.run(_resolve_cli() + ['--json'] + list(map(str, args)), capture_output=True, text=True)
    assert bool(result.returncode == 0) == success, result.stdout + result.stderr
    return json.loads(result.stdout)


def test_id_validation():
    assert sources.paper_id('https://arxiv.org/html/2607.15275v1') == '2607.15275'
    with pytest.raises(ValueError):
        sources.paper_id('../private')


def test_dry_run(tmp_path):
    dest = tmp_path / 'absent'
    assert invoke('--dry-run', 'project', 'init', dest)['dry_run']
    assert not dest.exists()


def test_json_failure(tmp_path):
    assert invoke('-p', tmp_path, 'project', 'status', success=False)['ok'] is False
    assert invoke('not-a-command', success=False)['ok'] is False


def test_channels_undo_and_lock(tmp_path):
    root = tmp_path / 'project'
    invoke('project', 'init', root)
    invoke('-p', root, 'project', 'channels', 'SJC')
    invoke('-p', root, 'project', 'undo')
    assert invoke('-p', root, 'project', 'status')['config']['channels'] == ['SJK', 'SJC']
    with project.locked(root):
        with pytest.raises(ValueError):
            with project.locked(root):
                pass


def test_stream_rejects_incomplete_and_empty():
    with pytest.raises(ValueError, match='incomplete'):
        generation.parse_stream([])
    with pytest.raises(ValueError, match='empty'):
        generation.parse_stream([b'data: {"type":"message_stop"}'])


def test_html_inventory():
    result = sources.inspect_html('<html><h1>Synthetic fixture</h1><figure><img src="method.png"><figcaption>Fixture, not a paper result</figcaption></figure></html>', 'file:///example/paper.html')
    assert result['figures'][0]['url'] == 'file:///example/method.png'


@pytest.fixture(scope="module")
def built_card(tmp_path_factory):
    """Not a model-science test: explicitly synthetic prose through real renderer/auditor."""
    from PIL import Image
    tmp_path = tmp_path_factory.mktemp("论文卡片")
    root = tmp_path / 'project'
    args = ['project', 'init', root]
    node = os.environ.get('PAPERCARD_TEST_NODE_ROOT')
    if node:
        args += ['--node-root', node]
    invoke(*args)
    html = tmp_path / 'source.html'
    html.write_text('<html><article><h1>Software test fixture</h1><p>Explicitly synthetic test input; no paper or experiment is represented.</p></article></html>')
    figure = tmp_path / 'test.png'
    Image.new('RGB', (8, 8), 'white').save(figure)
    ident = '2601.00001'
    invoke('-p', root, 'paper', 'add', html, '--id', ident, '--name', 'Synthetic fixture', '--version', 'v1', '--figure', figure)
    item = project.load(root)['papers'][0]
    card = {key: 'Synthetic test text; not a scientific claim.' for key in generation.FIELDS}
    card.update({key: item[key] for key in ['id', 'name', 'version', 'tag']})
    card['emphasis']={'method':[['Synthetic'],['Synthetic'],['Synthetic']],'takeaway':['Synthetic']}
    card.update(
        method=[['Input', 'Synthetic text.'], ['Process', 'Synthetic text.'], ['Output', 'Synthetic text.']],
        headers=['Fixture', 'Status', 'Type', 'Source', 'Stage', 'Reading'],
        rows=[['Not an experiment', 'Synthetic', 'Local', 'Sample', 'Test', 'Offline']],
    )
    sections = [{'number': f'{i:02d}', 'title': 'Synthetic fixture', 'markdown': '[Paper: User-provided excerpt] Explicitly synthetic fixture. [Analysis] No scientific result. [Hypothesis] innovation status: unverified; validation: software-only; failure mode: malformed input.'} for i in range(1, 17)]
    response = tmp_path / 'response.json'
    obj={'card':card,'full':{'primary':'methods','secondary':'None','sections':sections}}
    generation.validate(obj,item)
    bad=json.loads(json.dumps(obj));bad['card']['emphasis']['method'][0]=['invented phrase']
    with pytest.raises(ValueError):generation.validate(bad,item)
    response.write_text(json.dumps({'card': card, 'full': {'primary': 'methods', 'secondary': 'None', 'sections': sections}}))
    invoke('-p', root, 'response', 'import', ident, response)
    assert invoke('-p', root, '--dry-run', 'generate')['papers'][0]['action'] == 'reuse'
    # Fail if real Node dependencies are missing; no fake renderer or skipped E2E.
    assert invoke('-p', root, 'doctor')['ok']
    assert invoke('-p', root, 'run')['build']['papers'] == 1
    output = root / 'output'
    assert 'data:image/png;base64,' in (output / '论文卡片.html').read_text()
    assert (output / 'cards' / (ident + '.md')).is_file()
    with pytest.raises(ValueError):
        broken = dict(card)
        broken['rows'] = [['mismatched']]
        generation.validate({'card': broken, 'full': {'primary': 'methods', 'sections': sections}}, item)
    return root, output, ident


def test_actual_backend_render(built_card):
    """Build the standalone HTML and Markdown before opening a browser."""
    _, output, ident = built_card
    assert (output / '论文卡片.html').stat().st_size > 10_000
    for name in ['论文卡片.html', 'inline.html']:
        page = (output / name).read_text(encoding='utf-8')
        assert 'data:image/png;base64,' in page
        assert 'createObjectURL' in page and 'revokeObjectURL' in page
        assert ('data-standalone="true"' in page.split('<head>', 1)[0]) == (name == '论文卡片.html')
        assert '@layer paper-defaults' in page
        assert 'Source Han Serif CN' in page
        assert '点击放大' not in page
    markdown = (output / 'cards' / (ident + '.md')).read_text(encoding='utf-8')
    assert 'Synthetic fixture' in markdown
    assert 'No scientific result' in markdown


def test_actual_backend_with_synthetic_input(built_card, tmp_path):
    root, output, ident = built_card
    standalone = tmp_path / '论文卡片.html'
    shutil.copy2(output / standalone.name, standalone)
    from playwright.sync_api import sync_playwright
    from cli_anything.papercard.utils.papercard_backend import browser_executable
    with sync_playwright() as pw:
        browser=pw.chromium.launch(headless=True,executable_path=browser_executable())
        page=browser.new_page(offline=True)
        page.goto(standalone.as_uri())
        page.locator('.method li p strong').first.wait_for()
        zoom = page.locator('.method-figure figure a[href^="blob:"]')
        zoom.wait_for()
        with page.expect_popup() as popup:
            zoom.click()
        enlarged = popup.value
        enlarged.locator('img').wait_for()
        assert enlarged.locator('img').evaluate('image => image.naturalWidth') == 8
        enlarged.close()
        assert page.locator('.method li p strong').count()==3
        assert page.locator('.method li p').first.text_content()=='Synthetic text.'
        assert page.locator('[data-cell-role=neutral]').count()>0
        page.set_viewport_size({"width": 320, "height": 740})
        table = page.locator('.evidence [data-slot="table-container"]')
        table.focus()
        assert table.evaluate('node => node === document.activeElement && node.scrollWidth > node.clientWidth')
        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
        page.get_by_role("button", name="论文对照").click()
        page.locator(".matrix button").first.click()
        assert page.get_by_role("tab").first.evaluate('node => node === document.activeElement')
        browser.close()
    for width, dark in [(728, False), (390, True)]:
        args = ['-p', root, 'preview', 'capture', '--width', width]
        if dark:
            args.append('--dark')
        bundle = invoke(*args)
        assert (Path(bundle['_bundle_dir']) / 'artifacts' / 'reading.png').read_bytes().startswith(b'\x89PNG')
        assert (Path(bundle['_bundle_dir']) / 'artifacts' / (ident + '.png')).is_file()
    assert invoke('-p', root, 'preview', 'latest')['status'] == 'ok'
