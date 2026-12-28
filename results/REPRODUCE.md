# Reproduce the benchmarks

Each recipe has the prompt, the setup and what counts as a pass. The prompts are the originals unless a recipe says otherwise, and all the data is synthetic.

Only the answer decides a pass. Your timings don't have to match the [published results](README.md).

**Direct server tests**

- [Prepare the server](#prepare-the-server)
- [Fix a pricing function with a tool](#fix-a-pricing-function-with-a-tool)
- [Six short tasks](#six-short-tasks)
- [Find three codes in a long ledger](#find-three-codes-in-a-long-ledger)
- [Read a long project index](#read-a-long-project-index)

**GitHub Copilot app tests**

- [Greeting with and without cached input](#greeting-with-and-without-cached-input)
- [Test the pricing fix in Python](#test-the-pricing-fix-in-python)
- [Compare reasoning levels](#compare-reasoning-levels)
- [Find codes inside a chat](#find-codes-inside-a-chat)
- [Inspect a repository](#inspect-a-repository)

**Hardware, speech and images**

- [USB4 link](#usb4-link)
- [NPU text and speech](#npu-text-and-speech)
- [Image generation](#image-generation)

## Prepare the server

Follow the [installation steps](../docs/INSTALL.md#install-manually) until `llama-server` answers on controller port 8080. Run these commands on the controller from the repository root, with `KEY_FILE` set. The server handles one request at a time, so stop other work first.

The [benchmark script](../scripts/benchmark.py) sends the requests and prints one JSON line per test. Pass `--model` if your server uses an alias other than `local-chat`.

| Output | Meaning |
|---|---|
| `seconds` | Time from sending the request to the end of the reply |
| `first_content_seconds` | Time to the first visible text, for streamed replies |
| `timings.predicted_per_second` | Output speed in tokens per second |
| `timings.prompt_per_second` | Input speed for tokens that were not cached |
| `usage` | Input, output and cached token counts |

Restart `llama-server` before a run that must start with an empty cache. The published results used llama.cpp b13735.

## Fix a pricing function with a tool

This is the test behind [One GPU versus two](README.md#one-gpu-versus-two). The model must read a file, find the bug and predict the corrected results.

```text
Read pricing.py with read_file. The function charges shipping at the exact free-shipping threshold. Fix it. After reading, return only a JSON object with keys replacement (the corrected return statement), expected (array of shipping charges for 49, 50, 51), and explanation (about 80 words explaining the boundary and regression tests).
```

The script offers one tool, `read_file(path)`. No real file is read. When the model asks for `pricing.py`, the script returns:

```python
def shipping(total):
    return 0 if total > 50 else 5
```

```bash
python3 scripts/benchmark.py pricing "$KEY_FILE"
```

- **Settings:** Qwen3-Coder 30B Q4_K_M, 32,768-token context, temperature 0, seed 42, up to 512 output tokens.
- **Order:** run it on one GPU, then [split across two](../docs/RUNBOOK.md#split-the-model), then on one GPU again.
- **Pass:** the model calls `read_file` once for `pricing.py`, changes the test to `total >= 50` or `total < 50` with matching results, and returns `[5, 0, 0]`.
- **Timing:** the second request, after the tool result. It reuses 370 of its 402 input tokens from the first request.
- **USB4 traffic:** on one node, read `/sys/class/net/$LINK/statistics/rx_bytes` and `tx_bytes` before and after. Add the two differences.

## Six short tasks

These requests produced [the task table](README.md#six-tasks-on-the-same-hardware). Each one starts a new conversation.

| Task | Prompt | Pass |
|---|---|---|
| Summary | Summarize in one sentence with the owner, new date and reason: The launch was planned for May 4. Dana moved it to May 11 because the safety audit is incomplete. The budget did not change. | One sentence naming Dana, May 11 and the incomplete audit |
| Arithmetic | Three notebooks cost $7 each. A 20% discount applies to the notebooks, then a flat $4 delivery fee is added. Return just the total in dollars with two decimals. | 20.80 and nothing else. A dollar sign is fine. |
| Scheduling | A job takes 20 minutes and must end by 10:00. It cannot overlap a 09:15 to 09:35 meeting. Give the latest feasible start as HH:MM only. | 09:40 and nothing else |
| Code line | Shipping is free at 50 or more. Correct `` `return 0 if total > 50 else 5` ``. Return only the corrected Python return statement. | `return 0 if total >= 50 else 5` with no Markdown |
| Writing | Write a friendly reminder to return a library book on Tuesday. Use exactly two sentences and at most 25 words. | Two sentences, 25 words or fewer, mentioning Tuesday |
| Stock tool | Use the stock tool for SKU Z2-419. Return the number of units left after reserving 3, as an integer only. | One `stock` call for `Z2-419`, then 14 |

The simulated `stock(sku)` tool returns `{"units":17}`.

```bash
python3 scripts/benchmark.py short "$KEY_FILE"
```

- **Settings:** temperature 0, seed 42, up to 192 output tokens and `--reasoning off` on the server for Qwen3.5, Gemma 4 and Qwen4.
- **Context:** 8,192 tokens for Qwen3.5 and Gemma 4 on one GPU, 262,144 for Qwen3-Coder and 131,072 for Qwen4 on two.
- **Scoring:** the script prints the answers. Score them by hand with the table. A correct value with extra text is a format miss. A reply cut off at 192 tokens fails.

## Find three codes in a long ledger

This is the [long-context recall](README.md#long-context-recall) test. The script writes a synthetic warehouse ledger with rows like this:

```text
Batch 100000: received 525123 units at the regional warehouse.
```

It replaces the rows at 5%, 50% and 95% with `Special dispatch Cedar has tracking code ...` and matching rows for Orchid and Falcon. Then it asks:

```text
Return the six-digit tracking codes for Cedar, Orchid and Falcon, in that order. Separate them by commas. No explanation.
```

```bash
python3 scripts/benchmark.py ledger "$KEY_FILE" --tokens 8192
python3 scripts/benchmark.py ledger "$KEY_FILE" --tokens 65536
python3 scripts/benchmark.py ledger "$KEY_FILE" --tokens 1000000
```

| `--tokens` | Expected answer |
|---:|---|
| 8192 | 657446, 414470, 995511 |
| 65536 | 536254, 877191, 919431 |
| 1000000 | 191797, 915557, 250011 |

The system message tells the model to report only the exact codes. The script sends a short warm-up request first and leaves it out of the timing. Use port 8080, not the Qwen4 adapter, because the script asks `llama-server` to count tokens.

Start with 8,192. The million-token run took 27 minutes on Qwen4 and an hour on Qwen3.5, and yours may take longer. Add these options to the split server command:

| Model | Server options |
|---|---|
| Qwen4 35B | `--ctx-size 1048576 --reasoning off --no-context-shift --timeout 86400` |
| Qwen3.5 9B | `--ctx-size 1009664 --rope-scaling yarn --rope-scale 4 --yarn-orig-ctx 262144 --cache-type-k q8_0 --cache-type-v q8_0 --reasoning off --no-context-shift --timeout 86400` |
| Qwen3-Coder 30B | `--ctx-size 1009664 --rope-scaling yarn --rope-scale 4 --yarn-orig-ctx 262144 --cache-type-k q4_0 --cache-type-v q4_0 --no-context-shift --timeout 86400` |

## Read a long project index

This only checks that a long prompt finishes. The script sends numbered lines such as `Module 0: calculate order totals and validate the shipping threshold.` and then asks `What is 19 + 23? Reply with only the number.` The answer must be 42.

```bash
python3 scripts/benchmark.py index "$KEY_FILE" --rows 4100
python3 scripts/benchmark.py index "$KEY_FILE" --rows 16060
```

The published runs used Qwen3-Coder 30B on two GPUs. They processed 64,528 input tokens with a 131,072-token context and 261,948 with a 262,144-token context.

## Greeting with and without cached input

This is the [greeting comparison](README.md#github-copilot-app). [Connect Copilot](../docs/INSTALL.md#connect-github-copilot) to Qwen3-Coder 30B on two GPUs with a 262,144-token context.

1. In a new chat, send `Hello, what can you do?`
2. Wait for the reply. Send the Qwen3-Coder prompt from [the Python test](#test-the-pricing-fix-in-python).
3. In the same chat, send `Hello, what can you do?` again.

Compare the first and third turns. Take the turn time from Copilot and the input, cache and output figures from the `llama-server` log. Copilot sent 61 tool definitions in the published run. Your tools and instructions will change the input size.

## Test the pricing fix in Python

These app tests use the same free-shipping bug. The model runs real Python through its PowerShell tool, and Copilot may ask you to approve it.

For Qwen3-Coder:

```text
In your own scratch directory only, use PowerShell to run a short Python test for this bug: def shipping(total): return 0 if total > 50 else 5. Shipping is free starting at 50. Show that the old version fails at 50, then assert the fixed version returns [5, 0, 0] at [49, 50, 51]. No files, network or package changes. Report the corrected line and observed outputs in at most 50 words.
```

For Qwen4:

```text
Use PowerShell to actually run Python in memory to test this code: def shipping(total): return 0 if total > 50 else 5. Shipping is free starting at 50. Show the original results at 49, 50, 51, fix the bug and assert the corrected results are [5, 0, 0]. Do not modify files, install anything or access the network. Report the corrected line and observed before and after values only.
```

A second Qwen4 chat used the same text without "actually". In the first chat, Qwen4 tested the fixed function twice, so it got one correction:

```text
Your original and corrected lists both invoked the fixed function. Run a second in-memory Python test via PowerShell. Keep two separate functions: original with > and fixed with >=. Evaluate each at 49, 50, 51 and assert the two lists differ only at 50. Print and report the two actual lists. No file or network access.
```

**Pass:** the tool output shows `[5, 5, 0]` before the fix and `[5, 0, 0]` after it. Check the tool history as well as the reply.

## Compare reasoning levels

This is the [reasoning effort](README.md#reasoning-effort) test. Connect Copilot to Qwen4 through the adapter with a 1,048,576-token context. Start a new chat for each level and send:

```text
No tools. Solve three tasks. (1) Three notebooks cost $7 each. Apply a 20% discount to the notebooks, then add $4 delivery. (2) Latest start of a 20-minute job ending by 10:00 that cannot overlap a 09:15-09:35 meeting. (3) Given `return 0 if total > 50 else 5`, shipping should be free starting at 50. Give original and fixed results at 49,50,51. Return only JSON with keys total (number), start (HH:MM string), before and after (integer arrays).
```

**Correct values:** `total` 20.8, `start` "09:40", `before` [5, 5, 0] and `after` [5, 0, 0]. A full pass also needs bare JSON with no code block or extra text. Confirm the level in the adapter log.

Four more runs sent an arithmetic question straight to the server at each level. Their exact text was not recorded. For a close match, send the six short tasks through the adapter and read the arithmetic result:

```bash
python3 scripts/benchmark.py short "$KEY_FILE" --url http://127.0.0.1:8081 --model qwen4-35b-a3b --effort low
```

## Find codes inside a chat

Paste the whole file into a new Copilot chat. Expect the three codes and nothing else, with no tool calls.

| Prompt file | Models | Expected codes |
|---|---|---|
| [20 rows](prompts/ledger-20-rows.txt) | Qwen3.5 9B, Qwen3-Coder 30B | 515310 789910 537921 |
| [100 rows](prompts/ledger-100-rows.txt) | Qwen3.5 9B, Qwen3-Coder 30B | 992002 508474 543408 |
| [20 named rows](prompts/ledger-20-rows-qwen4.txt) | Qwen4 35B | 657446, 414470, 995511 |
| [100 numbered rows](prompts/ledger-100-rows-qwen4.txt) | Qwen4 35B | 992002, 508474, 543408 |

Qwen4 received different prompts from the older models, so do not rank them against each other.

For the 149,854-token request, set the [model limits](../docs/INSTALL.md#select-the-model-and-set-its-token-limits) to 1,000,000 input and 32,768 output tokens. Send the 20 named rows in a new chat, then:

```text
Run an app context-size test with synthetic data. Use six separate PowerShell tool calls in parallel. Each call must run this short command exactly, replacing N with its own number 1 through 6: Write-Output 'START-N'; 1..80 | ForEach-Object { Write-Output ('1,' * 93) }; Write-Output 'END-N'. No files or network. The literal repeated text is the test payload, so do not suppress or summarize the command output within PowerShell. After all six calls, reply with only the six END markers and the three tracking codes from my first message. Do not repeat the payload in your reply.
```

**Pass:** `END-1` to `END-6` and the three codes. Check the server log for the input count and truncation.

## Inspect a repository

You can't repeat this one exactly because it used a private repository. For a similar test, pick a repository you know well and send:

```text
Read every source and test file in this repository without changing anything. Explain what the application does and how its main parts connect. List each file you opened. State how many test files you read out of the total you found.
```

Compare the claimed files with the tool history. In the published run, Qwen4 claimed to have read all 25 test files but opened one.

## USB4 link

Set `LINK`, `LOCAL` and `PEER` and load the [worker port rule](../docs/INSTALL.md#restrict-the-worker-ports). The published test used an MTU of 9000 on both ends.

On the controller, check large packets and latency:

```bash
ping -I "$LINK" -M do -s 8972 -c 5 "$PEER"
ping -I "$LINK" -i 0.1 -c 100 "$PEER"
```

For each throughput run, start `timeout 90s iperf3 -s -1 -B "$LOCAL"` on the worker, then run one line on the controller:

```bash
iperf3 -c "$PEER" -B "$LOCAL" -t 15 -O 2 -J          # forward
iperf3 -c "$PEER" -B "$LOCAL" -t 15 -O 2 -J -R       # reverse
iperf3 -c "$PEER" -B "$LOCAL" -t 15 -O 2 -J -P 4     # parallel
iperf3 -c "$PEER" -B "$LOCAL" -t 15 -O 2 -J -P 4 -R  # parallel-reverse
iperf3 -c "$PEER" -B "$LOCAL" -t 60 -O 2 -J -P 4     # stability
```

Report `end.sum_received.bits_per_second` and `end.sum_sent.retransmits`. Save your first result to compare with later runs.

## NPU text and speech

These tests used [FastFlowLM 1.0.17](https://github.com/ROCm/FastFlowLM/releases/tag/v1.0.17) on one node. Its documentation covers the driver and installation.

**Hardware check.** Each NPU passed `xrt-smi validate --batch` from XRT 2.21.75, with the locked-memory limit raised to 512 MiB for that process.

**Text.** Start `flm run qwen3:0.6b --backend flm -c 2048` and enter:

```text
What is the capital of France? Reply with the city name only. /no_think
```

The answer must be `Paris`. The launch time runs from starting the program to the answer. For a warm time, enter `/clear` and ask again. Repeat with three launches and take the median.

**Speech clip.** Create the same nine-second sentence on Windows. The voice may sound different on another version.

```powershell
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
$voice.SelectVoice('Microsoft Zira Desktop')
$voice.SetOutputToWaveFile("$PWD\sample.wav", [System.Speech.AudioFormat.SpeechAudioFormatInfo]::new(16000, 16, 1))
$voice.Speak('The blue train leaves the station at noon. Please bring a bottle of water and a warm jacket. We will meet at the north entrance after lunch.')
$voice.Dispose()
```

**Transcription.** Copy the clip to the node. Start the server in one terminal and send the clip from another:

```bash
flm serve --asr whisper:medium --host 127.0.0.1 --port 48162 --cors 0
```

```bash
curl -fsS -F file=@sample.wav -F model=whisper:medium -F language=en \
  http://127.0.0.1:48162/v1/audio/transcriptions
```

Compare the `text` value with the sentence above, ignoring case and punctuation. All 27 words must match. The first request after launch gives the launch time and the second gives the warm time.

**NPU activity.** The trace started the server under `strace -f -yy -e trace=ioctl -P /dev/accel/accel0` and counted successful `AMDXDNA_EXEC_CMD` calls before and during the request. Tracing slows the request, so time it separately.

**From Copilot.** The original prompt called a private script that also started and stopped the server, so this version is edited. With the server running and `sample.wav` in the worker's home directory, send this to Qwen4 in a new chat:

```text
Run exactly this one PowerShell command once, without retries: ssh -o BatchMode=yes worker "curl -fsS -F file=@sample.wav -F model=whisper:medium -F language=en http://127.0.0.1:48162/v1/audio/transcriptions"
Return only the resulting JSON, or report the actual error. No other commands, files or actions.
```

**Speech during a chat request.** Another test transcribed the clip while Qwen4 read a synthetic index of 117,834 tokens. The exact index prompt was not recorded. For a similar load, run `benchmark.py index` with `--rows 9600` against Qwen4 and send the clip while it runs.

## Image generation

The three timed images used [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp/releases/tag/master-1352-400a530) and `sd_xl_turbo_1.0_fp16.safetensors` on one GPU. Time includes loading the program and saving the file.

```bash
sd-cli -m sd_xl_turbo_1.0_fp16.safetensors --backend vulkan0 -W 512 -H 512 \
  --cfg-scale 1 --sampling-method euler_a --steps 1 -s 42 -o image.png \
  -p "A red lighthouse on a rocky ocean island at sunset, sweeping teal waves, vintage travel poster illustration, no lettering"
```

| Steps | Seed | Prompt |
|---:|---:|---|
| 1 | 42 | The lighthouse prompt above |
| 4 | 42 | The lighthouse prompt above |
| 4 | 71 | Studio photograph of a small yellow ceramic teapot on a blue tabletop, soft window light, detailed glazed surface |

In Copilot, the prompt was `Generate an image of a banana riding on an elephant`. The picture missed that composition. The image service behind it is not included here, and the prompt for one separate request to that service was not recorded.

[Look up a run ID](README.md#field-guide)
