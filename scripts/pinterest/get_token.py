"""
One-time, run locally: authorize the MomRise Pinterest account and print the
refresh token + board IDs to paste into GitHub secrets.

  1. In your Pinterest developer app, add redirect URI  http://localhost:8085/
  2. python scripts/pinterest/get_token.py <APP_ID> <APP_SECRET> [--save]
  3. Approve in the browser while signed in to the MomRise Pinterest account.

--save stores the app id, secret, refresh token and a category->board map as
GitHub Actions secrets via the `gh` CLI (nothing is printed or written to disk).
Board matching: a board whose name contains "breakfast", "snack" or "dinner"
gets those recipes; "Main Course" goes to the dinner board; everything else
goes to a board named like "recipe", else the first board.

Without --save, nothing is written to disk. Endpoints follow Pinterest API v5 OAuth; if
Pinterest changes them, the error printed will say so.
"""
import base64
import http.server
import json
import subprocess
import sys
import urllib.parse
import urllib.request
import webbrowser

REDIRECT = "http://localhost:8085/"
SCOPES = "boards:read,pins:read,pins:write"


def main():
    app_id, secret = sys.argv[1], sys.argv[2]
    url = "https://www.pinterest.com/oauth/?" + urllib.parse.urlencode(
        {"client_id": app_id, "redirect_uri": REDIRECT, "response_type": "code", "scope": SCOPES})
    got = {}

    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(self):
            got.update(urllib.parse.parse_qs(urllib.parse.urlparse(self.path).query))
            self.send_response(200); self.end_headers()
            self.wfile.write(b"Done. You can close this tab and go back to the terminal.")

        def log_message(self, *a):
            pass

    print("Opening:", url)
    webbrowser.open(url)
    http.server.HTTPServer(("localhost", 8085), H).handle_request()
    if "code" not in got:
        raise SystemExit(f"No code returned: {got}")

    basic = base64.b64encode(f"{app_id}:{secret}".encode()).decode()
    body = urllib.parse.urlencode({"grant_type": "authorization_code", "code": got["code"][0],
                                   "redirect_uri": REDIRECT}).encode()
    req = urllib.request.Request("https://api.pinterest.com/v5/oauth/token", data=body, method="POST",
                                 headers={"Authorization": f"Basic {basic}",
                                          "Content-Type": "application/x-www-form-urlencoded"})
    tok = json.loads(urllib.request.urlopen(req).read())
    save = "--save" in sys.argv
    if not save:
        print("\nPINTEREST_REFRESH_TOKEN =", tok.get("refresh_token"))
    print("(refresh token expires in", tok.get("refresh_token_expires_in"), "seconds)\n")

    req = urllib.request.Request("https://api.pinterest.com/v5/boards?page_size=100",
                                 headers={"Authorization": f"Bearer {tok['access_token']}"})
    boards = json.loads(urllib.request.urlopen(req).read()).get("items", [])
    for b in boards:
        print(f"board  {b['id']}  {b['name']}")
    if not save:
        return
    if not boards:
        raise SystemExit("No boards on this account yet. Create them on Pinterest, then rerun.")

    def find(word):
        return next((b["id"] for b in boards if word in b["name"].lower()), None)

    bmap = {}
    for key, word in [("Breakfast", "breakfast"), ("Snack", "snack"), ("Dinner", "dinner"),
                      ("Main Course", "dinner")]:
        if find(word):
            bmap[key] = find(word)
    bmap["*"] = find("recipe") or boards[0]["id"]
    print("\nBoard map:", {k: next(b["name"] for b in boards if b["id"] == v) for k, v in bmap.items()})

    for name, val in [("PINTEREST_APP_ID", app_id), ("PINTEREST_APP_SECRET", secret),
                      ("PINTEREST_REFRESH_TOKEN", tok["refresh_token"]),
                      ("PINTEREST_BOARD_ID", bmap["*"]), ("PINTEREST_BOARD_MAP", json.dumps(bmap))]:
        subprocess.run(["gh", "secret", "set", name, "--repo", "cmadd123/consciousmamaapp.github.io"],
                       input=val, text=True, check=True)
        print("saved", name)
    print("\nAll set. Tell Claude to run the queue workflow.")


if __name__ == "__main__":
    main()
