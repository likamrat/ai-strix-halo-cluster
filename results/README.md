# Strix Halo cluster benchmarks

These benchmarks compare local inference on one Strix Halo workstation and on two connected over USB4. They measure how fast models reply, whether the answers are right and whether a model can find facts in a million-token document.

The GitHub Copilot app timings include tool calls. Direct measurements separate the time spent reading the prompt from the time spent generating the answer.

**Contents**

- [One GPU versus two](#one-gpu-versus-two)
- [Qwen4 layer placement](#qwen4-layer-placement)
- [Six tasks on the same hardware](#six-tasks-on-the-same-hardware)
- [GitHub Copilot app](#github-copilot-app)
- [Long-context recall](#long-context-recall)
- [USB4 measurements](#usb4-measurements)
- [Speech and text on the NPU](#speech-and-text-on-the-npu)
- [Publish a comparison](#publish-a-comparison)
- [Reading the raw data](#field-guide)
- [Reproduce the benchmarks](REPRODUCE.md)
- [Run index](index.md)
- [Download the measurements](reference.json)

> [!NOTE]
> The tests ran on two HP Z2 Mini G1a workstations with Ryzen AI Max+ PRO 395 processors, Radeon 8060S graphics and 64 GiB of installed memory each. Each GPU has its own memory, so the pair can't allocate one 128 GiB graphics buffer.
>
> Use the numbers for reference. Many come from a single run, and your hardware, drivers, model files and settings will change them.

## One GPU versus two

For this test, the model read a small pricing function through a tool, fixed a free-shipping bug and predicted the corrected charges. [Qwen3-Coder 30B](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/tree/b17cb02dd882d5b6ab62fc777ad2995f19668350) generated 87 tokens per second on one machine and 71 on two. If a model and its context fit on one machine, try that first.

![One GPU generated 86.95 tokens per second, two generated 70.92, and one again generated 87.39.](split.svg)

| Qwen3-Coder 30B | First visible content | Output (tok/s) | USB4 bytes during the test |
|---|---:|---:|---:|
| Controller alone | 0.406 s | 86.95 | 0 |
| Split over USB4 | 0.985 s | 70.92 | 91,696,662 |
| Controller alone again | 0.391 s | 87.39 | 0 |

The function charged 5 for shipping at exactly 50, where shipping should be free. A pass needed the corrected line and charges of 5, 0 and 0 at 49, 50 and 51. All three runs passed. [Run this test yourself](REPRODUCE.md#fix-a-pricing-function-with-a-tool). The timing covers the second request, after the tool returned the file. Each reply had 114 output tokens. Of 402 input tokens, 370 came from the cache. The link counters cover both requests, measured at one end.

The controller held 8,976 MiB of model buffers and the worker held 8,549 MiB. The runtime was llama.cpp b13735 with Vulkan, Q4_K_M weights and a 32,768-token slot. `llmfit` estimated 37.3 tok/s. Use that estimate to shortlist models, then measure your model on one GPU and on two. These are three single requests, so they don't show what happens with several at once. Qwen4 35B hasn't been tested on one GPU, so it's unknown whether splitting made it faster.

## Qwen4 layer placement

The Qwen4 35B A3B model used `UD-Q4_K_M` weights. The controller loaded the model once and assigned different groups of layers to each GPU. The two weight files on disk do not define the split.

| Device on the controller | Main layers, numbered from zero | Model buffer reported at startup |
|---|---|---:|
| `Vulkan0` on Node 1 | 0 to 20 (21 layers) | 10,645 MiB |
| `RPC0` on Node 2 | 21 to 39 (19 layers) | 11,013 MiB |

The buffer sizes are measurements. The layer ranges come from the [llama.cpp b13735 placement code](https://github.com/ggml-org/llama.cpp/blob/fd36a77cf9f29abaabf0ab43dbd0667110077e15/src/llama-model.cpp#L1962-L1998) and the launch settings, not a trace of every layer.

The loader reported 40 main layers, one additional prediction block and an output layer. That gives 42 positions for allocation. With `--device Vulkan0,RPC0 --split-mode layer --tensor-split 1,1 --fit off -ngl 99`, the second device starts at position 21. The extra prediction block does not count toward the 40 main layers.

The worker exposes its own Vulkan device through the RPC server. The controller also allocated host memory. The GPU model buffers exclude that memory and the context cache. Some operations can run on the CPU even when a layer is assigned to a GPU.

## Six tasks on the same hardware

Each model got the same six short requests: summarize a project delay, calculate a discounted total, find the latest start time for a job, correct one line of Python, write a reminder and look up stock with a tool. [See the exact prompts and pass rules](REPRODUCE.md#six-short-tasks).

- Qwen3-Coder 30B ran across both machines with Q4_K_M weights.
- [Qwen4 35B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_M) ran across both machines with both UD-Q4_K_M shards.
- [Qwen3.5 9B](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/3885219b6810b007914f3a7950a8d1b469d598a5) ran on one machine with Q4_K_M weights.
- [Gemma 4 12B](https://huggingface.co/unsloth/gemma-4-12B-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606) ran on one machine with Q4_K_M weights.

![Output speed and results on six tasks. Two GPUs: Qwen3-Coder 66.8 tokens per second, 3 of 6 passed; Qwen4 37.6, 3 of 6 with three correct answers in the wrong format. One GPU: Qwen3.5 38.5, 4 of 6; Gemma 4 27.6, 4 of 6.](overview.svg)

Each cell reports **outcome and elapsed seconds** for the same prompt. Compare the first pair of model columns for split inference and the second pair for single-machine inference. A format miss means the value was correct but the answer would need cleanup before a program could use it.

| Task and success condition | Coder 30B, split | Qwen4 35B, split | Qwen3.5 9B, single | Gemma 4 12B, single |
|---|---:|---:|---:|---:|
| Summarize a delay with the owner, date and reason | Miss 4.46 | Pass 2.61 | Pass 2.68 | Pass 1.04 |
| Return only the discounted total, $20.80 | Miss 0.26 | Format 2.24 | Miss 0.26 | Miss 0.40 |
| Return only the latest start, 09:40 | Cut off 2.85 | Format 2.18 | Cut off 5.03 | Pass 0.41 |
| Return only the corrected Python line for free shipping at 50 | Pass 0.37 | Format 0.79 | Pass 0.45 | Miss 0.65 |
| Write a Tuesday reminder in two sentences, 25 words or fewer | Pass 0.85 | Pass 0.94 | Pass 0.59 | Pass 0.84 |
| Look up 17 units, reserve three and report 14 | Pass 1.27 | Pass 1.76 | Pass 1.59 | Pass 1.37 |
| Median output speed (tok/s) | 66.8 | 37.6 | 38.5 | 27.6 |

These were direct requests, one per task and model, with a second call for the simulated stock tool. The median uses all seven generation rates for each model. The smaller models used 8,192-token slots, Coder used 262,144 and Qwen4 used 131,072. The trials excluded model loading. A wrong answer or a reply cut off at the output limit doesn't pass.

## GitHub Copilot app

These tests ran in the GitHub Copilot app, which sent Chat Completions requests to the local endpoint. Turn time runs from the user message to the final answer, including tool calls. One turn can include many model calls. The [run index](index.md) lists direct requests separately.

To measure the cost of a new chat, the app sent `Hello, what can you do?` twice in one chat, with one other request between them. [Repeat the greeting test](REPRODUCE.md#greeting-with-and-without-cached-input).

![The greeting took 68.48 seconds in a new Copilot chat and 6.60 seconds with cached input in the same chat.](greeting.svg)

| Same greeting, Qwen3-Coder 30B | New chat | Repeat in the same chat |
|---|---:|---:|
| Input tokens | 54,823 | 56,145 |
| Cached input | 5 | 55,803 |
| Input processed again or for the first time | 54,818 | 342 |
| Tool definitions included in input | 31,274 | 31,274 |
| Output tokens | 104 | 104 |
| First output | 63.80 s | 1.68 s |
| Prompt processing | 63.69 s | 1.58 s |
| Output speed (tok/s) | 22.40 | 21.18 |
| Full turn | 68.48 s | 6.60 s |

The first request included 61 tool definitions. Reusing cached input cut prompt processing from 63.69 seconds to 1.58 seconds. Output speed changed little.

In both Copilot timing charts, the reading and writing times come from the server. The total is the full turn in the app, so it also includes a little time for transport and the app itself.

### A repository task

Qwen4 was asked to read and explain the code of a private Windows application. It took 8 minutes 41 seconds. The code and prompt are not published, but you can [try a similar inspection](REPRODUCE.md#inspect-a-repository). It made 70 model calls and 138 tool calls. The largest input was **205,451 tokens**. The sum of input across calls was 9,039,307 tokens, including 8,840,883 cache reads (97.8%). Subtracting those reads leaves 198,424 processed input tokens. The model generated 7,854 tokens in 272.5 seconds of generation time, about 28.8 tok/s.

The model opened all 76 application C# files but only one of 25 C# test files. It claimed to have read all the tests. Check the tool history before you trust a claim like that.

### Reasoning effort

![Fresh Qwen4 chats took 48.72 seconds at Low, 44.02 at High and 64.31 at Extra High.](effort.svg)

| Qwen4 setting | Input | Output | First token | Full turn | Correct |
|---|---:|---:|---:|---:|---:|
| Low | 57,298 | 395 | 37.22 s | 48.72 s | 3/3 |
| High | 57,303 | 271 | 36.00 s | 44.02 s | 3/3 |
| Extra High | 57,295 | 948 | 36.01 s | 64.31 s | 3/3 |

Each level got one prompt with three questions in a fresh chat: total a discounted order, find the latest start for a job and predict shipping charges before and after a one-line fix. [See the prompt and answers](REPRODUCE.md#compare-reasoning-levels). All three earned partial credit because the answers were correct but came with extra formatting instead of bare JSON. One run per level isn't enough to say which is fastest.

With thinking disabled on the server, a High request failed. The gateway used for these tests had to turn thinking on for each level. That gateway isn't included here, but the [Qwen4 adapter](../scripts/qwen4-gateway.py) does the same. The Qwen4 template rejects Medium.

### What the app can send

The Qwen4 server advertised a 1,048,576-token context window. Copilot's prompt budget depended on the provider settings:

- The baseline configuration reported a 128,000-token prompt budget.
- With limits of 1,000,000 input tokens and 32,768 output tokens, a new chat reported a 1,000,000-token prompt budget.

To pass the old limit, the app read a short list with three codes, received six long tool outputs, then had to repeat the codes. [See both prompts](REPRODUCE.md#find-codes-inside-a-chat). The app and server both counted 149,854 input tokens, including 58,377 cached tokens. The model returned all six markers and all three codes from the conversation in 100.24 seconds. The million-token requests went directly to the server.

## Long-context recall

Each model was asked to read a synthetic warehouse ledger of about a million tokens and return three tracking codes hidden near the start, middle and end. [Build the same ledger](REPRODUCE.md#find-three-codes-in-a-long-ledger).

![Qwen4 took 27 minutes 8 seconds and Qwen3.5 took 1 hour and 10 seconds. Qwen3-Coder stopped after 3 hours 59 minutes 58 seconds without an answer.](context.svg)

| Direct cluster request | Input tokens | Time | Exact codes |
|---|---:|---:|---|
| Qwen4 35B, native context | 1,000,079 | 27m 08s | 3/3 |
| Qwen3.5 9B, extended context | 1,000,068 | 1h 00m 10s | 3/3 |
| Qwen3-Coder 30B, extended context | 1,000,072 | 3h 59m 58s | No answer |

The 30B run last reported 903,168 tokens processed before the controller's GPU timed out. The driver recovered, but the request failed. A server can accept a context size and still fail partway through a prompt that long.

The ledger contained three six-digit codes at 5%, 50% and 95% of its rows. A pass required all three codes in the requested order. Qwen4 used native context and a 16-bit cache. The older models used fourfold YaRN scaling and different cache precisions, so the setups weren't identical. Qwen4 read the input at 615.28 tok/s and generated its 23-token answer at 10.03 tok/s.

![Cumulative processing speed fell for all three models. The Coder run stopped at 903,168 tokens.](reading.svg)

| Average input speed (tok/s) | Near 100,000 | Last checkpoint |
|---|---:|---:|
| Qwen4 35B | 1,497 | 616 |
| Qwen3.5 9B | 1,290 | 277 |
| Qwen3-Coder 30B | 566 | 63 (stopped) |

The chart shows the cumulative rate at roughly 100,000-token intervals and at the last recorded checkpoint. Speed drops as the prompt gets longer, so an estimate from the first minute will be too short.

| Find three codes in a short list pasted into Copilot | 20 rows | 100 rows |
|---|---|---|
| Qwen3.5 9B | 3/3 | 1/3 |
| Qwen3-Coder 30B | Invalid: used tools | 0/3 |
| Qwen4 35B | 3/3 | 3/3, delivery tool used |

The app tests [pasted a short list](REPRODUCE.md#find-codes-inside-a-chat) with about 56,000 to 59,000 total input tokens including app context. Qwen4 delivered the correct longer answer through a messaging tool, contrary to the no-tools instruction. It did not use a lookup tool. The prompts differed between models, so don't rank them by this table.

## USB4 measurements

The rear Thunderbolt 4 ports negotiated a USB4 link of **40 Gb/s**. `iperf3` measured **8.84 Gb/s** in the forward direction.

The first number is the speed the ports agreed on. The second is what the network test reached. The cable, ports, drivers and packet size weren't tested separately, so the reason for the gap is unknown. [Measure your own link](REPRODUCE.md#usb4-link).

- One stream: 8.84 Gb/s forward and 8.83 Gb/s in reverse.
- Four streams: 8.84 Gb/s over 60 seconds with no retransmissions.
- Latency: all 100 pings returned, averaging 0.803 ms.

The throughput tests used an MTU of 9000. The [setup examples](../examples/controller.yaml) start at 1500. Verify both ends before increasing the packet size.

## Speech and text on the NPU

The NPUs stayed suspended during distributed Vulkan inference. A separate test ran on one machine:

- [FastFlowLM](https://github.com/ROCm/FastFlowLM/releases/tag/v1.0.17) submitted 512 accelerator commands during one Qwen3 reply.
- [Qwen3 0.6B](https://huggingface.co/FastFlowLM/Qwen3-0.6B-NPU2/tree/6fd0c18ca5e89984c5286871d83688b3d45fbf5f) answered "Paris" when asked for the capital of France, in a median of 1.696 seconds from process launch and 0.851 seconds warm, across three launches. This was not a cold disk test.

[Whisper Medium](https://huggingface.co/FastFlowLM/Whisper-Medium-NPU2/tree/244db36809b1595d214313608bc66072d9570897) ran directly on the worker, outside Copilot. It transcribed the same 9.255-second synthetic English clip with zero word errors out of 27 in all six timed runs. The median was 4.65 seconds from launch and 2.81 seconds warm. A separate trace recorded 9,833 NPU submissions. During a 117,834-token Qwen4 request, the worker GPU sampled at 80% to 88% busy and a warm transcription took 2.79 seconds. One trial isn't enough to say how much they slow each other down. No real speech recordings were used. [Create the clip and run both tests](REPRODUCE.md#npu-text-and-speech).

For comparison, [SDXL Turbo](https://huggingface.co/stabilityai/sdxl-turbo/tree/71153311d3dbb46851df1931d3ca6e939de83304) ran on one GPU. Three 512 x 512 images took 3.28 to 3.93 seconds each including startup. In the app, the model returned a working image link but missed the requested composition, a banana riding an elephant. [See the image prompts](REPRODUCE.md#image-generation).

### Speech transcription from the GitHub Copilot app

In one fresh chat, Qwen4 called a local transcription tool once and returned all 27 words correctly. The tool ran Whisper Medium on the worker's NPU between two Qwen4 requests. The audio stayed on the worker. Qwen4 ran on the two GPUs.

| Measurement | Time |
|---|---:|
| Full Copilot turn | 70.824 s |
| Tool call within the turn | 9.359 s |
| Traced transcription within the tool call | 5.063 s |

The times overlap. The trace recorded zero NPU submissions during the idle check and 9,833 during transcription. The 9.255-second synthetic clip was the same one used for the direct tests. The traced run included monitoring overhead.

| Qwen4 request | Input tokens | Cached input | Output tokens | Generation (tok/s) |
|---|---:|---:|---:|---:|
| Invoke the tool | 58,436 | 0 | 94 | 33.39 |
| Return the transcript | 58,689 | 58,529 | 213 | 33.15 |

## Publish a comparison

1. Start from [the example collection](reference.json). Keep only your own measurements. Use a separate collection for each hardware or runtime configuration. Give each run a unique descriptive ID. Include the workload, sampling settings, success criteria and trial count in your accompanying Markdown.
2. Store one entry per run and one ordered `calls` entry per measured request. Keep failures. Omit unknown values, including token fields for speech or images. Never substitute zero. Runs named `effort-low`, `effort-high` or `effort-xhigh` need `wall_ms` and an output token count because the chart uses both. Review the data for credentials, addresses, device IDs, personal paths, prompts and private links before sharing it.
3. From `results/`, install `jsonschema` in an isolated Python environment and run:

```sh
python -m pip install "jsonschema>=4.18,<5"
python publish.py reference.json --out .
```

- The [versioned JSON Schema](schema.json) defines the fields for each run.
- The [local publisher](publish.py) checks the schema, duplicate IDs, totals, cache accounting and scores. Without `--out` it only validates.
- The [run index](index.md) lists each measurement.
- The [README overview](overview.svg) is one of six charts the publisher rebuilds alongside the index.
- The charts embed the Asta Sans font under the [SIL Open Font License](fonts/OFL.txt).

For your own results use a new directory, keep matching IDs only for equivalent tests, and adapt the chart groups for new comparisons. Review the generated files before committing. Nothing uploads automatically.

## Field guide

<details>
<summary>Look up a test or field in the raw benchmark data</summary>

### Find a test in the run index

| What did the test measure? | Run IDs | How to interpret the result |
|---|---|---|
| Did the model follow the instructions? | `short-*` | Each model tried the same six tasks. The settings were temperature 0, seed 42 and a 192-token output limit. |
| How long did a model switch take? | `gateway-*` | The timer includes the switch and a short reply. The byte count comes from a separate streaming check. |
| Could chat recover after the network address moved to the other node? | `coding-vip-*` | Check whether the model finished a reply. A reachable address alone does not prove recovery. |
| Could the server finish a long request? | `context`, `context-256k` | These tests checked completion. The [recall tests](#long-context-recall) checked whether the model could find facts in the input. |

### What the JSON fields mean

| Field | How to read it |
|---|---|
| `harness`, `layout`, `model` | Client or measurement tool, hardware path and model. Hardware-only checks have a null model. |
| `quantization`, `cache_type`, `context`, `effort` | Weight format, cache precision, configured server tokens and explicit reasoning setting. A missing effort is not evidence of a particular setting. |
| `status`, `failure`, `correct`, `possible` | Pass, partial, wrong answer, invalid procedure or execution error. Score exact items separately. |
| `wall_ms`, `request_ms` | Elapsed run versus single request, in milliseconds. App wall time includes tools. Direct coding calls time the streamed reply only. |
| `input`, `output`, `total` | Per-call token counts. Total is input plus output. Input includes reused context. |
| `cache_read`, `cache_write`, `uncached` | Reused tokens, reported writes and newly evaluated input. For app calls, uncached equals input minus reads. |
| `tool_definitions`, `tools_available`, `tool_calls` | Definition tokens already included in input, tools offered per call and tools invoked during the run. |
| `prompt_budget`, `output_budget`, `context` | Client input limit, configured output limit and server window. Neither limit measures actual usage. |
| `reasoning` | Reasoning tokens only if separately reported. Do not infer them from output length. |
| `fixture_tokens`, `processed`, `truncated` | Test document alone, last confirmed progress on a failed run, and whether the server reported truncation. |
| `progress` | Ordered checkpoints with processed tokens, elapsed seconds and cumulative input tokens per second. |
| `first_token_ms`, `first_output_ms`, `inter_token_ms` | Time to first token, time to first visible content and delay between tokens, as measured by the client. |
| `prefill_ms`, `generation_ms`, `prefill_tps`, `generation_tps` | Input and output phase times and their respective tokens per second. Server rates may exclude the first token. |
| `link_bytes`, `link_rx_bytes`, `gpu_vram_bytes`, `gpu_gtt_bytes` | Both directions at one endpoint or receive only, plus per-node graphics and shared memory counters. Shared memory overlaps system memory. |
| `receiver_gbps`, `retransmits`, `packets`, `lost`, `mean_rtt_ms` | Receiver throughput, retransmissions, ping count, missing replies and average round-trip time. |
| `tops`, `latency_us`, `ops_s` | Trillions of matrix operations per second, microseconds and operations per second from hardware tests. These are not tokens per second. |
| `audio_ms`, `words`, `word_errors`, `steps` | Audio duration, reference word count, word errors or image sampling steps. |
| `tool_model`, `tool_accelerator` | Model and processor used by a tool, separate from the chat model and its hardware. |
| `tool_ms`, `transcription_ms` | Time spent in the tool call, including transport, and time spent on its transcription request. Both are included in the app turn. |
| `npu_idle_submissions`, `npu_submissions` | Successful accelerator command submissions during the idle window and during the request. These counts do not measure percentage utilization. |

[Check the hardware before repeating a test](../docs/RUNBOOK.md#check-both-machines)

</details>
