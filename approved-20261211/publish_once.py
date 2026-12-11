import hashlib
import json
import os
import re
import time
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

EXPECTED_REPO = "Ion08/the-business-reveal-autopost"
EXPECTED_BRANCH = "refs/heads/publish-approved-20261211"
EXPECTED_ACCOUNT = "thebusinessreveal"
EXPECTED_IG_ID = "17841426153154908"
HERE = Path(__file__).resolve().parent
CAPTIONS = {
    "lululemon": "lululemon launched its first running shoe in 2022. On Dec 8, 2026, it announced plans to exit footwear. In that same report, Americas comparable sales were down 19% year over year. That’s a regional figure across the business, not a readout of shoe sales or proof of why it’s leaving.",
    "mcdonalds": "“Ask my landlord.” In a conventional McDonald’s franchise, the person running the restaurant can pay McDonald’s rent. McDonald’s reported $10.442 billion in franchise rent in 2025. That’s revenue, not profit. Fictional scene, real number.",
}
ASSETS = ["lululemon-01.jpg", "lululemon-02.jpg", "lululemon-03.jpg", "mcdonalds-reel.mp4"]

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

def sources():
    sha = os.environ["GITHUB_SHA"]
    if not re.fullmatch(r"[0-9a-f]{40}", sha):
        raise RuntimeError("Unexpected GitHub revision")
    manifest = json.loads((HERE/"sha256.json").read_text())
    if list(manifest) != ASSETS:
        raise RuntimeError("Unexpected asset set")
    result = {}
    for fname in ASSETS:
        raw = f"https://raw.githubusercontent.com/{EXPECTED_REPO}/{sha}/approved-20261211/{fname}"
        target = manifest[fname]
        if hashlib.sha256((HERE/fname).read_bytes()).hexdigest() != target:
            raise RuntimeError(f"Checked-out file hash mismatch: {fname}")
        for attempt in range(6):
            try:
                with urlopen(raw, timeout=30) as response:
                    b = response.read(12_000_000)
                if hashlib.sha256(b).hexdigest() == target:
                    break
            except URLError:
                pass
            time.sleep(4)
        else:
            raise RuntimeError(f"Public staging verification failed: {fname}")
        result[fname] = raw
    return result

def main():
    if any([
        os.environ.get("GITHUB_REPOSITORY") != EXPECTED_REPO,
        os.environ.get("GITHUB_REF") != EXPECTED_BRANCH,
        os.environ.get("GITHUB_RUN_ATTEMPT") != "1",
        (HERE/"GO").read_text().strip() != "LULULEMON_CAROUSEL_AND_MCDONALDS_REEL_ONLY"
    ]):
        raise RuntimeError("One-shot publishing gate did not match")
    me = req("GET", "me", {"fields": "user_id,username"})
    ig = str(me.get("user_id") or me.get("id"))
    if ig != EXPECTED_IG_ID or me.get("username") != EXPECTED_ACCOUNT:
        raise RuntimeError("GitHub secret does not belong to @thebusinessreveal")
    quota = req("GET", f"{ig}/content_publishing_limit", {"fields": "quota_usage,config"}).get("data", [])
    if not quota:
        raise RuntimeError("Instagram did not return publishing access")
    used = quota[0].get("quota_usage")
    total = (quota[0].get("config") or {}).get("quota_total")
    if isinstance(used,int) and isinstance(total,int) and total-used < 2:
        raise RuntimeError("Fewer than two publishing slots available")
    previous = req("GET", f"{ig}/media", {"fields": "id,caption,permalink,media_type,media_product_type", "limit": 40}).get("data", [])
    urls = sources()
    failures = []
    for kind in ("lululemon", "mcdonalds"):
        cap = CAPTIONS[kind]
        matched = next((p for p in previous if p.get("caption") == cap), None)
        if matched:
            print(f"VERIFIED_EXISTING {kind} {matched.get('permalink','')} ({matched['id']})", flush=True)
            continue
        try:
            if kind == "lululemon":
                children = []
                for fname in ASSETS[:3]:
                    ch = ident(req("POST", f"{ig}/media", {"image_url": urls[fname], "is_carousel_item": "true"}))
                    wait_ready(ch)
                    children.append(ch)
                params = {"media_type": "CAROUSEL", "children": ",".join(children), "caption": cap}
            else:
                params = {"media_type": "REELS", "video_url": urls[ASSETS[3]], "caption": cap, "share_to_feed": "true"}
            parent = ident(req("POST", f"{ig}/media", params))
            wait_ready(parent)
            print(f"PUBLISH_ATTEMPT {kind} container={parent}", flush=True)
            published = ident(req("POST", f"{ig}/media_publish", {"creation_id": parent}))
            print(f"PUBLISHED_ID {kind} {published}", flush=True)
            for _ in range(5):
                post = req("GET", published, {"fields": "id,permalink,username,media_type,media_product_type"})
                if post.get("permalink"):
                    break
                time.sleep(4)
            if post.get("username") and post["username"] != EXPECTED_ACCOUNT:
                raise RuntimeError("Published account could not be confirmed")
            if not post.get("permalink"):
                raise RuntimeError("Meta gave a publication ID but no verified permalink")
            print(f"VERIFIED_PUBLISHED {kind} {post['permalink']}", flush=True)
        except Exception as e:
            failures.append(kind)
            print(f"NOT_VERIFIED {kind} {e}", flush=True)
    if failures:
        raise SystemExit(1)

if __name__ == "__main__":
    main()

