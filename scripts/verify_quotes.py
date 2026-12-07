"""Check that every quote in a company model really appears on its source page.

    python scripts/verify_quotes.py data/neo4j_company.json

Fetches each source once, strips the HTML and looks for the quote. Exit code 1 if any quote is missing.
Sources that are not web pages (an artifact, a sheet) are listed as not checkable.
"""
import html
import json
import re
import sys
import urllib.request


def page_text(url: str) -> str:
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    raw = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "ignore")
    raw = re.sub(r"(?s)<(script|style|noscript|svg)[^>]*>.*?</\1>", " ", raw)
    return norm(html.unescape(re.sub(r"<[^>]+>", " ", raw)))


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).replace("’", "'").replace("“", '"').replace("”", '"').strip()


def main(path: str) -> int:
    facts = [f for f in json.load(open(path))["facts"] if f.get("quote")]
    pages, missing, unchecked = {}, [], []
    for f in facts:
        src = f["source"]
        if "claude.ai/" in src:
            unchecked.append(f)
            continue
        if src not in pages:
            try:
                pages[src] = page_text(src)
            except Exception as e:  # a page that will not load counts as unverified
                pages[src] = ""
                print(f"could not load {src}: {e}")
        if norm(f["quote"]).rstrip(".,;:!") not in pages[src]:
            missing.append(f)
    print(f"{path}: {len(facts)} quotes, {len(facts) - len(missing) - len(unchecked)} found on their page, "
          f"{len(missing)} missing, {len(unchecked)} not checkable")
    for f in missing:
        print(f"  missing  {f['class']:<11} {f['name']}: \"{f['quote']}\"  ({f['source']})")
    for f in unchecked:
        print(f"  unchecked {f['class']:<10} {f['name']}  ({f['source']})")
    return 1 if missing else 0


if __name__ == "__main__":
    sys.exit(max(main(p) for p in sys.argv[1:]))
