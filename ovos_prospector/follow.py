"""Following a sentence through OpenVoiceOS, as OVOS Atlas' map does it – the same simulation, in Python.

A simulation from the atlas' data, not a running OVOS: each channel's pipeline order, and a word match
between the sentence and every sentence the skills' own .intent templates unfold to, in its language.
OVOS' real matchers (padatious, adapt) decide differently in the details; a real OVOS never has every
skill installed. What it tells is which skill's sentences are most like yours, and the way there.
"""
import random as _random
import re

EN_LIGHT = set("the a an is it to of me my please for in on do you i can could would will hey mycroft tell now".split())
#: the word match a pipeline stage needs: padatious-high takes a sentence very like a skill's, -medium a fairly
#: like one, -low a bit like one (lower than padatious' own, since adapt's keywords aren't compared here)
BAR = {"high": 0.85, "medium": 0.55, "low": 0.4}
TOLD = {"stop": "the stop pipeline stops everything", "ocp": "OCP (OVOS Common Play) plays it",
        "query": "common query asks the question-answering skills", "fallback": "nothing fits – the fallback skills are asked last"}


def words(s):
    return [w for w in re.sub(r"[^\w{}' ]+", " ", str(s).lower()).split() if w]


def unfold(tpl, cap=400):
    """A template's sentences: (a|b) and [maybe] unfolded, every {slot} as {x} – at most cap of them."""
    tpl = re.sub(r"\{[^}]*\}", "{x}", re.sub(r"<[^>]*>", "{x}", tpl))
    i = 0

    def seq():
        nonlocal i
        outs = [""]
        while i < len(tpl):
            c = tpl[i]
            if c in "|)]":
                break
            if c in "([":
                i += 1
                part = alts()
                i += 1
                if c == "[":
                    part = part + [""]
            else:
                j = i
                while j < len(tpl) and tpl[j] not in "()[]|":
                    j += 1
                part = [tpl[i:j]]
                i = j
            nxt = []
            for o in outs:
                for q in part:
                    if len(nxt) < cap:
                        nxt.append(o + q)
            outs = nxt
        return outs

    def alts():
        nonlocal i
        out = seq()
        while i < len(tpl) and tpl[i] == "|":
            i += 1
            out += seq()
        return out[:cap]

    return [x for x in (re.sub(r"\s+", " ", s).strip() for s in alts()) if x]


class Follower:
    """sim: the atlas' sim.json; lang: the language's own data (sim-<code>.json, or sim.json for English)."""

    def __init__(self, sim, lang, code="en-US"):
        self.sim, self.lang, self.code = sim, lang, code
        self.light = set(lang.get("light") or []) | (EN_LIGHT if code == "en-US" else set())
        self._sent, self._special = {}, {}

    # ---------------------------------------------------------------- the word match
    def weight(self, t):
        return 0.15 if t in self.light else 1

    def likeness(self, u, sample):
        st, slots = set(), 0
        for t in words(sample):
            if t.startswith("{"):
                slots += 1
            else:
                st.add(t)
        said = set(u)
        common = sum(self.weight(t) for t in st if t in said)
        only_s = sum(self.weight(t) for t in st if t not in said)
        shared = sum(1 for t in st if t in said and t not in self.light)
        only_u = sum(self.weight(t) for t in said if t not in st)
        heavy = sum(1 for t in said if t not in st and t not in self.light)
        # a {slot} takes one real word it is filled with; a template with slots is a little less sure, and one
        # that is mostly slots (shares fewer than two real words) counts half
        only_u = max(0, only_u - min(heavy, slots))
        if not common:
            return 0.0
        return common / (common + only_s + only_u) * 0.92 ** slots * (0.5 if slots and shared < 2 else 1)

    def sentences(self, skill, intent):
        key = (skill[1], intent)
        if key not in self._sent:
            out = []
            for tpl in skill[2][intent]:
                if len(out) >= 1500:
                    break
                out += unfold(tpl)
            self._sent[key] = out[:1500]
        return self._sent[key]

    def _index(self):
        """word -> the intents whose templates have it, so only intents sharing a real word are unfolded and
        compared (one that shares none can't reach any stage's bar)."""
        if not hasattr(self, "_idx"):
            self._idx = {}
            for k, s in enumerate(self.lang.get("skills") or []):
                for intent, lines in s[2].items():
                    for w in set(words(re.sub(r"\{[^}]*\}|<[^>]*>|[()\[\]|]", " ", " ".join(lines)))):
                        self._idx.setdefault(w, set()).add((k, intent))
        return self._idx

    def guesses(self, text, n=5):
        u, out = words(text), []
        heavy = [w for w in u if w not in self.light and not w.startswith("{")]
        idx = self._index()
        wanted = set().union(*(idx.get(w, set()) for w in heavy)) if heavy else None
        for k, s in enumerate(self.lang.get("skills") or []):
            for intent in s[2]:
                if wanted is not None and (k, intent) not in wanted:
                    continue
                best, like = 0.0, ""
                for x in self.sentences(s, intent):
                    v = self.likeness(u, x)
                    if v > best:
                        best, like = v, x
                if best > 0:
                    out.append({"skill": s[1], "intent": intent, "score": round(best, 3), "like": like, "node": s[0]})
        out.sort(key=lambda g: -g["score"])
        return out[:n]

    # ---------------------------------------------------------------- stop, play, questions
    def special(self, kind):
        if kind not in self._special:
            out = []
            for tpl in self.lang.get(kind) or []:
                if len(out) < 1500:
                    out += unfold(tpl)
            self._special[kind] = out
        return self._special[kind]

    def is_stop(self, text):
        u = words(text)
        return len(u) <= 5 and any(self.likeness(u, x) >= 0.75 for x in self.special("stop"))

    def is_play(self, text):
        u = words(text)
        if not u:
            return False
        for x in self.special("ocp"):
            w = words(x)
            if len(w) > 1 and w[0] == u[0] and w[-1].startswith("{"):
                return True
        return False

    def is_question(self, text):
        if re.search(r"\?\s*$", text):
            return True
        u = words(text)
        return bool(u) and u[0] in (self.lang.get("q") or [])

    # ---------------------------------------------------------------- the way through the pipeline
    def follow(self, text, channel="testing"):
        """Which pipeline stage takes the sentence, on a channel (stable, testing, alpha, or "" for ovos-config's
        defaults), and the skills most like it: {"channel", "order", "taken_by", "kind", "skill", "says", "guesses"}."""
        pipes = self.sim.get("pipelines") or {}
        ch = channel if channel in pipes else ("testing" if "testing" in pipes else "")
        pipe = pipes.get(ch) or pipes.get("") or []
        best = self.guesses(text)
        top = best[0] if best else None
        question = self.is_question(text)
        tried, hit, kind = [], None, None
        for s in pipe:
            lv = re.search(r"-(high|medium|low)$", s)
            if s.endswith("stop-pipeline-plugin-high") and self.is_stop(text):
                hit, kind = s, "stop"
                break
            if s.endswith("ocp-pipeline-plugin-high") and self.is_play(text):
                hit, kind = s, "ocp"
                break
            if top and re.search("padatious|adapt", s) and lv and top["score"] >= BAR[lv.group(1)]:
                hit, kind = s, "intent"
                break
            if question and "common-query" in s:
                hit, kind = s, "query"
                break
            if s.endswith("fallback-pipeline-plugin-low"):
                hit, kind = s, "fallback"
                break
            tried.append(s)
        skill = {k: top[k] for k in ("skill", "intent", "score", "like")} if kind == "intent" else None
        says = (f"{short(hit)} matches {top['skill']}'s intent {top['intent']} (most like “{top['like']}”, "
                f"{round(top['score'] * 100)}%)" if kind == "intent" else (short(hit) + ": " + TOLD[kind] if hit else "no pipeline plugin takes it"))
        return {"sentence": text, "language": self.code, "channel": ch or "defaults",
                "order": [short(s) for s in tried + ([hit] if hit else [])], "taken_by": short(hit) if hit else None,
                "kind": kind, "skill": skill, "says": says,
                "guesses": [{k: g[k] for k in ("skill", "intent", "score", "like")} for g in best[:3]]}

    def random_sentence(self, rnd=_random):
        """One of the skills' own sentences, picked at random (its slots left as …)."""
        skills = [s for s in self.lang.get("skills") or [] if s[2]]
        if not skills:
            return None
        s = rnd.choice(skills)
        line = rnd.choice(s[2][rnd.choice(list(s[2]))])
        out = unfold(re.sub(r"\{[^}]*\}", "…", line))
        return rnd.choice(out) if out else None


def short(stage):
    return re.sub(r"-pipeline(-plugin)?", "", re.sub(r"^ovos-", "", stage or ""))
