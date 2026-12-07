"""The Fetcher: code, no model. Saves a dated copy of a page so every fact can be traced to it.

It stays inside the company's own domain, follows robots.txt, and stores the readable text with a
hash. A page whose text has not changed is not stored twice.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import re
import urllib.error
import urllib.parse
import urllib.request
import urllib.robotparser

from . import store

AGENT = "Mozilla/5.0 (compatible; market-map-research)"
_robots: dict[str, urllib.robotparser.RobotFileParser] = {}


class Refused(Exception):
    """The Fetcher will not read this address."""


def norm(text: str) -> str:
    """One spelling for spaces and quote marks, so a quote can be matched against a page exactly."""
    return re.sub(r"\s+", " ", text).replace("’", "'").replace("“", '"').replace("”", '"').strip()


def readable(raw: str) -> str:
    raw = re.sub(r"(?s)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    return norm(html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def host(url: str) -> str:
    return (urllib.parse.urlparse(url).hostname or "").removeprefix("www.")


def _get(url: str) -> tuple[str, str]:
    req = urllib.request.Request(url, headers={"User-Agent": AGENT})
    with urllib.request.urlopen(req, timeout=25) as resp:
        return resp.geturl(), resp.read().decode("utf-8", "ignore")


def _allowed(url: str) -> bool:
    root = "{0.scheme}://{0.netloc}".format(urllib.parse.urlparse(url))
    if root not in _robots:
        rp = urllib.robotparser.RobotFileParser()
        try:
            rp.parse(_get(root + "/robots.txt")[1].splitlines())
        except (urllib.error.URLError, OSError):
            rp.parse([])            # no robots.txt: nothing is disallowed
        _robots[root] = rp
    return _robots[root].can_fetch(AGENT, url)


def fetch(con, company: str, url: str) -> int:
    """Save one page and return its snapshot id."""
    domain = con.execute("SELECT domain FROM companies WHERE name = ?", (company,)).fetchone()["domain"]
    try:
        if host(url) != domain and not host(url).endswith("." + domain):
            raise Refused(f"outside {domain}")
        if not _allowed(url):
            raise Refused("robots.txt disallows it")
        final, raw = _get(url)
        if host(final) != domain and not host(final).endswith("." + domain):
            raise Refused(f"redirected outside {domain}")
    except (Refused, urllib.error.URLError, OSError) as e:
        store.audit(con, "fetcher", company, "fetch", url, f"failed: {e}")
        raise
    body = readable(raw)
    sha = hashlib.sha256(body.encode()).hexdigest()
    con.execute("INSERT OR IGNORE INTO snapshots (company, url, fetched_at, sha256, body) VALUES (?,?,?,?,?)",
                (company, url, dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds"), sha, body))
    con.commit()
    store.audit(con, "fetcher", company, "fetch", url, f"ok: {len(body)} characters")
    return con.execute("SELECT id FROM snapshots WHERE url = ? AND sha256 = ?", (url, sha)).fetchone()["id"]
