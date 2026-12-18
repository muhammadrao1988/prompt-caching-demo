"""Prompt caching demo on Amazon Bedrock.

It sends the same long handbook three times, each time with a different short
question, and shows how many tokens were written to the cache and read from it.

Run:  python3 demo.py
Needs no extra packages. The key is read from a file outside this project.
"""
import json
import os
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

# ---- settings ---------------------------------------------------------------
MODEL = "eu.amazon.nova-micro-v1:0"   # cheap model; supports prompt caching
MAX_CALLS = 3                         # hard limit: this run never makes more calls
MAX_OUTPUT_TOKENS = 60                # keep answers (and the bill) small
KEY_FILE = Path.home() / ".config" / "ai-demos" / "bedrock.env"

QUESTIONS = [
    "Can I return a helmet I already opened?",
    "How long is the warranty on a frame?",
    "I ordered at 15:30 on Tuesday. When does it leave the warehouse?",
]


def load_key_file() -> None:
    """Read NAME=value lines from the key file into the environment."""
    if not KEY_FILE.exists():
        return
    for line in KEY_FILE.read_text().splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            name, value = line.split("=", 1)
            os.environ.setdefault(name.strip(), value.strip().strip('"').strip("'"))


def ask(question: str, handbook: str, use_cache: bool) -> tuple[dict, float]:
    """Send one request. Returns the usage numbers and the seconds it took."""
    system = [{"text": handbook}]
    if use_cache:
        # Everything before this marker is saved and reused by later calls.
        system.append({"cachePoint": {"type": "default"}})
    body = {
        "system": system,
        "messages": [{"role": "user", "content": [{"text": question}]}],
        "inferenceConfig": {"maxTokens": MAX_OUTPUT_TOKENS, "temperature": 0},
    }
    region = os.environ["AWS_REGION"]
    url = (f"https://bedrock-runtime.{region}.amazonaws.com/model/"
           f"{urllib.parse.quote(MODEL, safe='')}/converse")
    request = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {os.environ['AWS_BEARER_TOKEN_BEDROCK']}",
        },
    )
    started = time.perf_counter()
    try:
        with urllib.request.urlopen(request, timeout=60) as response:
            answer = json.load(response)
    except urllib.error.HTTPError as error:
        sys.exit(f"Bedrock said no ({error.code}): {error.read().decode()[:300]}")
    seconds = time.perf_counter() - started
    text = answer["output"]["message"]["content"][0]["text"].strip()
    print(f"  Q: {question}\n  A: {text}\n")
    return answer["usage"], seconds


def main() -> None:
    load_key_file()
    for name in ("AWS_BEARER_TOKEN_BEDROCK", "AWS_REGION"):
        if not os.environ.get(name):
            sys.exit(f"Missing {name}. Put it in {KEY_FILE}")

    use_cache = "--no-cache" not in sys.argv
    handbook = (Path(__file__).parent / "handbook.txt").read_text()
    print(f"Model: {MODEL}   Caching: {'on' if use_cache else 'off'}\n")

    rows = []
    for number, question in enumerate(QUESTIONS[:MAX_CALLS], 1):
        usage, seconds = ask(question, handbook, use_cache)
        rows.append((number, seconds, usage.get("inputTokens", 0),
                     usage.get("cacheWriteInputTokens", 0),
                     usage.get("cacheReadInputTokens", 0),
                     usage.get("outputTokens", 0)))

    print("call  seconds  normal input  written to cache  read from cache  output")
    for number, seconds, normal, written, read, output in rows:
        print(f"{number:>4}  {seconds:>7.2f}  {normal:>12}  {written:>16}  {read:>15}  {output:>6}")

    read_total = sum(row[4] for row in rows)
    if use_cache and read_total:
        print(f"\n{read_total} input tokens were read from the cache. "
              "Those are billed at the cheaper cache-read price.")
    elif use_cache:
        print("\nNo cache read this time. The handbook may be under the model's "
              "minimum size, or the calls were served by different servers.")


if __name__ == "__main__":
    main()
