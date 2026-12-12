"""Core logic: fetch RSS/Atom feeds, filter, dedupe, render a digest.

Zero dependencies: urllib + xml.etree from the standard library.
"""
import hashlib
import json
import os
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta

CST = timezone(timedelta(hours=8))
ATOM = "{http://www.w3.org/2005/Atom}"


def fetch(url, timeout=30):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 rss-digest"})
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return resp.read().decode("utf-8", "replace")


def _text(elem, tag):
    child = elem.find(tag)
    if child is None or child.text is None:
        return ""
    return child.text.strip()


def _strip_html(text):
    return re.sub(r"<[^>]+>", "", text or "").strip()


def parse_feed(xml_text):
    """Parse RSS 2.0 or Atom into [{title, link, summary}]."""
    root = ET.fromstring(xml_text)
    items = []
    # RSS 2.0
    for item in root.iter("item"):
        items.append({
            "title": _text(item, "title"),
            "link": _text(item, "link"),
            "summary": _strip_html(_text(item, "description"))[:200],
        })
    if items:
        return items
    # Atom
    for entry in root.iter(f"{ATOM}entry"):
        link = ""
        for link_elem in entry.findall(f"{ATOM}link"):
            if link_elem.get("rel") in (None, "alternate"):
                link = link_elem.get("href", "")
                break
        items.append({
            "title": _text(entry, f"{ATOM}title"),
            "link": link,
            "summary": _strip_html(_text(entry, f"{ATOM}summary"))[:200],
        })
    return items


def filter_items(items, keywords, max_items):
    if keywords:
        lowered = [k.lower() for k in keywords]
        items = [
            it for it in items
            if any(k in (it["title"] + " " + it["summary"]).lower() for k in lowered)
        ]
    return items[:max_items]


def item_key(item):
    raw = item["link"] or item["title"]
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:16]


def load_seen(path):
    if os.path.exists(path):
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    return []


def save_seen(path, seen, keep=2000):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(seen[-keep:], f, ensure_ascii=False)


def fetch_feed(instances, path):
    """Try each RSSHub instance in order; return parsed items."""
    last_err = None
    for base in instances:
        try:
            return parse_feed(fetch(base.rstrip("/") + path))
        except Exception as e:  # noqa: BLE001 - isolate per-instance failures
            last_err = e
    raise RuntimeError(f"all instances failed for {path}: {last_err}")


def render_digest(date_str, sections):
    lines = [f"# 信息差日报 {date_str}", ""]
    total = 0
    for name, items in sections:
        lines.append(f"## {name}（{len(items)} 条新）")
        lines.append("")
        if not items:
            lines.append("- 无新内容")
        for it in items:
            total += 1
            if it["link"]:
                lines.append(f"- [{it['title']}]({it['link']})")
            else:
                lines.append(f"- {it['title']}")
            if it["summary"]:
                lines.append(f"  {it['summary']}")
        lines.append("")
    lines.append(f"共 {total} 条新内容。")
    return "\n".join(lines) + "\n"


def push_ntfy(topic, title, body):
    req = urllib.request.Request(
        f"https://ntfy.sh/{topic}",
        data=body.encode("utf-8"),
        headers={"Title": title.encode("utf-8").decode("latin-1", "ignore") or "rss-digest",
                 "Tags": "newspaper"},
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=20) as resp:
        return resp.status


def run(config_path="feeds.json", data_dir="data", today=None):
    with open(config_path, encoding="utf-8") as f:
        config = json.load(f)
    instances = config.get("instances", ["https://rsshub.app"])
    seen_path = os.path.join(data_dir, "seen.json")
    seen = load_seen(seen_path)
    seen_set = set(seen)
    date_str = today or datetime.now(CST).strftime("%Y-%m-%d")

    sections = []
    errors = []
    for feed in config["feeds"]:
        try:
            items = fetch_feed(instances, feed["path"])
        except Exception as e:  # noqa: BLE001 - one bad feed must not kill the digest
            errors.append(f"{feed['name']}: {e}")
            sections.append((feed["name"], []))
            continue
        items = filter_items(items, feed.get("keywords", []), feed.get("max_items", 10))
        fresh = [it for it in items if item_key(it) not in seen_set]
        for it in fresh:
            seen.append(item_key(it))
            seen_set.add(item_key(it))
        sections.append((feed["name"], fresh))

    digest = render_digest(date_str, sections)
    os.makedirs(data_dir, exist_ok=True)
    out_path = os.path.join(data_dir, f"digest-{date_str}.md")
    total_fresh = sum(len(items) for _, items in sections)
    # A same-day re-run with nothing new must not wipe the earlier digest.
    if total_fresh > 0 or not os.path.exists(out_path):
        with open(out_path, "w", encoding="utf-8") as f:
            f.write(digest)
    save_seen(seen_path, seen)

    topic = os.environ.get("NTFY_TOPIC", "").strip()
    if topic:
        headline = "\n".join(
            f"{name}: {len(items)} 条新" for name, items in sections
        )
        try:
            push_ntfy(topic, f"信息差日报 {date_str}", headline)
        except Exception as e:  # noqa: BLE001
            errors.append(f"ntfy push failed: {e}")

    return {"date": date_str, "path": out_path,
            "counts": {name: len(items) for name, items in sections},
            "errors": errors}
