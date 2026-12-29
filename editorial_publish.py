"""Publish only date-matched, fact-checked editorial assets on the official account."""
import argparse
import hashlib
import json
import os
import re
import subprocess
import time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode, urlparse
from urllib.request import Request, urlopen
from zoneinfo import ZoneInfo

REPO = "Ion08/the-business-reveal-autopost"
ACCOUNT = "thebusinessreveal"
IG = "17841426153154908"
TZ = ZoneInfo("Europe/Chisinau")
SLOTS = (11, 13, 15, 17, 19)
LEGACY_KINDS = ("reel", "carousel", "carousel", "reel", "carousel")
KINDS = ("reel",) * len(SLOTS)
STUDIO_FORMAT = "short-film-studio-ink-v1"
SERIAL_FORMAT = "short-film-studio-serial-v2"
SERIAL_FROM = "2026-12-29"
SERIAL_TO = "2026-12-29"
SHORT_RETURN_FROM = "2026-12-30"
LEGACY_MAX_BYTES = 12_000_000
SERIAL_MAX_BYTES = 24_000_000
REELS_ONLY_FROM = "2026-12-17"
STATE = Path("data/editorial-state.json")

def req(verb, edge, params=None):
    token = os.environ.get("INSTAGRAM_ACCESS_TOKEN", "").strip()
    if not token:
        raise RuntimeError("INSTAGRAM_ACCESS_TOKEN is missing")
    url = "https://graph.instagram.com/v26.0/" + edge
    payload = None
    if verb == "GET" and params:
        url += "?" + urlencode(params)
    elif params:
        payload = urlencode(params).encode()
    try:
        with urlopen(Request(url, method=verb, data=payload, headers={
            "Authorization": "Bearer " + token,
            "Content-Type": "application/x-www-form-urlencoded",
            "User-Agent": "TheBusinessRevealApprovedPublisher/1.0"
        }), timeout=45) as response:
            return json.load(response)
    except HTTPError as e:
        try:
            err = json.load(e).get("error", {})
            raise RuntimeError(f"Meta HTTP {e.code}, code {err.get('code')}, subcode {err.get('error_subcode')}: {str(err.get('message',''))[:220].replace(token,'[redacted]')}") from None
        except (ValueError, AttributeError):
            raise RuntimeError(f"Meta HTTP {e.code}") from None
    except URLError:
        raise RuntimeError("Meta network request did not complete") from None

def ident(value):
    i = str(value["id"])
    if not i.isdecimal():
        raise RuntimeError("Unexpected Instagram ID")
    return i

def wait_ready(i, serial=False):
    for _ in range(90 if serial else 48):
        data = req("GET", i, {"fields": "status_code"})
        status = data.get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED", "PUBLISHED"):
            raise RuntimeError(f"Container {i}: {status}")
        time.sleep(3)
    raise RuntimeError(f"Container {i} did not finish processing")


def is_serial(day):
    return SERIAL_FROM <= day <= SERIAL_TO


def expected_format(day):
    return SERIAL_FORMAT if is_serial(day) else STUDIO_FORMAT


def asset_limit(day):
    return SERIAL_MAX_BYTES if is_serial(day) else LEGACY_MAX_BYTES


def validate(day):
    root = Path("queue") / day
    manifest = root / "manifest.json"
    if not manifest.is_file():
        return []
    posts = json.loads(manifest.read_text())
    kinds = KINDS if day >= REELS_ONLY_FROM else LEGACY_KINDS
    serial = is_serial(day)
    if (serial or day >= SHORT_RETURN_FROM) and (not isinstance(posts, list) or len(posts) != len(SLOTS)):
        raise ValueError("Stage all five daily Reels together")
    slots = set()
    captions = set()
    used_assets = set()
    used_digests = set()
    story_ids = set()
    fiction_flags = set()
    for p in posts:
        i = p["slot"]
        names = p["assets"]
        cap = p["caption"].strip()
        if type(i) is not int or i not in range(5) or i in slots or p["kind"] != kinds[i]:
            raise ValueError("Invalid or duplicate editorial slot")
        if day >= REELS_ONLY_FROM and p.get("format") != expected_format(day):
            raise ValueError("Studio Reel format is required")
        if not cap or len(cap) > 2200 or cap in captions or p["fact_checked"] != day:
            raise ValueError("Caption or fact-check date invalid")
        if serial:
            story_id = p.get("story_id")
            if not isinstance(story_id, str) or not re.fullmatch(re.escape(day) + r"-[a-z0-9][a-z0-9-]{0,74}", story_id):
                raise ValueError("Date-specific serial story ID required")
            if type(p.get("part")) is not int or p["part"] != i + 1 or type(p.get("part_total")) is not int or p["part_total"] != len(SLOTS):
                raise ValueError("Serial episode number must match its slot")
            if type(p.get("fictional")) is not bool:
                raise ValueError("Explicit fictional flag required")
            story_ids.add(story_id)
            fiction_flags.add(p["fictional"])
            sources = p.get("sources")
            if not isinstance(sources, list):
                raise ValueError("Sources must be an array")
            if not p["fictional"] and not sources:
                raise ValueError("Factual stories require primary source links")
            if any(not isinstance(u, str) or urlparse(u).scheme != "https" or not urlparse(u).hostname for u in sources):
                raise ValueError("Source links must be valid HTTPS URLs")
            if p["fictional"] and not re.search(r"\bfiction(?:al)?\b", cap, re.I):
                raise ValueError("Fiction must be disclosed in each episode caption")
            if not re.search(r"\bpart\s+" + str(i + 1) + r"\b", cap, re.I):
                raise ValueError("Caption must clearly number this part")
        elif day >= SHORT_RETURN_FROM:
            if type(p.get("fictional")) is not bool:
                raise ValueError("Explicit factual/fictional flag required for short reels")
            sources = p.get("sources")
            if not isinstance(sources, list) or (not p["fictional"] and not sources):
                raise ValueError("Factual shorts require primary source links")
            if any(not isinstance(u, str) or urlparse(u).scheme != "https" or not urlparse(u).hostname for u in sources):
                raise ValueError("Source links must be valid HTTPS URLs")
            if p["fictional"] and not re.search(r"\bfiction(?:al)?\b", cap, re.I):
                raise ValueError("Fiction must be disclosed in the caption")
        elif not p["sources"] or any(urlparse(u).scheme != "https" or not urlparse(u).hostname for u in p["sources"]):
            raise ValueError("Source links required")
        suffix = "mp4" if p["kind"] == "reel" else "jpg"
        if (suffix == "mp4" and len(names) != 1) or (suffix == "jpg" and not 3 <= len(names) <= 5):
            raise ValueError("Incorrect media count")
        for name, digest in names.items():
            if not re.fullmatch(r"[A-Za-z0-9_-]+\." + suffix, name) or name in used_assets:
                raise ValueError("Invalid or reused asset")
            file = root / name
            if not file.is_file() or not 0 < file.stat().st_size <= asset_limit(day) or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                raise ValueError("Invalid staged asset or hash")
            if (serial or day >= SHORT_RETURN_FROM) and digest in used_digests:
                raise ValueError("Duplicate video content")
            used_assets.add(name)
            used_digests.add(digest)
        slots.add(i)
        captions.add(cap)
        if serial or day >= SHORT_RETURN_FROM:
            verify_reel_length(day, p)
    if day >= SHORT_RETURN_FROM and (not isinstance(posts, list) or slots != set(range(len(SLOTS)))):
        raise ValueError("Stage five new short Reels together")
    if serial and (slots != set(range(len(SLOTS))) or len(story_ids) != 1 or len(fiction_flags) != 1):
        raise ValueError("One complete, coherent five-part series per day is required")
    return posts

def get_urls(day, posts, rev):
    if not re.fullmatch(r"[0-9a-f]{40}", rev):
        raise ValueError("Invalid media revision")
    urls = {}
    for p in posts:
        for name, digest in p["assets"].items():
            url = f"https://raw.githubusercontent.com/{REPO}/{rev}/queue/{day}/{name}"
            with urlopen(url, timeout=30) as response:
                if hashlib.sha256(response.read(asset_limit(day) + 1)).hexdigest() != digest:
                    raise ValueError("Published staging hash mismatch")
            urls[name] = url
    return urls

def account():
    me = req("GET", "me", {"fields": "user_id,username"})
    if str(me.get("user_id") or me.get("id")) != IG or me.get("username") != ACCOUNT:
        raise ValueError("Instagram token is not for the expected account")
    quota = req("GET", f"{IG}/content_publishing_limit", {"fields": "quota_usage,config"}).get("data", [])
    if not quota:
        raise ValueError("Instagram publishing quota could not be verified")
    return quota[0]

def save(state):
    STATE.parent.mkdir(exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2) + "\n")
    subprocess.run(["git","add",str(STATE)],check=True)
    subprocess.run(["git","-c","user.name=Business Reveal Publisher","-c","user.email=41898282+github-actions[bot]@users.noreply.github.com","commit","-m","Record editorial publishing state"],check=True)
    subprocess.run(["git","push","origin","HEAD:main"],check=True)

def due(now):
    elapsed = (now.minute-35) % 60
    h = now.hour if now.minute >= 35 else now.hour-1
    if h not in SLOTS or elapsed > 40:
        return None
    return SLOTS.index(h)

def verify_reel_length(day, post):
    assets = post["assets"]
    if len(assets) != 1:
        raise ValueError("Exactly one Studio Reel MP4 is required")
    name = next(iter(assets))
    if not re.fullmatch(r"[A-Za-z0-9_-]+\.mp4", name):
        raise ValueError("Invalid Studio Reel filename")
    file = Path("queue") / day / name
    try:
        probe = json.loads(subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,codec_name,duration,width,height", "-of", "json", str(file)],
            stderr=subprocess.PIPE, timeout=15, text=True,
        ))
        streams = probe["streams"]
        if sorted(s["codec_type"] for s in streams) != ["audio", "video"]:
            raise ValueError("Expected one video and one audio stream")
        durations = [float(probe["format"]["duration"])] + [float(s["duration"]) for s in streams]
        if is_serial(day):
            if not all(45 <= d <= 80 for d in durations):
                raise ValueError("Serial episodes must run 45–80 seconds")
            video = next(s for s in streams if s["codec_type"] == "video")
            audio = next(s for s in streams if s["codec_type"] == "audio")
            if video["codec_name"] != "h264" or audio["codec_name"] != "aac":
                raise ValueError("Serial episodes require H.264/AAC")
            width, height = video["width"], video["height"]
            if not (width >= 540 and height >= 960 and width * 16 == height * 9):
                raise ValueError("Serial episodes require portrait 9:16, at least 540x960")
            if max(durations) - min(durations) > 0.5:
                raise ValueError("Serial episode stream lengths differ materially")
        elif day >= SHORT_RETURN_FROM:
            if not all(8 <= d < 12.0 for d in durations):
                raise ValueError("Short Reels must run 8–under 12 seconds")
            video = next(s for s in streams if s["codec_type"] == "video")
            audio = next(s for s in streams if s["codec_type"] == "audio")
            if video["codec_name"] != "h264" or audio["codec_name"] != "aac":
                raise ValueError("Short Reels require H.264/AAC")
            width, height = video["width"], video["height"]
            if not (width >= 540 and height >= 960 and width * 16 == height * 9):
                raise ValueError("Short Reels require portrait 9:16, at least 540x960")
            if max(durations) - min(durations) > 0.5:
                raise ValueError("Short Reel stream lengths differ materially")
        elif not all(0 < d < 12.0 for d in durations):
            raise ValueError("Studio Reel runtime must be strictly under 12 seconds")
    except (OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        raise ValueError("Unable to verify Studio Reel runtime") from exc


def serial_metadata(p):
    return {
        "story_id": p["story_id"],
        "part": p["part"],
        "part_total": p["part_total"],
        "asset_sha256": next(iter(p["assets"].values())),
    }


def valid_reel_permalink(link):
    if not isinstance(link, str):
        return False
    parsed = urlparse(link)
    return (parsed.scheme == "https" and parsed.hostname in {"instagram.com", "www.instagram.com"}
            and re.fullmatch(r"/reel/[A-Za-z0-9_-]+/?", parsed.path) is not None)


def verify_serial_predecessors(day, queue, p, state):
    """Require verified, distinct prior parts of precisely the same staged story."""
    by_slot = {entry["slot"]: entry for entry in queue}
    prior_ids, prior_links = set(), set()
    for slot in range(p["slot"]):
        prior = state.get(f"{day}/{slot}", {})
        if prior.get("status") != "published" or any(prior.get(k) != v for k, v in serial_metadata(by_slot[slot]).items()):
            raise ValueError(f"Serial part {slot + 1} is not verified published")
        prior_id, prior_link = prior.get("id"), prior.get("permalink")
        if (not isinstance(prior_id, str) or not prior_id.isdecimal() or not valid_reel_permalink(prior_link)
                or prior_id in prior_ids or prior_link in prior_links):
            raise ValueError(f"Serial part {slot + 1} lacks a distinct verified reel")
        prior_ids.add(prior_id)
        prior_links.add(prior_link)
    return prior_ids, prior_links


def publish(day, p, rev):
    if is_serial(day):
        raise ValueError("Long serial publishing stopped by owner on Dec 29; no remaining episodes may be published")
    if p.get("kind") != "reel" or p.get("format") != expected_format(day):
        raise ValueError("Only Short Film Studio Reels may be published")
    key = f"{day}/{p['slot']}"
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if key in state:
        if state[key]["status"] == "published":
            print(f"ALREADY_PUBLISHED {key} {state[key].get('permalink','')}")
            return
        raise ValueError("Unresolved publishing attempt; inspect Instagram before retrying")
    serial = is_serial(day)
    short = day >= SHORT_RETURN_FROM
    meta = serial_metadata(p) if serial else ({"format":p["format"], "asset_sha256":next(iter(p["assets"].values()))} if short else {})
    if serial:
        queue = validate(day)
        if p not in queue:
            raise ValueError("Episode is not in the complete validated daily series")
        prior_ids, prior_links = verify_serial_predecessors(day, queue, p, state)
    else:
        prior_ids, prior_links = set(), set()
        if short:
            if p not in validate(day):
                raise ValueError("Short Reel is not in the validated daily queue")
            for state_key, entry in state.items():
                if state_key.startswith(day + "/"):
                    if entry.get("status") != "published":
                        raise ValueError("Unresolved daily publishing attempt; inspect before continuing")
                    prior_ids.add(entry.get("id"))
                    prior_links.add(entry.get("permalink"))
    verify_reel_length(day, p)
    q = account()
    used,total = q.get("quota_usage"),(q.get("config") or {}).get("quota_total")
    if isinstance(used,int) and isinstance(total,int) and used >= total:
        raise ValueError("Instagram publishing quota exhausted")
    previous = req("GET", f"{IG}/media", {"fields":"id,caption,permalink","limit":50}).get("data",[])
    if serial:
        live_pairs = {(str(x.get("id")), x.get("permalink")) for x in previous}
        for slot in range(p["slot"]):
            prior = state[f"{day}/{slot}"]
            if (prior["id"], prior["permalink"]) not in live_pairs:
                raise ValueError(f"Serial part {slot + 1} is not present in the verified live feed")
    matched = next((x for x in previous if x.get("caption") == p["caption"] and x.get("permalink")), None)
    if matched:
        if (serial or short) and (not valid_reel_permalink(matched["permalink"]) or ident(matched) in prior_ids or matched["permalink"] in prior_links):
            raise ValueError("Existing Instagram media is not a distinct verified reel")
        state[key] = {"status":"published","permalink":matched["permalink"],"id":ident(matched), **meta}
        save(state)
        print(f"VERIFIED_EXISTING {key} {matched['permalink']}")
        return
    # Verify every immutable asset before making the first continuation promise public.
    verified_urls = get_urls(day, queue if serial and p["slot"] == 0 else [p], rev)
    urls = [verified_urls[name] for name in p["assets"]]
    params = {"media_type":"REELS","video_url":urls[0],"share_to_feed":"true"}
    parent = ident(req("POST",f"{IG}/media",dict(params,caption=p["caption"])))
    wait_ready(parent, serial=serial)
    state[key] = {"status":"attempting","container":parent, **meta}
    save(state)
    mid = ident(req("POST",f"{IG}/media_publish",{"creation_id":parent}))
    for _ in range(5):
        post = req("GET",mid,{"fields":"id,permalink,username"})
        if post.get("permalink"):
            break
        time.sleep(4)
    if not post.get("permalink") or post.get("username", ACCOUNT) != ACCOUNT:
        raise ValueError("Instagram publication permalink not verified")
    if (serial or short) and (not valid_reel_permalink(post["permalink"]) or mid in prior_ids or post["permalink"] in prior_links):
        raise ValueError("Instagram returned a non-reel or duplicate media")
    state[key] = {"status":"published","permalink":post["permalink"],"id":mid, **meta}
    save(state)
    print(f"VERIFIED_PUBLISHED {key} {post['permalink']}")

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode",nargs="?",default="validate")
    ap.add_argument("--check",action="store_true")
    ap.add_argument("--scheduled",action="store_true")
    args = ap.parse_args()
    now = datetime.now(TZ)
    if not args.check and not args.scheduled:
        day = args.mode
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day):
            raise ValueError("Supply a YYYY-MM-DD date for local validation")
        posts = validate(day)
        print(f"Validated {len(posts)} editorial placements")
        return
    day = now.date().isoformat()
    if os.getenv("GITHUB_REPOSITORY") != REPO or os.getenv("GITHUB_REF") != "refs/heads/main":
        raise ValueError("Unexpected GitHub repository or ref")
    posts = validate(day)
    rev = subprocess.check_output(["git","rev-parse","HEAD"],text=True).strip()
    if args.check:
        account()
        get_urls(day,posts,rev)
        print(f"Verified @{ACCOUNT} and {len(posts)} staged placements. No write to Instagram.")
        return
    cron = os.getenv("EDITORIAL_CRON", "")
    if os.getenv("GITHUB_EVENT_NAME") != "schedule" or os.getenv("GITHUB_RUN_ATTEMPT") != "1" or cron not in {f"35 {h} * * *" for h in SLOTS}:
        raise ValueError("Live publishing requires its first scheduled invocation")
    if is_serial(day):
        print("Long serial publishing stopped; preserve already published episodes, no additional long Reels")
        return
    i = due(now)
    if day < REELS_ONLY_FROM or i is None or cron != f"35 {SLOTS[i]} * * *":
        print("No due Short Film Studio Reel for this invocation")
        return
    p = next((p for p in posts if p["slot"] == i),None)
    if p is None:
        print("No eligible content for this Chișinău slot")
        return
    publish(day,p,rev)

if __name__ == "__main__":
    main()
