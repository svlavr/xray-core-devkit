"""Refresh one public XTLS issue, pull request, or Discussion for local history search."""

import argparse
from collections import Counter
from contextlib import contextmanager
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from search_history import AUTHORS, BOT, CACHE, comment


THREAD_URL = re.compile(
    r"https://github\.com/XTLS/([\w.-]+)/(issues|pull|discussions)/([1-9][0-9]*)"
    r"(?:/files)?(?:#[\w-]+)?$", re.I,
)
AREAS = {"Issue": "issues", "PullRequest": "pull", "Discussion": "discussions"}
AUTHOR = "author{login __typename ... on User{databaseId}}"
TEXT = f"id url body createdAt lastEditedAt {AUTHOR}"
HEADER = {
    "Issue": f"{TEXT} number updatedAt state",
    "PullRequest": f"{TEXT} number updatedAt state headRefOid baseRefOid mergedAt mergeCommit{{oid}}",
    "Discussion": f"{TEXT} number updatedAt closed",
}
CONNECTIONS = {
    "Issue": {"comments": (f"{TEXT} isMinimized", "conversation")},
    "PullRequest": {
        "comments": (f"{TEXT} isMinimized", "conversation"),
        "reviews": (f"{TEXT} state submittedAt", "review"),
        "reviewThreads": ("id", None),
    },
    "Discussion": {"comments": (f"{TEXT} isMinimized", "comment")},
}
NESTED = {
    "PullRequest": (
        "reviewThreads", "PullRequestReviewThread", "comments",
        f"{TEXT} isMinimized pullRequestReview{{state}}", "inline",
    ),
    "Discussion": ("comments", "DiscussionComment", "replies", f"{TEXT} isMinimized", "reply"),
}


def github(deadline):
    def ask(query, **fields):
        remaining = deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("Thread query exceeded its time budget")
        command = ["gh", "api", "graphql", "--hostname", "github.com", "-f", f"query={query}"]
        for name, value in fields.items():
            if value is not None:
                command.extend(["-F" if isinstance(value, int) else "-f", f"{name}={value}"])
        result = subprocess.run(
            command, capture_output=True, encoding="utf-8", timeout=min(remaining, 30), check=False,
        )
        if result.returncode != 0:
            raise RuntimeError(result.stderr.strip()[:400] or "GitHub request failed")
        payload = json.loads(result.stdout)
        if payload.get("errors") or not payload.get("data"):
            raise RuntimeError("GitHub returned incomplete GraphQL data")
        return payload["data"]

    return ask


def fetch_nodes(ask, node, node_type, field, selection, *, first=None):
    query = (
        "query($id:ID!,$cursor:String){node(id:$id){... on " + node_type + "{"
        + field + "(first:50,after:$cursor){totalCount pageInfo{endCursor hasNextPage}"
        + " nodes{" + selection + "}}}}}"
    )
    seen = set()
    cursor = None
    expected = first["totalCount"] if first is not None else None
    while True:
        block = first if first is not None else ask(query, id=node, cursor=cursor)["node"][field]
        first = None
        if expected is None:
            expected = block["totalCount"]
        if expected != block["totalCount"]:
            raise RuntimeError(f"{field} changed while reading pages")
        for row in block["nodes"]:
            if row["id"] in seen:
                raise RuntimeError(f"Duplicate {field} row while reading pages")
            seen.add(row["id"])
            yield row
        page = block["pageInfo"]
        if not page["hasNextPage"]:
            break
        if not page["endCursor"] or page["endCursor"] == cursor:
            raise RuntimeError(f"Invalid continuation for {field}")
        cursor = page["endCursor"]
    if len(seen) != expected:
        raise RuntimeError(f"Incomplete {field} connection")


def head(ask, repo, area, number):
    wanted = ("Discussion",) if area == "discussions" else ("Issue", "PullRequest")
    field = "discussion" if area == "discussions" else "issueOrPullRequest"
    fragments = []
    for name in wanted:
        counts = " ".join(f"{key}(first:0){{totalCount}}" for key in CONNECTIONS[name])
        fragments.append(f"... on {name}{{{HEADER[name]} {counts}}}")
    query = (
        'query($repo:String!,$number:Int!){repository(owner:"XTLS",name:$repo){'
        f"nameWithOwner visibility target:{field}(number:$number)"
        "{__typename " + " ".join(fragments) + "}}}"
    )
    result = ask(query, repo=repo, number=number)["repository"]
    if result is None or result["visibility"] != "PUBLIC" or result["nameWithOwner"].casefold() != f"xtls/{repo.casefold()}":
        raise ValueError("Repository is outside the public XTLS scope")
    target = result["target"]
    if target is None or (area == "pull" and target["__typename"] != "PullRequest"):
        raise ValueError("Thread is unavailable at the requested URL")
    return result["nameWithOwner"], target


def take_rows(ask, target):
    owner = target["__typename"]
    yield ("discussion" if owner == "Discussion" else "issue"), target
    nested = NESTED.get(owner)
    for field, (selection, kind) in CONNECTIONS[owner].items():
        if target[field]["totalCount"] == 0:
            continue
        child_field = None
        if nested is not None and field == nested[0]:
            _, node_type, child_field, child_selection, child_kind = nested
            selection += (
                f" {child_field}(first:15){{totalCount pageInfo{{endCursor hasNextPage}}"
                f" nodes{{{child_selection}}}}}"
            )
        for row in fetch_nodes(ask, target["id"], owner, field, selection):
            if kind is not None:
                yield kind, row
            if child_field:
                for child in fetch_nodes(ask, row["id"], node_type, child_field, child_selection, first=row[child_field]):
                    yield child_kind, child


def snapshot(ask, repo, area, number):
    repo = repo.split("/")[-1]
    # Verify the current owner and visibility before reading any thread bodies.
    identity = ask(
        'query($repo:String!){repository(owner:"XTLS",name:$repo){nameWithOwner visibility}}',
        repo=repo,
    )["repository"]
    if identity is None or identity["visibility"] != "PUBLIC" or identity["nameWithOwner"].casefold() != f"xtls/{repo.casefold()}":
        raise ValueError("Repository is outside the public XTLS scope")
    observed = datetime.now(timezone.utc).isoformat()
    full_repo, target = head(ask, repo, area, number)
    owner = target["__typename"]
    canonical_area = AREAS[owner]
    kinds = {
        "PullRequest": ["issue", "conversation", "inline", "review"],
        "Issue": ["issue", "conversation"],
        "Discussion": ["discussion", "comment", "reply"],
    }[owner]
    opener = target["author"] or {}
    login = opener.get("login")
    opener_type = opener.get("__typename")
    bot_thread = opener_type == "Bot" or bool(BOT.search(login or ""))
    openers = {(repo.casefold(), number): (login, opener_type)} if owner == "PullRequest" else {}
    counts, records = Counter(), {}
    if bot_thread:
        counts["bot-opened-thread"] = 1
    else:
        for kind, row in take_rows(ask, target):
            counts[f"read {kind}"] += 1
            user = row["author"] or {}
            if user.get("databaseId") not in AUTHORS:
                continue
            if (row.get("pullRequestReview") or {}).get("state") == "PENDING" or row.get("state") == "PENDING":
                continue
            source = dict(row, user_id=user["databaseId"])
            if row is target:
                # State/title/link changes can advance updatedAt without editing the body.
                source.pop("updatedAt")
            link = THREAD_URL.fullmatch(row["url"])
            if not link or link.group(1).casefold() != repo.casefold() or int(link.group(3)) != number:
                raise RuntimeError("GitHub returned a message outside the requested thread")
            source["url"] = row["url"].replace(f"/{number}/files#", f"/{number}#")
            normalized, omission = comment(source, kind, openers)
            if omission:
                counts[omission] += 1
                continue
            key, record = normalized
            if opener_type != "User":
                record["quarantine"].append("thread opener attribution unknown")
            if record["quarantine"]:
                record["text"] = ""
                counts["quarantined"] += 1
            records[key] = record
        if head(ask, repo, area, number) != (full_repo, target):
            raise RuntimeError("Thread metadata changed while reading comments. Refresh again.")
    return {
        "thread": {
            "repo": full_repo, "number": number, "area": canonical_area, "fetchedAt": observed,
            "kinds": kinds, "url": target["url"], "updatedAt": target["updatedAt"],
            "state": target.get("state"), "closed": target.get("closed"),
            "headRefOid": target.get("headRefOid"), "baseRefOid": target.get("baseRefOid"),
            "mergedAt": target.get("mergedAt"), "mergedOid": (target.get("mergeCommit") or {}).get("oid"),
            "opener": {"login": login, "type": opener_type, "bot": bot_thread},
        },
        "counts": dict(counts),
        "records": list(records.values()),
    }


@contextmanager
def publication_lock(directory):
    # A process exit releases the OS lock. Keep the shared lock file in place.
    with (directory / ".publication.lock").open("a+b") as lock:
        if os.name == "nt":
            import msvcrt

            lock.seek(0)
            msvcrt.locking(lock.fileno(), msvcrt.LK_LOCK, 1)
        else:
            import fcntl

            fcntl.flock(lock, fcntl.LOCK_EX)
        yield


def install(data, cache):
    thread = data["thread"]
    repo = thread["repo"].split("/")[-1].lower()
    path = cache.parent / "threads" / f"{repo}-{thread['area']}-{thread['number']}.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as directory:
        pending = Path(directory) / path.name
        pending.write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        with publication_lock(path.parent):
            previous = json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None
            if previous is not None and previous["thread"]["fetchedAt"] > thread["fetchedAt"]:
                return path, "newer snapshot retained", None
            pending.replace(path)
    delta = None
    if previous is not None:
        old = {row["url"]: row for row in previous["records"]}
        current = {row["url"]: row for row in data["records"]}
        delta = {
            "added": sorted(current.keys() - old.keys()),
            "removed or filtered": sorted(old.keys() - current.keys()),
            "changed": sorted(url for url in current.keys() & old.keys() if current[url] != old[url]),
        }
    return path, "refreshed", delta


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("url", help="Original https://github.com/XTLS/<repo>/<area>/<number> permalink")
    parser.add_argument("--cache", type=Path, default=CACHE, help="Public history cache whose sibling threads directory receives the snapshot")
    args = parser.parse_args()
    match = THREAD_URL.fullmatch(args.url)
    if match is None or match.group(1) in (".", ".."):
        parser.error("Expected a public XTLS issue, pull request, or Discussion permalink")
    repo, area, number = match.groups()
    sys.stdout.reconfigure(encoding="utf-8")
    try:
        result = snapshot(github(time.monotonic() + 120), repo, area.lower(), int(number))
        path, status, delta = install(result, args.cache)
    except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError, TypeError) as error:
        print(json.dumps({"status": "unavailable", "cached evidence": "previous snapshot retained if present", "error": str(error)}))
        return 1
    print(json.dumps({
        "status": status, "path": str(path), "thread": result["thread"],
        "counts": result["counts"], "retained": len(result["records"]), "change from prior snapshot": delta,
    }, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
