"""Apple Mail backend plugin.

Exposes :class:`AppleMailBackend`, the driver that reads the Apple Mail
``Envelope Index`` and ``.emlx`` files through the public plugin API.
"""

from __future__ import annotations

from mailquery_plugins.apple_mail.backend import AppleMailBackend

__all__ = ["AppleMailBackend"]
