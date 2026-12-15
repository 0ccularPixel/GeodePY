"""Small standard-library client for the official Geode Mod Index API."""
from __future__ import annotations
from dataclasses import dataclass
import json
from urllib.error import HTTPError, URLError
from urllib.parse import quote
from urllib.request import Request, urlopen


class GeodeIndexError(RuntimeError):
    """An error returned while communicating with the Geode Index."""


@dataclass(frozen=True, slots=True)
class IndexMod:
    id: str
    name: str
    version: str | None = None
    developer: str | None = None
    description: str | None = None
    api: dict | None = None
    raw: dict | None = None

    @property
    def api_headers(self) -> tuple[str, ...]:
        """Public headers declared by this mod's Geode API metadata."""
        if not isinstance(self.api, dict):
            return ()
        headers = self.api.get("headers", self.api.get("include", []))
        if isinstance(headers, str):
            headers = [headers]
        if not isinstance(headers, list):
            return ()
        return tuple(header for header in headers if isinstance(header, str))

    @classmethod
    def from_payload(cls, payload: dict) -> "IndexMod":
        if not isinstance(payload, dict):
            raise GeodeIndexError("Geode Index returned an unexpected response.")
        info = payload
        for _ in range(3):
            if isinstance(info, dict) and "id" not in info and ("mod" in info or "data" in info):
                info = info.get("mod", info.get("data"))
            else:
                break
        if isinstance(info, list) and info:
            info = info[0]
        if not isinstance(info, dict) or not info.get("id"):
            raise GeodeIndexError("Geode Index response did not contain mod metadata.")
        api = info.get("api")
        return cls(id=str(info["id"]), name=str(info.get("name", info["id"])),
                   version=info.get("version"), developer=info.get("developer"),
                   description=info.get("description"), api=api if isinstance(api, dict) else None,
                   raw=info)


class IndexClient:
    """Read-only client for official mod lookup by exact Geode mod ID."""
    DEFAULT_BASE_URL = "https://api.geode-sdk.org"

    def __init__(self, base_url: str = DEFAULT_BASE_URL, timeout: float = 15.0):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout

    def get_mod(self, mod_id: str) -> IndexMod:
        if not mod_id or not mod_id.strip():
            raise ValueError("mod_id must be a non-empty Geode mod ID")
        url = f"{self.base_url}/v1/mods/{quote(mod_id.strip(), safe='')}"
        request = Request(url, headers={"Accept": "application/json", "User-Agent": "GeodePy"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                payload = json.loads(response.read().decode("utf-8"))
        except HTTPError as error:
            if error.code == 404:
                raise GeodeIndexError(f"Geode Index has no mod with ID {mod_id!r}.") from error
            raise GeodeIndexError(f"Geode Index request failed with HTTP {error.code}.") from error
        except (URLError, TimeoutError, OSError) as error:
            raise GeodeIndexError(f"Could not reach the Geode Index: {error}") from error
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise GeodeIndexError("Geode Index returned invalid JSON.") from error
        return IndexMod.from_payload(payload)
