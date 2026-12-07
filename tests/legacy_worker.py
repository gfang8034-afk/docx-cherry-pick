"""Historical test fixture only. Never imported by the plugin."""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'src'))
from shared.docx_io import inspect, read_doc, digest, W, PART, XML_SPACE
from core.cherry_pick import make_diff, analyze, load_diff, write_json, replacement, anchor
from core.cherry_pick import apply as apply_core
from engine.word_com import word_verify
from engine.control import TaskControl

def apply(diff_path, target, adopt, workspace, target_sha256, control=None):
    verify = word_verify if control is None else lambda *args: word_verify(*args, control=control)
    checkpoint = control.checkpoint if control else lambda *args: None
    return apply_core(diff_path, target, adopt, workspace, target_sha256, verify=verify, checkpoint=checkpoint)


if __name__ == '__main__':
    folder = Path(sys.argv[1])
    request = json.loads((folder/'request.json').read_text('utf8'))
    request.pop('op')
    request['diff_path'] = request.pop('diff')
    request['workspace'] = folder
    write_json(folder/'execution.json', apply(**request))
