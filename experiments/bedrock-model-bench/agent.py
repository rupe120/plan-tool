"""Minimal coding agent over the Bedrock Converse API, usable as a plan-tool backend binary.

Emits claude-style stream-json so plan-tool's claude stream parser reads it unchanged.
"""

import argparse
import fcntl
import fnmatch
import json
import os
import re
import sys
import time
from pathlib import Path

import boto3
from botocore.config import Config
from botocore.exceptions import BotoCoreError, ClientError

import sandbox
from models import MODELS

HERE = Path(__file__).parent
LEDGER = HERE / "results" / "ledger.jsonl"
MAX_TURNS = int(os.environ.get("BENCH_MAX_TURNS", "30"))
CONTEXT_LIMIT_TOKENS = int(os.environ.get("BENCH_MAX_INPUT", "600000"))  # cumulative per invocation


def tool(name, description, **props):
    required = [k for k, v in props.items() if not v.get("optional")]
    schema = {k: {x: y for x, y in v.items() if x != "optional"} for k, v in props.items()}
    return {"toolSpec": {"name": name, "description": description, "inputSchema": {
        "json": {"type": "object", "properties": schema, "required": required}}}}


S = {"type": "string"}
TOOLS = [
    tool("Read", "Read a file, optionally a line range (offset is 1-based).", file_path=S,
         offset={"type": "integer", "optional": True}, limit={"type": "integer", "optional": True}),
    tool("Write", "Create or overwrite a file.", file_path=S, content=S),
    tool("Edit", "Replace one exact, unique occurrence of old_string in a file.",
         file_path=S, old_string=S, new_string=S),
    tool("Glob", "List files matching a glob pattern.", pattern=S),
    tool("Grep", "Search files for a regular expression.", pattern=S),
    tool("Bash", "Run a shell command in the working directory (no network).", command=S),
]


def inside(root: Path, raw: str) -> Path:
    path = (root / raw).resolve()
    if path != root and root not in path.parents:
        raise ValueError(f"path outside the working directory: {raw}")
    return path


def files(root: Path):
    for p in sorted(root.rglob("*")):
        if p.is_file() and not p.is_symlink() and ".git" not in p.relative_to(root).parts:
            yield p, str(p.relative_to(root))


def call_tool(root: Path, name: str, a: dict) -> str:
    if name == "Read":
        text = inside(root, a["file_path"]).read_text(errors="replace")
        if "offset" in a or "limit" in a:
            start = max(int(a.get("offset", 1)) - 1, 0)
            text = "".join(text.splitlines(True)[start:start + int(a.get("limit", 200))])
        return text[:40_000]
    if name == "Write":
        path = inside(root, a["file_path"])
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(a["content"])
        return "written"
    if name == "Edit":
        path = inside(root, a["file_path"])
        text = path.read_text()
        count = text.count(a["old_string"])
        if count != 1:
            raise ValueError(f"old_string occurs {count} times; it must occur exactly once")
        path.write_text(text.replace(a["old_string"], a["new_string"], 1))
        return "edited"
    if name == "Glob":
        pat = a["pattern"]
        hits = [r for _, r in files(root) if fnmatch.fnmatch(r, pat) or fnmatch.fnmatch(r, pat.replace("**/", ""))]
        return "\n".join(hits[:200]) or "(no matches)"
    if name == "Grep":
        rx = re.compile(a["pattern"])
        hits = [f"{r}:{i}: {line[:200]}" for p, r in files(root)
                for i, line in enumerate(p.read_text(errors="replace").splitlines(), 1) if rx.search(line)]
        return "\n".join(hits[:100]) or "(no matches)"
    if name == "Bash" and not os.environ.get("BENCH_NO_BASH"):
        code, out = sandbox.run(a["command"], str(root))
        return f"exit {code}\n{out}"
    raise ValueError(f"unknown tool {name}")


def masked_json(obj) -> str:
    """AWS error text names the account and organization; result files are committed."""
    text = json.dumps(obj)
    text = re.sub(r"(arn:aws[\w-]*:[\w-]*:[\w-]*:)\d{12}(?=:)", r"\g<1>000000000000", text)
    text = re.sub(r"\bo-(?=[a-z0-9]*\d)[a-z0-9]{10,32}\b", "o-redacted", text)
    return re.sub(r"\bp-(?=[a-z0-9]*\d)[a-z0-9]{8}\b", "p-redacted", text)


def emit(obj):
    print(masked_json(obj), flush=True)


def spent() -> float:
    if not LEDGER.exists():
        return 0.0
    return sum(json.loads(l)["cost"] for l in LEDGER.read_text().splitlines() if l.strip())


def record(entry):
    LEDGER.parent.mkdir(exist_ok=True)
    with LEDGER.open("a") as fh:
        fcntl.flock(fh, fcntl.LOCK_EX)
        fh.write(masked_json(entry) + "\n")


def main():
    if "--version" in sys.argv:
        print("bedrock-agent 1")
        return 0
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, choices=sorted(MODELS))
    ap.add_argument("-p", "--prompt", required=True)
    args = ap.parse_args()

    budget = float(os.environ.get("BENCH_BUDGET_USD", "40"))
    override = HERE / "results" / "budget_override.txt"  # lets the cap change while a long run is in progress
    if override.exists():
        budget = float(override.read_text().strip())
    model_id, price_in, price_out, *region = MODELS[args.model]
    claude = "anthropic" in model_id
    client = boto3.Session(profile_name="sandbox-bedrock", region_name=region[0] if region else "us-east-1").client(
        "bedrock-runtime", config=Config(read_timeout=600, retries={"max_attempts": 8, "mode": "adaptive"}))
    root = Path.cwd().resolve()
    tools = [t for t in TOOLS if not (os.environ.get("BENCH_NO_BASH") and t["toolSpec"]["name"] == "Bash")]
    system = [{"text": f"You are a coding agent working non-interactively in {root}. Use the tools to "
                       "inspect and change files; use relative paths. Nobody can answer questions. "
                       "When the task is done, reply with the final answer in the exact format requested."}]
    messages = [{"role": "user", "content": [{"text": args.prompt}]}]
    usage = {"input_tokens": 0, "output_tokens": 0, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}
    logged = 0.0
    cost, turns, final, error, max_out, started = 0.0, 0, "", None, 16000, time.time()

    while turns < MAX_TURNS:
        if spent() >= budget:
            error = f"budget cap ${budget} reached"
            break
        if sum((usage["input_tokens"], usage["cache_read_input_tokens"], usage["cache_creation_input_tokens"])) > CONTEXT_LIMIT_TOKENS:
            error = "input token limit for one invocation reached"
            break
        tool_config = {"tools": tools + ([{"cachePoint": {"type": "default"}}] if claude else [])}
        sent = messages
        if claude:  # cache the growing conversation prefix
            last = messages[-1]
            sent = messages[:-1] + [{"role": last["role"], "content": last["content"] + [{"cachePoint": {"type": "default"}}]}]
        try:
            resp = client.converse(modelId=model_id, system=system, messages=sent,
                                   toolConfig=tool_config, inferenceConfig={"maxTokens": max_out})
        except (ClientError, BotoCoreError) as exc:
            text = str(exc)
            if re.search(r"max.?tokens|maximum tokens", text, re.I) and max_out > 4096:
                max_out //= 2
                continue
            if "reasoningContent" in text:
                for m in messages:
                    m["content"] = [c for c in m["content"] if "reasoningContent" not in c]
                continue
            error = text[:600]
            break
        turns += 1
        u = resp["usage"]
        usage["input_tokens"] += u["inputTokens"]
        usage["output_tokens"] += u["outputTokens"]
        usage["cache_read_input_tokens"] += u.get("cacheReadInputTokens", 0)
        usage["cache_creation_input_tokens"] += u.get("cacheWriteInputTokens", 0)
        cost += (u["inputTokens"] * price_in + u["outputTokens"] * price_out
                 + u.get("cacheReadInputTokens", 0) * price_in * 0.1
                 + u.get("cacheWriteInputTokens", 0) * price_in * 1.25) / 1e6
        call_cost = cost - logged
        logged = cost
        record({"model": args.model, "tag": os.environ.get("BENCH_TAG", ""), "cost": call_cost, "error": None})
        message = resp["output"]["message"]
        # Some models leak template tokens into tool names; Converse rejects those on replay.
        for c in message["content"]:
            if "toolUse" in c:
                name = c["toolUse"]["name"].split("<|")[0]
                c["toolUse"]["name"] = re.sub(r"[^a-zA-Z0-9_-]", "_", name)[:64] or "unknown"
        messages.append(message)
        text = "".join(c.get("text", "") for c in message["content"])
        uses = [c["toolUse"] for c in message["content"] if "toolUse" in c]
        emit({"type": "assistant", "message": {"content": [
            {"type": "tool_use", "name": t["name"], "input": t["input"]} for t in uses] or [{"type": "text", "text": text}]}})
        if not uses:
            final = re.sub(r"<(reasoning|thinking)>.*?</\1>", "", text, flags=re.S).strip()
            break
        results = []
        for t in uses:
            try:
                out, status = call_tool(root, t["name"], t["input"]), "success"
            except Exception as exc:  # any bad tool call is reported back to the model
                out, status = f"error: {exc!r}", "error"
            result = {"toolUseId": t["toolUseId"], "content": [{"text": out or "(empty)"}]}
            if claude:
                result["status"] = status
            results.append({"toolResult": result})
        messages.append({"role": "user", "content": results})
    else:
        error = f"no final answer within {MAX_TURNS} turns"

    record({"model": args.model, "tag": os.environ.get("BENCH_TAG", ""), "cost": 0.0, "total_cost": cost, "turns": turns,
            "seconds": round(time.time() - started, 1), "error": error, **usage})
    if os.environ.get("BENCH_DUMP"):  # diagnosis aid: keep each final reply, off by default
        dump = Path(os.environ["BENCH_DUMP"])
        dump.mkdir(parents=True, exist_ok=True)
        (dump / f"{int(time.time() * 1000)}-{args.model}.txt").write_text(final or "(no final text)")
    emit({"type": "result", "result": final if not error else f"error: {error}", "usage": usage,
          "total_cost_usd": round(cost, 6), "is_error": bool(error)})
    return 1 if error else 0


if __name__ == "__main__":
    sys.exit(main())
