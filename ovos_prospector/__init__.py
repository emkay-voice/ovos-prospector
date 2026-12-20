"""ovos-prospector: OpenVoiceOS' whole ecosystem – OVOS Atlas and OVOS Klondike Mercantile – as answers,
for an MCP server, a skill, or your own code.

    from ovos_prospector import Prospector
    p = Prospector()
    p.follow("hvad er klokken", language="da-DK")
    p.repo("ovos-skill-weather")["channels"]
"""
from .data import Data
from .follow import Follower, unfold
from .prospector import Prospector
from .versions import inside, vkey

__all__ = ["Data", "Follower", "Prospector", "inside", "unfold", "vkey"]
