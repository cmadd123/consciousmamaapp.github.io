"""
Daily: post the next few APPROVED pins through the official Pinterest API v5.

Approved = present in batches/*.json on the `pinterest-state` branch (that
is, merged by a person; see queue.py). Posts at most PINS_PER_RUN per run so
the account never floods (Pinterest spam policy). Records only our own
bookkeeping in posted.json (slug + date): Pinterest's developer guidelines
forbid storing data read back from the API, so nothing from API responses is
kept.

Env (GitHub Actions secrets):
  PINTEREST_APP_ID, PINTEREST_APP_SECRET, PINTEREST_REFRESH_TOKEN
  PINS_PER_RUN (default 2), DRY_RUN=1 to print instead of post.

Usage: python scripts/pinterest/publish.py <state_dir>
"""
import base64
import datetime as dt
import json
import os
import sys
import urllib.error
import urllib.parse
import urllib.request

API = "https://api.pinterest.com/v5"


def http(method, url, headers=None, data=None):
    req = urllib.request.Request(url, method=method, headers=headers or {}, data=data)
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            body = r.read()
            return r.status, (json.loads(body) if body else {})
    except urllib.error.HTTPError as e:
        body = e.read().decode("utf-8", "replace")
        return e.code, {"error": body[:500]}


def access_token():
    app_id, secret = os.environ["PINTEREST_APP_ID"], os.environ["PINTEREST_APP_SECRET"]
    basic = base64.b64encode(f"{app_id}:{secret}".encode()).decode()
    body = urllib.parse.urlencode({"grant_type": "refresh_token",
                                   "refresh_token": os.environ["PINTEREST_REFRESH_TOKEN"]}).encode()
    code, j = http("POST", f"{API}/oauth/token",
                   {"Authorization": f"Basic {basic}", "Content-Type": "application/x-www-form-urlencoded"}, body)
    if code != 200 or "access_token" not in j:
        raise SystemExit(f"token refresh failed ({code}): {j}")
    if j.get("refresh_token") and j["refresh_token"] != os.environ["PINTEREST_REFRESH_TOKEN"]:
        print("::warning::Pinterest issued a new refresh token; update the PINTEREST_REFRESH_TOKEN secret.")
    return j["access_token"]


def image_live(url):
    code, _ = http("HEAD", url)
    return code == 200


def main():
    state = sys.argv[1]
    per_run = int(os.environ.get("PINS_PER_RUN", "2"))
    dry = os.environ.get("DRY_RUN") == "1"
    posted_path = os.path.join(state, "posted.json")
    posted = json.load(open(posted_path, encoding="utf-8")) if os.path.exists(posted_path) else []
    done = {p["slug"] for p in posted}

    approved = []
    bdir = os.path.join(state, "batches")
    for f in sorted(os.listdir(bdir)) if os.path.isdir(bdir) else []:
        if f.endswith(".json"):
            approved += json.load(open(os.path.join(bdir, f), encoding="utf-8"))
    todo = [p for p in approved if p["slug"] not in done][:per_run]
    if not todo:
        print("no approved pins waiting")
        return 0

    token = None if dry else access_token()
    failures = 0
    for p in todo:
        if not p.get("board_id"):
            print(f"::error::{p['slug']}: no board_id (set PINTEREST_BOARD_ID or PINTEREST_BOARD_MAP)")
            failures += 1
            continue
        if not image_live(p["image_url"]):
            print(f"::warning::{p['slug']}: card not live yet at {p['image_url']}; will retry next run")
            continue
        body = {"board_id": p["board_id"], "title": p["title"], "description": p["description"],
                "link": p["link"], "alt_text": p["alt_text"],
                "media_source": {"source_type": "image_url", "url": p["image_url"]}}
        if dry:
            print("DRY_RUN would post:", json.dumps(body)[:300])
            continue
        code, j = http("POST", f"{API}/pins",
                       {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
                       json.dumps(body).encode())
        if code in (200, 201):
            posted.append({"slug": p["slug"], "posted_at": dt.datetime.utcnow().isoformat(timespec="seconds") + "Z"})
            print(f"posted {p['slug']}")
        else:
            failures += 1
            print(f"::error::{p['slug']}: Pinterest returned {code}: {j}")
    if not dry:
        json.dump(posted, open(posted_path, "w", encoding="utf-8"), indent=2)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
