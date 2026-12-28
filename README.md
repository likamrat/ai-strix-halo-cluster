# Strix Halo AI Cluster

Connect two Ubuntu workstations over USB4, split a chat model between their Radeon GPUs with llama.cpp, and use it locally in the GitHub Copilot app. Speech transcription runs separately on one machine's NPU.

> [!NOTE]
> This setup was built and tested on two HP Z2 Mini G1a workstations, each with an AMD Ryzen AI Max+ PRO 395, Radeon 8060S graphics and 64 GiB of memory. USB4 connects their rear Thunderbolt 4 ports at 40 Gb/s.
>
> The numbers in this repository come from those two machines and are for reference only. Yours will be different, so measure your own setup.

### What I learned and what I'd like to try next

I started experimenting with local AI about three years before I built this cluster. Watching two machines work on a single reply in Copilot was a fun reminder of how far things had come. Next, I'd like to try running a personal AI assistant on them.

I'm impressed by how quickly local models are improving. I still rely on frontier models every day, though, and for the kind of work I do, I don't see local models replacing them anytime soon.

I wrote down how I set up the hardware I had on hand and what I could run on it. If you're building your own Strix Halo cluster, I hope this helps you get started.

Got a question about the setup? [Open an issue](https://github.com/likamrat/ai-strix-halo-cluster/issues/new) and I'll be happy to help.

## Contents

- [Results at a glance](#results-at-a-glance)
- [Install it yourself](docs/INSTALL.md#install-manually)
- [Ready-made coding agent prompt](#install-with-a-coding-agent)
- [Configure the Copilot provider, context and reasoning](docs/INSTALL.md#connect-github-copilot)
- [Architecture](#architecture)
- [Benchmarks](results/README.md)
- [Run the benchmarks yourself](results/REPRODUCE.md)
- [Separate NPU speech tests](results/README.md#speech-and-text-on-the-npu)
- [Troubleshooting and recovery](docs/RUNBOOK.md#recover-from-a-failure)
- [Agent prompts by stage](docs/PROMPTS.md)
- [Contributing and license](#contributing-and-license)
- [Credits](#credits)

## Results at a glance

![Median output speed and strict passes on six tasks. Two GPUs: Qwen3-Coder 66.8 tokens per second, 3 of 6; Qwen4 37.6, 3 of 6 with three format misses. One GPU: Qwen3.5 38.5, 4 of 6; Gemma 4 27.6, 4 of 6.](results/overview.svg)

Each model got the same six short requests: summarize a delay, total an order, find a start time, fix one line of Python, write a reminder and look up stock. Qwen4 got every answer right but used the wrong format on three. Compare speeds only between models that ran on the same number of GPUs.

Splitting a model can slow it down. Qwen3-Coder wrote 87 tokens per second on one GPU and 71 on two while fixing a small pricing function. Split a model when its weights or context need more room.

- [Compare answers and timings for all six tasks](results/README.md#six-tasks-on-the-same-hardware)
- [Compare one GPU with two](results/README.md#one-gpu-versus-two)
- [Long-context recall](results/README.md#long-context-recall): the largest direct request that worked had **1,000,079 input tokens**.
- [Repository task in the GitHub Copilot app](results/README.md#a-repository-task): the largest request had **205,451 input tokens**.
- [Speech on the NPU](results/README.md#speech-and-text-on-the-npu): Whisper Medium transcribed a 9-second clip in **2.81 seconds** and got every word right.

<details>
<summary>Results and model files for all seven models</summary>

| Model | Result |
|---|---|
| [Qwen4 35B](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_M) | Found three codes hidden in a million-token synthetic ledger in 27m 08s. |
| [Qwen3.5 9B](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/3885219b6810b007914f3a7950a8d1b469d598a5) | Found the same three codes in 1h 00m 10s with extended context. |
| [Qwen3-Coder 30B](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/blob/b17cb02dd882d5b6ab62fc777ad2995f19668350/Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf) | Generated 87 tok/s on one GPU and 71 on two. The million-token run timed out at 90%. |
| [Gemma 4 12B](https://huggingface.co/unsloth/gemma-4-12B-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606) | Passed four of six short tasks on one GPU. Missed arithmetic and the code fix. |
| [SDXL Turbo](https://huggingface.co/stabilityai/sdxl-turbo/tree/71153311d3dbb46851df1931d3ca6e939de83304) | Generated a 512 × 512 image in 3.28 to 3.93 s across three runs. |
| [Qwen3 0.6B](https://huggingface.co/FastFlowLM/Qwen3-0.6B-NPU2/tree/6fd0c18ca5e89984c5286871d83688b3d45fbf5f) | Named the capital of France in 0.85 s on a warm NPU, median of three runs. |
| [Whisper Medium](https://huggingface.co/FastFlowLM/Whisper-Medium-NPU2/tree/244db36809b1595d214313608bc66072d9570897) | Transcribed a 9.26 s clip in 2.81 s on the NPU, with all 27 words correct. |

Each row is a different test. [See how each one ran](results/README.md).

</details>

## Getting started

You'll need two Ubuntu machines with GPUs that support [Vulkan](https://www.vulkan.org/), USB4 ports that can network two computers together, a USB4 data cable and Ethernet on each machine. Make sure you can log in to both locally if the network drops. The GitHub Copilot app runs on a third computer and connects over SSH.

### Install with a coding agent

Open this repository in your coding agent and paste:

```text
Set up this cluster and connect the GitHub Copilot app to it. Read
docs/INSTALL.md first, including each "Watch for" note. Confirm which two
Ubuntu hosts are authorized and which is the controller. If I haven't
said, ask what I'll use it for and how it should run when you finish: on
one GPU, split for this session or split with automatic startup.

Start read-only. Run scripts/preflight.sh on each host as the inference
user and check what is already installed and running. Keep whatever passes
the guide's checks. If you resume later, check again instead of trusting
earlier notes. Report problems, the remaining work and a rollback plan.
Get my approval before each install, download, configuration change or
reboot, and before stopping a running service or opening the worker port.

Keep Ethernet working. Adapt the USB4 profiles to the detected interfaces
and an unused private subnet. Change one host at a time with a tested local
rollback armed. Never reload live networking. Stop if a fresh Ethernet
login fails. Never print secrets. Keep chat on loopback. Allow worker
traffic only from the controller's address over the USB4 interface.

Test one GPU first, then the split if I chose it. Send the same request
each time. Check the answer, confirm that a request without the key is
rejected and show which GPUs did the work. For the split, also show USB4
traffic during the reply. Then switch to the mode I chose. If I haven't
approved it, restore what was running before you began.

Connect Copilot to the mode that stays running. If nothing does, stop and
ask me. Give me the provider settings and token limits without the key. In
a new chat, confirm that the request reaches this server, the reply streams
and a file read works. For Qwen4, check the reasoning effort the adapter
received. If the model, context or mode changes, repeat the checks.

Finish with a short handoff: what is running, how to use and restart it,
the speeds you measured and what you couldn't verify. The figures in this
repository are for reference only.
```

### Install manually

[Install it yourself](docs/INSTALL.md#install-manually) using the commands in the guide.

## Architecture

![The GitHub Copilot app connects over Ethernet to llama-server on Node 1, which connects over USB4 to ggml-rpc-server on Node 2. The 40 layers of Qwen4 35B span both nodes: layers 0 to 20 on the GPU in Node 1 and layers 21 to 39 on the GPU in Node 2. Both nodes have XDNA 2 NPUs. Node 2 runs Whisper on its NPU.](docs/images/architecture.svg)

- **GitHub Copilot app:** runs on your computer and sends prompts to Node 1 through an SSH tunnel over Ethernet.
- **Node 1 (controller):** `llama-server` loads the chat model, runs the first layers and streams the reply back to Copilot.
- **Node 2 (worker):** `ggml-rpc-server` lets Node 1 run the remaining layers on Node 2's GPU using remote procedure calls (RPC). [Start the worker](docs/RUNBOOK.md#split-the-model).
- **USB4:** carries the worker's model weights at startup and intermediate results during each reply. [See the throughput measurements](results/README.md#usb4-measurements).
- **Qwen4 35B:** the example chat model. Both machines run parts of the same model. [Change the model](docs/INSTALL.md#change-the-model).
- **Radeon 8060S GPUs:** each small box represents one layer. Node 1 runs layers 0 to 20 and Node 2 runs layers 21 to 39. [How llama.cpp assigns layers](results/README.md#qwen4-layer-placement).
- **XDNA 2 NPUs:** these processors run separate workloads. Node 2 used Whisper to [transcribe speech](results/README.md#speech-and-text-on-the-npu). Neither NPU runs Qwen4.

## Contributing and license

- [Share a setup or benchmark](CONTRIBUTING.md)
- [MIT License](LICENSE) covers this repository's original work. Third-party tools and model weights retain their own licenses.

## Credits

- [llama.cpp](https://github.com/ggml-org/llama.cpp) runs the model across both GPUs.
- [Unsloth](https://huggingface.co/unsloth) publishes the quantized chat models.
- [Netplan](https://github.com/canonical/netplan) configures the USB4 network.
- [iperf3](https://github.com/esnet/iperf) measures link throughput.
- [llmfit](https://github.com/AlexsJones/llmfit) estimates which models fit in memory.
- [amdtop](https://github.com/lhl/amdtop) shows GPU activity.
- [FastFlowLM](https://github.com/ROCm/FastFlowLM) runs the separate NPU tests for speech and text.
- [stable-diffusion.cpp](https://github.com/leejet/stable-diffusion.cpp) generates the test images.
