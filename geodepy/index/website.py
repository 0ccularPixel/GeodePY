"""Fallback source-link discovery from public Geode mod listing pages."""
from __future__ import annotations

from html.parser import HTMLParser
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlsplit, urlunsplit
from urllib.request import Request, urlopen


_SOURCE_HOSTS = {
    "github.com", "gitlab.com", "codeberg.org", "bitbucket.org",
    "git.sr.ht", "gitlab.freedesktop.org",
}


class _LinkParser(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.links: list[tuple[str, str]] = []
        self._current: dict[str, str] | None = None

    def handle_starttag(self, tag, attrs):
        if tag.lower() == "a":
            values = dict(attrs)
            href = values.get("href", "")
            if href:
                self._current = {
                    "href": href,
                    "label": " ".join((values.get("aria-label", ""), values.get("title", ""))),
                }

    def handle_data(self, data):
        if self._current is not None:
            self._current["label"] += " " + data

    def handle_endtag(self, tag):
        if tag.lower() == "a" and self._current is not None:
            self.links.append((self._current["href"], self._current["label"].strip()))
            self._current = None


def normalize_repository_url(url: str) -> str | None:
    parsed = urlsplit(url)
    host = (parsed.hostname or "").lower()
    if parsed.scheme not in {"http", "https"} or host not in _SOURCE_HOSTS:
        return None
    parts = [part for part in parsed.path.split("/") if part]
    if host == "github.com":
        if len(parts) < 2:
            return None
        parts = parts[:2]
    elif host == "gitlab.com" or host == "gitlab.freedesktop.org":
        if "/-/" in parsed.path:
            parts = [part for part in parsed.path.split("/-/")[0].split("/") if part]
        if len(parts) < 2:
            return None
    elif host == "codeberg.org" or host == "bitbucket.org":
        if len(parts) < 2:
            return None
        parts = parts[:2]
    elif host == "git.sr.ht":
        if not parts or not parts[0].startswith("~"):
            return None
        parts = parts[:2]
    path = "/" + "/".join(parts)
    if path.endswith(".git"):
        path = path[:-4]
    return urlunsplit((parsed.scheme, parsed.netloc, path.rstrip("/"), "", ""))


def extract_source_repository(html: str) -> str | None:
    """Find the listing's Source Code/Repository anchor and normalize its URL."""
    parser = _LinkParser()
    parser.feed(html)
    candidates: list[tuple[int, str]] = []
    for href, label in parser.links:
        text = label.lower()
        explicit_source = any(word in text for word in ("source code", "source", "repository", "repo"))
        normalized = normalize_repository_url(href)
        if not normalized and explicit_source:
            parsed = urlsplit(href)
            host = (parsed.hostname or "").lower()
            parts = [part for part in parsed.path.split("/") if part]
            if parsed.scheme in {"http", "https"} and host not in {"geode-sdk.org", "www.geode-sdk.org"} and len(parts) >= 2:
                normalized = urlunsplit((parsed.scheme, parsed.netloc, parsed.path.rstrip("/"), "", ""))
        if not normalized:
            continue
        if "source code" in text:
            score = 140
        elif "source" in text:
            score = 130
        elif "repository" in text or "repo" in text:
            score = 100
        else:
            score = 10
        candidates.append((score, normalized))
    if not candidates:
        return None
    highest = max(score for score, _ in candidates)
    best = list(dict.fromkeys(url for score, url in candidates if score == highest))
    if highest == 10 and len(best) != 1:
        return None
    return best[0]


class GeodeWebsiteClient:
    """Read the public Geode listing as a fallback when Index metadata lacks links."""

    def __init__(self, timeout: float = 15.0):
        self.timeout = timeout

    def get_source_url(self, mod_id: str) -> str | None:
        page_url = "https://geode-sdk.org/mods/" + quote(mod_id, safe=".-_")
        request = Request(page_url, headers={"User-Agent": "GeodePy/0.6 (+https://github.com/OccularPixel-zac/GeodePY)"})
        try:
            with urlopen(request, timeout=self.timeout) as response:
                html = response.read(2 * 1024 * 1024).decode("utf-8", errors="replace")
        except (HTTPError, URLError, TimeoutError, OSError):
            return None
        return extract_source_repository(html)
