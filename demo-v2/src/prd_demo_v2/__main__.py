"""CLI: ``prd-demo-v2 init | serve | make-fixtures``."""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .config import DEFAULT_PORT, DEMO_ROOT, HOST, load_settings, save_settings


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="prd-demo-v2", description="Personal Research Dossier demo V2")
    sub = ap.add_subparsers(dest="cmd", required=True)
    i = sub.add_parser("init", help="create a pack folder (optionally from the demo seed)")
    i.add_argument("path")
    i.add_argument("--seed", action="store_true", help="copy the shipped demo seed pack (4 library papers)")
    i.add_argument("--title", default="My research dossier")
    s = sub.add_parser("serve", help="start the local agent + UI on 127.0.0.1")
    s.add_argument("--pack", help="open this pack folder (remembered in ~/.config/prd-demo-v2/config.yaml)")
    s.add_argument("--port", type=int, default=None)
    s.add_argument("--offline", action="store_true", help="never call a model (deterministic extractive)")
    f = sub.add_parser("make-fixtures", help="(re)generate demo PDFs into demo-v2/fixtures/pdfs")
    f.add_argument("--out", default=str(DEMO_ROOT / "fixtures" / "pdfs"))
    a = ap.parse_args(argv)

    if a.cmd == "init":
        from .pack import PackError, init_pack
        try:
            root = init_pack(Path(a.path), seed=a.seed, title=a.title)
        except PackError as e:
            print(f"error: {e}", file=sys.stderr)
            return 2
        st = load_settings()
        st.pack_path = str(root)
        save_settings(st)
        print(f"Pack ready at {root}{' (demo seed loaded)' if a.seed else ''}")
        return 0
    if a.cmd == "make-fixtures":
        from .fixtures import make_fixtures
        for p in make_fixtures(Path(a.out)):
            print(p)
        return 0
    if a.cmd == "serve":
        import uvicorn

        from .api import create_app
        st = load_settings()
        if a.pack:
            st.pack_path = str(Path(a.pack).expanduser().resolve())
        if a.port:
            st.port = a.port
        save_settings(st)
        if a.offline:  # this run only; not written to config
            st.model_provider = "offline"
        port = st.port or DEFAULT_PORT
        print(f"prd-demo-v2: open http://{HOST}:{port}  (pack: {st.pack_path or 'not chosen yet'})")
        uvicorn.run(create_app(st), host=HOST, port=port, log_level="info")
        return 0
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
