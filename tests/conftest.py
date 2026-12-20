"""A tiny atlas and Klondike as files, so the tests need no network."""
import json
import pathlib

import pytest

from ovos_prospector import Data, Prospector

PIPE = ["ovos-stop-pipeline-plugin-high", "ovos-ocp-pipeline-plugin-high", "ovos-padatious-pipeline-plugin-high",
        "ovos-adapt-pipeline-plugin-high", "ovos-padatious-pipeline-plugin-medium", "ovos-common-query-pipeline-plugin",
        "ovos-padatious-pipeline-plugin-low", "ovos-fallback-pipeline-plugin-low"]
TESTING = PIPE[:1] + ["ovos-common-reading-pipeline-plugin-high"] + PIPE[1:]
SKILLS = [
    [1, "ovos-skill-date-time.openvoiceos", {"what_time_is_it": ["(what's|what is) the time", "what time is it [in {location}]"]}],
    [2, "ovos-skill-weather.openvoiceos", {"weather": ["(what's|what is|how's) the weather [like] [today|tomorrow]"]}],
    [3, "ovos-skill-alerts.openvoiceos", {"create_timer": ["(set|start) a timer [for {duration}]"]}],
]
DA = [
    [1, "ovos-skill-date-time.openvoiceos", {"what_time_is_it": ["hvad er klokken [i {location}]", "hvad tid er det"]}],
    [3, "ovos-skill-alerts.openvoiceos", {"create_timer": ["(sæt|start|lav) en timer [på {duration}]"]}],
]


def repo(name, built_on=(), **kw):
    return {"api": 1, "name": name, "full": f"OpenVoiceOS/{name}", "kind": "skill" if "skill" in name else "library",
            "summary": kw.get("summary", ""), "package": name, "version": "1.0.0", "built_on": list(built_on),
            "channels": {"stable": {"installs": ">=0.9,<1.1", "today": "inside", "held_back": False, "needs": []}},
            "health": {"to_fix": 0, "to_look_at": 0, "findings": []}, "sends": [], "hears": [], "pypi": {"state": "ok"}}


@pytest.fixture()
def site(tmp_path):
    root = tmp_path / "atlas"
    (root / "api" / "repos").mkdir(parents=True)
    repos = {
        "ovos-utils": repo("ovos-utils", summary="utilities"),
        "ovos-workshop": repo("ovos-workshop", ["ovos-utils"], summary="skill base classes"),
        "ovos-skill-weather": repo("ovos-skill-weather", ["ovos-workshop"], summary="the weather forecast"),
        "ovos-skill-date-time": repo("ovos-skill-date-time", ["ovos-workshop"], summary="time and date"),
    }
    for n, r in repos.items():
        (root / "api" / "repos" / f"{n}.json").write_text(json.dumps(r))
    index = {n: {k: r[k] for k in ("full", "kind", "version", "package", "summary", "built_on")} | {"channels": ["stable"]}
             for n, r in repos.items()}
    (root / "api" / "repos.json").write_text(json.dumps({"repos": index}))
    (root / "api" / "messages.json").write_text(json.dumps({"messages": {
        "speak": {"senders": ["ovos-skill-weather"], "listeners": ["ovos-audio"], "also_as": "ovos.utterance.speak"}}}))
    (root / "api" / "channels.json").write_text(json.dumps({"channels": {
        "stable": {"pipeline": PIPE, "pins": {"pytest": ">=1.0,<99"}}, "testing": {"pipeline": TESTING, "pins": {}}}}))
    (root / "api" / "changes.json").write_text(json.dumps({"nights": [
        {"date": "2026-12-21", "changes": [{"name": "ovos-skill-weather", "what": "version 1.0.0 → 1.0.1"}]}]}))
    (root / "sim.json").write_text(json.dumps({
        "pipelines": {"": PIPE, "stable": PIPE, "testing": TESTING}, "skills": SKILLS, "light": ["the", "a"],
        "stop": ["stop", "stop everything"], "ocp": ["play {query}"], "q": ["who", "what"],
        "langs": [{"code": "en-US", "cover": 1.0}, {"code": "da-DK", "cover": 0.9}, {"code": "nb-NO", "cover": 0.3}]}))
    (root / "sim-da-DK.json").write_text(json.dumps({
        "skills": DA, "light": ["en", "er"], "stop": ["stop", "stands"], "ocp": ["spil {query}", "afspil {query}"],
        "q": ["hvem", "hvad"]}))
    klondike = tmp_path / "skills.json"
    klondike.write_text(json.dumps([{"name": "ovos-skill-fairytales", "source": "https://github.com/andlo/ovos-skill-fairytales",
                                      "description": "Fairy tales read aloud", "tags": ["stories"], "component_type": "Skill",
                                      "on_pypi": True, "pypi_version": "1.0.0", "stars": 4}]))
    return root, klondike


@pytest.fixture()
def p(site, tmp_path):
    root, klondike = site
    return Prospector(Data(atlas=root.as_uri() + "/", klondike=klondike.as_uri(), cache=str(tmp_path / "cache")))
