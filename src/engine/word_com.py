"""Microsoft Word COM adapter; all Word lifecycle calls live here."""
import time
from shared.docx_io import inspect

def with_word(action, control=None):
    """Call action only after establishing exclusive process ownership."""
    import pythoncom
    import pywintypes
    from win32com.client import DispatchEx
    import win32api
    import win32con
    import win32job
    import win32process
    from engine.control import TaskControl

    control = control or TaskControl()

    def retry(fn):
        for attempt in range(20):
            control.checkpoint()
            try:
                return fn()
            except pywintypes.com_error as error:
                if error.hresult not in (-2147418111, -2147417846) or attempt == 19:
                    raise
                pythoncom.PumpWaitingMessages()
                time.sleep(.2)

    pythoncom.CoInitialize()
    word = None
    owned = False
    job = process = None
    probe = None
    existing_pids = set(win32process.EnumProcesses())
    try:
        control.checkpoint('word_starting')
        word = retry(lambda: DispatchEx('Word.Application'))
        # Word exposes Hwnd on Window, not Application. A fresh instance may
        # have no windows, so create only an empty ownership probe document.
        if word.Windows.Count:
            window = word.Windows.Item(1)
        else:
            probe = retry(lambda: word.Documents.Add())
            window = probe.Windows.Item(1)
        _, pid = win32process.GetWindowThreadProcessId(window.Hwnd)
        if pid in existing_pids:
            # Do not close or reconfigure a process that might belong to the user.
            if probe is not None:
                probe.Close(0)
                probe = None
            word = None
            raise RuntimeError('WORD_OWNERSHIP: Word未创建独立进程，已停止以保护用户窗口')
        owned = True
        process = win32api.OpenProcess(win32con.PROCESS_SET_QUOTA | win32con.PROCESS_TERMINATE | win32con.PROCESS_QUERY_INFORMATION, False, pid)
        job = win32job.CreateJobObject(None, '')
        limits = win32job.QueryInformationJobObject(job, win32job.JobObjectExtendedLimitInformation)
        limits['BasicLimitInformation']['LimitFlags'] |= win32job.JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE
        win32job.SetInformationJobObject(job, win32job.JobObjectExtendedLimitInformation, limits)
        win32job.AssignProcessToJobObject(job, process)
        control.emit('word_owned', pid=pid)
        control.checkpoint()
        if probe is not None:
            probe.Close(0)
            probe = None
        word.Visible = False
        word.DisplayAlerts = 0
        word.AutomationSecurity = 3
        return action(word, retry, control)
    finally:
        try:
            if word is not None and owned:
                # Cleanup must run even after cancellation; no cancellation checkpoints here.
                word.Quit(0)
        finally:
            if job is not None:
                job.Close()
            if process is not None:
                process.Close()
            if owned:
                control.emit('word_released')
            pythoncom.CoUninitialize()




def word_verify(original, candidate, folder, control=None):
    """Historical candidate smoke tests only."""
    def verify(word, retry, control):
        left = retry(lambda: word.Documents.Open(str(original), ReadOnly=True, AddToRecentFiles=False))
        right = retry(lambda: word.Documents.Open(str(candidate), ReadOnly=True, AddToRecentFiles=False))
        control.checkpoint('comparing')
        compared = retry(lambda: word.CompareDocuments(left, right, 2, 0, True))
        count = retry(lambda: compared.Revisions.Count)
        retry(lambda: compared.AcceptAllRevisions())
        control.checkpoint('verifying')
        if retry(lambda: compared.Revisions.Count) != 0:
            raise ValueError('VERIFY_FAILED: 残留修订')
        proof = folder/'word-verified.docx'
        retry(lambda: compared.SaveAs2(str(proof), 16))
        if inspect(proof)[3] != inspect(candidate)[3]:
            raise ValueError('VERIFY_FAILED: Word接受修订后文字与候选不符')
        # Render the exact candidate that will be published, not the normalized proof.
        control.checkpoint('rendering')
        retry(lambda: right.ExportAsFixedFormat(str(folder/'preview.pdf'), 17))
        return {'word_version': word.Version, 'accepted_revision_count': count}
    return with_word(verify, control)
