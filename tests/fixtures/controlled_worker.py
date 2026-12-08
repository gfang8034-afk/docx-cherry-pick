"""Disposable protocol fixture; never starts Microsoft Word."""
import json
import sys
import time
import os
import subprocess
from pathlib import Path

request = json.load(sys.stdin)
mode = request.get('mode', 'ok')
if mode == 'missing_dependency':
    raise ModuleNotFoundError("No module named 'lxml'")
if mode == 'jobhang':
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]/'src'))
    from engine.control import TaskControl
    import win32api
    import win32con
    import win32job
    control = TaskControl(request['control'])
    # Own disposable Python child, never Word or any existing process.
    job = win32job.CreateJobObject(None, '')
    limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
    limits['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
    win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
    child = subprocess.Popen([sys.executable, '-c', 'import time; time.sleep(60)'], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    process = win32api.OpenProcess(win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE, False, child.pid)
    win32job.AssignProcessToJobObject(job, process)
    control.emit('word_owned', pid=child.pid, worker_pid=os.getpid())
    time.sleep(60)
print(json.dumps({'event': 'progress', 'phase': 'fixture_ready'}), flush=True)
if mode == 'hang':
    time.sleep(60)
elif mode == 'late':
    while not Path(request['control']['cancelFile']).exists():
        time.sleep(.01)
elif mode == 'bad':
    sys.stdout.write('invalid-json')
    sys.stdout.flush()
    sys.exit(0)
print(json.dumps({'ok': True, 'result': {'fixture': True}}), flush=True)
