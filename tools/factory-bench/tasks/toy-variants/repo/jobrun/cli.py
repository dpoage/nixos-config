"""Command line: `python -m jobrun {show,count,replay,summary} FILE`.

Exit status: 0 success, 1 the log cannot be read or is invalid, 2 usage or a bad
JOBRUN_FORMAT. `show` reads JOBRUN_FORMAT only when --format is absent.
"""

import argparse
import os
import sys

from . import config, metrics, replay, store, summary, timeline
from .events import KINDS

EXIT_OK, EXIT_FILE, EXIT_USAGE = 0, 1, 2


def build_parser() -> argparse.ArgumentParser:
    epilog = "\n".join([
        "environment:",
        "  JOBRUN_FORMAT  default format of show: label (unset or empty) or json",
        "  kinds: " + ", ".join(KINDS),
    ])
    parser = argparse.ArgumentParser(
        prog="jobrun",
        description="Inspect a job event log.",
        epilog=epilog,
        formatter_class=argparse.RawDescriptionHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    show = sub.add_parser("show", help="print events in display order")
    show.add_argument("path")
    show.add_argument("--format", choices=config.FORMATS, default=None)
    count = sub.add_parser("count", help="count events by kind")
    count.add_argument("path")
    state = sub.add_parser("replay", help="print the state of each job")
    state.add_argument("path")
    summ = sub.add_parser("summary", help="one row per job")
    summ.add_argument("path")
    return parser


def main(argv=None, environ=None) -> int:
    try:
        args = build_parser().parse_args(argv)
    except SystemExit as exc:
        return exc.code if isinstance(exc.code, int) else EXIT_OK
    environ = os.environ if environ is None else environ
    try:
        if args.command == "show":
            fmt = args.format or config.output_format(environ)
            for line in timeline.lines(store.load(args.path), fmt):
                print(line)
        elif args.command == "count":
            for kind, n in metrics.counts(store.load(args.path)).items():
                print(f"{kind}: {n}")
        elif args.command == "summary":
            print(summary.text(store.load(args.path)))
        else:
            for job, state in replay.fold(store.load(args.path)).items():
                print(f"{job}: {state}")
    except config.SettingError as exc:
        print(f"jobrun: {exc}", file=sys.stderr)
        return EXIT_USAGE
    except store.FileError as exc:
        print(f"jobrun: {exc}", file=sys.stderr)
        return EXIT_FILE
    return EXIT_OK
