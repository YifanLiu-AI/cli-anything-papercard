"""The accepted real UI builder and unmodified upstream audit tool."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from ..core.generation import RES

def browser_executable():
    configured=os.environ.get('PAPERCARD_BROWSER_EXECUTABLE')
    if configured:
        if not Path(configured).is_file():raise ValueError('PAPERCARD_BROWSER_EXECUTABLE 不存在。')
        return configured
    chrome=Path('/Applications/Google Chrome.app/Contents/MacOS/Google Chrome')
    if chrome.is_file():return str(chrome)
    system=shutil.which('chromium') or shutil.which('google-chrome')
    if system:return system
    # Reuse an already installed standalone Chromium; never connect to a user's browser session.
    cache=Path.home()/'Library/Caches/ms-playwright'
    candidates=sorted(cache.glob('chromium-*/chrome-mac-arm64/Google Chrome for Testing.app/Contents/MacOS/Google Chrome for Testing'),key=lambda p:p.stat().st_mtime,reverse=True)
    return str(candidates[0]) if candidates else None

def run(args,timeout=300):
    try:result=subprocess.run([str(x) for x in args],capture_output=True,text=True,timeout=timeout)
    except subprocess.TimeoutExpired:raise ValueError('后端命令超时：'+Path(str(args[0])).name) from None
    if result.returncode:
        # These subprocesses never receive credentials.
        raise ValueError('后端执行失败：'+result.stderr[-1200:]+result.stdout[-1200:])
    return result

def doctor(data):
    node=shutil.which('node');deps=Path(data['config']['node_root'])
    required=['esbuild','react','react-dom','tailwindcss','radix-ui']
    missing=[x for x in required if not (deps/'node_modules'/x/'package.json').exists()]
    audit=RES/'nature-paper-card/scripts/audit_paper_card.py'
    return {'ok':bool(node) and not missing and audit.is_file(),'node':node,'node_root':str(deps),
            'missing_node_modules':missing,'audit_script':str(audit),'audit_available':audit.is_file(),
            'model':'claude-sonnet-5-5','channels':data['config']['channels'],'credential_values':'never reported',
            'preview_browser':browser_executable() or 'Playwright managed Chromium; install if absent',
            'install_hint':'backend install installs locked Node packages; preview capture requires Playwright Chromium'}

def install_node(data,dry_run=False):
    root=Path(data['config']['node_root'])
    if (root/'node_modules/esbuild/package.json').exists():return {'action':'reuse','node_root':str(root)}
    if dry_run:return {'action':'npm ci','node_root':str(root),'dry_run':True}
    if not shutil.which('npm'):raise ValueError('缺少 npm。')
    if root.exists() and any(root.iterdir()) and not (root/'package-lock.json').exists():raise ValueError('依赖目录非空且无锁文件，请选新目录。')
    root.mkdir(parents=True,exist_ok=True)
    for n in ['package.json','package-lock.json']:shutil.copy2(RES/n,root/n)
    run(['npm','ci','--prefix',root],timeout=600)
    return {'action':'installed','node_root':str(root)}

def audit_file(card,report):
    script=RES/'nature-paper-card/scripts/audit_paper_card.py'
    result=subprocess.run([sys.executable,str(script),'--card',str(card),'--locator-mode','structure-grounded','--report',str(report)],capture_output=True,text=True)
    if not report.exists():raise ValueError('原装审计器失败。'+result.stderr[-500:])
    data=json.loads(report.read_text())
    return data

def build_ui(staging,data):
    status=doctor(data)
    if not status['ok']:raise ValueError('缺少构建依赖；运行 doctor 或 backend install。')
    run([status['node'],RES/'build.mjs',staging,data['config']['node_root']])
    for name in ['论文卡片.html','inline.html']:
        file=Path(staging)/name
        if not file.exists() or file.stat().st_size<10000:raise ValueError('真实构建未生成有效 HTML。')
    return {'standalone':str(Path(staging)/'论文卡片.html'),'inline':str(Path(staging)/'inline.html')}
