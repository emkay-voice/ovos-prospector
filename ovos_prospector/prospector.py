"""The questions ovos-prospector answers – the same for the MCP server and for a skill.

Each answer is a plain dict (JSON-ready) and carries "data_age_hours": how old the atlas' and Klondike's
files it is made from are.
"""
import re
from collections import defaultdict

from .data import Data, norm
from .follow import Follower
from .versions import inside, vkey


def _hours(sec):
    return None if sec is None else round(sec / 3600, 1)


class Prospector:
    def __init__(self, data=None, **kw):
        self.data = data or Data(**kw)
        self._followers = {}

    def _done(self, answer):
        if isinstance(answer, dict):
            answer["data_age_hours"] = _hours(self.data.age())
        return answer

    # ---------------------------------------------------------------- finding things
    def search(self, query, kind=None, limit=10):
        """Skills, plugins and libraries for a few words ("fairy tales", "weather", "home assistant"), from the
        atlas and Klondike together, best first."""
        q = [w for w in re.split(r"\W+", str(query).lower()) if w]
        repos = self.data.repos()
        klon = {}
        try:
            for x in self.data.klondike():
                src = (x.get("source") or "").rstrip("/").split("github.com/")[-1].lower()
                if src:
                    klon[src] = x
        except LookupError:
            pass
        found = {}

        def score(texts):
            t = " ".join(str(x or "") for x in texts).lower()
            return sum((3 if re.search(r"\b" + re.escape(w) + r"\b", t) else 1 if w in t else 0) for w in q)

        for name, r in repos.items():
            k = klon.get((r.get("full") or "").lower()) or {}
            if kind and kind.lower() not in (r.get("kind") or "").lower():
                continue
            s = score([name, r.get("summary"), r.get("package"), k.get("description"), " ".join(k.get("tags") or []),
                       k.get("category")]) + score([name]) * 2
            if s:
                found[r["full"].lower()] = (s, {"name": name, "full": r["full"], "kind": r.get("kind"),
                                                "summary": r.get("summary") or k.get("description") or "",
                                                "version": r.get("version"), "pypi": r.get("pypi"),
                                                "channels": r.get("channels"), "to_fix": r.get("to_fix"),
                                                "stars": k.get("stars"), "tier": k.get("tier")})
        for full, k in klon.items():
            if full in found or (kind and kind.lower() not in (k.get("component_type") or "").lower()):
                continue
            s = score([k.get("name"), k.get("description"), " ".join(k.get("tags") or []), k.get("category")])
            if s:
                found[full] = (s, {"name": k.get("name"), "full": k.get("source", "").split("github.com/")[-1],
                                   "kind": k.get("component_type"), "summary": k.get("description") or "",
                                   "version": k.get("pypi_latest") or k.get("pypi_version"),
                                   "pypi": "ok" if k.get("on_pypi") else "missing", "stars": k.get("stars"),
                                   "tier": k.get("tier"), "in_atlas": False})
        hits = [x for _, x in sorted(found.values(), key=lambda x: (-x[0], -(x[1].get("stars") or 0)))][:limit]
        return self._done({"query": query, "found": len(found), "results": hits})

    def repo(self, name):
        """All the atlas knows about one repo: what it is, PyPI, each OVOS channel, health, old names, messages,
        dependencies, intents, shared sentences, settings, recent changes."""
        r = self.data.repo(name)
        if not r:
            return self._done({"error": f"no repo called {name!r} in the atlas", "try": self.search(name, limit=5)["results"]})
        return self._done(dict(r))

    def message(self, name):
        """Who sends and who hears a bus message, what it is for, its other name and its spec."""
        msgs = self.data.messages()
        if name in msgs:
            return self._done({"message": name, **msgs[name]})
        near = sorted(m for m in msgs if name.lower() in m.lower())[:20]
        return self._done({"error": f"no message called {name!r}", "near": near})

    def impact(self, name):
        """What a change to a repo can reach: the repos built on it, directly and through others."""
        found = self.data.find(name)
        if not found:
            return self._done({"error": f"no repo called {name!r} in the atlas"})
        by = defaultdict(set)
        for n, r in self.data.repos().items():
            for d in r.get("built_on") or []:
                by[d].add(n)
        direct = sorted(by.get(found, ()))
        seen, todo = set(), list(direct)
        while todo:
            x = todo.pop()
            if x not in seen and x != found:
                seen.add(x)
                todo += list(by.get(x, ()))
        r = self.data.repo(found) or {}
        return self._done({"repo": found, "used_by": direct, "through_others": sorted(seen - set(direct)),
                           "messages_it_sends": len(r.get("sends") or []), "messages_it_hears": len(r.get("hears") or [])})

    def changes(self, name=None, nights=7):
        """What changed in the last nights – everywhere, or in one repo."""
        want = self.data.find(name) if name else None
        if name and not want:
            return self._done({"error": f"no repo called {name!r} in the atlas"})
        out = []
        for night in self.data.changes()[:max(1, int(nights))]:
            cs = [c for c in night.get("changes") or [] if not want or c.get("name") == want]
            if cs or not want:
                out.append({"date": night["date"], "changes": cs})
        return self._done({"repo": want, "nights": out})

    def channels(self, name=None):
        """OpenVoiceOS' channels (stable, testing, alpha): their pipelines, or how one repo stands on each."""
        if name:
            r = self.data.repo(name)
            if not r:
                return self._done({"error": f"no repo called {name!r} in the atlas"})
            return self._done({"repo": r["name"], "version": r.get("version"), "pypi": r.get("pypi"),
                               "channels": r.get("channels")})
        return self._done({c: {"pipeline": v.get("pipeline"), "packages": len(v.get("pins") or {})}
                           for c, v in self.data.channels().items()})

    # ---------------------------------------------------------------- following a sentence
    def follower(self, language="en-US"):
        sim, lang, code = self.data.sim(language)
        if code not in self._followers:
            self._followers[code] = Follower(sim, lang, code)
        return self._followers[code]

    def follow(self, sentence, language="en-US", channel="testing", compare=None):
        """Which pipeline stage and skill would take a sentence, in its language, on an OVOS channel – a simulation
        from the atlas' data, not a running OVOS. compare: a second channel, side by side."""
        f = self.follower(language)
        a = f.follow(sentence, channel)
        a["simulation"] = True
        a["map"] = f"{self.data.atlas}#say={_q(sentence)}" + (f"&lang={f.code}" if f.code != "en-US" else "")
        cover = [l for l in self.data.sim()[0].get("langs") or [] if l["code"] == f.code]
        if cover and cover[0]["cover"] < 0.6:
            a["note"] = (f"{f.code} has {round(cover[0]['cover'] * 100)}% as many intents as English, so more sentences "
                         "end with common query or the fallback")
        if compare:
            b = f.follow(sentence, compare)
            a["compared"] = {"channel": b["channel"], "order": b["order"], "taken_by": b["taken_by"], "skill": b["skill"],
                             "same": (a["skill"] or {}).get("skill") == (b["skill"] or {}).get("skill") and a["kind"] == b["kind"]}
        return self._done(a)

    # ---------------------------------------------------------------- this machine
    def installed(self, packages=None):
        """The OVOS packages installed here, and which OpenVoiceOS channel each version belongs to – "you run alpha
        versions of ovos-core and ovos-audio, the rest is stable". Only on the machine it runs on."""
        from importlib import metadata
        chans = self.data.channels()
        pins = {c: {norm(k): v for k, v in (info.get("pins") or {}).items()} for c, info in chans.items()}
        names = set()
        for p in pins.values():
            names |= set(p)
        have = {}
        for dist in metadata.distributions():
            n = norm(dist.metadata.get("Name"))
            if n in names or (packages and n in {norm(x) for x in packages}):
                have[n] = dist.version
        rows, per = [], defaultdict(list)
        for n, v in sorted(have.items()):
            fits = [c for c in pins if n in pins[c] and inside(v, pins[c][n])]
            # the most careful channel it fits; outside every range → newer or older than them all
            label = next((c for c in ("stable", "testing", "alpha") if c in fits), None)
            if not label:
                ranges = [pins[c][n] for c in pins if n in pins[c]]
                lows = [vkey(m.group(1)) for r in ranges for m in [re.search(r">=?\s*([\w.]+)", r)] if m]
                label = "older than every channel" if lows and vkey(v) and vkey(v) < min(x for x in lows if x) else "newer than every channel"
            rows.append({"package": n, "version": v, "channel": label, "fits": fits})
            per[label].append(n)
        most = max(per, key=lambda k: len(per[k])) if per else None
        return self._done({"packages": rows, "by_channel": {k: sorted(v) for k, v in per.items()}, "mostly": most,
                           "says": _channel_words(per, most)})

    def would_break(self, name):
        """What removing a package or skill here would break: the installed packages built on it."""
        from importlib import metadata
        installed = {norm(d.metadata.get("Name")) for d in metadata.distributions()}
        found = self.data.find(name)
        if not found:
            return self._done({"error": f"no repo called {name!r} in the atlas"})
        users = self.impact(found)
        repos = self.data.repos()
        here = [u for u in users["used_by"] + users["through_others"]
                if norm((repos.get(u) or {}).get("package")) in installed]
        return self._done({"repo": found, "installed_here_built_on_it": sorted(here)})


def _q(s):
    from urllib.parse import quote
    return quote(s)


def _channel_words(per, most):
    if not most:
        return "No OpenVoiceOS packages found here."
    others = {k: v for k, v in per.items() if k != most}
    if not others:
        return f"Everything here is {most}."
    bits = [f"{', '.join(v[:4])}{' …' if len(v) > 4 else ''} {'is' if len(v) == 1 else 'are'} {k}" for k, v in sorted(others.items())]
    return f"Mostly {most}; " + "; ".join(bits) + "."
