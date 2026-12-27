"""CLI-Anything wrapper around the approved paper-card pipeline."""
from copy import deepcopy
from functools import wraps
import json
from pathlib import Path
import shlex
import sys
import click
from .core import project as proj,sources,generation,pipeline,preview as preview_core
from .utils import papercard_backend as backend

def emit(value):
    ctx=click.get_current_context();obj=ctx.obj or {}
    if obj.get('json'):click.echo(json.dumps(value,ensure_ascii=False))
    else:click.echo(json.dumps(value,ensure_ascii=False,indent=2))

def guarded(fn):
    @wraps(fn)
    def wrapper(*args,**kwargs):
        try:return fn(*args,**kwargs)
        except (click.ClickException,click.exceptions.Exit):raise
        except Exception as exc:
            # Only intentional validation errors may be rendered. HTTP/DB exceptions can hold secrets.
            msg=str(exc) if type(exc) is ValueError else '操作失败：'+type(exc).__name__
            ctx=click.get_current_context();obj=ctx.obj or {}
            if obj.get('json'):click.echo(json.dumps({'ok':False,'error':msg},ensure_ascii=False));ctx.exit(1)
            raise click.ClickException(msg) from None
    return wrapper

@click.group(invoke_without_command=True)
@click.option('--project','-p',default='.',type=click.Path(path_type=Path),help='项目目录或 project.json。')
@click.option('--json','use_json',is_flag=True,help='输出单个 JSON 对象。')
@click.option('--dry-run',is_flag=True,help='只输出计划，不写文件、不发请求。')
@click.version_option('1.1.0')
@click.pass_context
def cli(ctx,project,use_json,dry_run):
    """固定风格论文卡片：纯 Sonnet API、原图、16节与14px排版。"""
    ctx.obj={'root':proj.root_path(project),'json':use_json,'dry':dry_run}
    if ctx.invoked_subcommand is None:
        if not sys.stdin.isatty():
            ctx.invoke(repl)
        else:ctx.invoke(repl)

@cli.group()
def project():
    """创建项目、查看状态及撤销目录变更。"""

@project.command('init')
@click.argument('path',type=click.Path(path_type=Path))
@click.option('--from','baseline',type=click.Path(exists=True,path_type=Path),help='复制认可的六篇基线。')
@click.option('--node-root',type=click.Path(path_type=Path),help='已有锁定Node依赖目录。')
@click.pass_obj
@guarded
def init_cmd(obj,path,baseline,node_root):
    if baseline and not (baseline/'sonnet55/api-output').is_dir():raise ValueError('不是可导入的认可基线目录。')
    result=proj.init(path,node_root,obj['dry'])
    if baseline:
        result['baseline']=str(baseline)
        if not obj['dry']:result.update(sources.import_baseline(proj.root_path(path),baseline))
    emit(result)

@project.command('status')
@click.pass_obj
@guarded
def status_cmd(obj):
    data=proj.load(obj['root']);papers=[]
    for p in data['papers']:
        papers.append({**p,'response_reusable':generation.reusable(obj['root'],p)})
    emit({'project':str(obj['root']),'revision':data['revision'],'config':data['config'],'papers':papers,'output_exists':(obj['root']/'output/论文卡片.html').exists()})

@project.command('channels')
@click.argument('channel',nargs=-1,type=click.Choice(['SJK','SJC']))
@click.pass_obj
@guarded
def channels_cmd(obj,channel):
    if not channel or len(set(channel))!=len(channel):raise ValueError('提供一至两个不重复的 SJK/SJC 渠道名。')
    with proj.locked(obj['root']) as data:
        before=deepcopy(data);data['config']['channels']=list(channel)
        if not obj['dry']:proj.save(obj['root'],data,before,'set channels')
    emit({'channels':list(channel),'dry_run':obj['dry']})

@project.command('undo')
@click.pass_obj
@guarded
def undo_cmd(obj):emit(proj.history_move(obj['root'],'undo',obj['dry']))

@project.command('redo')
@click.pass_obj
@guarded
def redo_cmd(obj):emit(proj.history_move(obj['root'],'redo',obj['dry']))

@cli.group()
def source():
    """检查本地原文及其原图列表。"""

@source.command('inspect')
@click.argument('file',type=click.Path(exists=True,path_type=Path))
@guarded
def inspect_cmd(file):
    result=sources.inspect_html(file.read_text(),file.resolve().as_uri());result.pop('text')
    emit(result)

@source.command('check')
@click.argument('notes', type=click.Path(exists=True, dir_okay=False, path_type=Path))
@click.option('--source', 'text', type=click.Path(exists=True, dir_okay=False, path_type=Path),
              help='本地原文 TXT 或 Markdown。')
@click.option('--id', 'ident', help='使用已导入项目的论文原文。')
@click.option('--html', type=click.Path(path_type=Path), help='新建含完整原文的离线核对页。')
@click.pass_context
@guarded
def check_cmd(ctx, notes, text, ident, html):
    """逐条核对阅读批注 JSON 的摘录、行号及结果数字。"""
    from .core import review
    if (ident is None) == (text is None):
        raise ValueError('请在 --source 和 --id 中任选一个。')
    if ident is not None:
        root = ctx.obj['root']
        key = sources.paper_id(ident)
        if not any(item['id'] == key for item in proj.load(root)['papers']):
            raise ValueError('项目里没有这篇论文，请先用 paper list 查看。')
        text = root / 'sources' / key / 'paper.txt'
    report = review.run(notes, text, html, ctx.obj['dry'])
    emit(report)
    if not report['ok']:
        ctx.exit(1)

@cli.group()
def paper():
    """加入、列出或移除论文；选择方法原图。"""

@paper.command('add')
@click.argument('source')
@click.option('--id','ident')
@click.option('--name')
@click.option('--tag',default='论文精读')
@click.option('--version',help='原文版本记录，默认从正文标识读取。')
@click.option('--figure',help='明确的方法原图路径/URL，必须为位图。')
@click.option('--figure-index',type=click.IntRange(min=1),help='原文中的第几个图像；先用 source inspect 查。')
@click.pass_obj
@guarded
def add_cmd(obj,source,ident,name,tag,version,figure,figure_index):
    emit(sources.add(obj['root'],source,ident,name,tag,figure,figure_index,obj['dry'],version))

@paper.command('list')
@click.pass_obj
@guarded
def list_cmd(obj):emit({'papers':proj.load(obj['root'])['papers']})

@paper.command('remove')
@click.argument('ident')
@click.pass_obj
@guarded
def remove_cmd(obj,ident):emit(pipeline.remove(obj['root'],sources.paper_id(ident),obj['dry']))

@cli.group()
def response():
    """导入已有模型JSON；不伪造模型来源。"""

@response.command('import')
@click.argument('ident')
@click.argument('file',type=click.Path(exists=True,path_type=Path))
@click.pass_obj
@guarded
def response_cmd(obj,ident,file):emit(generation.import_response(obj['root'],sources.paper_id(ident),file,obj['dry']))

@cli.command('generate')
@click.option('--id','ids',multiple=True,help='仅生成所选编号，可重复。')
@click.option('--force',is_flag=True,help='显式重发，包括已有成功文案。')
@click.pass_context
@guarded
def generate_cmd(ctx,ids,force):
    result=generation.generate(ctx.obj['root'],tuple(sources.paper_id(i) for i in ids),force,ctx.obj['dry']);emit(result)
    if result['failed']:ctx.exit(1)

@cli.command('audit')
@click.pass_context
@guarded
def audit_cmd(ctx):
    result=pipeline.audit(ctx.obj['root'],ctx.obj['dry']);emit(result)
    if result.get('errors'):ctx.exit(1)

@cli.command('build')
@click.pass_obj
@guarded
def build_cmd(obj):emit(pipeline.build(obj['root'],obj['dry']))

@cli.command('run')
@click.pass_context
@guarded
def run_cmd(ctx):
    """缺失文案生成 → 原装审计 → 固定模板构建；复用有效响应。"""
    obj=ctx.obj
    if obj['dry']:
        emit({'generate':generation.generate(obj['root'],dry_run=True),'audit':pipeline.audit(obj['root'],True),'build':pipeline.build(obj['root'],True)});return
    if not backend.doctor(proj.load(obj['root']))['ok']:raise ValueError('缺少构建依赖，先运行 doctor/backend install；未发送付费请求。')
    gen=generation.generate(obj['root'])
    if gen['failed']:emit(gen);ctx.exit(1)
    result=pipeline.audit(obj['root'])
    if result['errors']:emit(result);ctx.exit(1)
    emit({'generate':gen,'audit':result,'build':pipeline.build(obj['root'])})

@cli.command('doctor')
@click.pass_context
@guarded
def doctor_cmd(ctx):
    result=backend.doctor(proj.load(ctx.obj['root']));emit(result)
    if not result['ok']:ctx.exit(1)

@cli.group('backend')
def backend_group():
    """安装锁定的真实构建依赖。"""

@backend_group.command('install')
@click.pass_obj
@guarded
def install_cmd(obj):
    with proj.locked(obj['root']) as data:emit(backend.install_node(data,obj['dry']))

@cli.group()
def preview():
    """实际Chromium截图及CLI-Anything预览包。"""

@preview.command('recipes')
def recipes_cmd():emit({'recipes':[{'name':'reading','engine':'Playwright Chromium','live':False,'formats':['PNG','self-contained HTML','JSON checks']} ]})

@preview.command('capture')
@click.option('--width',default=728,type=click.IntRange(320,1600))
@click.option('--dark',is_flag=True)
@click.pass_obj
@guarded
def capture_cmd(obj,width,dark):emit(preview_core.capture(obj['root'],width,dark,obj['dry']))

@preview.command('latest')
@click.pass_obj
@guarded
def latest_cmd(obj):emit(preview_core.latest(obj['root']))

@cli.command('repl')
@click.pass_context
def repl(ctx):
    """用同一组命令交互；输入 exit 退出。"""
    from .utils.repl_skin import ReplSkin
    skin=ReplSkin('papercard',version='1.1.0')
    if not ctx.obj['json']:skin.print_banner()
    prompt=skin.create_prompt_session() if sys.stdin.isatty() and not ctx.obj['json'] else None
    while True:
        try:
            line=skin.get_input(prompt,project_name=ctx.obj['root'].name) if prompt is not None else input('papercard> ' if sys.stdin.isatty() else '').strip()
        except (EOFError,KeyboardInterrupt):break
        if line in ('exit','quit'):break
        if not line:continue
        if line=='help':line='--help'
        args=['--project',str(ctx.obj['root'])]
        if ctx.obj['json']:args.append('--json')
        if ctx.obj['dry']:args.append('--dry-run')
        try:cli.main(args+shlex.split(line),standalone_mode=False)
        except (click.ClickException,ValueError) as e:skin.error(str(e))
        except click.exceptions.Exit:pass
    if not ctx.obj['json']:skin.print_goodbye()

def entrypoint():
    try:
        result=cli.main(standalone_mode=False)
        if isinstance(result,int):raise SystemExit(result)
    except click.exceptions.Exit as exc:raise SystemExit(exc.exit_code)
    except click.ClickException as exc:
        if '--json' in sys.argv:click.echo(json.dumps({'ok':False,'error':exc.format_message()},ensure_ascii=False))
        else:exc.show()
        raise SystemExit(exc.exit_code)
