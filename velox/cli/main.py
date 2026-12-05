"""Velox CLI (`velox version`, `velox new`, `velox info`)."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .. import __version__


def cmd_new(name: str) -> int:
    root = Path(name)
    root.mkdir(parents=True, exist_ok=True)
    starter = (
        'from velox import Velox, jsonify\n\n'
        'app = Velox(__name__, debug=True)\n\n'
        '@app.get("/")\n'
        'def index():\n'
        '    return jsonify({"framework": "Velox", "status": "running"})\n\n'
        'if __name__ == "__main__":\n'
        '    app.run(port=8000)\n'
    )
    (root / "app.py").write_text(starter, encoding="utf-8")
    print(f"Created Velox starter project at ./{name}/app.py")
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="velox", description="Velox unified Python web framework CLI")
    sub = parser.add_subparsers(dest="command")
    sub.add_parser("version", help="Print Velox version")
    sub.add_parser("info", help="List all 18 unified Velox subsystems")
    p_new = sub.add_parser("new", help="Scaffold a new Velox project")
    p_new.add_argument("name", help="Target project directory name")

    args = parser.parse_args(argv)
    if args.command == "version":
        print(f"Velox v{__version__}")
        return 0
    if args.command == "info":
        print(
            f"Velox v{__version__} — 18 unified subsystems: core, http, templates, security, "
            "auth, db, api, realtime, forms, admin, i18n, assets, cache, session, mail, tasks, debug, cli"
        )
        return 0
    if args.command == "new":
        return cmd_new(args.name)
    parser.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
