"""Validate a benchmark collection and render local Markdown and SVG. No network."""
import argparse
import base64
import json
from decimal import Decimal
from pathlib import Path
from statistics import median
from xml.sax.saxutils import escape

import jsonschema

PANEL, RULE, INK, MUTED = "#16171b", "#f2f3f526", "#f2f3f5", "#a2a7b2"
GREEN, BLUE, VIOLET, AMBER, RED = "#3fb950", "#60a5fa", "#a78bfa", "#d29922", "#f85149"
FONT = base64.b64encode(Path(__file__).with_name("fonts").joinpath("asta-sans.woff2").read_bytes()).decode()

# Lucide icons, ISC License
ICONS = {
    "pass": (GREEN, "M20 6 9 17l-5-5"),
    "partial": (AMBER, "M5 15a6.5 6.5 0 0 1 7 0 6.5 6.5 0 0 0 7 0M5 9a6.5 6.5 0 0 1 7 0 6.5 6.5 0 0 0 7 0"),
    "fail": (RED, "M18 6 6 18M6 6l12 12"),
}

SOURCES = {
    "qwen3-coder-30b": "unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/tree/b17cb02dd882d5b6ab62fc777ad2995f19668350",
    "qwen3.5-9b": "unsloth/Qwen3.5-9B-GGUF/tree/3885219b6810b007914f3a7950a8d1b469d598a5",
    "qwen4-35b-a3b": "unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_M",
    "gemma-4-12b-it": "unsloth/gemma-4-12B-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606",
    "sdxl-turbo": "stabilityai/sdxl-turbo/tree/71153311d3dbb46851df1931d3ca6e939de83304",
    "whisper-medium": "FastFlowLM/Whisper-Medium-NPU2/tree/244db36809b1595d214313608bc66072d9570897",
    "qwen3-0.6b": "FastFlowLM/Qwen3-0.6B-NPU2/tree/6fd0c18ca5e89984c5286871d83688b3d45fbf5f",
}


def validate(data):
    schema = json.loads(Path(__file__).with_name("schema.json").read_text(encoding="utf-8"))
    jsonschema.validate(data, schema)
    runs = {}
    for run in data["runs"]:
        name = run["id"]
        if name in runs:
            raise ValueError(f"Duplicate run: {name}")
        runs[name] = run
        if run.get("correct", 0) > run.get("possible", 0):
            raise ValueError(f"Impossible score: {name}")
        for call in run.get("calls", []):
            if "total" in call and call["total"] != call["input"] + call["output"]:
                raise ValueError(f"Inconsistent total: {name}")
            if "input" in call and "cache_read" in call:
                difference = call["input"] - call["cache_read"]
                if difference < 0 or difference != call.get("uncached", difference):
                    raise ValueError(f"Inconsistent cache count: {name}")
    return runs


def text(x, y, value, size=17, color=INK, weight=500, anchor="start"):
    return (f'<text x="{x:g}" y="{y:g}" font-size="{size}" font-weight="{weight}" '
            f'fill="{color}" text-anchor="{anchor}">{escape(str(value))}</text>')


def label(x, y, value, anchor="start"):
    return text(x, y, value, 15, MUTED, 400, anchor)


def bar(x, y, width, color):
    return f'<rect x="{x:.2f}" y="{y}" width="{width:.2f}" height="12" rx="{min(4, width/2):g}" fill="{color}"/>'


def icon(x, y, status):
    color, path = ICONS[status]
    return (f'<path transform="translate({x-10} {y-10}) scale(.8333)" d="{path}" fill="none" stroke="{color}" '
            'stroke-width="2" stroke-linecap="round" stroke-linejoin="round"/>')


def frame(slug, height, heading, context, description):
    return [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1040 {height}" role="img" '
        f'aria-labelledby="{slug}-title {slug}-desc">',
        f'<title id="{slug}-title">{escape(heading)}</title>',
        f'<desc id="{slug}-desc">{escape(description)}</desc>',
        f'<style>@font-face{{font-family:"Asta Sans";src:url("data:font/woff2;base64,{FONT}") format("woff2");'
        'font-weight:300 800}text{font-family:"Asta Sans","Segoe UI",Arial,sans-serif}</style>',
        f'<defs><radialGradient id="{slug}-bg" cx=".55" cy=".35" r=".9"><stop stop-color="#25272d"/>'
        '<stop offset="1" stop-color="#111215"/></radialGradient></defs>',
        f'<rect width="1040" height="{height}" rx="18" fill="url(#{slug}-bg)"/>',
        f'<rect x="24" y="24" width="992" height="{height-48}" rx="14" fill="{PANEL}" stroke="#ffffff38" stroke-width="1.25"/>',
        '<g>',
        text(52, 66, heading, 22, INK, 600),
    ] + ([text(52, 92, context, 16, MUTED, 400)] if context else [])


def save(folder, slug, parts):
    (folder / f"{slug}.svg").write_text("\n".join(parts + ["</g></svg>"]) + "\n", encoding="utf-8")


def duration(milliseconds):
    minutes, seconds = divmod(round(milliseconds/1000), 60)
    hours, minutes = divmod(minutes, 60)
    return f"{hours}h {minutes:02d}m {seconds:02d}s" if hours else f"{minutes}m {seconds:02d}s"


def chart(folder, slug, heading, context, entries, show, columns=(), failure=None):
    top = (150 if columns else 124) if context else 98
    right = 988 - 104*len(columns)
    span = right - 120 - 230
    bottom = top + 46*len(entries)
    readings = [f"{name}: {show(value)}" for name, value, _ in entries]
    if failure:
        readings.append(": ".join(failure))
    parts = frame(slug, bottom + (46 if failure else 0) + 28, heading, context,
                  (f"{context}. " if context else "") + "; ".join(readings) + ".")
    for i, (title, _, color) in enumerate(columns):
        x = right + 104*i
        parts.append(text(x, top-20, title, 15, color or MUTED, 400, "end"))
    if columns:
        parts.append(label(988, top-20, "Total", "end"))
    maximum = max(value for _, value, _ in entries) or 1
    for i, (name, value, run) in enumerate(entries):
        y = top + 46*i
        parts.append(text(52, y+15, name))
        x = 230
        for amount, color in [(read(run), color) for _, read, color in columns if color] or [(value, GREEN)]:
            width = span*amount/maximum
            parts.append(bar(x, y+3, max(width-2, 1), color))
            x += width
        for j, (_, read, color) in enumerate(columns):
            parts.append(text(right+104*j, y+15, show(read(run)) if color else f"{read(run):,}", 16, MUTED, 400, "end"))
        parts.append(text(988, y+15, show(value), anchor="end"))
    if failure:
        parts.extend([text(52, bottom+15, failure[0]), text(230, bottom+15, failure[1], 16, RED, 400)])
    save(folder, slug, parts)


def overview(runs, folder):
    models = [("coder", "Qwen3-Coder 30B"), ("qwen4", "Qwen4 35B"),
              ("qwen", "Qwen3.5 9B"), ("gemma", "Gemma 4 12B")]
    cases = ("summary", "reasoning", "planning", "coding", "writing", "tool")
    if not all(f"short-{model}-{case}" in runs for model, _ in models for case in cases):
        return
    rows = [[runs[f"short-{model}-{case}"] for case in cases] for model, _ in models]
    if any(len(row.get("calls", [])) != (2 if case == "tool" else 1)
           or any(call.get("generation_tps") is None for call in row["calls"])
           for group in rows for case, row in zip(cases, group)):
        return
    rates = [median(call["generation_tps"] for row in group for call in row["calls"]) for group in rows]
    svg = frame("overview", 376, "Four models on the same six tasks", None,
                "Bars show median output tokens per second across seven calls per model. "
                "The icons distinguish passes, format errors and failed answers.")
    svg.extend([label(52, 108, "Model"), label(252, 108, "GPUs", "middle"), label(300, 108, "Output (tok/s)"),
                label(988, 108, "Passed", "end")])
    for j, title in enumerate(("Summary", "Math", "Plan", "Code", "Write", "Tool")):
        svg.append(label(576+64*j, 108, title, "middle"))
    svg.append(f'<path d="M52 122H988M52 214H988M52 306H988" stroke="{RULE}"/>')
    for i, ((_, name), group, rate) in enumerate(zip(models, rows, rates)):
        layout = group[0]["layout"]
        if layout not in ("two-gpu", "one-gpu") or any(
                row["layout"] != layout or row["status"] not in ICONS for row in group):
            return
        y = 145 + i*46
        width = 150 * rate / max(rates) if max(rates) else 0
        passed = sum(row["status"] == "pass" for row in group)
        svg.extend([text(52, y+6, name), text(252, y+6, 2 if layout == "two-gpu" else 1, 16, MUTED, 400, "middle"),
                    bar(300, y-6, width, GREEN), text(508, y+6, f"{Decimal(str(rate)):.1f}", anchor="end"),
                    text(988, y+6, f"{passed}/6", anchor="end")])
        svg.extend(icon(576+64*j, y, row["status"]) for j, row in enumerate(group))
    for x, status, title in ((62, "pass", "Pass"), (142, "partial", "Correct answer, wrong format"),
                             (392, "fail", "Wrong or cut off")):
        svg.extend([icon(x, 328, status), label(x+18, 333, title)])
    save(folder, "overview", svg)


def reading_plot(runs, folder):
    series = [("qwen4-35b-a3b", "Qwen4 35B", GREEN), ("qwen3.5-9b-1m", "Qwen3.5 9B", VIOLET),
              ("qwen3-coder-30b-1m", "Qwen3-Coder 30B", BLUE)]
    if not all(runs.get(k+"-1000000", {}).get("progress") for k, *_ in series):
        return
    svg = frame("reading", 478, "Reading speed during a million-token prompt", "Average input tokens per second",
                "Each point shows the average input rate since processing began. Lines end at the last measured token.")
    samples = [p for k, *_ in series for p in runs[k+"-1000000"]["progress"]]
    step = max(1, int(max(p["average_tps"] for p in samples)//400+1)*100)
    right = max(p["tokens"] for p in samples)
    if not right:
        raise ValueError("Input speed needs a positive token count")
    for i in range(5):
        y = 380-62*i
        svg.append(f'<path d="M112 {y}H772" stroke="{RULE if i else "#5b616d"}"/>')
        svg.append(label(98, y+5, f"{i*step:,}", "end"))
    for i in range(6):
        tick = round(right*i/5)
        name = "1M" if round(tick/1000) == 1000 else f"{round(tick/1000)}K" if tick >= 1000 else tick
        svg.append(label(112+132*i, 404, name, "middle"))
    svg.append(label(442, 432, "Input tokens processed", "middle"))
    for model_id, name, color in series:
        run = runs[model_id+"-1000000"]
        points = [(112+660*p["tokens"]/right, 380-62*p["average_tps"]/step) for p in run["progress"]]
        coords = " ".join(f"{x:.2f},{y:.2f}" for x, y in points)
        svg.append(f'<polyline points="{coords}" fill="none" stroke="{color}" stroke-width="2.5" '
                   'stroke-linecap="round" stroke-linejoin="round"/>')
        svg.extend(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="4" fill="{PANEL}" stroke="{color}" stroke-width="2"/>'
                   for x, y in points[:-1])
        x, y = points[-1]
        svg.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="5.5" fill="{color}"/>')
        svg.append(text(794, round(y)+5, f"{name}, {run['progress'][-1]['average_tps']:,.0f}", 16, color))
        if run["status"] == "error":
            cause = {"gpu-timeout": "GPU timed out"}.get(run.get("failure"), "Failed")
            svg.append(label(794, round(y)+26, f"{cause} at {run['progress'][-1]['tokens']//1000}K"))
    save(folder, "reading", svg)


def render(runs, folder, machine):
    folder.mkdir(exist_ok=True, parents=True)
    overview(runs, folder)
    reading_plot(runs, folder)
    summary = ["# Run index", "", f"Reference measurements from {machine}. Times in milliseconds. Blank measurements appear as `n/a`.",
               "Input and output are sums across calls. Peak is the largest single input.",
               "Use [the field guide](README.md#field-guide) before comparing measurements.", "",
               "| Run | Harness | Model | Result | Wall | Calls | Input | Peak | Cache read | Output |",
               "|---|---|---|---|---:|---:|---:|---:|---:|---:|"]
    linked = set()
    for name, run in runs.items():
        calls = run.get("calls", [])
        def metric(key, op=sum):
            if not calls or any(key not in c for c in calls):
                return "n/a"
            return f"{op(c[key] for c in calls):,}"
        model = escape(run["model"] or "n/a").replace("|", "&#124;")
        source = SOURCES.get(model.removesuffix("-1m"))
        if source and model not in linked:
            linked.add(model)
            model = f"[{model}](https://huggingface.co/{source})"
        row = [name, run["harness"], model, run["status"], run.get("wall_ms", "n/a"),
               len(calls) or "n/a", metric("input"), metric("input", max), metric("cache_read"), metric("output")]
        summary.append("| " + " | ".join(map(str, row)) + " |")
    (folder / "index.md").write_text("\n".join(summary) + "\n", encoding="utf-8")

    def ready(*names):
        return all(name in runs and runs[name]["status"] in ("pass", "partial") for name in names)

    def seconds(value):
        return f"{value:,.1f} s"

    def phases(*names):
        measured = all(len(runs[name].get("calls", [])) == 1
                       and {"prefill_ms", "generation_ms"} <= runs[name]["calls"][0].keys() for name in names)
        return (("Reading", lambda run: run["calls"][0]["prefill_ms"]/1000, BLUE),
                ("Writing", lambda run: run["calls"][0]["generation_ms"]/1000, GREEN)) if measured else ()

    if ready("coding-single", "coding-split", "coding-restored"):
        single, split, again = (runs[name] for name in ("coding-single", "coding-split", "coding-restored"))
        rates = [run["calls"][0]["generation_tps"] for run in (single, split, again)]
        heading = ("This model ran faster on one GPU" if rates[1] < min(rates[0], rates[2])
                   else "One GPU compared with two")
        chart(folder, "split", heading, "Qwen3-Coder 30B, output tokens per second",
              list(zip(("One GPU", "Two GPUs", "One GPU again"), rates, (single, split, again))),
              lambda value: f"{value:.0f}")
    if ready("qwen4-35b-a3b-1000000", "qwen3.5-9b-1m-1000000"):
        entries = [(name, runs[key]["wall_ms"], runs[key]) for name, key in (
            ("Qwen4 35B", "qwen4-35b-a3b-1000000"), ("Qwen3.5 9B", "qwen3.5-9b-1m-1000000"))]
        coder = runs.get("qwen3-coder-30b-1m-1000000", {})
        failure = (("Qwen3-Coder 30B", f"No answer after {duration(coder['wall_ms'])}")
                   if coder.get("status") == "error" and "wall_ms" in coder else None)
        chart(folder, "context", "Time to find three codes in a million tokens",
              None,
              entries, duration, failure=failure)
    if ready("greeting", "greeting-warm"):
        entries = [(name, runs[key]["wall_ms"]/1000, runs[key]) for name, key in (
            ("New chat", "greeting"), ("Same chat, repeat", "greeting-warm"))]
        first, repeat = entries[0][1], entries[1][1]
        heading = (f"Cached input cut the wait from {first:.0f} s to {repeat:.0f} s" if repeat < first
                   else "Repeating the same greeting in Copilot")
        chart(folder, "greeting", heading, "Qwen3-Coder 30B in the GitHub Copilot app", entries, seconds,
              phases("greeting", "greeting-warm"))
    if ready("effort-low", "effort-high", "effort-xhigh"):
        entries = [(name, runs[key]["wall_ms"]/1000, runs[key]) for name, key in (
            ("Low", "effort-low"), ("High", "effort-high"), ("Extra High", "effort-xhigh"))]
        chart(folder, "effort", "Qwen4 reply time by reasoning setting",
              "Same three questions, one run each", entries, seconds,
              (("Output tokens", lambda run: run["calls"][0]["output"], None),
               *phases("effort-low", "effort-high", "effort-xhigh")))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("collection", type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    data = json.loads(args.collection.read_text(encoding="utf-8"))
    runs = validate(data)
    if args.out:
        render(runs, args.out, data["platform"]["machine"])
    print(f"Validated {len(runs)} runs, {sum(len(r.get('calls', [])) for r in runs.values())} recorded calls")
