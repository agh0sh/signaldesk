import argparse, sys
from .brief import build_brief

def main(argv=None):
    p = argparse.ArgumentParser(prog="signaldesk")
    sub = p.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("brief"); b.add_argument("tickers", nargs="+")
    b.add_argument("--horizon", choices=["short", "long"], default="long")
    s = sub.add_parser("serve"); s.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)
    if args.cmd == "brief":
        for t in args.tickers:
            brief = build_brief(t, args.horizon)
            print(brief.get("markdown") or f"# {t}\n{brief.get('error','')}")
            print("\n---\n")
    elif args.cmd == "serve":
        import uvicorn
        uvicorn.run("signaldesk.api:app", host="127.0.0.1", port=args.port)

if __name__ == "__main__":
    sys.exit(main())
