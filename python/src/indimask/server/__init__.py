"""HTTP API for indimask. Needs ``pip install 'indimask[server]'``.

Stateless by design: the vault goes back to the caller sealed with AES-256-GCM, so any
replica can unmask and nothing sensitive stays on the server. Request bodies are never logged.
"""

from .app import create_app
from .settings import Settings

__all__ = ["Settings", "create_app"]
