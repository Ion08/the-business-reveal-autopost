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

def wait_ready(i):
    for _ in range(48):
        data = req("GET", i, {"fields": "status_code"})
        status = data.get("status_code")
        if status == "FINISHED":
            return
        if status in ("ERROR", "EXPIRED", "PUBLISHED"):
            raise RuntimeError(f"Container {i}: {status}")
        time.sleep(3)
    raise RuntimeError(f"Container {i} did not finish processing")


def validate(day):
    root = Path("queue") / day
    manifest = root / "manifest.json"
    if not manifest.is_file():
        return []
    posts = json.loads(manifest.read_text())
    kinds = KINDS if day >= REELS_ONLY_FROM else LEGACY_KINDS
    slots = set()
    captions = set()
    used_assets = set()
    for p in posts:
        i = p["slot"]
        names = p["assets"]
        cap = p["caption"].strip()
        if type(i) is not int or i not in range(5) or i in slots or p["kind"] != kinds[i]:
            raise ValueError("Invalid or duplicate editorial slot")
        if day >= REELS_ONLY_FROM and p.get("format") != STUDIO_FORMAT:
            raise ValueError("Studio Reel format is required")
        if not cap or len(cap) > 2200 or cap in captions or p["fact_checked"] != day:
            raise ValueError("Caption or fact-check date invalid")
        if not p["sources"] or any(urlparse(u).scheme != "https" or not urlparse(u).hostname for u in p["sources"]):
            raise ValueError("Source links required")
        suffix = "mp4" if p["kind"] == "reel" else "jpg"
        if (suffix == "mp4" and len(names) != 1) or (suffix == "jpg" and not 3 <= len(names) <= 5):
            raise ValueError("Incorrect media count")
        for name, digest in names.items():
            if not re.fullmatch(r"[A-Za-z0-9_-]+\." + suffix, name) or name in used_assets:
                raise ValueError("Invalid or reused asset")
            file = root / name
            if not file.is_file() or not 0 < file.stat().st_size <= 12_000_000 or hashlib.sha256(file.read_bytes()).hexdigest() != digest:
                raise ValueError("Invalid staged asset or hash")
            used_assets.add(name)
        slots.add(i)
        captions.add(cap)
    return posts

def get_urls(day, posts, rev):
    if not re.fullmatch(r"[0-9a-f]{40}", rev):
        raise ValueError("Invalid media revision")
    urls = {}
    for p in posts:
        for name, digest in p["assets"].items():
            url = f"https://raw.githubusercontent.com/{REPO}/{rev}/queue/{day}/{name}"
            with urlopen(url, timeout=30) as response:
                if hashlib.sha256(response.read(12_000_001)).hexdigest() != digest:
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
            ["ffprobe", "-v", "error", "-show_entries", "format=duration:stream=codec_type,duration", "-of", "json", str(file)],
            stderr=subprocess.PIPE, timeout=15, text=True,
        ))
        streams = probe["streams"]
        if sorted(s["codec_type"] for s in streams) != ["audio", "video"]:
            raise ValueError("Expected one video and one audio stream")
        durations = [float(probe["format"]["duration"])] + [float(s["duration"]) for s in streams]
        if not all(0 < d < 12.0 for d in durations):
            raise ValueError("Studio Reel runtime must be strictly under 12 seconds")
    except (OSError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        raise ValueError("Unable to verify Studio Reel runtime") from exc


def publish(day, p, rev):
    if p.get("kind") != "reel" or p.get("format") != STUDIO_FORMAT:
        raise ValueError("Only Short Film Studio Reels may be published")
    key = f"{day}/{p['slot']}"
    state = json.loads(STATE.read_text()) if STATE.exists() else {}
    if key in state:
        if state[key]["status"] == "published":
            print(f"ALREADY_PUBLISHED {key} {state[key].get('permalink','')}")
            return
        raise ValueError("Unresolved publishing attempt; inspect Instagram before retrying")
    verify_reel_length(day, p)
    q = account()
    used,total = q.get("quota_usage"),(q.get("config") or {}).get("quota_total")
    if isinstance(used,int) and isinstance(total,int) and used >= total:
        raise ValueError("Instagram publishing quota exhausted")
    previous = req("GET", f"{IG}/media", {"fields":"id,caption,permalink","limit":50}).get("data",[])
    matched = next((x for x in previous if x.get("caption") == p["caption"] and x.get("permalink")), None)
    if matched:
        state[key] = {"status":"published","permalink":matched["permalink"],"id":ident(matched)}
        save(state)
        print(f"VERIFIED_EXISTING {key} {matched['permalink']}")
        return
    urls = list(get_urls(day,[p],rev).values())
    params = {"media_type":"REELS","video_url":urls[0],"share_to_feed":"true"}
    parent = ident(req("POST",f"{IG}/media",dict(params,caption=p["caption"])))
    wait_ready(parent)
    state[key] = {"status":"attempting","container":parent}
    save(state)
    mid = ident(req("POST",f"{IG}/media_publish",{"creation_id":parent}))
    for _ in range(5):
        post = req("GET",mid,{"fields":"id,permalink,username"})
        if post.get("permalink"):
            break
        time.sleep(4)
    if not post.get("permalink") or post.get("username", ACCOUNT) != ACCOUNT:
        raise ValueError("Instagram publication permalink not verified")
    state[key] = {"status":"published","permalink":post["permalink"],"id":mid}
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
