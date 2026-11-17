"""Optional Python-level read observation.

Scope is deliberately narrow: it sees `open()` audit events raised by the Python
interpreter that loaded this sitecustomize. It does not see subprocesses, C
extensions, the interpreter's own startup reads, or foreign runtimes. If the hook
did not activate, the receipt says so.
"""

import json
import os
from typing import Dict, List, Tuple

_SITECUSTOMIZE = r'''
import json as _json
import os as _os
import sys as _sys

_events = _os.environ.get("UNMACHINE_TRACE_EVENTS", "")
_root = _os.environ.get("UNMACHINE_WORKSPACE", "")
_busy = [False]


def _record(obj):
    if not _events or _busy[0]:
        return
    _busy[0] = True
    try:
        with open(_events, "a", encoding="utf-8") as _fh:
            _fh.write(_json.dumps(obj, ensure_ascii=True) + "\n")
    except Exception:
        pass
    finally:
        _busy[0] = False


def _hook(event, args):
    if event != "open" or not _events:
        return
    try:
        path = _os.fspath(args[0])
    except Exception:
        return
    if not isinstance(path, (str, bytes)):
        return
    if isinstance(path, bytes):
        try:
            path = path.decode("utf-8", "replace")
        except Exception:
            return
    absolute = _os.path.abspath(path)
    if absolute == _os.path.abspath(_events):
        return
    if _root and (absolute == _root or absolute.startswith(_root + _os.sep)):
        return
    _record({"event": "outside_read", "path": path})


_record({"activated": True, "pid": _os.getpid()})
_sys.addaudithook(_hook)
'''


def prepare(root_dir: str, work_dir: str) -> Tuple[Dict[str, str], str]:
    """Write sitecustomize.py and return (env_patch, events_path)."""
    trace_dir = os.path.join(root_dir, "trace")
    os.makedirs(trace_dir, exist_ok=True)
    events = os.path.join(trace_dir, "events.jsonl")
    with open(os.path.join(trace_dir, "sitecustomize.py"), "w",
              encoding="utf-8") as fh:
        fh.write(_SITECUSTOMIZE)
    patch = {"UNMACHINE_TRACE_EVENTS": events,
             "UNMACHINE_WORKSPACE": work_dir}
    existing = os.environ.get("PYTHONPATH", "")
    patch["PYTHONPATH"] = trace_dir + (os.pathsep + existing if existing else "")
    return patch, events


def read_events(events_path: str, max_events: int = 200,
                work_dir: str = "") -> Tuple[List[dict], bool]:
    """Return (outside_read_events, hook_activated). Paths are redacted."""
    if not os.path.exists(events_path):
        return [], False
    activated = False
    kept: List[dict] = []
    with open(events_path, "r", encoding="utf-8", errors="replace") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except ValueError:
                continue
            if obj.get("activated"):
                activated = True
                continue
            if len(kept) >= max_events:
                continue
            path = str(obj.get("path", ""))
            home = os.path.expanduser("~")
            if home and home != "~":
                path = path.replace(home, "~")
            kept.append({"event": "outside_read", "path": path[:500]})
    return kept, activated
