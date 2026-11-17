"""Command line parsing and presentation. The experiment lives in `orchestrator`."""

import argparse
import json
import os
import sys
from typing import Optional, Sequence

from . import (
    DEPENDS_ON, EXIT_DEPENDS_ON, EXIT_HERMETIC, EXIT_INCONCLUSIVE,
    EXIT_NONDETERMINISTIC, EXIT_RECEIPT_INVALID, EXIT_USAGE,
    HERMETIC, INCONCLUSIVE, NONDETERMINISTIC, __version__,
)
from . import orchestrator, receipt as receipt_mod, report
from .workspace import WorkspaceError

TRACE_SCOPE_NOTE = "opt-in Python open() observation; limited scope"


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="unmachine",
        description=(
            "Diagnose which ambient machine state a command depends on. "
            "A differential diagnostic, not a sandbox."
        ),
        epilog=(
            "Run a command: unmachine -- pytest -q\n"
            "Check a receipt: unmachine --verify receipt.json\n"
            "Options must appear before the -- boundary.\n"
            "Exit codes: 0 no dependency, 1 dependency found, "
            "2 inconclusive/error, 3 nondeterministic, 4 bad receipt."
        ),
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    p.add_argument("--verify", metavar="FILE", help="verify a sealed receipt")
    p.add_argument("--json", action="store_true", dest="json_output",
                   help="print only the JSON receipt to stdout")
    p.add_argument("--out", metavar="FILE", help="write the receipt to a file")
    p.add_argument("--timeout", type=float, default=30.0,
                   help="wall clock seconds per run (default 30)")
    p.add_argument("--max-output-bytes", type=int, default=1024 * 1024,
                   help="captured stdout/stderr budget (default 1048576)")
    p.add_argument("--matrix", choices=("all", "quick"), default="all",
                   help="all nine factors, or a four-factor quick set")
    p.add_argument("--include", action="append", default=[], metavar="ID",
                   help="add a variant id (repeatable)")
    p.add_argument("--exclude", action="append", default=[], metavar="ID",
                   help="remove a variant id (repeatable)")
    p.add_argument("--trace-python", action="store_true",
                   help=TRACE_SCOPE_NOTE)
    p.add_argument("--project-root", default=os.getcwd(), metavar="DIR",
                   help="directory copied into each run (default cwd)")
    p.add_argument("--version", action="version",
                   version="unmachine " + __version__)
    p.add_argument("command", nargs=argparse.REMAINDER,
                   help="command and arguments, preceded by --")
    return p


def _clean_command(raw: Sequence[str]) -> list:
    cmd = list(raw)
    if cmd and cmd[0] == "--":
        cmd.pop(0)
    return cmd


def _exit_code(verdict: str) -> int:
    return {
        HERMETIC: EXIT_HERMETIC,
        DEPENDS_ON: EXIT_DEPENDS_ON,
        NONDETERMINISTIC: EXIT_NONDETERMINISTIC,
        INCONCLUSIVE: EXIT_INCONCLUSIVE,
    }.get(verdict, EXIT_INCONCLUSIVE)


def main(argv: Optional[Sequence[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.verify:
        ok, msg = receipt_mod.verify_file(args.verify)
        sys.stdout.write(msg + "\n")
        return 0 if ok else EXIT_RECEIPT_INVALID

    command = _clean_command(args.command)
    if not command:
        parser.print_usage(sys.stderr)
        sys.stderr.write("unmachine: a command is required after --\n")
        return EXIT_USAGE

    session = None
    try:
        request = orchestrator.Request(
            command=command,
            project_root=args.project_root,
            matrix=args.matrix,
            include=tuple(args.include),
            exclude=tuple(args.exclude),
            timeout=args.timeout,
            max_output_bytes=args.max_output_bytes,
            trace_python=bool(args.trace_python),
        )
        session = orchestrator.Session(request)
        body = session.run()
    except (WorkspaceError, ValueError, OSError) as exc:
        sys.stderr.write("unmachine: %s\n" % exc)
        return EXIT_INCONCLUSIVE
    finally:
        if session is not None:
            for err in session.cleanup_errors:
                sys.stderr.write("unmachine: cleanup failed: " + err + "\n")

    try:
        if args.out:
            receipt_mod.safe_write(args.out, body)
            ok, msg = receipt_mod.verify_file(args.out)
            if not ok:
                raise OSError("written receipt failed self-check: " + msg)
    except (WorkspaceError, ValueError, OSError) as exc:
        sys.stderr.write("unmachine: %s\n" % exc)
        return EXIT_INCONCLUSIVE

    if args.json_output:
        sys.stdout.write(json.dumps(body, sort_keys=True, indent=2) + "\n")
    else:
        sys.stdout.write(report.render(body) + "\n")
        if args.out:
            sys.stdout.write("receipt written to " + args.out + "\n")
    return _exit_code(body["analysis"]["verdict"])
