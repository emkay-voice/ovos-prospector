"""python -m ovos_prospector "hvad er klokken" --language da-DK – a question from the command line, as JSON."""
import argparse
import json

from .prospector import Prospector


def main():
    ap = argparse.ArgumentParser(prog="python -m ovos_prospector")
    ap.add_argument("what", choices=["search", "repo", "message", "impact", "changes", "channels", "follow", "installed"])
    ap.add_argument("text", nargs="?", default="")
    ap.add_argument("--language", default="en-US")
    ap.add_argument("--channel", default="testing")
    ap.add_argument("--compare", default="")
    ap.add_argument("--offline", action="store_true")
    a = ap.parse_args()
    p = Prospector(offline=a.offline)
    if a.what == "follow":
        out = p.follow(a.text, a.language, a.channel, a.compare or None)
    elif a.what in ("changes", "channels"):
        out = getattr(p, a.what)(a.text or None)
    elif a.what == "installed":
        out = p.installed()
    else:
        out = getattr(p, a.what)(a.text)
    print(json.dumps(out, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    main()
