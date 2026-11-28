"""Build and search local public XTLS author comments. Search never uses the network."""

import argparse
from collections import Counter
from datetime import datetime
import gzip
import hashlib
import json
from pathlib import Path
import re
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
CACHE = ROOT / ".local/research/upstream-authors/comments.json.gz"
AUTHORS = {63339210: "RPRX", 45535409: "Fangliding"}
AUTHOR_LOGINS = {author.casefold(): author for author in AUTHORS.values()}
URL = re.compile(
    r"https://github\.com/XTLS/([\w.-]+)/(issues|pull|discussions)/(\d+)"
    r"(#[\w-]+)?$", re.IGNORECASE,
)
ISSUE_KIND = {"issues": "issue", "pull": "pull request", "discussions": "discussion"}
KINDS = ("conversation", "inline", "issue", "review", "discussion", "comment", "reply")
BOT = re.compile(r"\[bot\]$|^(?:copilot(?:[-_].*)?|dependabot|github-actions|codex(?:[-_].*)?)$", re.I)
AI_ATTRIBUTION = re.compile(
    r"(?im)(?:co-authored-by|generated-by|created-by)\s*:.*?(?:copilot|codex|claude|chatgpt|\bai\b)"
    r"|(?:^|[.!?\n])\s*(?:the following (?:is|was)\s+)?(?:generated|written|drafted|summarized|translated)"
    r"\s+(?:entirely\s+)?(?:by|with)\s+(?:ai|claude|copilot|chatgpt|codex)\b"
    r"|(?:ai|copilot|chatgpt|claude|codex)\s*(?:生成|写的|编写|翻译)|(?:由|用)\s*(?:ai|copilot|chatgpt|claude|codex)\s*(?:生成|编写|起草|翻译)"
    r"|(?:сгенерирован\w*|написан\w*|перевед[её]н\w*)\s+(?:claude|copilot|chatgpt|codex|ии)\b"
)


def load(path):
    with (gzip.open(path, "rt", encoding="utf-8") if path.suffix == ".gz" else path.open(encoding="utf-8-sig")) as source:
        return json.load(source)


def original_text(body):
    """Keep prose and inline identifier names for search. The permalink owns exact wording."""
    body = body.replace("\r\n", "\n").replace("\r", "\n")
    body = re.sub(r"(?is)<!--.*?(?:-->|\Z)|<(blockquote|s|strike|del|pre|code)\b[^>]*>.*?(?:</\1>|\Z)", " ", body)
    body = re.sub(r"(?m)^ {0,3}>[^\n]*(?:\n[^\n]+)*", "", body)
    clean, fence = [], None
    for line in body.splitlines():
        marker = re.match(r"^ {0,3}(`{3,}|~{3,})", line)
        if marker:
            token = marker[1]
            if fence is None:
                fence = token
            elif token.startswith(fence) and not line[marker.end():].strip():
                fence = None
            continue
        if fence is None and not line.startswith(("    ", "\t")):
            clean.append(line)
    body = re.sub(r"(?s)~~.+?~~", " ", "\n".join(clean))
    body = re.sub(r"(`+)([^`\n]+)\1", lambda m: m[2] if re.fullmatch(r"[\w.>/:-]+", m[2]) else " ", body)
    return body.strip()


def opener_lookup(metadata):
    """Consume the independent all-state GitHub inventory."""
    result = {}
    for row in metadata:
        repo = row["repo"].split("/")[-1].casefold()
        author = row["author"] or {}
        result[(repo, int(row["number"]))] = (author.get("login"), author.get("__typename"))
    return result


def comment(row, kind, openers):
    url = row.get("html_url") or row["url"]
    match = URL.fullmatch(url)
    if not match:
        raise ValueError(f"Unexpected XTLS permalink: {url!r}")
    repo, area, number, anchor = match.groups()
    area, number = area.casefold(), int(number)
    user = row.get("user") or row.get("author") or {}
    account = row.get("user_id") or user.get("id")
    login = row.get("user_login") or user.get("login", "")
    author = AUTHORS.get(account) if isinstance(account, int) else AUTHOR_LOGINS.get(login.casefold())
    if author is None or row.get("performed_via_github_app"):
        return None, "other-or-app-author"

    opener = None
    if area in ("pull", "issues"):
        opener = openers.get((repo.casefold(), number))
    # Issue-comment permalinks sometimes use /issues on the same PR conversation.
    thread = "pull request" if opener else ISSUE_KIND[area]
    if opener and (opener[1] == "Bot" or BOT.search(opener[0] or "")):
        return None, "bot-opened-thread"

    body = row.get("body") or ""
    prose = original_text(body)
    reasons = []
    if (area == "pull" or opener) and not (opener and opener[0] and opener[1] == "User"):
        reasons.append("PR opener unknown")
    if AI_ATTRIBUTION.search(body):
        reasons.append("AI attribution marker")
    if row.get("minimized") or row.get("isMinimized"):
        reasons.append("minimized by GitHub")
    created = row.get("created_at") or row.get("createdAt") or row.get("submittedAt")
    updated = row.get("lastEditedAt") or row.get("updated_at") or row.get("updatedAt")
    key_area = "pull" if thread == "pull request" else area
    record = {
        "repo": f"XTLS/{repo}", "number": number, "kind": kind, "thread": thread,
        "url": url, "author": author, "identity": "account ID" if isinstance(account, int) else "GraphQL login",
        "created": created, "updated": updated, "updated_since_creation": updated > created if updated else None,
        "text": "" if reasons else prose, "quarantine": reasons,
    }
    key = (repo.casefold(), key_area, number, anchor or "")
    return (key, record), None


def inputs(root):
    for author in AUTHORS.values():
        lower = author.casefold()
        yield root / f"discussion/issues-comments-{lower}-all.json.gz", "conversation"
        yield root / f"discussion/pulls-comments-{lower}-all.json.gz", "inline"
        yield root / f"discussion/issue-bodies-{lower}.json", "issue"
    for path in sorted((root / "org-conversations/repositories").glob("*.json")):
        yield path, "records"
    for repo in sorted((root / "community").iterdir()):
        if not repo.is_dir():
            continue
        for author in AUTHORS.values():
            yield repo / f"reviews-{author}.json", "review"
        if (repo / "discussions.json").exists():
            yield repo / "discussions.json", "discussions"


def build(root, pr_file, cache):
    openers = opener_lookup(load(pr_file))
    records, source_hashes, counts = {}, {}, Counter()
    for location, source_kind in inputs(root):
        with location.open("rb") as source:
            source_hashes[location.relative_to(root).as_posix()] = hashlib.file_digest(source, "sha256").hexdigest()
        rows = load(location)
        if source_kind == "issue":
            rows = rows["items"]
        elif source_kind == "records":
            rows = rows["records"]
        for row in rows:
            kind = row["kind"] if source_kind in ("records", "discussions") else source_kind
            if kind == "authored_issue":
                kind = "issue"
            normalized, omission = comment(row, kind, openers)
            counts["input records"] += 1
            if omission:
                counts[omission] += 1
                continue
            key, record = normalized
            previous = records.get(key)
            if previous is not None:
                counts["duplicate records"] += 1
                if (previous["updated"] or previous["created"]) >= (record["updated"] or record["created"]):
                    continue
            records[key] = record
    counts["retained records"] = len(records)
    counts["quarantined records"] = sum(bool(row["quarantine"]) for row in records.values())
    cutoffs = [
        load(root / "discussion/coverage.json")["cutoff_created_at"],
        load(root / "org-conversations/coverage.json")["cutoff_utc"],
    ]
    cache.parent.mkdir(parents=True, exist_ok=True)
    with pr_file.open("rb") as source:
        metadata_sha = hashlib.file_digest(source, "sha256").hexdigest()
    meta = {"version": 1, "counts": dict(counts), "REST creation cutoffs UTC": cutoffs,
            "PR inventory SHA256": metadata_sha, "input capture SHA256": source_hashes}
    # Readers always see a complete old or complete new image.
    with tempfile.TemporaryDirectory(dir=cache.parent) as temporary:
        pending = Path(temporary) / cache.name
        with gzip.open(pending, "wt", encoding="utf-8") as out:
            json.dump({"metadata": meta, "records": list(records.values())}, out, ensure_ascii=False)
        pending.replace(cache)
    return meta


def with_overlays(data, overlays):
    """Replace complete partitions only. A newer snapshot may contain zero matching records."""
    records = data["records"]
    freshness = []
    ordered = sorted(overlays, key=lambda value: datetime.fromisoformat(value["thread"]["fetchedAt"]))
    for snapshot in ordered:
        thread = snapshot["thread"]
        repo, number, kinds = thread["repo"], thread["number"], set(thread["kinds"])
        fetched = datetime.fromisoformat(thread["fetchedAt"])
        if not kinds or not kinds.issubset(KINDS):
            raise ValueError("A thread snapshot must name its complete comment kinds.")

        def in_scope(row):
            return (row["repo"].casefold() == repo.casefold()
                    and row["number"] == number and row["kind"] in kinds)

        current = snapshot["records"]
        if any(not in_scope(row) for row in current):
            raise ValueError("Thread snapshot includes records outside its completeness scope.")

        outside = []
        newer = set()
        for row in records:
            if not in_scope(row):
                outside.append(row)
            elif datetime.fromisoformat(row["updated"] or row["created"]) > fetched:
                outside.append(row)
                newer.add(row["url"])
        records = outside + [row for row in current if row["url"] not in newer]
        freshness.append(thread)
    return {**data, "records": records, "freshness": freshness}


def snippet(body, terms):
    folded = body.casefold()
    first = min((folded.find(term) for term in terms), default=0)
    start = max(first - 65, 0)
    sample = " ".join(body[start:start + 210].split())
    return ("…" if start else "") + sample + ("…" if start + 210 < len(body) else "")


def find(data, opts):
    terms = [term.casefold() for term in opts.terms]
    hits = []
    if data["metadata"]["version"] != 1:
        raise ValueError("Unsupported cache version. Rebuild with the current search_history.py.")
    for row in data["records"]:
        if row["quarantine"] and not opts.include_quarantined:
            continue
        if opts.author and opts.author.casefold() != row["author"].casefold():
            continue
        if opts.repo and opts.repo.split("/")[-1].casefold() != row["repo"].split("/")[-1].casefold():
            continue
        if opts.number is not None and opts.number != row["number"]:
            continue
        if opts.kind and opts.kind != row["kind"]:
            continue
        text = row["text"].casefold()
        if not all(term in text for term in terms):
            continue
        at = (row["updated"] if opts.order == "updated" else None) or row["created"]
        if opts.since and at < opts.since:
            continue
        hits.append((at, row))
    hits.sort(key=lambda hit: (hit[0], hit[1]["url"]), reverse=True)
    results = []
    for _, row in hits[:opts.limit]:
        item = {key: value for key, value in row.items() if key != "text"}
        item["excerpt"] = snippet(row["text"], terms) if not row["quarantine"] else None
        results.append(item)
    return {
        "matches": len(hits), "results": results,
        "REST creation cutoffs UTC": data["metadata"]["REST creation cutoffs UTC"],
        "thread snapshots": data.get("freshness", []),
        "verification": "Source leads. Open permalink and check current wording, thread and later changes.",
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cache", type=Path, default=CACHE)
    commands = parser.add_subparsers(dest="command", required=True)
    compile_cache = commands.add_parser("build", help="Normalize already captured public GitHub JSON")
    compile_cache.add_argument("--captures", type=Path, required=True)
    compile_cache.add_argument("--prs", type=Path, required=True, help="Independent PR opener inventory")
    search = commands.add_parser("search", help="Find original comment excerpts and permalinks")
    search.add_argument("terms", nargs="*", help="Case-insensitive substrings; all terms must match")
    search.add_argument("--author", choices=tuple(AUTHORS.values()))
    search.add_argument("--repo")
    search.add_argument("--number", type=int)
    search.add_argument("--kind", choices=KINDS)
    search.add_argument("--since", help="ISO date/time applied to the selected sort key")
    search.add_argument("--order", choices=("updated", "created"), default="updated")
    search.add_argument("--include-quarantined", action="store_true", help="Return pointers without excerpts")
    search.add_argument("--limit", type=int, default=8)
    search.add_argument("--overlay", action="append", type=Path, default=[],
                        help="Search a fresh public-thread snapshot. Repeat for additional threads.")
    opts = parser.parse_args()
    if opts.command == "build":
        result = build(opts.captures, opts.prs, opts.cache)
    else:
        if not 1 <= opts.limit <= 100:
            parser.error("--limit must be 1 through 100")
        local_threads = opts.cache.parent / "threads"
        overlays = sorted(local_threads.glob("*.json")) if opts.cache.resolve() == CACHE.resolve() else []
        overlays.extend(opts.overlay)
        if opts.cache.is_file():
            data = load(opts.cache)
        elif overlays:
            data = {"metadata": {"version": 1, "REST creation cutoffs UTC": []}, "records": []}
        else:
            parser.error(f"Cache missing at {opts.cache}. Run build, use --cache, or search an available --overlay.")
        result = find(with_overlays(data, [load(path) for path in overlays]), opts)
    sys.stdout.reconfigure(encoding="utf-8")
    print(json.dumps(result, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
