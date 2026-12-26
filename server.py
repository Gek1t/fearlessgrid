"""FearlessGrid HTTP API & Static Tactical Terminal Server.

Zero-dependency Python 3.11+/3.14 standard-library server (`http.server`) that:
  - Loads real parsed GRID LoL telemetry via `engine.grid_ingestor.load_or_build_bundle()`
    (or gracefully falls back to the license-compliant synthetic demo bundle if
    raw GRID files are absent on a judge's machine).
  - Exposes clean JSON endpoints (`/api/health`, `/api/teams`, `/api/champions`,
    `/api/scout`, `/api/draft/evaluate`, `/api/draft/brief`, `/api/ingest/upload`).
  - Serves the pure Swiss International Style frontend from `web/`.

Usage:
    python server.py --port 8765
    python server.py --port 8765 --data-dir ../_external_grid_data/stl-hackathon-2026-grid-starter
"""

from __future__ import annotations

import argparse
import json
import mimetypes
import os
import re
import sys
import traceback
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

# Ensure repo root is on sys.path when launched directly from PyCharm or CLI
REPO_ROOT = Path(__file__).resolve().parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from engine.fearless_engine import DraftRuleError, FearlessSeriesState
from engine.scouting_engine import ScoutingEngine
from engine.winrate_model import DraftWinrateModel

MAX_UPLOAD_BYTES = 40 * 1024 * 1024  # 40 MB safety cap for .jsonl.zst / .json uploads


class FearlessAppContext:
    """Shared read-mostly application context holding parsed GRID bundle & engines."""

    def __init__(
        self,
        bundle: dict[str, Any],
        web_dir: Path | None = None,
    ) -> None:
        self.bundle = bundle
        self.winrate_model = DraftWinrateModel(bundle)
        self.scouting_engine = ScoutingEngine(bundle, winrate_model=self.winrate_model)
        self.web_dir = (web_dir or (REPO_ROOT / "web")).resolve()
        self._teams_payload_cache: dict[str, Any] | None = None

    def get_teams_payload(self) -> dict[str, Any]:
        if self._teams_payload_cache is None:
            self._teams_payload_cache = self.scouting_engine.list_teams_payload()
        return self._teams_payload_cache

    def get_health_payload(self) -> dict[str, Any]:
        summary = dict(self.bundle.get("summary") or {})
        teams = self.bundle.get("teams") or {}
        champs = self.bundle.get("champions") or {}
        return {
            "status": "ok",
            "mode": self.scouting_engine.mode,
            "is_synthetic_fallback": self.scouting_engine.is_synthetic_fallback,
            "license_notice": self.scouting_engine.license_notice,
            "summary": summary,
            "global_stats": dict(self.bundle.get("global_stats") or {}),
            "series_count": int(summary.get("total_series_files", summary.get("valid_series_count", 0))),
            "valid_games_count": int(summary.get("total_valid_games", 0)),
            "teams_count": int(summary.get("teams_count", len(teams))),
            "champions_count": int(summary.get("champions_count", len(champs))),
            "cloud9_team_id": str(summary.get("cloud9_team_id", "47351")),
        }


def _parse_multipart_file(content_type: str, raw_body: bytes) -> tuple[str, bytes]:
    """Extract `(filename, file_bytes)` from multipart/form-data without deprecated `cgi`."""
    match = re.search(r'boundary=(?:"([^"]+)"|([^\s;]+))', content_type)
    if not match:
        return "upload.jsonl", raw_body
    boundary = (match.group(1) or match.group(2)).encode("latin-1")
    delimiter = b"--" + boundary
    parts = raw_body.split(delimiter)
    for part in parts[1:]:
        if part.startswith(b"--"):
            break
        header_end = part.find(b"\r\n\r\n")
        sep_len = 4
        if header_end == -1:
            header_end = part.find(b"\n\n")
            sep_len = 2
        if header_end == -1:
            continue
        headers_blob = part[:header_end].decode("utf-8", errors="replace")
        body_blob = part[header_end + sep_len :]
        if body_blob.endswith(b"\r\n"):
            body_blob = body_blob[:-2]
        elif body_blob.endswith(b"\n"):
            body_blob = body_blob[:-1]
        fn_match = re.search(r'filename="([^"]+)"', headers_blob)
        if fn_match:
            return Path(fn_match.group(1)).name, body_blob
    return "upload.jsonl", raw_body


def _make_handler(ctx: FearlessAppContext) -> type[BaseHTTPRequestHandler]:
    class FearlessRequestHandler(BaseHTTPRequestHandler):
        server_version = "FearlessGrid/1.0"

        def log_message(self, format: str, *args: Any) -> None:
            # Keep stderr concise and clean in CLI/test output
            if os.environ.get("FEARLESSGRID_QUIET") == "1":
                return
            sys.stderr.write(f"[FearlessGrid] {self.address_string()} - {format % args}\n")

        def _send_cors_headers(self) -> None:
            self.send_header("Access-Control-Allow-Origin", "*")
            self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
            self.send_header("Access-Control-Allow-Headers", "Content-Type, X-Filename")

        def _send_json(self, payload: Any, status: int = HTTPStatus.OK) -> None:
            body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self._send_cors_headers()
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _send_bytes(
            self,
            data: bytes,
            content_type: str,
            status: int = HTTPStatus.OK,
            extra_headers: dict[str, str] | None = None,
        ) -> None:
            self.send_response(status)
            self._send_cors_headers()
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(data)))
            if extra_headers:
                for k, v in extra_headers.items():
                    self.send_header(k, v)
            self.end_headers()
            self.wfile.write(data)

        def _read_body(self) -> bytes:
            length_str = self.headers.get("Content-Length", "0")
            try:
                length = int(length_str)
            except ValueError:
                length = 0
            if length < 0 or length > MAX_UPLOAD_BYTES:
                raise ValueError(f"Request body exceeds {MAX_UPLOAD_BYTES // (1024 * 1024)} MB safety limit.")
            return self.rfile.read(length) if length > 0 else b""

        def _read_json_body(self) -> dict[str, Any]:
            raw = self._read_body()
            if not raw:
                return {}
            parsed = json.loads(raw.decode("utf-8"))
            if not isinstance(parsed, dict):
                raise ValueError("JSON request body must be an object.")
            return parsed

        def do_OPTIONS(self) -> None:
            self.send_response(HTTPStatus.NO_CONTENT)
            self._send_cors_headers()
            self.send_header("Content-Length", "0")
            self.end_headers()

        def do_GET(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/") or "/"
            query = parse_qs(parsed.query)

            try:
                if path == "/api/health":
                    self._send_json(ctx.get_health_payload())
                    return
                if path == "/api/teams":
                    self._send_json(ctx.get_teams_payload())
                    return
                if path == "/api/champions":
                    self._send_json({"champions": ctx.scouting_engine.list_champions()})
                    return
                if path == "/api/scout":
                    team_id = (query.get("team") or [ctx.scouting_engine._cloud9_id()])[0]
                    vs_id = (query.get("vs") or [None])[0]
                    dossier = ctx.scouting_engine.build_scouting_dossier(team_id, vs_team_id=vs_id)
                    self._send_json(dossier)
                    return
                if path.startswith("/api/"):
                    self._send_json({"error": f"Unknown API endpoint: {path}"}, status=HTTPStatus.NOT_FOUND)
                    return
                self._serve_static(parsed.path)
            except Exception as exc:
                self._send_json(
                    {"error": str(exc), "type": type(exc).__name__},
                    status=HTTPStatus.INTERNAL_SERVER_ERROR,
                )

        def do_POST(self) -> None:
            parsed = urlparse(self.path)
            path = parsed.path.rstrip("/")
            query = parse_qs(parsed.query)

            try:
                if path == "/api/draft/evaluate":
                    body = self._read_json_body()
                    state = FearlessSeriesState.from_dict(body)
                    result = ctx.winrate_model.evaluate_draft(state)
                    self._send_json(result)
                    return

                if path == "/api/draft/brief":
                    body = self._read_json_body()
                    fmt = (query.get("format") or [str(body.get("format", "json"))])[0].lower()
                    draft_state = None
                    if body.get("games") or body.get("prior_games") or body.get("current_actions") or body.get("actions"):
                        draft_state = FearlessSeriesState.from_dict(body)
                    team_id = str(
                        body.get("team_id")
                        or body.get("red_team_id")
                        or (draft_state.current_game.red_team_id if draft_state else ctx.scouting_engine._cloud9_id())
                    )
                    vs_team_id = body.get("vs_team_id") or body.get("blue_team_id") or (
                        draft_state.current_game.blue_team_id if draft_state else None
                    )
                    filename, md = ctx.scouting_engine.generate_tactical_brief_markdown(
                        team_id=team_id,
                        vs_team_id=str(vs_team_id) if vs_team_id else None,
                        draft_state=draft_state,
                    )
                    if fmt in ("markdown", "md", "raw"):
                        self._send_bytes(
                            md.encode("utf-8"),
                            "text/markdown; charset=utf-8",
                            extra_headers={"Content-Disposition": f'attachment; filename="{filename}"'},
                        )
                    else:
                        self._send_json({"filename": filename, "markdown": md})
                    return

                if path == "/api/ingest/upload":
                    self._handle_ingest_upload(query)
                    return

                self._send_json({"error": f"Unknown API endpoint: {path}"}, status=HTTPStatus.NOT_FOUND)
            except (ValueError, DraftRuleError, json.JSONDecodeError) as exc:
                self._send_json({"error": str(exc), "type": type(exc).__name__}, status=HTTPStatus.BAD_REQUEST)
            except Exception as exc:
                traceback.print_exc()
                self._send_json(
                    {"error": str(exc), "type": type(exc).__name__},
                    status=HTTPStatus.INTERNAL_SERVER_ERROR,
                )

        def _handle_ingest_upload(self, query: dict[str, list[str]]) -> None:
            from engine.grid_ingestor import parse_series_file

            raw_body = self._read_body()
            if not raw_body:
                self._send_json({"error": "Empty upload body."}, status=HTTPStatus.BAD_REQUEST)
                return

            ctype = (self.headers.get("Content-Type") or "").lower()
            filename = (
                self.headers.get("X-Filename")
                or (query.get("filename") or [""])[0]
                or "uploaded_series.jsonl"
            )
            filename = Path(unquote(filename)).name

            payload_bytes = raw_body
            if "multipart/form-data" in ctype:
                filename, payload_bytes = _parse_multipart_file(self.headers.get("Content-Type", ""), raw_body)
            elif "application/json" in ctype:
                try:
                    decoded = json.loads(raw_body.decode("utf-8"))
                    if isinstance(decoded, dict) and "content" in decoded:
                        filename = Path(str(decoded.get("filename") or filename)).name
                        content_val = decoded["content"]
                        payload_bytes = (
                            content_val.encode("utf-8")
                            if isinstance(content_val, str)
                            else json.dumps(content_val).encode("utf-8")
                        )
                    elif isinstance(decoded, dict) and not filename.endswith((".json", ".jsonl", ".zst")):
                        filename = filename + ".json"
                except json.JSONDecodeError:
                    # Raw JSONL sent with application/json header — pass straight to parser
                    pass

            parsed_series = parse_series_file(payload_bytes, filename=filename)
            self._send_json(
                {
                    "status": "ok",
                    "filename": filename,
                    "bytes_received": len(payload_bytes),
                    "parsed_series": parsed_series,
                }
            )

        def _serve_static(self, raw_path: str) -> None:
            clean = unquote(raw_path).lstrip("/")
            if not clean:
                clean = "index.html"
            target = (ctx.web_dir / clean).resolve()
            # Strict directory traversal guard
            try:
                target.relative_to(ctx.web_dir)
            except ValueError:
                self._send_json({"error": "Forbidden"}, status=HTTPStatus.FORBIDDEN)
                return
            if target.is_dir():
                target = target / "index.html"
            if not target.is_file():
                self._send_json({"error": f"Not found: /{clean}"}, status=HTTPStatus.NOT_FOUND)
                return
            mime, _ = mimetypes.guess_type(str(target))
            if target.suffix == ".js":
                mime = "application/javascript; charset=utf-8"
            elif target.suffix == ".css":
                mime = "text/css; charset=utf-8"
            elif target.suffix == ".html":
                mime = "text/html; charset=utf-8"
            elif target.suffix == ".svg":
                mime = "image/svg+xml"
            elif not mime:
                mime = "application/octet-stream"
            self._send_bytes(target.read_bytes(), mime)

    return FearlessRequestHandler


def create_server(
    host: str = "127.0.0.1",
    port: int = 8765,
    data_dir: str | Path | None = None,
    cache_path: str | Path | None = None,
    force_rebuild: bool = False,
    bundle: dict[str, Any] | None = None,
) -> tuple[ThreadingHTTPServer, FearlessAppContext]:
    """Instantiate a configured FearlessGrid ThreadingHTTPServer ready to serve."""
    if bundle is None:
        from engine.grid_ingestor import load_or_build_bundle

        bundle = load_or_build_bundle(
            data_dir=data_dir,
            cache_path=cache_path,
            force_rebuild=force_rebuild,
        )
    ctx = FearlessAppContext(bundle=bundle)
    handler_cls = _make_handler(ctx)
    httpd = ThreadingHTTPServer((host, port), handler_cls)
    return httpd, ctx


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="FearlessGrid — Hard Fearless BO5 Draft & Macro Scouting Server")
    parser.add_argument("--host", default="127.0.0.1", help="Bind address (default: 127.0.0.1)")
    parser.add_argument("--port", type=int, default=8765, help="Bind port (default: 8765)")
    parser.add_argument(
        "--data-dir",
        default=os.environ.get("GRID_DATA_DIR") or os.environ.get("STL_DATA_DIR"),
        help="Path to local cloud9esports/stl-hackathon-2026-grid-starter checkout",
    )
    parser.add_argument("--cache-path", default=None, help="Optional path for gitignored scouting_bundle.json cache")
    parser.add_argument("--rebuild", action="store_true", help="Force full re-ingestion of GRID series")
    args = parser.parse_args(argv)

    httpd, ctx = create_server(
        host=args.host,
        port=args.port,
        data_dir=args.data_dir,
        cache_path=args.cache_path,
        force_rebuild=args.rebuild,
    )
    actual_port = httpd.server_address[1]
    health = ctx.get_health_payload()
    print(
        f"FearlessGrid running at http://{args.host}:{actual_port} "
        f"[mode={health['mode']} | series={health['series_count']} | teams={health['teams_count']}]",
        flush=True,
    )
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down FearlessGrid server.", flush=True)
    finally:
        httpd.server_close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
