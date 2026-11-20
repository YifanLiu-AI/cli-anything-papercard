"""Project state and operation locking. Content artifacts are never undone or deleted."""
from contextlib import contextmanager
from copy import deepcopy
from datetime import datetime, timezone
import fcntl
import json
import os
from pathlib import Path
import tempfile

DEFAULT_BASELINE = Path.home()/'.local/share/cli-anything-papercard/baseline'
DEFAULT_NODE = Path.home()/'.local/share/cli-anything-papercard/node'

def now():
    return datetime.now(timezone.utc).isoformat()

def dump(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.'+path.name+'.', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
            f.write('\n');f.flush();os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):os.unlink(tmp)

def root_path(value):
    p = Path(value).expanduser().resolve()
    return p.parent if p.name == 'project.json' else p

def load(root):
    path = Path(root)/'project.json'
    if not path.is_file():raise ValueError('项目不存在；先运行 project init PATH。')
    data = json.loads(path.read_text())
    if data.get('format') != 'paper-card-project/v1':raise ValueError('不支持的项目格式。')
    return data

@contextmanager
def locked(root):
    root = Path(root)
    if not (root/'project.json').is_file():raise ValueError('项目不存在。')
    with (root/'.operation.lock').open('a+') as f:
        # Do not hang behind a generation process or interrupt another task.
        try:fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:raise ValueError('该项目有命令正在运行，请结束后再操作。')
        try:yield load(root)
        finally:fcntl.flock(f, fcntl.LOCK_UN)

def save(root, data, before=None, action='update'):
    if before is not None:
        snapshot = {'papers':deepcopy(before['papers']), 'config':deepcopy(before['config'])}
        data.setdefault('undo', []).append(snapshot)
        data['redo'] = []
    data['revision'] = data.get('revision', 0)+1
    data['updated_at'] = now()
    data.setdefault('history', []).append({'at':now(), 'action':action})
    dump(Path(root)/'project.json', data)

def init(path, node_root=None, dry_run=False):
    root = root_path(path)
    if root.exists() and any(root.iterdir()):raise ValueError('目标目录必须为空，避免覆盖已有文件。')
    node = str(Path(node_root).expanduser().resolve()) if node_root else str(DEFAULT_NODE if DEFAULT_NODE.exists() else Path.home()/'.local/share/cli-anything-papercard/node')
    data = {'format':'paper-card-project/v1', 'revision':0, 'created_at':now(), 'papers':[],
            'config':{'model':'claude-sonnet-5-5','channels':['SJK','SJC'],'node_root':node,'max_tokens':24000},
            'undo':[], 'redo':[], 'history':[]}
    if not dry_run:
        root.mkdir(parents=True, exist_ok=True)
        save(root,data,action='init')
    return {'project':str(root),'dry_run':dry_run,'config':data['config']}

def history_move(root, direction, dry_run=False):
    with locked(root) as data:
        reverse = 'redo' if direction=='undo' else 'undo'
        if not data[direction]:raise ValueError('没有可'+direction+'的目录或配置变更。')
        target = data[direction].pop()
        data[reverse].append({'papers':data['papers'],'config':data['config']})
        data.update(target)
        if not dry_run:save(root,data,action=direction)
        return {'direction':direction,'papers':len(data['papers']),'dry_run':dry_run,
                'scope':'catalog/config only; generated files and API cost are unchanged'}

def select(data, ids=()):
    items = data['papers'] if not ids else [p for p in data['papers'] if p['id'] in ids]
    missing = set(ids)-{p['id'] for p in items}
    if missing:raise ValueError('未知论文：'+', '.join(sorted(missing)))
    if not items:raise ValueError('项目尚无论文。')
    return items
