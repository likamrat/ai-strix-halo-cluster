# Run index

Reference measurements from HP Z2 Mini G1a. Times in milliseconds. Blank measurements appear as `n/a`.
Input and output are sums across calls. Peak is the largest single input.
Use [the field guide](README.md#field-guide) before comparing measurements.

| Run | Harness | Model | Result | Wall | Calls | Input | Peak | Cache read | Output |
|---|---|---|---|---:|---:|---:|---:|---:|---:|
| copilot-whisper | GitHub Copilot app | [qwen4-35b-a3b](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_M) | pass | 70824 | 2 | 117,125 | 58,689 | 58,529 | 307 |
| greeting | GitHub Copilot app | [qwen3-coder-30b](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/tree/b17cb02dd882d5b6ab62fc777ad2995f19668350) | pass | 68478 | 1 | 54,823 | 54,823 | 5 | 104 |
| shipping | GitHub Copilot app | qwen3-coder-30b | pass | 20619 | 2 | 111,070 | 55,702 | 110,573 | 382 |
| greeting-warm | GitHub Copilot app | qwen3-coder-30b | pass | 6603 | 1 | 56,145 | 56,145 | 55,803 | 104 |
| 9b-20 | GitHub Copilot app | [qwen3.5-9b-1m](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/3885219b6810b007914f3a7950a8d1b469d598a5) | pass | 48101 | 1 | 57,689 | 57,689 | 0 | 21 |
| 9b-100 | GitHub Copilot app | qwen3.5-9b-1m | fail | 48183 | 1 | 58,491 | 58,491 | 0 | 21 |
| coder-20 | GitHub Copilot app | [qwen3-coder-30b-1m](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/tree/b17cb02dd882d5b6ab62fc777ad2995f19668350) | invalid | n/a | 1 | 56,254 | 56,254 | 0 | 184 |
| coder-100 | GitHub Copilot app | qwen3-coder-30b-1m | fail | 85465 | 1 | 57,063 | 57,063 | 0 | 24 |
| q4-20 | GitHub Copilot app | qwen4-35b-a3b | pass | 37672 | 1 | 57,295 | 57,295 | 0 | 23 |
| q4-shipping | GitHub Copilot app | qwen4-35b-a3b | fail | 16433 | 2 | 115,754 | 57,986 | 115,258 | 277 |
| q4-retry | GitHub Copilot app | qwen4-35b-a3b | pass | 16101 | 2 | 120,477 | 60,427 | 118,441 | 411 |
| q4-100 | GitHub Copilot app | qwen4-35b-a3b | partial | 58379 | 2 | 116,549 | 58,364 | 58,272 | 152 |
| q4-fresh | GitHub Copilot app | qwen4-35b-a3b | pass | 56273 | 3 | 172,120 | 57,651 | 114,846 | 499 |
| q4-override | GitHub Copilot app | qwen4-35b-a3b | pass | 36042 | 1 | 57,291 | 57,291 | 0 | 23 |
| q4-beyond-128k | GitHub Copilot app | qwen4-35b-a3b | pass | 100239 | 2 | 207,655 | 149,854 | 115,690 | 624 |
| repo | GitHub Copilot app | qwen4-35b-a3b | partial | 521064 | 70 | 9,039,307 | 205,451 | 8,840,883 | 7,854 |
| effort-low | GitHub Copilot app | qwen4-35b-a3b | partial | 48716 | 1 | 57,298 | 57,298 | 0 | 395 |
| effort-high | GitHub Copilot app | qwen4-35b-a3b | partial | 44016 | 1 | 57,303 | 57,303 | 0 | 271 |
| effort-xhigh | GitHub Copilot app | qwen4-35b-a3b | partial | 64308 | 1 | 57,295 | 57,295 | 0 | 948 |
| coding-restored | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 114 |
| coding-single | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 114 |
| coding-split | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 114 |
| coding-vip-boot1 | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 114 |
| coding-vip-boot2 | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 114 |
| coding-vip-recovered | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 114 |
| coding-vip-standby | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 123 |
| coding-vip | Direct HTTP | qwen3-coder-30b | pass | n/a | 1 | 402 | 402 | 370 | 118 |
| context | Direct HTTP | qwen3-coder-30b | pass | 85050 | 1 | 64,528 | 64,528 | 1 | 3 |
| context-256k | Direct HTTP | qwen3-coder-30b | pass | 1195190 | 1 | 261,948 | 261,948 | 0 | 3 |
| qwen4-35b-a3b-8192 | Direct HTTP | qwen4-35b-a3b | pass | 6360 | 1 | 8,279 | 8,279 | 13 | 23 |
| qwen4-35b-a3b-65536 | Direct HTTP | qwen4-35b-a3b | pass | 39980 | 1 | 65,615 | 65,615 | 13 | 23 |
| qwen4-35b-a3b-1000000 | Direct HTTP | qwen4-35b-a3b | pass | 1627830 | 1 | 1,000,079 | 1,000,079 | 13 | 23 |
| qwen3.5-9b-1m-8192 | Direct HTTP | qwen3.5-9b-1m | pass | 5940 | 1 | 8,268 | 8,268 | 0 | 21 |
| qwen3.5-9b-1m-1000000 | Direct HTTP | qwen3.5-9b-1m | pass | 3609750 | 1 | 1,000,068 | 1,000,068 | 0 | 23 |
| qwen3-coder-30b-1m-8192 | Direct HTTP | qwen3-coder-30b-1m | pass | 4730 | 1 | 8,266 | 8,266 | 1 | 21 |
| qwen3-coder-30b-1m-1000000 | Direct HTTP | qwen3-coder-30b-1m | error | 14398050 | 1 | 1,000,072 | 1,000,072 | n/a | n/a |
| short-coder-summary | Direct HTTP | qwen3-coder-30b | fail | 4456 | 1 | n/a | n/a | n/a | 28 |
| short-coder-reasoning | Direct HTTP | qwen3-coder-30b | fail | 262 | 1 | n/a | n/a | n/a | 6 |
| short-coder-planning | Direct HTTP | qwen3-coder-30b | fail | 2850 | 1 | n/a | n/a | n/a | 192 |
| short-coder-coding | Direct HTTP | qwen3-coder-30b | pass | 368 | 1 | n/a | n/a | n/a | 13 |
| short-coder-writing | Direct HTTP | qwen3-coder-30b | pass | 848 | 1 | n/a | n/a | n/a | 20 |
| short-coder-tool | Direct HTTP | qwen3-coder-30b | pass | 1272 | 2 | n/a | n/a | n/a | 57 |
| short-qwen-summary | Direct HTTP | [qwen3.5-9b](https://huggingface.co/unsloth/Qwen3.5-9B-GGUF/tree/3885219b6810b007914f3a7950a8d1b469d598a5) | pass | 2678 | 1 | n/a | n/a | n/a | 30 |
| short-qwen-reasoning | Direct HTTP | qwen3.5-9b | fail | 263 | 1 | n/a | n/a | n/a | 6 |
| short-qwen-planning | Direct HTTP | qwen3.5-9b | fail | 5033 | 1 | n/a | n/a | n/a | 192 |
| short-qwen-coding | Direct HTTP | qwen3.5-9b | pass | 454 | 1 | n/a | n/a | n/a | 13 |
| short-qwen-writing | Direct HTTP | qwen3.5-9b | pass | 592 | 1 | n/a | n/a | n/a | 15 |
| short-qwen-tool | Direct HTTP | qwen3.5-9b | pass | 1593 | 2 | n/a | n/a | n/a | 34 |
| short-gemma-summary | Direct HTTP | [gemma-4-12b-it](https://huggingface.co/unsloth/gemma-4-12B-it-GGUF/tree/fc034cfff751157913579611efad8462ac1be606) | pass | 1038 | 1 | n/a | n/a | n/a | 18 |
| short-gemma-reasoning | Direct HTTP | gemma-4-12b-it | fail | 395 | 1 | n/a | n/a | n/a | 6 |
| short-gemma-planning | Direct HTTP | gemma-4-12b-it | pass | 405 | 1 | n/a | n/a | n/a | 6 |
| short-gemma-coding | Direct HTTP | gemma-4-12b-it | fail | 645 | 1 | n/a | n/a | n/a | 13 |
| short-gemma-writing | Direct HTTP | gemma-4-12b-it | pass | 842 | 1 | n/a | n/a | n/a | 19 |
| short-gemma-tool | Direct HTTP | gemma-4-12b-it | pass | 1374 | 2 | n/a | n/a | n/a | 25 |
| short-qwen4-summary | Direct HTTP | qwen4-35b-a3b | pass | 2610 | 1 | n/a | n/a | n/a | 29 |
| short-qwen4-reasoning | Direct HTTP | qwen4-35b-a3b | partial | 2240 | 1 | n/a | n/a | n/a | 69 |
| short-qwen4-planning | Direct HTTP | qwen4-35b-a3b | partial | 2179 | 1 | n/a | n/a | n/a | 65 |
| short-qwen4-coding | Direct HTTP | qwen4-35b-a3b | partial | 793 | 1 | n/a | n/a | n/a | 15 |
| short-qwen4-writing | Direct HTTP | qwen4-35b-a3b | pass | 935 | 1 | n/a | n/a | n/a | 22 |
| short-qwen4-tool | Direct HTTP | qwen4-35b-a3b | pass | 1757 | 2 | n/a | n/a | n/a | 34 |
| forward | iperf3 | n/a | pass | 15001 | n/a | n/a | n/a | n/a | n/a |
| reverse | iperf3 | n/a | pass | 14999 | n/a | n/a | n/a | n/a | n/a |
| parallel | iperf3 | n/a | pass | 15001 | n/a | n/a | n/a | n/a | n/a |
| parallel-reverse | iperf3 | n/a | pass | 15000 | n/a | n/a | n/a | n/a | n/a |
| stability | iperf3 | n/a | pass | 60002 | n/a | n/a | n/a | n/a | n/a |
| hardware-1 | XRT | n/a | pass | n/a | n/a | n/a | n/a | n/a | n/a |
| hardware-2 | XRT | n/a | pass | n/a | n/a | n/a | n/a | n/a | n/a |
| image-1 | sd-cli | [sdxl-turbo](https://huggingface.co/stabilityai/sdxl-turbo/tree/71153311d3dbb46851df1931d3ca6e939de83304) | pass | 3926 | n/a | n/a | n/a | n/a | n/a |
| image-2 | sd-cli | sdxl-turbo | pass | 3280 | n/a | n/a | n/a | n/a | n/a |
| image-3 | sd-cli | sdxl-turbo | pass | 3281 | n/a | n/a | n/a | n/a | n/a |
| gateway-qwen3.5-9b | Direct HTTP | qwen3.5-9b | pass | 14810 | n/a | n/a | n/a | n/a | n/a |
| gateway-gemma-4-12b-it | Direct HTTP | gemma-4-12b-it | pass | 8860 | n/a | n/a | n/a | n/a | n/a |
| gateway-qwen3-coder-30b | Direct HTTP | qwen3-coder-30b | pass | 16590 | n/a | n/a | n/a | n/a | n/a |
| image-http | Direct HTTP | sdxl-turbo | pass | 4620 | n/a | n/a | n/a | n/a | n/a |
| gateway-qwen-qwen3.5-9b | Direct HTTP | qwen3.5-9b | pass | 7840 | n/a | n/a | n/a | n/a | n/a |
| gateway-qwen-qwen3.5-9b-1m | Direct HTTP | qwen3.5-9b-1m | pass | 7410 | n/a | n/a | n/a | n/a | n/a |
| gateway-qwen-qwen3-coder-30b-1m | Direct HTTP | qwen3-coder-30b-1m | pass | 15000 | n/a | n/a | n/a | n/a | n/a |
| gateway-qwen-qwen3-coder-30b | Direct HTTP | qwen3-coder-30b | pass | 15590 | n/a | n/a | n/a | n/a | n/a |
| whisper-launch-1 | FastFlowLM | [whisper-medium](https://huggingface.co/FastFlowLM/Whisper-Medium-NPU2/tree/244db36809b1595d214313608bc66072d9570897) | pass | 5323 | n/a | n/a | n/a | n/a | n/a |
| whisper-warm-1 | FastFlowLM | whisper-medium | pass | 2809 | n/a | n/a | n/a | n/a | n/a |
| whisper-launch-2 | FastFlowLM | whisper-medium | pass | 4573 | n/a | n/a | n/a | n/a | n/a |
| whisper-warm-2 | FastFlowLM | whisper-medium | pass | 2811 | n/a | n/a | n/a | n/a | n/a |
| whisper-launch-3 | FastFlowLM | whisper-medium | pass | 4649 | n/a | n/a | n/a | n/a | n/a |
| whisper-warm-3 | FastFlowLM | whisper-medium | pass | 2793 | n/a | n/a | n/a | n/a | n/a |
| npu-chat-launch-1 | FastFlowLM | [qwen3-0.6b](https://huggingface.co/FastFlowLM/Qwen3-0.6B-NPU2/tree/6fd0c18ca5e89984c5286871d83688b3d45fbf5f) | pass | 1905 | n/a | n/a | n/a | n/a | n/a |
| npu-chat-warm-1 | FastFlowLM | qwen3-0.6b | pass | 851 | n/a | n/a | n/a | n/a | n/a |
| npu-chat-launch-2 | FastFlowLM | qwen3-0.6b | pass | 1671 | n/a | n/a | n/a | n/a | n/a |
| npu-chat-warm-2 | FastFlowLM | qwen3-0.6b | pass | 853 | n/a | n/a | n/a | n/a | n/a |
| npu-chat-launch-3 | FastFlowLM | qwen3-0.6b | pass | 1696 | n/a | n/a | n/a | n/a | n/a |
| npu-chat-warm-3 | FastFlowLM | qwen3-0.6b | pass | 849 | n/a | n/a | n/a | n/a | n/a |
| whisper-overlap-launch | FastFlowLM | whisper-medium | pass | 4858 | n/a | n/a | n/a | n/a | n/a |
| whisper-overlap-warm | FastFlowLM | whisper-medium | pass | 2789 | n/a | n/a | n/a | n/a | n/a |
| gpu-overlap | Direct HTTP | qwen4-35b-a3b | pass | 80835 | 1 | 117,834 | 117,834 | 0 | 4 |
| ping | ping | n/a | pass | n/a | n/a | n/a | n/a | n/a | n/a |
| image-chat | GitHub Copilot app | sdxl-turbo | partial | 4009 | n/a | n/a | n/a | n/a | n/a |
| high-before-fix | GitHub Copilot app | qwen4-35b-a3b | error | n/a | n/a | n/a | n/a | n/a | n/a |
| direct-effort-none | Direct HTTP | qwen4-35b-a3b | fail | 260 | 1 | n/a | n/a | n/a | 6 |
| direct-effort-low | Direct HTTP | qwen4-35b-a3b | pass | 1640 | 1 | n/a | n/a | n/a | 39 |
| direct-effort-high | Direct HTTP | qwen4-35b-a3b | pass | 3520 | 1 | n/a | n/a | n/a | 121 |
| direct-effort-xhigh | Direct HTTP | qwen4-35b-a3b | pass | 2140 | 1 | n/a | n/a | n/a | 66 |
