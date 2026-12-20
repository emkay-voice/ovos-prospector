import os

from ovos_prospector import Data, Prospector, inside, unfold


def test_unfold():
    assert sorted(unfold("what time is it [in {location}]")) == ["what time is it", "what time is it in {x}"]
    assert unfold("(a|b) c") == ["a c", "b c"]


def test_inside():
    assert inside("1.5.9a5", ">=1.5.9a5")
    assert inside("1.0.0", ">=0.9,<1.1")
    assert not inside("2.0.0", ">=0.9,<1.1")
    assert inside("x", ">=1") is None


def test_follow_english(p):
    a = p.follow("what time is it")
    assert a["kind"] == "intent" and a["skill"]["skill"] == "ovos-skill-date-time.openvoiceos"
    assert a["simulation"] and "#say=what%20time%20is%20it" in a["map"]
    assert p.follow("stop")["kind"] == "stop"
    assert p.follow("play some jazz")["kind"] == "ocp"
    assert p.follow("who is albert einstein")["kind"] == "query"
    assert p.follow("make me a sandwich")["kind"] == "fallback"


def test_follow_danish(p):
    a = p.follow("hvad er klokken", language="Danish")
    assert a["language"] == "da-DK" and a["skill"]["skill"] == "ovos-skill-date-time.openvoiceos"
    assert p.follow("sæt en timer på ti minutter", language="da")["skill"]["skill"] == "ovos-skill-alerts.openvoiceos"
    assert p.follow("spil noget jazz", language="da-DK")["kind"] == "ocp"
    assert p.follow("hvem er albert einstein", language="da-DK")["kind"] == "query"
    assert "&lang=da-DK" in a["map"]


def test_follow_compare(p):
    a = p.follow("what time is it", channel="stable", compare="testing")
    assert a["channel"] == "stable" and a["compared"]["channel"] == "testing"
    assert "common-reading-high" not in a["order"] and a["compared"]["order"][1] == "common-reading-high"
    assert a["compared"]["same"]


def test_search(p):
    hits = p.search("weather")["results"]
    assert hits[0]["name"] == "ovos-skill-weather"
    fairy = p.search("fairy tales")["results"]
    assert fairy and fairy[0]["name"] == "ovos-skill-fairytales" and fairy[0]["in_atlas"] is False


def test_repo_and_find(p):
    assert p.repo("OpenVoiceOS/ovos-skill-weather")["name"] == "ovos-skill-weather"
    assert p.repo("ovos_skill_weather")["name"] == "ovos-skill-weather"
    assert "error" in p.repo("nothing-like-it")


def test_impact(p):
    i = p.impact("ovos-utils")
    assert i["used_by"] == ["ovos-workshop"]
    assert i["through_others"] == ["ovos-skill-date-time", "ovos-skill-weather"]


def test_message_changes_channels(p):
    assert p.message("speak")["also_as"] == "ovos.utterance.speak"
    assert p.message("spea")["near"] == ["speak"]
    assert p.changes("weather")["nights"][0]["changes"][0]["what"].startswith("version")
    assert set(p.channels()) >= {"stable", "testing"}


def test_installed(p):
    # pytest is pinned by the fixture's stable channel, so it is "installed" here
    out = p.installed()
    assert any(x["package"] == "pytest" and x["channel"] == "stable" for x in out["packages"])


def test_offline_uses_what_is_kept(site, tmp_path):
    root, klondike = site
    cache = str(tmp_path / "kept")
    Prospector(Data(atlas=root.as_uri() + "/", klondike=klondike.as_uri(), cache=cache)).repo("ovos-skill-weather")
    for f in root.rglob("*.json"):
        os.remove(f)
    off = Prospector(Data(atlas=root.as_uri() + "/", klondike=klondike.as_uri(), cache=cache, offline=True))
    assert off.repo("ovos-skill-weather")["name"] == "ovos-skill-weather"
    assert off.repo("ovos-skill-weather")["data_age_hours"] is not None
