#!/usr/bin/env python3
"""
scripts/etsy_oauth.py — one-time OAuth2/PKCE flow for Etsy Open API v3.

Produces the ETSY_OAUTH_TOKEN needed by engine/etsy_client.py, plus a
refresh token and your numeric ETSY_SHOP_ID.

Prerequisites
-------------
1. In your Etsy app settings (Manage your apps -> your app), add this exact
   redirect URI:  http://localhost:3003/oauth/redirect
2. Export your keystring (the "ETSY_API_KEY" from app creation):
       export ETSY_KEYSTRING="your_keystring_here"

Usage
-----
    python scripts/etsy_oauth.py

It will open your browser to Etsy's authorization page. Log in, approve the
scopes, and you'll be redirected back to localhost — the script catches that
automatically and prints the tokens + shop id to export.

Notes
-----
* Etsy v3 access tokens look like "{user_id}.{token}" — that ENTIRE string
  (including the dot) is your ETSY_OAUTH_TOKEN / Bearer token.
* Access tokens expire (Etsy's current lifetime is ~1 hour); the refresh
  token is long-lived. This script prints both — store the refresh token
  somewhere safe even though engine/etsy_client.py doesn't use it yet.
* Etsy's user-shops endpoint (used to auto-fetch shop id) requires
  "x-api-key: keystring:shared_secret" rather than the bare keystring most
  other endpoints accept. Set ETSY_SHARED_SECRET to enable auto-fetch, or
  just look up your shop_id manually (see printed instructions if skipped).
* Scopes requested: listings_w (create/edit listings — what the publisher
  needs), listings_r and shops_r (read access, used here just to fetch your
  shop id and to inspect listings if you ever need to).
"""

from __future__ import annotations

import base64
import hashlib
import http.server
import os
import secrets
import sys
import threading
import urllib.parse
import webbrowser

import httpx

REDIRECT_URI = "http://localhost:3003/oauth/redirect"
SCOPES = "listings_w listings_r shops_r"
AUTH_URL = "https://www.etsy.com/oauth/connect"
TOKEN_URL = "https://api.etsy.com/v3/public/oauth/token"


def _b64url(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


class _CallbackHandler(http.server.BaseHTTPRequestHandler):
    result: dict = {}

    def do_GET(self) -> None:  # noqa: N802
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        _CallbackHandler.result = {k: v[0] for k, v in params.items()}
        self.send_response(200)
        self.send_header("Content-Type", "text/html")
        self.end_headers()
        if "code" in params:
            msg = "<h2>Etsy authorized ✅ — you can close this tab and return to the terminal.</h2>"
        else:
            msg = f"<h2>Authorization failed</h2><pre>{params}</pre>"
        self.wfile.write(msg.encode("utf-8"))

    def log_message(self, *args) -> None:  # silence default request logging
        pass


def main() -> int:
    keystring = os.environ.get("ETSY_KEYSTRING") or os.environ.get("ETSY_API_KEY")
    if not keystring:
        print("Set ETSY_KEYSTRING (or ETSY_API_KEY) to your app's keystring first.")
        return 1

    # --- PKCE pair --------------------------------------------------------
    verifier = _b64url(secrets.token_bytes(32))                       # 43 chars
    challenge = _b64url(hashlib.sha256(verifier.encode("ascii")).digest())
    state = _b64url(secrets.token_bytes(16))

    auth_params = {
        "response_type": "code",
        "client_id": keystring,
        "redirect_uri": REDIRECT_URI,
        "scope": SCOPES,
        "state": state,
        "code_challenge": challenge,
        "code_challenge_method": "S256",
    }
    auth_url = f"{AUTH_URL}?{urllib.parse.urlencode(auth_params)}"

    # --- Local server to catch the redirect --------------------------------
    server = http.server.HTTPServer(("localhost", 3003), _CallbackHandler)
    thread = threading.Thread(target=server.handle_request, daemon=True)
    thread.start()

    print("Opening your browser for Etsy authorization...\n")
    print(f"If it doesn't open automatically, visit:\n{auth_url}\n")
    webbrowser.open(auth_url)

    thread.join(timeout=180)
    server.server_close()
    result = _CallbackHandler.result
    if not result:
        print("Timed out waiting for the redirect.")
        return 1
    if "code" not in result:
        print(f"Authorization failed: {result}")
        return 1
    if result.get("state") != state:
        print("State mismatch — possible CSRF, aborting.")
        return 1

    code = result["code"]
    print("Got authorization code, exchanging for tokens...\n")

    # --- Token exchange ------------------------------------------------------
    resp = httpx.post(TOKEN_URL, json={
        "grant_type": "authorization_code",
        "client_id": keystring,
        "redirect_uri": REDIRECT_URI,
        "code": code,
        "code_verifier": verifier,
    })
    if resp.status_code != 200:
        print(f"Token exchange failed [{resp.status_code}]: {resp.text}")
        return 1
    data = resp.json()
    access_token = data["access_token"]
    refresh_token = data["refresh_token"]
    user_id = access_token.split(".")[0]

    # --- Fetch shop id ---------------------------------------------------------
    # NOTE: this endpoint rejects a bare keystring — Etsy requires
    # "x-api-key: keystring:shared_secret" here (undocumented quirk found
    # during testing; most other endpoints accept the bare keystring fine).
    shared_secret = os.environ.get("ETSY_SHARED_SECRET")
    shop_id = None
    if shared_secret:
        shops_resp = httpx.get(
            f"https://api.etsy.com/v3/application/users/{user_id}/shops",
            headers={"x-api-key": f"{keystring}:{shared_secret}",
                     "Authorization": f"Bearer {access_token}"},
        )
        if shops_resp.status_code == 200:
            shop_id = shops_resp.json().get("shop_id")
        else:
            print(f"Shop lookup failed [{shops_resp.status_code}]: {shops_resp.text}")
    else:
        print("ETSY_SHARED_SECRET not set — skipping shop id auto-fetch.\n"
              "Get it from etsy.com/shop/YourShopName page source (search for shop_id),\n"
              "or: curl 'https://api.etsy.com/v3/application/shops?shop_name=YourShopName' "
              "-H 'x-api-key: KEYSTRING:SHARED_SECRET'")

    print("=" * 70)
    print("SUCCESS — export these:\n")
    print(f'export ETSY_OAUTH_TOKEN="{access_token}"')
    if shop_id:
        print(f'export ETSY_SHOP_ID="{shop_id}"')
    else:
        print("# Could not auto-fetch shop id — check the response below")
        print(shops_resp.text)
    print(f"\n# Refresh token (save this securely, ~1hr access token lifetime):")
    print(f'# ETSY_REFRESH_TOKEN="{refresh_token}"')
    print("=" * 70)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
