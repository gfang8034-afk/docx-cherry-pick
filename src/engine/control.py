"""Worker-local cancellation checkpoints and parent process lifetime guard."""
import json
import os
import sys
import threading
import time
from pathlib import Path


class TaskStopped(RuntimeError):
    code = 'CANCELLED'


class TaskControl:
    def __init__(self, config=None):
        self.config = config or {}
        self.phase = None
        parent = self.config.get('parentPid')
        if parent:
            self.watch_parent(int(parent))

    def emit(self, phase, **info):
        if self.config.get('progress'):
            print(json.dumps({'event': 'progress', 'phase': phase, **info}), flush=True)

    def checkpoint(self, phase=None, **info):
        cancel = self.config.get('cancelFile')
        if cancel and Path(cancel).exists():
            raise TaskStopped('CANCELLED: 任务已取消')
        if phase and (phase != self.phase or info):
            self.phase = phase
            self.emit(phase, **info)

    @staticmethod
    def watch_parent(pid):
        if os.name == 'nt':
            import ctypes
            from ctypes import wintypes
            kernel = ctypes.WinDLL('kernel32', use_last_error=True)
            kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
            kernel.OpenProcess.restype = wintypes.HANDLE
            kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
            kernel.CloseHandle.argtypes = [wintypes.HANDLE]
            handle = kernel.OpenProcess(0x100000, False, pid)  # SYNCHRONIZE only
            if not handle:
                raise RuntimeError('PARENT_UNAVAILABLE: 无法确认调用进程')
            def watch():
                kernel.WaitForSingleObject(handle, 0xFFFFFFFF)
                kernel.CloseHandle(handle)
                # Dropping this process closes its owned Word Job Object handle.
                os._exit(3)
        else:
            def watch():
                while os.getppid() == pid:
                    time.sleep(.25)
                os._exit(3)
        threading.Thread(target=watch, daemon=True).start()
