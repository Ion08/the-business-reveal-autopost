"""Select and render a fresh English business story per publishing slot."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from hashlib import sha256
from html import unescape
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
from urllib.parse import urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

from PIL import Image, ImageDraw, ImageFont
import publish as legacy

ROOT, TZ = legacy.ROOT, legacy.TIMEZONE
STATE = ROOT / "data" / "news-state.json"
FEEDS = (
    ("FTC", "https://www.ftc.gov/feeds/press-release.xml"),
    ("SEC", "https://www.sec.gov/news/pressreleases.rss"),
    ("Apple Newsroom", "https://www.apple.com/newsroom/rss-feed.rss"),
    ("Google", "https://blog.google/rss/"),
    ("Microsoft", "https://blogs.microsoft.com/feed/"),
    ("OpenAI", "https://openai.com/news/rss.xml"),
    ("Federal Reserve", "https://www.federalreserve.gov/feeds/press_all.xml"),
)
ANGLES = (
    (r"\b(off-channel|recordkeeping rule)\b",
     "When work chats become a compliance issue", "How would the proposal change what financial firms need to record?", 6),
    (r"\b(antitrust|monopoly|lawsuit|sues|charges|settlement|fine|fraud|enforcement|alleges|complaint)\b",
     "Behind the dispute", "What market practice is under scrutiny?", 5),
    (r"\b(merger|acquisition|acquire[sd]?|takeover|buyout)\b",
     "Who gains leverage?", "Does the deal change customers’ options or give the buyer more bargaining power?", 6),
    (r"\b(invests?|investments? in|funding|earnings|revenue|profit|buyback|layoffs?|cuts jobs)\b",
     "Follow the money", "Does this change how the business makes money, or how much it costs to grow?", 5),
    (r"\b(tariffs?|interest rates?|monetary policy|federal funds rate|rate cuts?|rate hike)\b",
     "The cost of money", "Which businesses are most exposed if financing costs change?", 5),
    (r"\b(partnership|pricing|prices?|subscription|launches|rolls out|data center)\b",
     "What is the strategy?", "Will this win new customers, raise spending from existing ones, or both?", 3),
)
STOP = set("what the this that with from says its and for into new after over more will have about are news release".split())
FONT = Path("/usr/share/fonts/truetype/dejavu")


def read_text(raw):
    return " ".join(unescape(re.sub(r"<[^>]+>", " ", unescape(raw or ""))).split())


def tokens(title):
    return set(re.findall(r"[a-z0-9]{3,}", title.lower())) - STOP


def same_story(a, b):
    x, y = tokens(a), tokens(b)
    return bool(x and y) and len(x & y) / len(x | y) >= .64


def read_date(raw):
    try:
        dt = parsedate_to_datetime(raw)
    except (ValueError, TypeError):
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    if dt.tzinfo is None:
        raise ValueError("Source date has no timezone")
    return dt


def parse_feed(raw, name, feed_url):
    root = ET.fromstring(raw)
    host = urlsplit(feed_url).hostname.removeprefix("www.")
    for node in root.iter():
        if node.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        fields = {e.tag.rsplit("}", 1)[-1]: e for e in node}
        def get(key):
            e = fields.get(key)
            return (e.text or "") if e is not None else ""
        link = fields.get("link")
        url = urlsplit(get("link") or (link.get("href", "") if link is not None else ""))
        if url.scheme != "https" or not url.hostname or url.username or url.password:
            continue
        if url.hostname != host and not url.hostname.endswith("." + host):
            continue
        title = read_text(get("title"))
        summary = read_text(get("description") or get("summary"))
        try:
            when = read_date(get("pubDate") or get("published") or get("updated"))
        except (ValueError, OverflowError):
            continue
        if not 18 <= len(title) <= 200:
            continue
        canonical = url._replace(query="", fragment="").geturl()
        yield dict(title=title, summary=summary, url=canonical, source=name, published=when)


def fetch_feed(feed):
    name, url = feed
    try:
        req = Request(url, headers={"User-Agent": "TheBusinessReveal/1.0 (+https://github.com/Ion08/the-business-reveal-autopost)"})
        with urlopen(req, timeout=12) as response:
            raw = response.read(1_500_001)
        if len(raw) > 1_500_000:
            raise ValueError("Oversize feed")
        items = list(parse_feed(raw, name, url))
        print(f"{name}: {len(items)} dated stories")
        return items
    except (OSError, ValueError, ET.ParseError) as exc:
        print(f"{name} unavailable: {exc}", file=sys.stderr)
        return []


def choose(items, now, history):
    candidates = []
    for item in items:
        age = now - item["published"]
        if not timedelta(0) <= age <= timedelta(hours=72):
            continue
        if any(item["url"] == x["url"] or same_story(item["title"], x["title"]) for x in history):
            continue
        matches = [a for a in ANGLES if re.search(a[0], item["title"], re.I)]
        if not matches:
            continue
        _, hook, question, weight = max(matches, key=lambda a: a[3])
        if hook == "Behind the dispute" and item["source"] not in ("FTC", "SEC"):
            continue  # A company advisory is not a legal dispute.
        if item["source"] == "Federal Reserve" and hook != "The cost of money":
            continue
        if item["source"] in ("Apple Newsroom", "Google", "Microsoft", "OpenAI") and weight <= 3:
            continue  # No routine launches or promotional filler.
        score = weight + (1 if re.search(r"[$€%]|\bbillion\b|\bmillion\b", item["title"], re.I) else 0)
        score += 1 - age.total_seconds() / (72 * 3600)
        candidates.append((score, dict(item, hook=hook, question=question)))
    return max(candidates, key=lambda pair: (pair[0], pair[1]["published"], pair[1]["url"]))[1] if candidates else None


def pieces(item):
    title, src = item["title"], item["source"]
    day = item["published"].astimezone(TZ).strftime("%d %b %Y")
    context = ("A regulator’s allegation is not a court finding. Check the release for the case’s current status."
               if item["hook"] == "Behind the dispute"
               else "This is based on the original announcement. It does not establish what the ultimate effect will be.")
    # The headline is attributed. We do not republish the source article or its photographs.
    detail = title
    if src in ("FTC", "SEC", "Federal Reserve") and item["summary"]:
        lead = re.split(r"(?<=[.!?])\s+(?=[A-Z])", item["summary"], maxsplit=1)[0]
        words = lead.split()
        if len(words) >= 8 and not same_story(title, lead):
            detail = "“" + " ".join(words[:24]) + ("…”" if len(words) > 24 else "”")
    return [
        ("THE BUSINESS REVEAL", item["hook"], title),
        ("THE NEWS", "What was announced", f"{src}: {detail}"),
        ("THE BUSINESS QUESTION", "Why it matters", item["question"]),
        ("WHAT TO WATCH", "What we don’t know yet", context),
        ("READ THE SOURCE", src, f"{day}. Original source URL in the caption."),
    ]


def font(size, bold=False):
    return ImageFont.truetype(str(FONT / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf")), size)


def wrapped(draw, body, style, width):
    lines = []
    for word in body.split():
        if lines and draw.textlength(lines[-1] + " " + word, font=style) <= width:
            lines[-1] += " " + word
        else:
            lines.append(word)
    return "\n".join(lines)


def block(draw, body, start, max_bottom, sizes, bold, color):
    for size in sizes:
        style = font(size, bold)
        value = wrapped(draw, body, style, 910)
        bounds = draw.multiline_textbbox((80, start), value, font=style, spacing=16)
        if bounds[3] <= max_bottom and bounds[2] <= 995:
            draw.multiline_text((80, start), value, font=style, fill=color, spacing=16)
            return
    raise legacy.PublishError("Slide text will not fit")


def render(item, out):
    out.mkdir(parents=True, exist_ok=True)
    paths = []
    for i, (label, headline, desc) in enumerate(pieces(item), 1):
        im = Image.new("RGB", (1080, 1350), "#121212")
        draw = ImageDraw.Draw(im)
        draw.rectangle((80, 84, 180, 93), fill="#F0DD8B")
        draw.text((80, 122), label, font=font(30, True), fill="#F0DD8B")
        block(draw, headline, 277, 535, range(104, 40, -4), True, "#F7F4EB")
        block(draw, desc, 595, 1110, range(57, 27, -3), False, "#DDD8CB")
        draw.line((80, 1190, 1000, 1190), fill="#626059", width=2)
        draw.text((80, 1230), "THE BUSINESS REVEAL", font=font(24, True), fill="#F7F4EB")
        draw.text((905, 1227), f"{i:02d}/05", font=font(24), fill="#F0DD8B")
        path = out / f"{i:02d}.jpg"
        im.save(path, quality=83, optimize=True)
        paths.append(path)
    return paths


def eligible_slot(now):
    local = now.astimezone(TZ)
    return f"{local:%Y-%m-%d}-{local.hour:02d}" if local.hour in legacy.SLOT_HOURS and local.minute <= 25 else None


def commit(paths, message):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, text=True).strip()
    git("config", "user.name", "github-actions[bot]")
    git("config", "user.email", "41898282+github-actions[bot]@users.noreply.github.com")
    git("add", "--", *[str(p.relative_to(ROOT)) for p in paths])
    staged = git("diff", "--cached", "--name-only")
    if staged:
        git("commit", "-m", message)
        git("push", "origin", "HEAD:main")
    return git("rev-parse", "HEAD")


def load_config():
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not re.fullmatch(r"[a-zA-Z0-9_.-]+/[a-zA-Z0-9_.-]+", repo):
        raise legacy.PublishError("Invalid GITHUB_REPOSITORY")
    token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not token:
        raise legacy.PublishError("Missing Instagram Login secret: INSTAGRAM_ACCESS_TOKEN")
    return repo, legacy.GraphAPI(token, instagram_login=True)


def verify_instagram_account(api):
    account = api.request("GET", "me", {"fields": "user_id,username"})
    ig = str(account.get("user_id") or account.get("id") or "")
    if str(account.get("username", "")).lower() != "thebusinessreveal" or not ig.isdecimal():
        raise legacy.PublishError("Instagram Login token must belong to @thebusinessreveal")
    quota = api.request("GET", f"{ig}/content_publishing_limit",
                        {"fields": "quota_usage,config"})
    if not quota.get("data"):
        raise legacy.PublishError("Instagram did not return the content publishing quota")
    return ig


def publish_story(item, slot, state, caption):
    repo, api = load_config()
    ig = verify_instagram_account(api)
    key = sha256(item["url"].encode()).hexdigest()[:16]
    files = render(item, ROOT / "assets" / "news" / key)
    rev = commit(files, f"Stage news carousel {key}")
    urls = [f"https://raw.githubusercontent.com/{repo}/{rev}/{p.relative_to(ROOT).as_posix()}" for p in files]
    for attempt in range(3):
        try:
            legacy.verify_media_urls(urls)
            break
        except legacy.PublishError:
            if attempt == 2:
                raise
            time.sleep(4)
    parent = legacy.prepare_instagram(api, ig, urls, caption)
    record = dict(url=item["url"], title=item["title"], status="attempting", parent_id=parent)
    state[slot] = record
    def persist(message):
        STATE.write_text(json.dumps(state, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        commit([STATE], message)
    persist(f"Reserve news slot {slot}")
    record["media_id"] = api.request("POST", f"{ig}/media_publish", {"creation_id": parent})["id"]
    record["status"] = "published"
    persist(f"Record news publication {slot}")
    print(f"Instagram published media ID {record['media_id']}")


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--live", action="store_true")
    p.add_argument("--check-meta", action="store_true")
    p.add_argument("--out", default="news-preview")
    args = p.parse_args()
    if args.check_meta:
        _, api = load_config()
        verify_instagram_account(api)
        print("Instagram identity and publishing-limit access verified for @thebusinessreveal; nothing published")
        return 0
    now = datetime.now(timezone.utc)
    slot = eligible_slot(now)
    if args.live and (os.environ.get("NEWS_PUBLISH_ENABLED") != "true" or not slot):
        print("Live publishing disabled or outside a verified slot")
        return 0
    state = json.loads(STATE.read_text(encoding="utf-8"))
    if args.live and (slot in state or any(x["status"] == "attempting" for x in state.values())):
        print("Slot already used or prior publish unresolved. Check Instagram before retrying.")
        return 0
    with ThreadPoolExecutor(max_workers=7) as pool:
        items = [item for results in pool.map(fetch_feed, FEEDS) for item in results]
    if not items:
        raise legacy.PublishError("No usable feed data")
    item = choose(items, now, state.values())
    if not item:
        print("No fresh relevant story; skipped rather than reposting or filling the slot.")
        return 0
    caption = f"{item['hook']}\n\n{item['source']}: {item['title']}\n\n{item['question']}\n\nOriginal source: {item['url']}"
    if args.live:
        publish_story(item, slot, state, caption)
    else:
        out = Path(args.out)
        render(item, out)
        (out / "caption.txt").write_text(caption + "\n", encoding="utf-8")
        print(f"Dry run: preview saved to {out}; no Meta requests or publication.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (legacy.PublishError, subprocess.CalledProcessError) as error:
        print(f"News publisher stopped: {error}", file=sys.stderr)
        sys.exit(1)
