"""JSON process adapter for the independent core and local Word engine."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from shared.docx_io import inspect, read_doc, digest, W, PART, XML_SPACE
from core.cherry_pick import make_diff, analyze, load_diff, write_json, replacement, anchor
from core.cherry_pick import apply as apply_core
from engine.word_com import word_verify
from engine.control import TaskControl

def apply(diff_path, target, adopt, workspace, target_sha256, control=None):
    verify = word_verify if control is None else lambda *args: word_verify(*args, control=control)
    checkpoint = control.checkpoint if control else lambda *args: None
    return apply_core(diff_path, target, adopt, workspace, target_sha256, verify=verify, checkpoint=checkpoint)

def handle(request):
    control = TaskControl(request.get('control'))
    control.checkpoint('starting')
    op = request['op']
    if op in ('diff','apply'):
        workspace = Path(request['workspace']).resolve()
        workspace.mkdir(parents=True, exist_ok=True)
    if op == 'diff':
        return make_diff(request['base'], request['revised'], workspace)
    if op == 'analyze':
        return analyze(request['diff'], request['target'])
    if op == 'inspect':
        doc = inspect(request['target'])
        return {'sha256': digest(Path(request['target'])), 'paragraph_count': len(doc[3])}
    if op == 'apply':
        return apply(request['diff'], request['target'], request['adopt'], workspace, request['target_sha256'], control)
    raise ValueError('UNKNOWN_OPERATION')


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding='utf-8')
    sys.stdin.reconfigure(encoding='utf-8')
    try:
        request = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig')) if len(sys.argv)>1 else json.load(sys.stdin)
        print(json.dumps({'ok': True, 'result': handle(request)}, ensure_ascii=False))
    except Exception as error:
        print(json.dumps({'ok': False, 'error': str(error), 'code': getattr(error, 'code', 'ENGINE_FAILED')}, ensure_ascii=False))
        sys.exit(1)
