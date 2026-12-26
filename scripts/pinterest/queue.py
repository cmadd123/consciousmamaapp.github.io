"""
Weekly: propose the next batch of pins for a human to approve.

Pinterest's developer guidelines require that for scheduled publishing "the
end user must choose each Pin to be published". So nothing posts until a
person approves it: this script writes batches/<date>.json into the state
checkout, and the workflow opens a pull request against the
`pinterest-state` branch. Merging the PR approves every pin left in it.
To reject one, delete its entry in the PR (and add its slug to skip.txt if
it should never be proposed again).

Usage: python scripts/pinterest/queue.py <state_dir> [--size N]
"""
import argparse
import datetime as dt
import json
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import pinlib  # noqa: E402


def board_for(category, board_map):
    for key, board in board_map.items():
        if key.lower() in (category or "").lower():
            return board
    return board_map.get("*", "")


def used_slugs(state):
    used = set()
    bdir = os.path.join(state, "batches")
    if os.path.isdir(bdir):
        for f in os.listdir(bdir):
            if f.endswith(".json"):
                used.update(p["slug"] for p in json.load(open(os.path.join(bdir, f), encoding="utf-8")))
    skip = os.path.join(state, "skip.txt")
    if os.path.exists(skip):
        used.update(l.strip() for l in open(skip, encoding="utf-8") if l.strip() and not l.startswith("#"))
    return used


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("state")
    ap.add_argument("--size", type=int, default=int(os.environ.get("PIN_BATCH_SIZE", "14")))
    a = ap.parse_args()
    board_map = json.loads(os.environ.get("PINTEREST_BOARD_MAP") or "{}")
    if os.environ.get("PINTEREST_BOARD_ID"):
        board_map.setdefault("*", os.environ["PINTEREST_BOARD_ID"])

    used = used_slugs(a.state)
    fresh = [r for r in pinlib.catalog() if r["slug"] not in used]
    # rotate categories so a week isn't all desserts
    by_cat = {}
    for r in fresh:
        by_cat.setdefault(r["category"] or "Other", []).append(r)
    picks = []
    while len(picks) < a.size and any(by_cat.values()):
        for cat in sorted(by_cat):
            if by_cat[cat] and len(picks) < a.size:
                picks.append(by_cat[cat].pop(0))
    if not picks:
        print("nothing new to queue")
        return 0

    today = dt.date.today().isoformat()
    batch = []
    for r in picks:
        t = pinlib.pin_text(r, board=(r["category"] or "recipes").lower().replace(" ", "-"))
        batch.append({"slug": r["slug"], "board_id": board_for(r["category"], board_map),
                      "image_url": f'{pinlib.SITE}/r/{r["slug"]}/pin.png', **t})
    os.makedirs(os.path.join(a.state, "batches"), exist_ok=True)
    out = os.path.join(a.state, "batches", f"{today}.json")
    json.dump(batch, open(out, "w", encoding="utf-8"), indent=2, ensure_ascii=False)

    md = [f"## Pinterest batch {today}: {len(batch)} pins", "",
          "Merging this PR approves every pin below. They post a few per day.",
          "To drop one, delete its entry from the JSON file in this PR before merging.", ""]
    for p in batch:
        md += [f"### {p['title']}", f"![{p['alt_text']}]({p['image_url']})", "",
               f"> {p['description']}", "", f"Link: {p['link']}",
               f"Board: `{p['board_id'] or 'MISSING: set PINTEREST_BOARD_ID / PINTEREST_BOARD_MAP'}`", ""]
    open(os.path.join(a.state, "BATCH.md"), "w", encoding="utf-8").write("\n".join(md))
    print(f"queued {len(batch)} -> {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
