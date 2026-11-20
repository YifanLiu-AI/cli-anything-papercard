"""Truthful previews from the actual built HTML in Chromium; no display takeover."""
from datetime import datetime,timezone
import json
from pathlib import Path
import shutil
from uuid import uuid4
from . import project
from ..utils.preview_bundle import artifact_record,finalize_bundle,find_latest_manifest
from ..utils.papercard_backend import browser_executable

def latest(root):
    result=find_latest_manifest('papercard',project_path=str(Path(root)/'project.json'))
    if not result:raise ValueError('没有预览；运行 preview capture。')
    return result

def capture(root,width=728,dark=False,dry_run=False):
    with project.locked(root) as data:
        source=Path(root)/'output/论文卡片.html'
        if not source.is_file():raise ValueError('没有已构建的页面；先运行 build。')
        if dry_run:return {'dry_run':True,'source':str(source),'width':width,'engine':'Playwright Chromium'}
        from playwright.sync_api import sync_playwright
        stamp=datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
        bundle_id=stamp+'_'+uuid4().hex[:8]+'_reading'
        dest=Path(root)/'.cli-anything/previews/papercard/reading'/bundle_id
        (dest/'artifacts').mkdir(parents=True)
        errors=[];checks=[]
        with sync_playwright() as pw:
            try:browser=pw.chromium.launch(headless=True,executable_path=browser_executable())
            except Exception:raise ValueError('浏览器启动失败；设置 PAPERCARD_BROWSER_EXECUTABLE，或运行 python -m playwright install chromium。') from None
            try:
                page=browser.new_page(viewport={'width':width,'height':1000},color_scheme='dark' if dark else 'light')
                page.on('pageerror',lambda e:errors.append(str(e)))
                page.goto(source.as_uri());page.locator('.claim').wait_for()
                tabs=page.get_by_role('tab')
                if tabs.count()!=len(data['papers']):raise ValueError('页面论文导航数量不匹配。')
                for i in range(tabs.count()):
                    tabs.nth(i).click();panel=page.get_by_role('tabpanel');panel.locator('.claim').wait_for()
                    img=panel.locator('.method-figure img')
                    if not img.is_visible() or not img.evaluate('(x)=>x.complete && x.naturalWidth>0'):raise ValueError('方法原图加载失败。')
                    if page.evaluate('document.documentElement.scrollWidth>innerWidth'):raise ValueError('页面存在横向溢出。')
                    font=panel.locator('.typeset').first.evaluate('(x)=>getComputedStyle(x).fontSize')
                    if font!='14px':raise ValueError('正文未使用固定的14px排版。')
                    color=panel.locator('.typeset').first.evaluate('(x)=>getComputedStyle(x).color')
                    if dark and color=='rgb(36, 35, 31)':raise ValueError('深色模式没有生效。')
                    checks.append({'id':data['papers'][i]['id'],'figure':'visible','font':font,'text_color':color,'horizontal_overflow':False})
                tabs.first.click()
                page.screenshot(path=str(dest/'artifacts/reading.png'),full_page=True)
            finally:browser.close()
        if errors:raise ValueError('页面运行时出现错误。')
        shutil.copy2(source,dest/'artifacts/cards.html')
        # Keep links to imported local method figures usable inside the HTML artifact.
        for item in data['papers']:
            if not item.get('figure_url'):
                shutil.copy2(Path(root)/'output'/(item['id']+'.png'),dest/'artifacts'/(item['id']+'.png'))
        project.dump(dest/'artifacts/checks.json',checks)
        from PIL import Image
        with Image.open(dest/'artifacts/reading.png') as im:size=im.size
        files=[artifact_record(str(dest),str(dest/'artifacts/reading.png'),'reading','hero','image','Chromium 实际渲染','image/png',width=size[0],height=size[1]),
               artifact_record(str(dest),str(dest/'artifacts/cards.html'),'page','document','document','可离线交互卡片','text/html'),
               artifact_record(str(dest),str(dest/'artifacts/checks.json'),'checks','inspection','json','实际界面检查','application/json')]
        return finalize_bundle(str(dest),bundle_id,'capture','papercard','reading',
            {'project_path':str(Path(root)/'project.json'),'html_mtime_ns':source.stat().st_mtime_ns},files,
            {'headline':'论文卡片实际渲染','facts':checks,'warnings':['科学事实正确性不由像素或结构测试证明。']},
            cache_key='stat:'+str(source.stat().st_mtime_ns)+':'+str(width)+':'+str(dark),
            generator={'entry_point':'cli-anything-papercard','harness_version':'1.0.0','backend':'Playwright Chromium'},metrics={'papers':len(checks),'width':width,'dark':dark})
