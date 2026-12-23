#!/usr/bin/env python3
"""Call DeepSeek API through the custom.deepseek registered credential.

Usage:
  deepseek.py models
  deepseek.py balance
  deepseek.py chat --prompt-file <file> [--model deepseek-flash]
              [--system-file <file>] [--thinking disabled|enabled]
              [--reasoning-effort none|low|high|max]
              [--temperature 0.7] [--max-tokens 8192] [--show-reasoning]
Prints JSON. The API key never appears here; dynamic_credentials places a
surrogate that Muse swaps for the real credential on the registered host.
"""
import argparse
import json
import pathlib
import sys
import urllib.error
import urllib.request

sys.path.insert(0, "/opt/muse/skills/custom-connector-setup/bin")
from dynamic_credentials import add_surrogate_to_request, read_json_response

HOST = "api.deepseek.com"


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        raise RuntimeError("redirect refused, verify the endpoint")


def call(path, body=None):
    request = urllib.request.Request(
        f"https://{HOST}{path}",
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json"},
        method="POST" if body is not None else "GET",
    )
    add_surrogate_to_request(request, "custom.deepseek", allowed_hosts=[HOST])
    try:
        with urllib.request.build_opener(NoRedirect()).open(
                request, timeout=300) as response:
            return read_json_response(response)
    except urllib.error.HTTPError as e:
        print(json.dumps({"error": e.code,
                          "detail": e.read().decode(errors="replace")[:1000]},
                         ensure_ascii=False))
        sys.exit(1)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("models")
    sub.add_parser("balance")
    chat = sub.add_parser("chat")
    chat.add_argument("--model", default="deepseek-flash")
    chat.add_argument("--prompt-file")
    chat.add_argument("--prompt")
    chat.add_argument("--system-file")
    chat.add_argument("--thinking", choices=["disabled", "enabled"],
                      default="disabled")
    chat.add_argument("--reasoning-effort",
                      choices=["none", "low", "high", "max"])
    chat.add_argument("--temperature", type=float)
    chat.add_argument("--max-tokens", type=int)
    chat.add_argument("--show-reasoning", action="store_true")
    chat.add_argument("--input-file", help="material file appended to the prompt, read from disk so it never enters Muse context")
    chat.add_argument("--output-file", help="write reply text to this file and print only usage metadata")
    args = ap.parse_args()

    if args.cmd == "models":
        data = call("/models")
        print(json.dumps(
            {"models": [m.get("id") for m in data.get("data", [])]},
            ensure_ascii=False))
        return
    if args.cmd == "balance":
        print(json.dumps(call("/user/balance"), ensure_ascii=False))
        return

    if args.prompt_file:
        with open(args.prompt_file) as f:
            prompt = f.read()
    elif args.prompt:
        prompt = args.prompt
    else:
        ap.error("need --prompt-file or --prompt")

    messages = []
    if args.system_file:
        with open(args.system_file) as f:
            messages.append({"role": "system", "content": f.read()})
    if args.input_file:
        with open(args.input_file) as f:
            prompt = prompt + "\n\n--- MATERIAL START ---\n" + f.read() + "\n--- MATERIAL END ---"
    messages.append({"role": "user", "content": prompt})

    body = {
        "model": args.model,
        "messages": messages,
        "thinking": {"type": args.thinking},
        "stream": False,
    }
    if args.reasoning_effort:
        body["reasoning_effort"] = args.reasoning_effort
    if args.temperature is not None:
        body["temperature"] = args.temperature
    if args.max_tokens:
        body["max_tokens"] = args.max_tokens

    data = call("/chat/completions", body)
    choice = (data.get("choices") or [{}])[0]
    message = choice.get("message", {})
    out = {
        "model": data.get("model", args.model),
        "text": message.get("content", ""),
        "usage": data.get("usage"),
        "finish_reason": choice.get("finish_reason"),
    }
    if args.show_reasoning and message.get("reasoning_content"):
        out["reasoning_content"] = message["reasoning_content"]
    if args.output_file:
        pathlib.Path(args.output_file).parent.mkdir(parents=True, exist_ok=True)
        pathlib.Path(args.output_file).write_text(out["text"])
        out = {"model": out["model"], "output_file": args.output_file,
               "chars": len(out["text"]), "usage": out["usage"],
               "finish_reason": out["finish_reason"]}
    print(json.dumps(out, ensure_ascii=False))


if __name__ == "__main__":
    main()
