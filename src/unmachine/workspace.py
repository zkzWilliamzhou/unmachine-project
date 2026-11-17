"""Private per-run workspaces and compact side-effect snapshots.

Never follows a symlink while copying. Never records file content or symlink
targets. Never deletes anything outside directories this class created.
"""

import hashlib
import os
import shutil
import stat
import subprocess
import tempfile
from dataclasses import dataclass
from typing import Dict, List, Optional, Set, Tuple

from .model import Limits, SideEffect

SKIP_DIRS = frozenset({".git", ".hg", ".svn"})
EXCLUDE_TOP = frozenset({"io", "home", "tmp", "trace"})
_HASH_CAP = 1024 * 1024


class WorkspaceError(Exception):
    pass


@dataclass(frozen=True)
class RunPaths:
    run_root: str
    work: str
    home: str
    tmp: str
    io: str


def _small_hash(path: str) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        left = _HASH_CAP
        while left > 0:
            chunk = fh.read(min(65536, left))
            if not chunk:
                break
            h.update(chunk)
            left -= len(chunk)
    return h.hexdigest()


class Workspace:
    """Owns a set of temporary run roots. `close()` must be called."""

    def __init__(self, source_root: str, limits: Limits):
        self.source = os.path.realpath(os.path.abspath(source_root))
        if not os.path.isdir(self.source):
            raise WorkspaceError("project root is not a directory: " + source_root)
        self.limits = limits
        self._roots: List[str] = []
        self.warnings: List[str] = []
        self._entries, self.symlink_escapes = self._scan()

    # ---------- source inspection ----------

    def _scan(self) -> Tuple[List[Tuple[str, str, int]], List[str]]:
        entries: List[Tuple[str, str, int]] = []
        escapes: List[str] = []
        files = 0
        total = 0
        stack: List[Tuple[str, str, int]] = [(self.source, "", 0)]
        while stack:
            absdir, reldir, depth = stack.pop()
            if depth > self.limits.max_depth:
                raise WorkspaceError("project tree exceeds max_depth=%d" %
                                     self.limits.max_depth)
            with os.scandir(absdir) as it:
                for item in it:
                    rel = os.path.join(reldir, item.name) if reldir else item.name
                    st = item.stat(follow_symlinks=False)
                    mode = st.st_mode
                    if stat.S_ISDIR(mode):
                        if item.name in SKIP_DIRS:
                            continue
                        entries.append((rel, "dir", 0))
                        stack.append((item.path, rel, depth + 1))
                    elif stat.S_ISLNK(mode):
                        entries.append((rel, "symlink", 0))
                        target = os.readlink(item.path)
                        resolved = os.path.realpath(os.path.join(absdir, target))
                        if not (resolved == self.source or
                                resolved.startswith(self.source + os.sep)):
                            escapes.append(rel)
                    elif stat.S_ISREG(mode):
                        files += 1
                        total += st.st_size
                        if files > self.limits.max_files:
                            raise WorkspaceError("project exceeds max_files=%d" %
                                                 self.limits.max_files)
                        if total > self.limits.max_total_bytes:
                            raise WorkspaceError("project exceeds max_total_bytes=%d" %
                                                 self.limits.max_total_bytes)
                        entries.append((rel, "file", st.st_size))
                    else:
                        entries.append((rel, "special", 0))
                        self.warnings.append(
                            "special file skipped during copy: " + rel)
        if escapes:
            self.warnings.append(
                "%d symlink(s) resolve outside the project root; they are copied "
                "as links and never followed" % len(escapes))
        return entries, escapes

    def tracked_paths(self) -> Optional[Set[str]]:
        """Return git-tracked relative paths, or None when git is unavailable."""
        try:
            proc = subprocess.run(
                ["git", "-C", self.source, "ls-files", "-z"],
                stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                timeout=10, shell=False, check=False,
            )
        except (OSError, subprocess.SubprocessError):
            return None
        if proc.returncode != 0:
            return None
        out: Set[str] = set()
        for raw in proc.stdout.split(b"\x00"):
            if not raw:
                continue
            rel = raw.decode("utf-8", "replace")
            rel = os.path.normpath(rel)
            if rel.startswith("..") or os.path.isabs(rel):
                continue
            out.add(rel)
        return out or None

    # ---------- per-run workspaces ----------

    def make_run(self, mode: str, tracked: Optional[Set[str]]) -> RunPaths:
        if mode == "tracked" and tracked is None:
            raise WorkspaceError("tracked_only requires a readable git index")
        root = tempfile.mkdtemp(prefix="unmachine-run-")
        self._roots.append(root)
        work = os.path.join(root, "work")
        home = os.path.join(root, "home")
        tmp = os.path.join(root, "tmp")
        io = os.path.join(root, "io")
        for path in (work, home, tmp, io):
            os.mkdir(path)
        self._copy(work, mode, tracked)
        return RunPaths(root, work, home, tmp, io)

    def _copy(self, dst: str, mode: str, tracked: Optional[Set[str]]) -> None:
        for rel, kind, _size in self._entries:
            if mode == "tracked" and tracked is not None and rel not in tracked:
                continue
            src = os.path.join(self.source, rel)
            target = os.path.join(dst, rel)
            parent = os.path.dirname(target)
            if parent and not os.path.isdir(parent):
                os.makedirs(parent, exist_ok=True)
            if kind == "dir":
                os.makedirs(target, exist_ok=True)
            elif kind == "symlink":
                os.symlink(os.readlink(src), target)
            elif kind == "file":
                shutil.copy2(src, target)
            # "special" and untracked entries are deliberately not copied.

    # ---------- snapshots ----------

    def snapshot(self, root: str) -> Dict[str, dict]:
        """Compact tree state. No content, no symlink targets, no host paths."""
        found: Dict[str, dict] = {}
        stack: List[Tuple[str, str, int]] = [(root, "", 0)]
        while stack:
            absdir, reldir, depth = stack.pop()
            if depth > self.limits.max_depth:
                self.warnings.append("snapshot depth limit reached")
                continue
            with os.scandir(absdir) as it:
                for item in it:
                    if not reldir and item.name in EXCLUDE_TOP:
                        continue
                    rel = os.path.join(reldir, item.name) if reldir else item.name
                    st = item.stat(follow_symlinks=False)
                    mode = st.st_mode
                    if stat.S_ISDIR(mode):
                        found[rel] = {"kind": "dir", "size": 0, "h": "",
                                      "escapes": False}
                        stack.append((item.path, rel, depth + 1))
                    elif stat.S_ISLNK(mode):
                        target = os.readlink(item.path)
                        resolved = os.path.realpath(os.path.join(absdir, target))
                        escapes = not (resolved == root or
                                       resolved.startswith(root + os.sep))
                        found[rel] = {"kind": "symlink", "size": 0, "h": "",
                                      "escapes": escapes}
                    elif stat.S_ISREG(mode):
                        found[rel] = {"kind": "file", "size": st.st_size,
                                      "h": _small_hash(item.path),
                                      "escapes": False}
                    else:
                        found[rel] = {"kind": "special", "size": 0, "h": "",
                                      "escapes": False}
        return found

    @staticmethod
    def diff(before: Dict[str, dict], after: Dict[str, dict]) -> List[SideEffect]:
        out: List[SideEffect] = []
        for rel in sorted(set(before) | set(after)):
            b, a = before.get(rel), after.get(rel)
            if b is None:
                out.append(SideEffect(rel, "added", None, a["size"],
                                      a["escapes"]))
            elif a is None:
                out.append(SideEffect(rel, "removed", b["size"], None,
                                      b["escapes"]))
            elif b != a:
                kind = "modified"
                if "symlink" in (b["kind"], a["kind"]):
                    kind = "symlink_change"
                out.append(SideEffect(rel, kind, b["size"], a["size"],
                                      a["escapes"] or b["escapes"]))
        return out

    # ---------- cleanup ----------

    def close(self) -> List[str]:
        errors: List[str] = []
        for root in self._roots:
            try:
                shutil.rmtree(root)
            except OSError as exc:
                errors.append("%s: %s" % (root, exc))
        self._roots = []
        return errors
