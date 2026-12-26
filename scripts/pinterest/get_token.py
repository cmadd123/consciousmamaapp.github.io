"""
One-time, run locally: authorize the MomRise Pinterest account and print the
refresh token + board IDs to paste into GitHub secrets.

  1. In your Pinterest developer app, add redirect URI  http://localhost:8085/
  2. python scripts/pinterest/get_token.py <APP_ID> <APP_SECRET>
  3. Approve in the browser while signed in to the MomRise Pinterest account.

Nothing is written to disk. Endpoints follow Pinterest API v5 OAuth; if
Pinterest changes them, the error printed will say so.
"""
import base64
import http.server
import json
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
    print("\nPINTEREST_REFRESH_TOKEN =", tok.get("refresh_token"))
    print("(refresh token expires in", tok.get("refresh_token_expires_in"), "seconds)\n")

    req = urllib.request.Request("https://api.pinterest.com/v5/boards?page_size=100",
                                 headers={"Authorization": f"Bearer {tok['access_token']}"})
    for b in json.loads(urllib.request.urlopen(req).read()).get("items", []):
        print(f"board  {b['id']}  {b['name']}")


if __name__ == "__main__":
    main()
