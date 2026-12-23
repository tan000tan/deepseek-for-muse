#!/usr/bin/env python3
"""DeepSeek API CLI for Muse text-offload connector.

Zero third-party dependencies (Python 3.8+ standard library only).
"""

import argparse
import json
import os
from pathlib import Path
import sys
from typing import Optional
import urllib.error
import urllib.request

BASE_URL = "https://api.deepseek.com"
DEFAULT_MODEL = "deepseek-flash"
DEFAULT_TIMEOUT = 120


class DeepSeekCliError(RuntimeError):
    """Raised on validation, transport, or API errors."""


class NoRedirect(urllib.request.HTTPRedirectHandler):
    """Block HTTP redirects so Authorization headers are never forwarded."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        raise DeepSeekCliError(
            f"HTTP {code} redirect blocked for security; only {BASE_URL} is allowed."
        )


def _resolve_api_key() -> str:
    """Resolve API key from Muse dynamic credentials or DEEPSEEK_API_KEY env var."""
    env_key = os.environ.get("DEEPSEEK_API_KEY", "").strip()
    if env_key:
        return env_key

    # Optional Muse runtime credential helper when running inside Muse container.
    helper_dir = Path("/opt/muse/skills/custom-connector-setup/bin")
    if helper_dir.is_dir():
        if str(helper_dir) not in sys.path:
            sys.path.insert(0, str(helper_dir))
        try:
            from dynamic_credentials import get_surrogate_token  # type: ignore

            token = str(get_surrogate_token("deepseek")).strip()
            if token:
                return token
        except Exception:
            pass

    raise DeepSeekCliError(
        "Missing DeepSeek API key. Set DEEPSEEK_API_KEY in your environment "
        "or configure the 'deepseek' credential in Muse."
    )


def _request_json(method: str, path: str, payload: Optional[dict] = None) -> dict:
    """Send an authenticated JSON request to api.deepseek.com without logging secrets."""
    api_key = _resolve_api_key()
    url = f"{BASE_URL}{path}"
    data = None
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Accept": "application/json",
    }
    if payload is not None:
        data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        headers["Content-Type"] = "application/json; charset=utf-8"

    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    opener = urllib.request.build_opener(NoRedirect())
    try:
        with opener.open(req, timeout=DEFAULT_TIMEOUT) as resp:
            raw = resp.read().decode("utf-8")
            return json.loads(raw)
    except urllib.error.HTTPError as exc:
        body_preview = ""
        try:
            body_preview = exc.read().decode("utf-8", errors="replace")[:500]
        except Exception:
            body_preview = "<unreadable response body>"
        raise DeepSeekCliError(
            f"DeepSeek API returned HTTP {exc.code}: {body_preview}"
        ) from None
    except urllib.error.URLError as exc:
        raise DeepSeekCliError(f"Network error contacting DeepSeek API: {exc.reason}") from None
    except json.JSONDecodeError as exc:
        raise DeepSeekCliError(f"Invalid JSON in DeepSeek API response: {exc}") from None


def cmd_models(_args: argparse.Namespace) -> int:
    result = _request_json("GET", "/models")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def cmd_balance(_args: argparse.Namespace) -> int:
    result = _request_json("GET", "/user/balance")
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0


def _read_utf8_file(path_str: str, label: str) -> str:
    path = Path(path_str)
    if not path.exists():
        raise DeepSeekCliError(f"{label} does not exist: {path}")
    if not path.is_file():
        raise DeepSeekCliError(f"{label} is not a file: {path}")
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise DeepSeekCliError(f"Failed to read {label} ({path}): {exc}") from None
    except UnicodeDecodeError as exc:
        raise DeepSeekCliError(f"{label} is not valid UTF-8 ({path}): {exc}") from None


def cmd_chat(args: argparse.Namespace) -> int:
    messages = []

    system_text = ""
    if args.system_file:
        system_text = _read_utf8_file(args.system_file, "system prompt file").strip()
    elif args.system:
        system_text = args.system.strip()

    if system_text:
        messages.append({"role": "system", "content": system_text})

    user_parts = []
    if args.prompt:
        user_parts.append(args.prompt.strip())
    if args.input_file:
        material = _read_utf8_file(args.input_file, "input file")
        user_parts.append(f"<material>\n{material}\n</material>")

    if not user_parts:
        raise DeepSeekCliError("Provide --prompt and/or --input-file for chat.")

    messages.append({"role": "user", "content": "\n\n".join(user_parts)})

    output_path: Optional[Path] = None
    if args.output_file:
        output_path = Path(args.output_file)
        if not output_path.parent.exists():
            raise DeepSeekCliError(
                f"Output directory does not exist: {output_path.parent}"
            )
        if output_path.exists() and output_path.is_dir():
            raise DeepSeekCliError(f"Output path is a directory: {output_path}")

    payload: dict = {
        "model": args.model,
        "messages": messages,
        "thinking": {"type": "enabled" if args.thinking else "disabled"},
    }
    if args.max_tokens is not None:
        payload["max_tokens"] = args.max_tokens
    if args.temperature is not None and not args.thinking:
        payload["temperature"] = args.temperature

    result = _request_json("POST", "/chat/completions", payload=payload)

    choices = result.get("choices") or []
    if not choices:
        raise DeepSeekCliError("DeepSeek API returned no choices.")
    content = (choices[0].get("message") or {}).get("content") or ""

    if output_path is not None:
        try:
            output_path.write_text(content, encoding="utf-8")
        except OSError as exc:
            raise DeepSeekCliError(
                f"Failed to write output file ({output_path}): {exc}"
            ) from None
        metadata = {
            "status": "ok",
            "model": result.get("model", args.model),
            "thinking": "enabled" if args.thinking else "disabled",
            "output_file": str(output_path),
            "output_chars": len(content),
            "finish_reason": choices[0].get("finish_reason"),
            "usage": result.get("usage", {}),
        }
        print(json.dumps(metadata, ensure_ascii=False, indent=2))
    else:
        print(content)

    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="DeepSeek API CLI for Muse long-text reading and report generation."
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_models = sub.add_parser("models", help="List available DeepSeek models.")
    p_models.set_defaults(func=cmd_models)

    p_balance = sub.add_parser("balance", help="Query DeepSeek account balance.")
    p_balance.set_defaults(func=cmd_balance)

    p_chat = sub.add_parser("chat", help="Run chat completion / file-to-report offload.")
    p_chat.add_argument(
        "--model",
        default=DEFAULT_MODEL,
        help=f"Model ID (default: {DEFAULT_MODEL}).",
    )
    p_chat.add_argument("--system", help="Inline system prompt text.")
    p_chat.add_argument("--system-file", help="Path to UTF-8 system prompt file.")
    p_chat.add_argument("--prompt", help="User instruction or task description.")
    p_chat.add_argument("--input-file", help="Path to UTF-8 material file.")
    p_chat.add_argument(
        "--output-file",
        help="Write report to UTF-8 file and print concise metadata JSON only.",
    )
    p_chat.add_argument("--max-tokens", type=int, help="Optional max_tokens limit.")
    p_chat.add_argument("--temperature", type=float, help="Optional temperature.")
    p_chat.add_argument(
        "--thinking",
        action="store_true",
        help="Enable thinking mode (disabled by default via thinking.type=disabled).",
    )
    p_chat.set_defaults(func=cmd_chat)

    return parser


def main(argv: Optional[list[str]] = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    try:
        return args.func(args)
    except DeepSeekCliError as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
