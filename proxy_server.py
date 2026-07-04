#!/usr/bin/env python3
"""
Simple local dev server with CORS proxy for FotMob API.
Serves static files AND proxies /api/fotmob/* → https://www.fotmob.com/api/*
Binds on IPv6 dual-stack (handles both [::] and 127.0.0.1).

Usage:
    python proxy_server.py [port]

Default port: 8000
"""

import sys
import os
import socket
import ssl
import json
import urllib.request
import urllib.parse
import urllib.error
from http.server import HTTPServer, SimpleHTTPRequestHandler

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8000
FOTMOB_BASE = "https://www.fotmob.com/api"

BRACKET_PREFIX = "/api/tournament/live-bracket"
MATCH_DETAILS_PREFIX = "/api/tournament/match-details"
CHECK_STREAM_PREFIX = "/api/tournament/check-stream"

# Headers that FotMob expects (mirrors your curl command)
FOTMOB_HEADERS = {
    "accept": "*/*",
    "accept-language": "id-ID,id;q=0.9,en-US;q=0.8,en;q=0.7",
    "dnt": "1",
    "user-agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/149.0.0.0 Safari/537.36"
    ),
    "sec-ch-ua": '"Google Chrome";v="149", "Chromium";v="149", "Not)A;Brand";v="24"',
    "sec-ch-ua-mobile": "?0",
    "sec-ch-ua-platform": '"macOS"',
    "sec-fetch-dest": "empty",
    "sec-fetch-mode": "cors",
    "sec-fetch-site": "same-origin",
    "referer": "https://www.fotmob.com/",
    "origin": "https://www.fotmob.com",
}


class ProxyHandler(SimpleHTTPRequestHandler):
    """Static file server + transparent API proxy."""

    def do_GET(self):
        if self.path.startswith(BRACKET_PREFIX):
            self._proxy_bracket_data()
        elif self.path.startswith(MATCH_DETAILS_PREFIX):
            self._proxy_match_details()
        elif self.path.startswith(CHECK_STREAM_PREFIX):
            self._check_stream_availability()
        else:
            super().do_GET()

    def do_OPTIONS(self):
        """Handle pre-flight CORS requests."""
        self.send_response(200)
        self._add_cors_headers()
        self.end_headers()

    # ------------------------------------------------------------------
    # Proxy logic
    # ------------------------------------------------------------------
    def _proxy_bracket_data(self):
        # Hardcode the upstream URL to completely hide it from the frontend
        upstream_url = FOTMOB_BASE + "/data/leagues?id=77&ccode3=IDN"

        print(f"[proxy] {self.path!r} → {upstream_url!r}")

        req = urllib.request.Request(upstream_url, headers=FOTMOB_HEADERS)

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = resp.read()
                status = resp.status
                content_type = resp.headers.get("Content-Type", "application/json")

            # Filter the response if it's JSON and 200 OK
            if status == 200 and b"application/json" in content_type.encode():
                try:
                    data = json.loads(body)
                    if "playoff" in data and "rounds" in data["playoff"]:
                        filtered_rounds = []
                        for r in data["playoff"]["rounds"]:
                            filtered_matchups = []
                            for m in r.get("matchups", []):
                                filtered_matchups.append({
                                    "homeTeamId": m.get("homeTeamId"),
                                    "awayTeamId": m.get("awayTeamId"),
                                    "drawOrder": m.get("drawOrder"),
                                    "stage": m.get("stage"),
                                    "bestOf": m.get("bestOf"),
                                    "winner": m.get("winner"),
                                    "homeScore": m.get("homeScore"),
                                    "awayScore": m.get("awayScore"),
                                    "homeTeam": m.get("homeTeam"),
                                    "awayTeam": m.get("awayTeam"),
                                    "homeTeamShortName": m.get("homeTeamShortName"),
                                    "awayTeamShortName": m.get("awayTeamShortName"),
                                    "tbdTeam1": m.get("tbdTeam1"),
                                    "tbdTeam2": m.get("tbdTeam2"),
                                    "matches": [
                                        {
                                            "matchId": match.get("matchId"),
                                            "home": match.get("home"),
                                            "away": match.get("away"),
                                            "pageUrl": match.get("pageUrl"),
                                            "status": {
                                                "utcTime": match.get("status", {}).get("utcTime"),
                                                "finished": match.get("status", {}).get("finished"),
                                                "started": match.get("status", {}).get("started"),
                                                "cancelled": match.get("status", {}).get("cancelled"),
                                                "awarded": match.get("status", {}).get("awarded"),
                                                "scoreStr": match.get("status", {}).get("scoreStr"),
                                                "reason": match.get("status", {}).get("reason")
                                            } if match.get("status") else None
                                        } for match in m.get("matches", [])
                                    ]
                                })
                            filtered_rounds.append({
                                "participantCount": r.get("participantCount"),
                                "stage": r.get("stage"),
                                "matchups": filtered_matchups,
                                "started": r.get("started")
                            })
                            
                        filtered_data = {"playoff": {"rounds": filtered_rounds}}
                        body = json.dumps(filtered_data).encode("utf-8")
                except Exception as parse_exc:
                    print(f"[proxy] JSON parse error: {parse_exc}")

            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self._add_cors_headers()
            self.end_headers()
            self.wfile.write(body)

        except urllib.error.HTTPError as e:
            body = e.read()
            self.send_response(e.code)
            self._add_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            print(f"[proxy] upstream HTTP error {e.code}: {e.reason}")

        except Exception as exc:
            self.send_response(502)
            self._add_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            error_body = json.dumps({"error": str(exc)}).encode()
            self.wfile.write(error_body)
            print(f"[proxy] error: {exc}")

    def _proxy_match_details(self):
        # Extract query parameters
        parsed_url = urllib.parse.urlparse(self.path)
        qs = parsed_url.query
        upstream_url = FOTMOB_BASE + "/data/matchDetails?" + qs
        print(f"[proxy] {self.path!r} → {upstream_url!r}")

        req = urllib.request.Request(upstream_url, headers=FOTMOB_HEADERS)

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                body = resp.read()
                status = resp.status
                content_type = resp.headers.get("Content-Type", "application/json")

            # Filter the matchDetails response to only include what the frontend needs
            if status == 200 and "application/json" in content_type:
                try:
                    data = json.loads(body)
                    
                    # Extract only the needed fields for tooltip:
                    # - header.status.reason.penalties
                    # - header.status.whoLostOnPenalties
                    # - general.homeTeam.name
                    # - general.awayTeam.name
                    # - content.matchFacts.infoBox.Stadium
                    
                    filtered_data = {
                        "header": {
                            "status": {
                                "reason": data.get("header", {}).get("status", {}).get("reason", {}),
                                "whoLostOnPenalties": data.get("header", {}).get("status", {}).get("whoLostOnPenalties")
                            }
                        },
                        "general": {
                            "homeTeam": {"name": data.get("general", {}).get("homeTeam", {}).get("name")},
                            "awayTeam": {"name": data.get("general", {}).get("awayTeam", {}).get("name")}
                        },
                        "content": {
                            "matchFacts": {
                                "infoBox": {
                                    "Stadium": data.get("content", {}).get("matchFacts", {}).get("infoBox", {}).get("Stadium")
                                }
                            }
                        }
                    }
                    body = json.dumps(filtered_data).encode("utf-8")
                except Exception as parse_exc:
                    print(f"[proxy] JSON parse error: {parse_exc}")

            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self._add_cors_headers()
            self.end_headers()
            self.wfile.write(body)

        except urllib.error.HTTPError as e:
            body = e.read()
            self.send_response(e.code)
            self._add_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(body)
            print(f"[proxy] upstream HTTP error {e.code}: {e.reason}")

        except Exception as exc:
            self.send_response(502)
            self._add_cors_headers()
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            error_body = json.dumps({"error": str(exc)}).encode()
            self.wfile.write(error_body)
            print(f"[proxy] Error proxying {self.path!r}: {exc}")

    def _check_stream_availability(self):
        parsed_url = urllib.parse.urlparse(self.path)
        query_params = urllib.parse.parse_qs(parsed_url.query)
        stream_url = query_params.get("url", [None])[0]
        
        if not stream_url:
            self.send_response(400)
            self._add_cors_headers()
            self.end_headers()
            self.wfile.write(b'{"error": "Missing url parameter"}')
            return
            
        try:
            req = urllib.request.Request(
                stream_url,
                headers={
                    "User-Agent": (
                        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
                        "AppleWebKit/537.36 (KHTML, like Gecko) "
                        "Chrome/149.0.0.0 Safari/537.36"
                    )
                }
            )
            # Bypass SSL certificate verification for embedindia.st self-signed certificates
            ssl_context = ssl._create_unverified_context()
            with urllib.request.urlopen(req, timeout=3.0, context=ssl_context) as response:
                status_code = response.getcode()
                available = (status_code == 200)
        except urllib.error.HTTPError as e:
            print(f"[proxy] Stream check HTTP status {e.code} for {stream_url}")
            # If the status is 404, it definitely doesn't exist.
            # If it's 403 (Forbidden) or similar, it's likely Cloudflare blocking Python, but the stream is online.
            available = (e.code != 404)
        except urllib.error.URLError as e:
            print(f"[proxy] Stream check URL error for {stream_url}: {e}")
            reason_str = str(e.reason).lower()
            # If it is an SSL error, the server is up but certificate verification failed.
            if "ssl" in reason_str or "certificate" in reason_str:
                available = True
            else:
                available = False
        except Exception as e:
            print(f"[proxy] Stream check connection failed for {stream_url}: {e}")
            available = False
            
        self.send_response(200)
        self._add_cors_headers()
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"available": available}).encode("utf-8"))

    def _add_cors_headers(self):
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")

    def log_message(self, fmt, *args):
        # Suppress verbose static file logs, keep proxy logs
        if not (self.path.startswith(BRACKET_PREFIX) or self.path.startswith(MATCH_DETAILS_PREFIX)):
            pass  # comment out to re-enable static file logs
        else:
            super().log_message(fmt, *args)


class DualStackHTTPServer(HTTPServer):
    """HTTPServer that binds on IPv6 with dual-stack (accepts IPv4 too)."""
    address_family = socket.AF_INET6

    def server_bind(self):
        # Allow restart without "Address already in use"
        self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        # Dual-stack: also accept IPv4 connections on this IPv6 socket
        self.socket.setsockopt(socket.IPPROTO_IPV6, socket.IPV6_V6ONLY, 0)
        super().server_bind()


if __name__ == "__main__":
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    server = DualStackHTTPServer(("::", PORT), ProxyHandler)
    print(f"✅  Dev server running at  http://localhost:{PORT}  AND  http://[::1]:{PORT}")
    print(f"📡  Bracket proxy at       http://[::1]:{PORT}{BRACKET_PREFIX}")
    print(f"📡  Match details proxy at http://[::1]:{PORT}{MATCH_DETAILS_PREFIX}")
    print("    Press Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n🛑  Server stopped.")
