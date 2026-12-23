# DeepSeek

- `custom.deepseek` connects Muse to the DeepSeek API for offloading routine text work from Muse quota. It authenticates with the registered `api_key` credential and calls only `api.deepseek.com`.
- The helper is `bin/deepseek.py`. Installed in Muse it lives at `~/workspace/custom-connectors/custom.deepseek/bin/deepseek.py`. It lists models, reads the account balance and sends one chat prompt, printing JSON each time.
- This route is pay-as-you-go from the DeepSeek account balance. It is not a free tier and it does not use any subscription.

## Connect

- Register the connection with `credentials.request_api_access` and these details. Reuse them to reconnect:

```json
{
  "provider": "deepseek",
  "auth_scheme": "api_key",
  "placement": "bearer_header",
  "api_hosts": ["api.deepseek.com"]
}
```

- The user enters the API key on the secure entry page. It is stored in Muse's credential vault and never appears in chat, code, docs, command arguments, environment variables or logs.
- Prove access with a harmless read before relying on it:

```text
python3 ~/workspace/custom-connectors/custom.deepseek/bin/deepseek.py models
```

- Verified on 2026-12-23. The models list returned `deepseek-flash` and `deepseek-v4-pro`, the balance read succeeded, and a `deepseek-flash` chat call returned OK through the registered credential.

## Credentials

- The registered connection holds the credential. Helpers import `/opt/muse/skills/custom-connector-setup/bin/dynamic_credentials.py` and call `add_surrogate_to_request(request, "custom.deepseek", allowed_hosts=["api.deepseek.com"])`, which places an `hsurr:` surrogate where the provider reads the key. Muse swaps in the real credential only on an approved request to a registered host. There is no `get_surrogate_token` function; do not invent one.
- Never put a key, token, password or cookie in this doc, a helper, a command argument, an environment variable or a log. Never ask the user to paste one in chat. In particular, do not fall back to a `DEEPSEEK_API_KEY` environment variable inside Muse.
- Keep redirects disabled on authenticated requests.
- On a 401 or 403, check the request first. Confirm that the helper attached the credential, that the host is registered and that the placement matches.
- Only when a request that carried the credential is still rejected, call `credentials.request_api_access` with the details above and `"reconnect": true`.

## Generate text

- Use the helper for routine offload work such as summaries, classification, translation and first drafts. Put long prompts in a file.

```text
python3 ~/workspace/custom-connectors/custom.deepseek/bin/deepseek.py chat --prompt-file <file>
```

- The default model is `deepseek-flash` with thinking disabled (`"thinking": {"type": "disabled"}`), which keeps daily work fast and cheap. On 2026-12-23 the official pricing page listed `deepseek-flash` as DeepSeek-V4.1-Flash-1214. Add `--thinking enabled` and `--reasoning-effort high` or `max` only when the task needs deeper reasoning.
- Add `--system-file <file>` for system instructions. Add `--temperature` and `--max-tokens` only when the task needs them.
- Read `text` for the reply and `usage` for token counts. A non-zero exit prints JSON with `error` and `detail`.
- Ask the user before using `deepseek-v4-pro` or sending a large batch. Pro costs several times more than Flash and the balance is the user's money.

## Read files by report

- For material that already sits in a file, keep it out of Muse context. Pass the file with `--input-file` and write the reply with `--output-file`, so only usage metadata returns to Muse:

```text
python3 ~/workspace/custom-connectors/custom.deepseek/bin/deepseek.py chat --system-file prompts/report-system-prompt.md --prompt '<task>' --input-file <material> --output-file <report>
```

- Use `prompts/report-system-prompt.md` as the system prompt for report work. It forces conclusion first, a length cap, no verbatim copying and a separate anomalies section.
- With `--output-file`, stdout is one JSON object: `model`, `output_file`, `chars`, `usage`, `finish_reason`. The report text itself is only in the file. Parent directories of the report path are created automatically.
- Verified on 2026-12-23. A 2253 character report was written to a file from a material file, and only about 150 tokens of metadata returned to Muse.

## Read the balance

```text
python3 ~/workspace/custom-connectors/custom.deepseek/bin/deepseek.py balance
```

- The reply carries `is_available` and `balance_infos` with currency and total, granted and topped up amounts. Read it before a large job and when the user asks what is left.

## Recover from errors

- A 401 or 403 means the credential was rejected. Follow the credential checks above before asking the user to reconnect.
- A 402 means the balance is not enough for the request. Stop and tell the user instead of retrying.
- A 429 means a rate limit was hit. Wait briefly and retry once, or report it. Do not retry in a loop.
- A 500 or 503 means the provider side failed. Wait briefly and retry once with the same request.

## Limits

- Official pricing checked on 2026-12-23 lists Flash off-peak at $0.15 per 1M input tokens on a cache miss and $0.6 per 1M output tokens. Peak rates are double, and peak hours are weekdays 09:00 to 12:00 and 14:00 to 18:00 Beijing time, excluding Chinese public holidays. Prefer off-peak use; during peak, avoid calls unless the job is urgent or tiny.
- Both models support a 1M context and thinking and non-thinking modes. Flash supports vision and Pro does not, per the official pricing page checked on 2026-12-23.
- Keep private content off this route. Prompts leave Muse and go to DeepSeek servers. Never send private screenshots to DeepSeek.
- Search, fetch, file parsing, OCR and speech APIs exist on the same host but are not wrapped by the helper yet. Treat them as untested until a helper command runs them.

## Related skills

- Use `muse.skill_search` to find other skills and `muse.connector_search` to find other connectors.
