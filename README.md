# <img src='https://raw.githubusercontent.com/emkay-voice/ovos-prospector/main/icon.png' card_color='#1E2735' width='50' height='50' style='vertical-align:bottom'/> ovos-prospector

OpenVoiceOS' whole ecosystem as answers. It draws on two sources: [OVOS Atlas](https://emkay.ai/atlas/), which reads every OVOS repo's code each night, and [OVOS Klondike Mercantile](https://emkay.ai/klondike/), which lists every OVOS skill and plugin on GitHub and PyPI. You can use it as an **MCP server**, from a **skill**, or from your own Python. Made for [Emkay](https://emkay.ai), works with any OpenVoiceOS.

> **Alpha** – it works and is tested, but its answers may still change shape.

## What it answers

| Tool | Answers |
|---|---|
| `search` | Which skills, plugins and libraries exist for "fairy tales", "weather" or "home assistant", from the atlas and Klondike together |
| `repo` | Everything about one repo: what it is, PyPI, each OVOS channel and what holds it back, health, old message names to move, the messages it sends and hears, dependencies, intents, sentences it shares with other skills, settings and recent changes |
| `message` | Who sends and who hears a bus message, what it is for, its other name and its specification |
| `impact` | What a change to a repo can reach: the repos built on it, directly and through others |
| `changes` | What changed in the last nights, in the whole ecosystem or in one repo |
| `channels` | OpenVoiceOS' stable, testing and alpha channels and their pipelines, or how one repo stands on each |
| `follow` | Which pipeline stage and skill would take a sentence, in its own language, on a channel, with a second channel side by side if you ask |
| `installed` | The OVOS packages installed where it runs, and which channel each version belongs to |

`follow` is the same simulation as the atlas map's *Follow a sentence*. It works from the atlas' data and does not run OVOS. It tells you which skill's own sentences are most like yours, and the way the sentence takes through the pipeline. OVOS' real matchers decide differently in the details. Every answer also says how old its data is (`data_age_hours`).

## As an MCP server

```
pip install "ovos-prospector[mcp]"
```

To use it from Claude Desktop, add it to `claude_desktop_config.json`:

```json
{"mcpServers": {"ovos-prospector": {"command": "ovos-prospector"}}}
```

An OVOS persona can use it through [ovos-tool-adapters](https://github.com/OpenVoiceOS/ovos-tool-adapters)' stdio transport:

```json
{"toolboxes": ["ovos-mcp-toolbox"], "ovos-mcp-toolbox": {"transport": "stdio", "command": "ovos-prospector"}}
```

It runs on your own machine as a subprocess. There is no server to host and no account. It only reads emkay.ai's public files.

## From Python

```python
from ovos_prospector import Prospector

p = Prospector()
p.follow("hvad er klokken", language="da-DK", channel="testing", compare="stable")
p.repo("ovos-skill-weather")["channels"]
p.installed()["says"]          # "Mostly stable; ovos-core, ovos-audio are alpha."
```

Or from a shell: `python -m ovos_prospector follow "wie spät ist es" --language de`.

## Offline and "local only"

The files it reads are kept in `~/.cache/ovos-prospector` and fetched again after three hours. If the network is gone, it uses what it kept and says how old that is. With `Prospector(offline=True)`, `ovos-prospector --offline` or `OVOS_PROSPECTOR_OFFLINE=1`, it never fetches anything and uses only what it kept, for an OVOS set to "local only".

## Where the data comes from

- [emkay.ai/atlas/api/](https://emkay.ai/atlas/api/index.json) holds the atlas as JSON, one file per repo, plus the messages, channels and changes. It is remade every night.
- `sim.json` and `sim-<language>.json` are what following a sentence needs, in 19 languages.
- [Klondike's skills.json](https://emkay.ai/klondike/skills.json) holds every OVOS skill and plugin found on GitHub and PyPI, renewed every three hours.

## Questions and ideas

Ask, share an idea or show what you made in [Emkay Dev](https://github.com/orgs/emkay-voice/discussions/categories/emkay-dev) in Emkay's discussions – reading needs no account. Something that doesn't work goes in this repo's [issues](https://github.com/emkay-voice/ovos-prospector/issues).

## License

Apache-2.0. Made by [emkay-voice](https://github.com/emkay-voice), maintained by Andreas Lorensen.
