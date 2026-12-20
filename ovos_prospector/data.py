"""OVOS Atlas' and OVOS Klondike Mercantile's published data, fetched and kept.

Both are static files on emkay.ai, remade every night (the atlas) and every three
hours (Klondike). They are kept in a cache folder, so asking again costs nothing,
and so the answers still come with no network – then with how old they are.
Nothing is sent anywhere: only these public files are read.
"""
import json
import os
import re
import time
import urllib.error
import urllib.request

ATLAS = "https://emkay.ai/atlas/"
KLONDIKE = "https://emkay.ai/klondike/skills.json"
#: how long a kept file is used before it is fetched again
MAX_AGE = 3 * 3600


def cache_dir():
    base = os.environ.get("XDG_CACHE_HOME") or os.path.join(os.path.expanduser("~"), ".cache")
    return os.path.join(base, "ovos-prospector")


def norm(s):
    return re.sub(r"[-_.]+", "-", str(s or "").lower()).strip("-")


class Data:
    """The published files, by their path under the atlas ("api/repos.json") or the Klondike address.

    offline=True never fetches: what is kept is used however old it is (OVOS' "local only")."""

    def __init__(self, atlas=ATLAS, klondike=KLONDIKE, cache=None, max_age=MAX_AGE, offline=False, timeout=30):
        self.atlas = atlas if atlas.endswith("/") else atlas + "/"
        self.klondike_url = klondike
        self.cache = cache or cache_dir()
        self.max_age = max_age
        self.offline = offline
        self.timeout = timeout
        self.ages = {}            # url -> seconds old, of what was used
        self._mem = {}

    # ------------------------------------------------------------------ fetching and keeping
    def _file(self, url):
        return os.path.join(self.cache, re.sub(r"[^\w.-]+", "_", url.split("://", 1)[-1]))

    def get(self, path_or_url):
        url = path_or_url if "://" in path_or_url else self.atlas + path_or_url
        if url in self._mem:
            return self._mem[url]
        f = self._file(url)
        kept = os.path.exists(f)
        age = time.time() - os.path.getmtime(f) if kept else None
        data = None
        if not self.offline and (not kept or age > self.max_age):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "ovos-prospector"})
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    raw = r.read()
                data = json.loads(raw)
                os.makedirs(self.cache, exist_ok=True)
                tmp = f + ".part"
                with open(tmp, "wb") as out:
                    out.write(raw)
                os.replace(tmp, f)
                age = 0
            except urllib.error.HTTPError as e:
                if e.code == 404 and not kept:
                    self._mem[url] = None
                    return None
            except (OSError, ValueError):
                pass
        if data is None:
            if not kept:
                raise LookupError(f"{url} can't be fetched and isn't kept" + (" (offline)" if self.offline else ""))
            with open(f, encoding="utf-8") as fh:
                data = json.load(fh)
        self.ages[url] = age
        self._mem[url] = data
        return data

    def age(self):
        """How old the oldest file used so far is, in seconds (0 when all were fetched just now)."""
        return max(self.ages.values()) if self.ages else None

    # ------------------------------------------------------------------ the files
    def repos(self):
        return (self.get("api/repos.json") or {}).get("repos") or {}

    def repo(self, name):
        """The atlas' full record of a repo, by its name, owner/name or package; None when unknown."""
        found = self.find(name)
        return self.get(f"api/repos/{found}.json") if found else None

    def find(self, name):
        """A repo's name in the atlas from what someone calls it: ovos-skill-weather, OpenVoiceOS/ovos-skill-weather,
        the package, ovos_skill_weather, "weather" when only one repo ends so."""
        repos = self.repos()
        if name in repos:
            return name
        want = norm(str(name).split("/")[-1])
        for n, r in repos.items():
            if norm(n) == want or norm(r.get("full")) == norm(name) or norm(r.get("package")) == want:
                return n
        ends = [n for n in repos if norm(n).endswith("-" + want)]
        return ends[0] if len(ends) == 1 else None

    def messages(self):
        return (self.get("api/messages.json") or {}).get("messages") or {}

    def channels(self):
        return (self.get("api/channels.json") or {}).get("channels") or {}

    def changes(self):
        return (self.get("api/changes.json") or {}).get("nights") or []

    def sim(self, language="en-US"):
        """sim.json, and the language's own skills (sim-<code>.json; sim.json itself for English)."""
        base = self.get("sim.json")
        code = language_code(language or "en-US", [l["code"] for l in base.get("langs") or []]) or "en-US"
        if code == "en-US":
            return base, base, code
        return base, self.get(f"sim-{code}.json"), code

    def klondike(self):
        data = self.get(self.klondike_url)
        return data.get("skills") if isinstance(data, dict) and "skills" in data else (data or [])


def language_code(want, codes):
    """da, da-dk, da_DK, Danish → da-DK, among the codes there are; None when it isn't one."""
    names = {"danish": "da", "dansk": "da", "english": "en", "german": "de", "deutsch": "de", "swedish": "sv",
             "svenska": "sv", "norwegian": "nb", "norsk": "nb", "french": "fr", "spanish": "es", "italian": "it",
             "dutch": "nl", "portuguese": "pt", "polish": "pl", "finnish": "fi", "catalan": "ca"}
    w = str(want or "").replace("_", "-").lower()
    w = names.get(w, w)
    for c in codes:
        if c.lower() == w:
            return c
    for c in codes:
        if c.split("-")[0].lower() == w.split("-")[0]:
            return c
    return None
