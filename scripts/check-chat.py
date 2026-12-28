"""Check a local llama-server response without logging credentials or raw output."""

import argparse
import http.client
import json
import os
from pathlib import Path


def request(key=None):
    headers = {"Content-Type": "application/json"}
    if key is not None:
        headers["Authorization"] = "Bearer " + key
    payload = json.dumps({
        "model": "local-chat",
        "messages": [{"role": "user", "content":
                      "Shipping costs 5 below 50 and 0 otherwise. For totals 49, 50, 51 "
                      "return only a JSON array of the three shipping costs."}],
        "temperature": 0, "max_tokens": 128, "stream": False
    })
    conn = http.client.HTTPConnection("127.0.0.1", 8080, timeout=120)
    try:
        conn.request("POST", "/v1/chat/completions", payload, headers)
        response = conn.getresponse()
        if key is None:
            if response.status not in (401, 403):
                raise SystemExit(f"Expected authentication rejection, got HTTP {response.status}")
            return
        if response.status != 200:
            raise SystemExit(f"Authenticated request failed: HTTP {response.status}")
        return json.load(response)
    finally:
        conn.close()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("key_file", type=Path, help="Path to an owner-only key file on Ubuntu")
    args = parser.parse_args()
    info = args.key_file.stat()
    if not args.key_file.is_file() or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise SystemExit("Use a regular file owned by you with no group or other access")
    key = args.key_file.read_text(encoding="utf-8").strip()
    if not key or not key.isascii() or not key.isprintable() or " " in key:
        raise SystemExit("Expected one nonempty printable key without whitespace")
    request()
    result = request(key)
    choice = result["choices"][0]
    if choice["finish_reason"] != "stop":
        raise SystemExit("Generation did not finish normally")
    answer = json.loads(choice["message"]["content"])
    if answer != [5, 0, 0] or not all(type(value) is int for value in answer):
        raise SystemExit("Unexpected shipping costs")
    print("Authentication enforced. Correct answer: [5, 0, 0]. GPU placement not checked.")


if __name__ == "__main__":
    try:
        main()
    except (OSError, http.client.HTTPException) as error:
        raise SystemExit(f"File or local connection failed: {type(error).__name__}") from None
    except (ValueError, KeyError, TypeError, IndexError):
        raise SystemExit("Invalid key encoding, response structure or JSON answer") from None
