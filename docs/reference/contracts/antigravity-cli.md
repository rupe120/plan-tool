# Antigravity CLI contract

Reference contract for the Antigravity CLI (`agy`) as a plan-tool execution
backend. The agy backend normalizes `--output-format stream-json` NDJSON onto
the launcher's existing event model.

The stream uses `event` as the discriminator (`init`, `step_update`,
`result`). The answer is `result.response`. `text_delta` on `step_update` is
stream activity and stays out of that answer. **Version drift is likely** —
the values below are captured ground truth from a real installed binary, and
the fixtures under `tests/fixtures/agy/` are what the backend tests parse.

---

## STATUS: CAPTURED — probed against the real binary 2026-12-16

- **agy --version:** `1.5.32`
- **Capture date:** `2026-12-16`
- **Scratch-dir OS:** macOS (darwin 27.2.0)
- **Model in the success and tool fixtures:** `gemini-4-hydrogen-low` (this
  account's list that day also included `gemini-4-hydrogen-medium`,
  `gemini-4-hydrogen-high`, and `gemini-4-hydrogen-xhigh`). The manifest
  leaves `default_model` empty. The pin lives in this header, not the manifest.
- **Earlier probe:** agy `1.1.17` on the same day accepted the argv shape and
  returned an unknown-model error. The fixtures below are `1.5.32`. On this
  version `--print-timeout` defaults to `0s`, and help describes `0` as waiting
  until the turn completes. `--mode` also accepts `auto`.

Fixtures:

| File | Contents |
| --- | --- |
| `tests/fixtures/agy/reply-ok.jsonl` | Short reply. `text_delta` plus terminal `result` |
| `tests/fixtures/agy/tool-run.jsonl` | `run_command` tool step, `text_delta`, terminal `result` |
| `tests/fixtures/agy/unknown-model.jsonl` | `status` `ERROR`, message in `result.error` |

Conversation ids in the success fixtures are replaced with stable placeholders.

---

## Batch invocation

Headless batch and streaming use the same argv. A prompt of 100,000 bytes or
less (longer ones: § "Long prompts" below) is bound to
`--print` as the last element. A separate trailing prompt makes `--print`
consume the next flag (the failure names `--model`) and exits 2.

```
agy --output-format stream-json --print-timeout 0s --mode accept-edits --dangerously-skip-permissions [--model <id>] --print=<prompt>
```

| Flag | Role |
| --- | --- |
| `--print=<prompt>` / `-p` | Non-interactive mode. plan-tool passes the bound form so the prompt survives model injection |
| `--output-format stream-json` | NDJSON event stream on stdout |
| `--print-timeout 0s` | Accepted. On 1.5.32 this is the help default: wait until the turn completes |
| `--mode accept-edits` | With the flag omitted, print mode uses `agentMode` from `~/.gemini/antigravity-cli/settings.json`. `plan` is read-only |
| `--dangerously-skip-permissions` | Auto-approve tool calls. The tool fixture ran `echo hello` with `permission_mode` `always-proceed` |
| `--model <id>` | Optional model override (plan-tool splices via `model_flag` immediately before `--print=`; a long prompt has no `--print=`, so it goes at the tail) |

`--sandbox` stays off. The run has to write the workspace and execute commands.

**Long prompts** (verified 2026-12-24 on `agy` 1.6.2). Over 100,000 bytes the
prompt goes on stdin with `--input-format stream-json` in place of `--print=`,
as one line: `{"event":"user","message":{"role":"user","content":"..."}}`.
`agy` shortens a very large prompt (a `<truncated N bytes>` marker reaches the
model) and still reports `SUCCESS`, in both forms: 172,315 bytes arrived whole,
462,208 did not. plan-tool refuses a prompt over 170,000 bytes.
In a manifest, `"parser": "agy"` with `prompt_binding` selects this long-prompt
handling; `long_prompt_argv` is not read.

**Stdin:** otherwise pass `stdin=subprocess.DEVNULL` — inherited stdin can block or
contaminate the prompt.

**Batch output:** `batch_output="json"`. The terminal `result.response` string
is the text a caller receives. There is no cost field.

A `gemini-*` model selects this backend. Explicit `--backend gemini` stays the
provisional descriptor whose binary is `gemini`.

---

## Streaming event mapping

| agy event | Launcher mapping |
| --- | --- |
| `event: init` | passthrough `kind=system`. Non-empty `conversation_id` is the request id |
| `event: step_update`, `step_type: tool`, `state: ACTIVE` | `tool_use`. `tool_name` passes through. `tool_info.parameters.CommandLine` is the summary |
| `event: step_update`, `step_type: tool`, `state: DONE` | `tool_result` |
| `event: step_update` with `text_delta` | passthrough `kind=text_delta`. The delta stays out of the answer |
| `event: result` | terminal `result` + stats |

A `text_delta` keeps the silence watchdog alive. Folding deltas into the
answer would duplicate `result.response`, which is already the full text.

### Terminal `result` envelope

```json
{
  "event": "result",
  "result": {
    "conversation_id": "<conversation id>",
    "status": "SUCCESS",
    "response": "<final assistant text>",
    "duration_seconds": 1.41,
    "num_turns": 1,
    "usage": {
      "input_tokens": 15030,
      "output_tokens": 18,
      "thinking_tokens": 16,
      "cache_read_tokens": 0,
      "total_tokens": 15048
    }
  }
}
```

`finished_reason` is present on the unknown-model error line (`"error"`) and
absent on the success lines. The parser ignores it.

| `ClaudeRunStats` field | agy source |
| --- | --- |
| `final_text` | `result.response` when `status` is `SUCCESS`; otherwise `result.error` when that string is non-empty |
| `tokens_input` | `usage.input_tokens` |
| `tokens_output` | `usage.output_tokens` |
| `cache_read_tokens` | `usage.cache_read_tokens` |
| `cache_creation_tokens` | not reported (`None`) |
| `cost_usd` | not reported (`None`) |
| `request_id` | non-empty `conversation_id` |
| `is_error` | `status` other than `SUCCESS` |

`thinking_tokens` is on the usage object and is not stored. On the tool
fixture, `total_tokens` equals `input_tokens` + `output_tokens` while
`cache_read_tokens` is separate. The parser leaves `input_includes_cached`
unset; one transcript does not settle the accounting rule.

---

## Error shapes

Unknown model (`--model does-not-exist-model`), exit 1, stdout and stderr.
`result.status` is `ERROR`, `result.response` is empty, and `result.error`
holds the message. `finished_reason` is `error`.

Auth copy is provisional. A sandboxed run with the log directory and
credential store blocked printed `You are not logged into Antigravity.` The
headless docs also say an unauthenticated non-interactive run exits with
`authentication required`. No logged-out capture on this binary yet.

---

## Sandbox / approval mapping

| Claude | Antigravity |
| --- | --- |
| `--permission-mode acceptEdits` | `--mode accept-edits --dangerously-skip-permissions` |

There is no git-repo guard flag. The process cwd is the workspace
(`backend.spawn_cwd` scopes this for plan-tool entrypoints).

---

## Re-capture procedure

After an agy upgrade, re-run in a scratch directory outside the repo:

```bash
agy --version
agy --output-format stream-json --print-timeout 0s \
  --mode accept-edits --dangerously-skip-permissions \
  --model gemini-4-hydrogen-low \
  --print='Reply with exactly: ok'
agy --output-format stream-json --print-timeout 0s \
  --mode accept-edits --dangerously-skip-permissions \
  --model gemini-4-hydrogen-low \
  --print='Run echo hello and quote its output.'
uv run pytest tests/test_backend.py -q -k agy
```

Sanitize conversation ids if committing transcripts from a live account.
