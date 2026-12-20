"""ovos-prospector as an MCP server (stdio): OVOS Atlas and OVOS Klondike Mercantile as tools.

Run it as `ovos-prospector`; an MCP client (Claude Desktop, ovos-tool-adapters' stdio transport, …)
starts it as a subprocess. Read-only: it only reads emkay.ai's public files, and keeps them.
"""
import argparse
import os

from .prospector import Prospector


def build(prospector=None):
    try:                                          # mcp 2.x calls it MCPServer, 1.x FastMCP
        from mcp.server.mcpserver import MCPServer as Server
    except ImportError:
        try:
            from mcp.server.fastmcp import FastMCP as Server
        except ImportError as e:  # pragma: no cover
            raise SystemExit("The MCP server needs the mcp package: pip install 'ovos-prospector[mcp]'") from e
    p = prospector or Prospector(offline=bool(os.environ.get("OVOS_PROSPECTOR_OFFLINE")))
    mcp = Server("ovos-prospector", instructions=(
        "OpenVoiceOS' whole ecosystem, from OVOS Atlas (emkay.ai/atlas, read from every repo's code every night) "
        "and OVOS Klondike Mercantile (emkay.ai/klondike, every OVOS skill and plugin on GitHub and PyPI). "
        "Use it to find skills and plugins, look up a repo's health, versions and OVOS channels, see who sends or "
        "hears a bus message, what a change can reach, what changed lately, and to follow a sentence through "
        "OpenVoiceOS' pipeline (a simulation, not a running OVOS)."))

    @mcp.tool()
    def search(query: str, kind: str = "", limit: int = 10) -> dict:
        """Find OVOS skills, plugins and libraries for a few words, e.g. "fairy tales" or "home assistant".
        kind narrows it: skill, plugin, library."""
        return p.search(query, kind or None, limit)

    @mcp.tool()
    def repo(name: str) -> dict:
        """Everything about one repo (by name, owner/name or package): what it is, PyPI, each OVOS channel and
        what holds it back, health, old message names to move, messages it sends and hears, dependencies,
        intents, sentences shared with other skills, settings, recent changes."""
        return p.repo(name)

    @mcp.tool()
    def message(name: str) -> dict:
        """Who sends and who hears an OVOS bus message (e.g. "speak", "ovos.utterance.handled"), what it is for,
        its other name and the OVOS specification it belongs to."""
        return p.message(name)

    @mcp.tool()
    def impact(name: str) -> dict:
        """What a change to a repo can reach: the repos built on it, directly and through others."""
        return p.impact(name)

    @mcp.tool()
    def changes(name: str = "", nights: int = 7) -> dict:
        """What changed in the last nights – in the whole ecosystem, or in one repo."""
        return p.changes(name or None, nights)

    @mcp.tool()
    def channels(name: str = "") -> dict:
        """OpenVoiceOS' release channels (stable, testing, alpha): their pipelines – or how one repo stands on
        each: the range it installs, whether today's code is ahead, and what holds it back."""
        return p.channels(name or None)

    @mcp.tool()
    def follow(sentence: str, language: str = "en-US", channel: str = "testing", compare: str = "") -> dict:
        """Which pipeline stage and skill would take a sentence, in its language (en-US, da-DK, de-DE …), on an
        OVOS channel – and on a second channel side by side (compare). A simulation from the atlas' data: it says
        which skill's own sentences are most like it, not what a real OVOS would certainly do."""
        return p.follow(sentence, language, channel, compare or None)

    @mcp.tool()
    def installed() -> dict:
        """The OVOS packages installed where this server runs, and which channel each version belongs to."""
        return p.installed()

    return mcp


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--offline", action="store_true", help="never fetch: use the kept files however old")
    args = ap.parse_args()
    build(Prospector(offline=args.offline or bool(os.environ.get("OVOS_PROSPECTOR_OFFLINE")))).run()


if __name__ == "__main__":
    main()
