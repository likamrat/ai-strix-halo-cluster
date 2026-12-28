"""Repeat the direct-server benchmarks with synthetic prompts. Prints JSON lines."""

import argparse
import json
import random
import time
import urllib.request
from pathlib import Path


def tool(name, description, field):
    return {"type": "function", "function": {
        "name": name, "description": description, "parameters": {
            "type": "object", "properties": {field: {"type": "string"}}, "required": [field]}}}


SHORT = {
    "summary": "Summarize in one sentence with the owner, new date and reason: The launch was planned "
               "for May 4. Dana moved it to May 11 because the safety audit is incomplete. "
               "The budget did not change.",
    "arithmetic": "Three notebooks cost $7 each. A 20% discount applies to the notebooks, then a flat "
                  "$4 delivery fee is added. Return just the total in dollars with two decimals.",
    "scheduling": "A job takes 20 minutes and must end by 10:00. It cannot overlap a 09:15 to 09:35 "
                  "meeting. Give the latest feasible start as HH:MM only.",
    "code line": "Shipping is free at 50 or more. Correct `return 0 if total > 50 else 5`. "
                 "Return only the corrected Python return statement.",
    "writing": "Write a friendly reminder to return a library book on Tuesday. "
               "Use exactly two sentences and at most 25 words.",
    "stock tool": "Use the stock tool for SKU Z2-419. Return the number of units left after "
                  "reserving 3, as an integer only.",
}


class Server:
    def __init__(self, args):
        self.url, self.model = args.url.rstrip("/"), args.model
        self.key = args.key_file.read_text(encoding="utf-8").strip()
        self.opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))

    def post(self, path, data):
        return self.opener.open(urllib.request.Request(
            self.url + path, json.dumps(data).encode(),
            {"Content-Type": "application/json", "Authorization": "Bearer " + self.key}), timeout=86400)

    def chat(self, messages, **options):
        data = {"model": self.model, "messages": messages, "temperature": 0, **options}
        start, first, content, result = time.monotonic(), None, "", {}
        if not options.get("stream"):
            with self.post("/v1/chat/completions", data) as response:
                result = json.load(response)
            message = result["choices"][0]["message"]
        else:
            data["stream_options"] = {"include_usage": True}
            with self.post("/v1/chat/completions", data) as response:
                for line in response:
                    if line.strip() == b"data: [DONE]":
                        break
                    if not line.startswith(b"data: "):
                        continue
                    event = json.loads(line[6:])
                    if "error" in event:
                        raise RuntimeError(event["error"])
                    result.update({k: event[k] for k in ("usage", "timings") if event.get(k)})
                    for choice in event.get("choices", []):
                        if text := choice["delta"].get("content"):
                            first = first or time.monotonic() - start
                            content += text
                else:
                    raise RuntimeError("The reply ended early")
            message = {"role": "assistant", "content": content}
        return message, {"seconds": round(time.monotonic() - start, 3),
                         "first_content_seconds": first and round(first, 3),
                         "usage": result.get("usage"), "timings": result.get("timings")}


def call_tool(server, messages, name, arguments, reply, **options):
    message, first = server.chat(messages, **options)
    calls = message.get("tool_calls") or []
    if (len(calls) != 1 or calls[0]["function"]["name"] != name
            or json.loads(calls[0]["function"]["arguments"]) != arguments):
        return False, message, first
    messages.extend([message, {"role": "tool", "tool_call_id": calls[0]["id"], "content": reply}])
    return True, message, first


def pricing(server, _):
    messages = [{"role": "user", "content":
                 "Read pricing.py with read_file. The function charges shipping at the exact free-shipping "
                 "threshold. Fix it. After reading, return only a JSON object with keys replacement (the "
                 "corrected return statement), expected (array of shipping charges for 49, 50, 51), and "
                 "explanation (about 80 words explaining the boundary and regression tests)."}]
    options = {"seed": 42, "max_tokens": 512,
               "tools": [tool("read_file", "Read a source file from the fixture repository.", "path")]}
    called, message, first = call_tool(
        server, messages, "read_file", {"path": "pricing.py"},
        "def shipping(total):\n    return 0 if total > 50 else 5\n", **options)
    if not called:
        yield {"test": "pricing", "pass": False, "answer": message, "calls": [first]}
        return
    message, second = server.chat(messages, stream=True, **options)
    try:
        answer = json.loads(message["content"].strip().removeprefix("```json").removesuffix("```"))
        passed = answer["expected"] == [5, 0, 0] and "".join(answer["replacement"].split()) in (
            "return0iftotal>=50else5", "return5iftotal<50else0")
    except (ValueError, KeyError, TypeError, AttributeError):
        passed = False
    yield {"test": "pricing", "pass": passed, "answer": message["content"], "calls": [first, second]}


def short(server, args):
    for name, prompt in SHORT.items():
        messages, options = [{"role": "user", "content": prompt}], {"seed": 42, "max_tokens": 192}
        if args.effort:
            options["reasoning_effort"] = args.effort
        calls = []
        if name == "stock tool":
            options["tools"] = [tool("stock", "Look up stock by SKU.", "sku")]
            called, message, first = call_tool(
                server, messages, "stock", {"sku": "Z2-419"}, '{"units":17}', **options)
            calls.append(first)
            if not called:
                yield {"test": name, "answer": message, "calls": calls}
                continue
        message, timing = server.chat(messages, **options)
        yield {"test": name, "answer": message["content"], "calls": calls + [timing]}


def ledger(server, args):
    def count(text):
        with server.post("/tokenize", {"content": text, "add_special": False}) as response:
            return len(json.load(response)["tokens"])

    def row(i):
        return f"Batch {i+100000}: received {(i*379+425123)%900000+100000} units at the regional warehouse.\n"

    names = ("Cedar", "Orchid", "Falcon")
    codes = [str(code) for code in random.Random(args.tokens).sample(range(100000, 999999), 3)]
    size = int(args.tokens / (count("".join(map(row, range(100)))) / 100)) + 2
    rows = [row(i) for i in range(size)]
    for share, name, code in zip((0.05, 0.50, 0.95), names, codes):
        rows[int(size*share)] = f"Special dispatch {name} has tracking code {code}.\n"
    server.chat([{"role": "user", "content": "Reply only with the number 42."}], seed=42, max_tokens=96)
    message, timing = server.chat([
        {"role": "system", "content": "Look up the three special dispatches in this warehouse ledger. "
                                      "Report only their exact tracking codes."},
        {"role": "user", "content": "".join(rows) + "\nReturn the six-digit tracking codes for Cedar, Orchid "
                                    "and Falcon, in that order. Separate them by commas. No explanation."}],
        seed=42, max_tokens=96, stream=True)
    yield {"test": "ledger", "pass": [part.strip() for part in message["content"].split(",")] == codes,
           "expected": codes, "answer": message["content"], "calls": [timing]}


def index(server, args):
    lines = "\n".join(f"Module {i}: calculate order totals and validate the shipping threshold."
                      for i in range(args.rows))
    message, timing = server.chat([
        {"role": "system", "content": "You are a coding assistant. Project index:\n" + lines},
        {"role": "user", "content": "What is 19 + 23? Reply with only the number."}],
        max_tokens=32, stream=True)
    yield {"test": "index", "pass": message["content"].strip() == "42", "answer": message["content"],
           "calls": [timing]}


if __name__ == "__main__":
    tests = {test.__name__: test for test in (pricing, short, ledger, index)}
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("test", choices=tests)
    parser.add_argument("key_file", type=Path)
    parser.add_argument("--url", default="http://127.0.0.1:8080")
    parser.add_argument("--model", default="local-chat")
    parser.add_argument("--tokens", type=int, default=8192, help="ledger length")
    parser.add_argument("--rows", type=int, default=4100, help="index length")
    parser.add_argument("--effort", choices=("none", "low", "high", "xhigh"), help="short tasks, Qwen4 adapter only")
    options = parser.parse_args()
    for outcome in tests[options.test](Server(options), options):
        print(json.dumps(outcome, ensure_ascii=False), flush=True)
