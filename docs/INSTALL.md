# Installation guide

## Install with a coding agent

Open this repository in a coding agent that can reach both Ubuntu machines over SSH. Paste this prompt. Keep passwords and keys out of the chat.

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

Before you paste it:

- Set up the [SSH aliases](#set-up-ssh-aliases). From the environment where the agent runs, check `ssh -o BatchMode=yes controller true` and repeat for `worker`. Windows and WSL keep separate SSH settings.
- Stay nearby for administrator commands. An agent can stall at a `sudo` password prompt.

For one part of an existing installation, choose a [prompt by stage](PROMPTS.md).

## Install manually

Start with two Ubuntu Server machines on Ethernet. The **controller** stores the model and answers chat requests. The **worker** runs part of the model on its GPU. The [architecture diagram](../README.md#architecture) shows both connections. A third computer runs the GitHub Copilot app.

If a check works, move on. Your speeds and memory use don't have to match the numbers in this repository.

This guide sets up chat on two GPUs. It doesn't install the software for the [separate NPU tests](../results/README.md#speech-and-text-on-the-npu).

1. [Prepare both machines](#prepare-both-machines)
2. [Install the Ubuntu packages](#install-the-ubuntu-packages)
3. [Connect the machines over USB4](#connect-the-machines-over-usb4)
4. [Build llama.cpp on both machines](#build-llamacpp-on-both-machines)
5. [Run a model on the controller](#run-a-model-on-the-controller)
6. [Split the model across both GPUs](#split-the-model-across-both-gpus)
7. [Connect GitHub Copilot](#connect-github-copilot)
8. [Check recovery before enabling automatic startup](#check-recovery-before-enabling-automatic-startup)

### Prepare both machines

Keep the USB4 cable disconnected. Confirm that each machine has a host-to-host USB4 port, a working Ethernet login and a local console you can use if SSH drops. Use a USB4 data cable that supports the speed you want to test.

> [!NOTE]
> On the [HP Z2 Mini G1a](https://www.hp.com/ie-en/products/workstations/product-details/product-specifications/2103118668), use a rear Thunderbolt 4 port on each machine and a USB4 cable rated for at least 40 Gb/s. The side USB-C port supports only 10 Gb/s. An 80 Gb/s cable cannot raise the rear ports' 40 Gb/s limit.
>
> Each HP machine had 64 GiB of memory with 16 GiB reserved for graphics. Check your firmware settings before choosing a model. The two GPUs don't share one memory pool.

#### Set up SSH aliases

On the computer that will run Copilot, add SSH aliases named `controller` and `worker` for the two Ethernet addresses. Before accepting a host key, compare its fingerprint with the output of this command at that machine's console:

```bash
ssh-keygen -lf /etc/ssh/ssh_host_ed25519_key.pub
```

#### Check each machine

Copy this repository to both nodes. From its root, run the [inventory script](../scripts/preflight.sh) as the account that will run the model:

```bash
bash scripts/preflight.sh
```

If `vulkaninfo` is missing, [install the packages](#install-the-ubuntu-packages) and run it again. For other errors, [check the device, permissions and available storage](RUNBOOK.md#check-both-machines) before proceeding.

If either machine has been set up before, see what is still there. These commands change nothing:

```bash
command -v llama-server ggml-rpc-server
pgrep -l 'llama-server|ggml-rpc'
ss -lnt
systemctl list-units --all 'cluster-*' --no-pager
```

Skip any step whose check still passes. After a reboot, the [worker port rule](#restrict-the-worker-ports) and any programs you started by hand are gone.

**Watch for**

- Ubuntu's LVM layout can leave most of the drive unused. `df -h /` shows the space you can use now. `sudo vgs` shows what is unallocated. The example downloads take 18.6 GB for Qwen3-Coder and 35.2 GB for Qwen4.
- Linux saw about 45 GiB on each HP machine. Shared graphics memory comes out of that amount, so don't add the two.

### Install the Ubuntu packages

On both machines, review the changes before accepting the installation. If `iperf3` asks whether to start a permanent server, choose **No**. The link test uses a temporary listener.

```bash
sudo apt update
sudo apt install build-essential cmake git libvulkan-dev glslc \
  mesa-vulkan-drivers vulkan-tools libssl-dev libcurl4-openssl-dev \
  python3 ethtool iperf3 nftables
bash scripts/preflight.sh
```

Both reports should name a Radeon GPU. Stop if either node lists only a software renderer.

**Watch for**

- If Vulkan finds the Radeon only with `sudo`, run `sudo usermod -aG render "$USER"`, then sign out and back in. Don't run inference as root.

### Connect the machines over USB4

Check that Netplan and `systemd-networkd` manage the interfaces before using the supplied profiles. If the machines use NetworkManager, keep it and translate the settings.

**Watch for**

- Don't run `netplan apply` or restart networking on a live node. You can lose Ethernet access to both machines. Install the file on one node, reboot it and check it before touching the other.
- Run `umask 022` before generating Netplan files. With `umask 077`, `systemd-networkd` may be unable to read them and Ethernet can fall back to another address. After the reboot, this command should print nothing:

  ```bash
  sudo -u systemd-network sh -c 'for f in /run/systemd/network/*.network; do test -r "$f" || echo "Unreadable: $f"; done'
  ```

- Open a new SSH connection after each reboot. Cancel the rollback only after that login works.
- Exclude static Ethernet addresses from the router's DHCP pool. Choose a USB4 subnet that no VPN route covers.
- If no USB4 interface appears, run `sudo modprobe thunderbolt-net` on both nodes. If that fixes it, load the module at boot with `echo thunderbolt-net | sudo tee /etc/modules-load.d/thunderbolt-net.conf`.
- Keep the MTU at 1500 until the link works. Then change both ends or neither.

1. [Prepare and test local rollback](RUNBOOK.md#keep-a-way-back) on each node. Leave Ethernet as the default route.
2. Connect the cable directly. On each end, [identify the USB4 interface](RUNBOOK.md#connect-the-usb4-link). Its driver is `thunderbolt-net`. Replace the example interface names and addresses with your own on an unused private `/30` subnet.
   - [Node 1: controller profile](../examples/controller.yaml)
   - [Node 2: worker profile](../examples/worker.yaml)
3. Apply the [guarded change](RUNBOOK.md#keep-a-way-back) to one machine at a time. Confirm a new Ethernet login before touching the peer. Set `LINK`, `LOCAL` and `PEER` as described in the runbook.
4. Load the [worker port rule](#restrict-the-worker-ports), then [measure throughput in both directions](RUNBOOK.md#measure-the-cable). Confirm that traffic to the peer uses USB4 and the default route still uses Ethernet. Save the result so you can compare later tests with it.

#### Restrict the worker ports

On the worker, with `LINK`, `LOCAL` and `PEER` set, allow only the controller to reach the link test (5201) and the model worker (50123):

```bash
sudo nft -f - <<EOF
add table inet cluster_ports
delete table inet cluster_ports
table inet cluster_ports {
  chain input {
    type filter hook input priority -10; policy accept;
    iifname "${LINK:?set LINK}" ip saddr ${PEER:?set PEER} ip daddr ${LOCAL:?set LOCAL} tcp dport { 5201, 50123 } accept
    tcp dport { 5201, 50123 } drop
  }
}
EOF
sudo nft list table inet cluster_ports
```

The rule disappears at reboot. Load it again before starting either listener. If UFW or another firewall is active, it must also allow this traffic.

### Build llama.cpp on both machines

Use the same revision on both nodes. The commands below build [llama.cpp b13735](https://github.com/ggml-org/llama.cpp/tree/b13735) with Vulkan and RPC support. Run them as the inference user in Bash. Start with an unused `$HOME/llama.cpp` directory.

```bash
git clone --depth 1 --branch b13735 https://github.com/ggml-org/llama.cpp.git "$HOME/llama.cpp"
cmake -S "$HOME/llama.cpp" -B "$HOME/llama.cpp/build" \
  -DCMAKE_BUILD_TYPE=Release -DGGML_VULKAN=ON -DGGML_RPC=ON
cmake --build "$HOME/llama.cpp/build" --parallel 4 --target llama-server ggml-rpc-server
export PATH="$HOME/llama.cpp/build/bin:$PATH"
llama-server --list-devices
ggml-rpc-server --help
```

Repeat the `export` in each new server shell. Confirm that both nodes list the Radeon device. Use the device names from your build if they differ from `Vulkan0` or `RPC0`. Choose the Radeon entry, not `llvmpipe`, which runs on the CPU. Some other builds name the worker program `rpc-server`.

### Run a model on the controller

Choose a chat model in GGUF format that fits on the controller alone. [Check the model license and file digest](RUNBOOK.md#start-with-one-gpu) before loading it. Store the weights on the controller only.

In the controller shell, create a private service key. These commands keep an existing key and never print it:

```bash
export KEY_FILE="$HOME/.config/strix-halo/service.key"
install -d -m 700 "$(dirname "$KEY_FILE")"
( umask 077; test -s "$KEY_FILE" || openssl rand -hex 32 > "$KEY_FILE" )
```

This guide uses Qwen3-Coder. Download it and check its digest in the same shell. If the download stops, run the last command again to resume.

```bash
fetch() {
  mkdir -p "$HOME/models"
  curl -fL --retry 5 -C - -o "$HOME/models/$2.part" "$1/$2" &&
    echo "$3  $HOME/models/$2.part" | sha256sum -c - &&
    mv "$HOME/models/$2.part" "$HOME/models/$2"
}
export MODEL="$HOME/models/Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf"
fetch https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/resolve/b17cb02dd882d5b6ab62fc777ad2995f19668350 \
  Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf \
  fadc3e5f8d42bf7e894a785b05082e47daee4df26680389817e2093056f088ad
```

Continue only if the check reports `OK`. For another model, set `MODEL` to the full path of its weights.

1. Copy the [server function and single-GPU command](RUNBOOK.md#define-the-server-function) into that shell. Keep the terminal open.
2. In a second controller terminal, set `KEY_FILE` to the same path. From the repository root, run:

```bash
python3 scripts/check-chat.py "${KEY_FILE:?set private key file path}"
```

The script asks for the shipping cost at three order totals, 49, 50 and 51, where orders of 50 or more ship free. Expect `Authentication enforced. Correct answer: [5, 0, 0]. GPU placement not checked.` Note the response time and GPU allocation so you can compare them with the split.

### Split the model across both GPUs

> [!WARNING]
> The RPC service has no authentication or encryption. Before starting it, restrict the worker port to the controller's USB4 address on the direct interface. If you cannot enforce that rule, keep the model on one GPU. If the worker has rebooted, [load the rule again](#restrict-the-worker-ports).

Follow the [worker and controller commands](RUNBOOK.md#split-the-model) in order. The worker stops after 20 minutes. Confirm both devices appear before stopping the single-GPU server. Start the split server in the same shell so the `serve` function is still available.

Repeat the `check-chat.py` command from the single-GPU test. [Check both GPU allocations and USB4 traffic](RUNBOOK.md#prove-the-split) during the reply. A correct answer alone cannot tell you whether the worker ran any layers.

Before you connect Copilot, choose how the model will run:

- On one GPU: [stop the split and restore the single-GPU server](RUNBOOK.md#go-back-to-one-gpu).
- Split for this session: leave the timed trial running.
- Split with automatic startup: [set up the services](RUNBOOK.md#make-startup-repeatable). You still start the Qwen4 adapter by hand.

The two split options behave differently:

| | Timed trial | Persistent service |
|---|---|---|
| Worker | Stops after 20 minutes | Restarts after a failure |
| Access limit | `nftables` rule loaded by hand, lost at reboot | Built into the service |
| Cable reconnect | Restart the worker, then the controller | Both services start again when the USB4 interface returns |
| How to run it | Commands in the runbook | [Example service files](RUNBOOK.md#make-startup-repeatable) to adapt |

If the worker stops, the split model stops too. It does not fall back to one GPU.

### Connect GitHub Copilot

Skip this section if you only need direct requests. In the GitHub Copilot app, the **provider** tells Copilot where to send requests. The **model** determines which model ID to send, how much text fits and which reasoning options appear in chat.

> [!IMPORTANT]
> The 32,768-token server in the single-GPU test is only for the command-line check. A [Copilot greeting](../results/README.md#github-copilot-app) used 54,823 input tokens, including tool definitions, so even a short prompt may not fit. Your total depends on your tools and instructions.

Choose one connection:

- [Direct connection](#direct-connection) for the model you already started, with its default reasoning behavior.
- [Qwen4 with selectable reasoning](#qwen4-with-selectable-reasoning) for a split model with per-request effort.

Each option serves the model you started. To use a different one later, [change the model](#change-the-model).

The trial worker stops after 20 minutes, even during a chat. For a longer supervised session, replace `20m` with a limit such as `8h` and keep the firewall rule loaded. To leave it running, [set up the services](RUNBOOK.md#make-startup-repeatable). Keep the controller in the foreground for these checks.

#### Direct connection

Check the model's supported context and available memory. For a model that supports 131,072 tokens and fits at that size, stop the foreground controller with Ctrl+C. In the [server function](RUNBOOK.md#define-the-server-function), replace `--ctx-size 32768` with `--ctx-size 131072`. Keep `--parallel 1`. Run the revised function definition and restart the same single-GPU or split configuration.

Check the server startup log for the context available **per request**. Repeat the authenticated chat check. If the model fails to load, restore the previous setting or choose a smaller model. Raising a limit in Copilot cannot enlarge the server's context.

On the computer running Copilot, open this tunnel unless you already opened it from the runbook. Leave the terminal open.

```bash
ssh -N -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes -L 127.0.0.1:18088:127.0.0.1:8080 controller
```

Continue to [Add the provider](#add-the-provider).

#### Qwen4 with selectable reasoning

On the controller, download both [Qwen4 35B UD-Q4_K_M shards](https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/tree/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_M). Define the `fetch` function from [Run a model on the controller](#run-a-model-on-the-controller) again if you opened a new shell.

```bash
QWEN4=https://huggingface.co/unsloth/Qwen4-35B-A3B-GGUF/resolve/3260a77d6f04ad2a5b227b1915b6a1d148140fad/UD-Q4_K_M
fetch "$QWEN4" Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf \
  d37d19099ff3c2eebc58c0bea9e0919fb4a1a4697d61e6081660762489b5f433
fetch "$QWEN4" Qwen4-35B-A3B-UD-Q4_K_M-00002-of-00002.gguf \
  419b93856e79a6f2338160d98d3b6b75042c57786af92c3010405b7b808dc4b4
export MODEL="$HOME/models/Qwen4-35B-A3B-UD-Q4_K_M-00001-of-00002.gguf"
```

Both checks must report `OK`. Keep the filenames and directory unchanged because `llama-server` finds the second shard from the first. Set `KEY_FILE` to the same private key file and `PEER` to the worker's USB4 address. Check that the worker is running and `llama-server` lists both GPUs.

Stop the foreground controller with Ctrl+C. Start with 131,072 tokens. To reproduce the full-context configuration, change `CTX` to `1048576` and restart only after the smaller configuration works and you have checked available memory.

```bash
CTX=131072
llama-server --host 127.0.0.1 --port 8080 \
  --api-key-file "${KEY_FILE:?set KEY_FILE}" \
  --model "${MODEL:?set MODEL}" --alias qwen4-35b-a3b \
  --rpc "${PEER:?set PEER}:50123" --device Vulkan0,RPC0 \
  --split-mode layer --tensor-split 1,1 --fit off -ngl 99 \
  --ctx-size "$CTX" --parallel 1 --flash-attn on --jinja \
  --reasoning off --no-context-shift --timeout 86400 --no-ui
```

Confirm the startup log shows the requested context per slot and allocations on both GPUs. If loading fails, lower `CTX`. The `--reasoning off` flag sets the default. The adapter turns reasoning on when Copilot asks for a level. This was tested with llama.cpp b13735.

In a second controller terminal, set `KEY_FILE` to the same path. From the repository root, install the dependency and start the [Qwen4 adapter](../scripts/qwen4-gateway.py) as the inference user:

```bash
sudo apt install python3-aiohttp
python3 scripts/qwen4-gateway.py "${KEY_FILE:?set KEY_FILE}"
```

The adapter listens on loopback port `8081` and forwards model discovery and streaming Chat Completions to port `8080`. It accepts only `qwen4-35b-a3b` for chat. It does not switch models. The `check-chat.py` test expects the `local-chat` alias, so use the Copilot checks below instead.

In a third controller terminal, confirm that both ports reject a request without the key:

```bash
for port in 8080 8081; do
  curl -s -o /dev/null -w "$port: %{http_code}\n" -H 'Content-Type: application/json' \
    -d '{}' "http://127.0.0.1:$port/v1/chat/completions"
done
```

Expect `401` from both.

On the computer running Copilot, open a separate tunnel to the adapter and leave it running:

```bash
ssh -N -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes -L 127.0.0.1:18089:127.0.0.1:8081 controller
```

#### Add the provider

1. Confirm the tunnel for your chosen configuration is running. `controller` is the [SSH alias](#set-up-ssh-aliases) for that machine.
2. Sign in to the GitHub Copilot app. Open **Settings > Model providers > Add provider**.
3. Choose an OpenAI-compatible endpoint. Use lowercase letters and hyphens for the provider's **Display name**. Copilot rejects uppercase letters in this field.
4. Enter the settings for your connection and select **Add provider**. If you're editing an existing provider, select **Save changes** instead.

| Setting | Direct | Qwen4 adapter |
|---|---|---|
| Display name | `strix-halo` | `strix-halo-qwen4` |
| Base URL | `http://127.0.0.1:18088/v1` | `http://127.0.0.1:18089/v1` |
| Wire API | `completions` | `completions` |
| Custom headers (JSON) | Leave blank | Leave blank |

Use the base URL ending in `/v1`. The `completions` setting tells Copilot to use Chat Completions. Do not append `/chat/completions` to the base URL.

The app labels **API key** as optional, but both configurations require the controller's service key. When editing a saved provider, leave **Replace key** blank to keep the existing key. Never paste a key into chat. On Windows, run this in PowerShell yourself to copy the key without displaying it, then clear the clipboard after saving:

```powershell
(ssh controller 'cat ~/.config/strix-halo/service.key').Trim() | Set-Clipboard
```

Both examples use the same server port on the controller. Run one configuration at a time.

![Edit provider example with display name strix-halo-qwen4, a local tunnel URL, Wire API set to completions and the saved key unchanged.](images/copilot-provider.svg)

#### Select the model and set its token limits

Under **Settings > Model providers**, find the provider you saved. Look for `local-chat` under `strix-halo` or `qwen4-35b-a3b` under `strix-halo-qwen4`. If the list is empty, use **Sync models** or select **+** to add the model manually.

![Example provider list with one model. Qwen4 35B is the picker label and qwen4-35b-a3b is the ID sent to the server.](images/copilot-model-list.svg)

1. Open the model to edit it. Its **Display name** is the label in the model picker. The lowercase restriction applies to the provider name.
2. If you use a label like `Qwen4 35B`, enter `qwen4-35b-a3b` in **Wire model (optional)**. If the display name already matches the ID from `/v1/models`, leave **Wire model** blank.
3. Set **Max prompt tokens** and **Max output tokens** on the model. Save the changes and start a new chat.

| Server context per request | Max prompt tokens | Max output tokens | When to use it |
|---:|---:|---:|---|
| 131,072 | `114688` | `16384` | Example for the server configuration above |
| 1,048,576 | `1000000` | `32768` | Qwen4 35B benchmark configuration, only with the full context enabled on the server |

The prompt includes chat history, instructions, tool definitions and tool results. Leave room for the reply. These are example values. The two limits together should fit within the server's per-request context.

In the [Qwen4 context test](../results/README.md#what-the-app-can-send), Copilot reported a 128,000-token prompt budget even though the server advertised 1,048,576. Saving explicit model limits raised the reported budget to 1,000,000. The app completed a 149,854-token recall request. The million-token recall test ran directly against the server.

![Edit model form for qwen4-35b-a3b with 114688 maximum prompt tokens and 16384 maximum output tokens. Low, High and Extra High are selected. None, Minimal, Medium and Max are not.](images/copilot-edit-model.svg)

#### Configure reasoning effort

For a direct llama.cpp connection, leave reasoning at the model default unless the server and chat template support per-request effort. For Qwen4, the included adapter turns Copilot's `reasoning_effort` into the settings the model's chat template expects.

1. Edit the model under **Model providers**. Under **Reasoning effort (optional)**, select only **Low**, **High** and **Extra High** for Qwen4. The adapter rejects **Minimal**, **Medium** and **Max**.
2. Save the model. In a new chat, select the model under `strix-halo-qwen4` instead of **Auto**. Choose **Low** in the effort picker for the first request.
3. Repeat the same prompt in a new chat at **High**. Check the adapter log for `low` and `high` on the corresponding requests. **Extra High** maps to `xhigh`. You can't confirm the setting from the reply's length or speed.

If no effort picker appears, check whether the model entry advertises reasoning levels. If the server rejects a supported level because thinking is disabled, check that the adapter enables `enable_thinking` for that request. The [reasoning results](../results/README.md#reasoning-effort) apply only to the Qwen4 template that was tested.

#### Verify the connection

Start a new chat, select the local model and send:

```text
Shipping costs 5 below 50 and 0 otherwise. For totals 49, 50, 51
return only a JSON array of the three shipping costs.
```

- Check that the model picker shows your local model, not **Auto**. As you send the message, watch for a new `processing task` line in the `llama-server` terminal. For Qwen4, the adapter terminal also shows the request. The reply should stream into the chat. A correct answer alone doesn't show which server sent it.
- Expect `[5, 0, 0]`, because shipping is free from 50. If the numbers are correct but the model adds prose, the connection worked and the format check failed.
- If Copilot reports a smaller prompt budget than expected, verify the saved limits on the selected model. If the server rejects the input, check its per-request context and the space reserved for output.

For a tool check, open this repository in a local Copilot session, select the same model and send:

```text
Read examples/controller.yaml and examples/worker.yaml using the file
tool. Return each filename and its configured address. Do not change files.
```

Check the tool history for both reads. Expect `192.0.2.1/30` for the controller and `192.0.2.2/30` for the worker. These are documentation addresses. If the answer is right but the model didn't read the files, the check failed.

| Symptom | Check |
|---|---|
| Connection refused | Keep the tunnel open. For Qwen4, confirm the adapter is listening on port `8081`. |
| HTTP 401 | Use the same key for the controller, adapter and provider. |
| HTTP 502 from the adapter | Confirm llama.cpp finished loading on controller port `8080`. |
| The model appears but chat fails | Match the ID to `--alias` and use Chat Completions. For Qwen4, check the effort level. |
| HTTP 400 from the adapter | Select `qwen4-35b-a3b` with Low, High or Extra High. The adapter rejects Medium. |
| A new chat seems stuck | Wait for the first reply. Copilot can send more than 50,000 tokens before your prompt, and the first reply took 64 seconds to start on the HP machines. With `--parallel 1`, a second chat waits for the first. |
| Replies stop partway through a session | Check whether the worker reached its time limit. Restart the worker, then the controller. |
| The model fails while loading | Check the log for a memory allocation error, then lower `--ctx-size`. |
| A long request fails after loading | Run `sudo journalctl -k` and look for a GPU timeout or reset. That is not an out-of-memory error. Retry with a shorter prompt. |
| No effort appears in the adapter log | Use port `18089`, not `18088`. A successful Low request logs `effort=low thinking=True` and `/v1/chat/completions status=200`. |

To return to the direct setup, close the Qwen4 tunnel and stop the adapter and controller with Ctrl+C. Restore the single-GPU model path, start the direct configuration and select its provider in a new chat. Keep the worker firewall policy in place while the worker is running.

[GitHub's provider setup instructions](https://docs.github.com/en/copilot/how-tos/github-copilot-app/add-llm-models)

#### Change the model

These steps use the direct connection. For Qwen4, follow [its own section](#qwen4-with-selectable-reasoning), which has a different start command and adapter.

1. Download the new weights to the controller and check their digest. In the controller shell, set `MODEL` to the full path of the GGUF file. If the model comes in several files, use the first one.
2. Stop `llama-server` with Ctrl+C. For a split model, check that the worker is still running and start it again if its time limit has passed.
3. Restart the server with `serve`. In a new shell, [define the function](RUNBOOK.md#define-the-server-function) and set `KEY_FILE` first.

   For Copilot, [check the context size](#direct-connection) before restarting. The default 32,768 tokens may not fit the prompt and tool definitions.

   On one GPU:

   ```bash
   serve --device Vulkan0
   ```

   On both GPUs:

   ```bash
   serve --rpc "${PEER:?set worker USB4 address}:50123" \
     --device Vulkan0,RPC0 --split-mode layer --tensor-split 1,1
   ```

4. Run `check-chat.py` again. In Copilot, set token limits that fit the server's context and start a new chat. The model ID is still `local-chat`.

If the controller runs as a service, put the new weights in `/srv/strix-halo`. Edit `--model`, `--alias` and any model-specific settings in `/etc/systemd/system/cluster-controller.service`, then run:

```bash
sudo systemctl daemon-reload
sudo systemctl restart cluster-controller
```

If you changed the alias, update the model ID in Copilot to match.

### Check recovery before enabling automatic startup

The commands you ran in a terminal won't come back after a reboot.

- To end the trial, [restore the single-GPU server](RUNBOOK.md#go-back-to-one-gpu).
- To keep the split, [configure permanent services](RUNBOOK.md#make-startup-repeatable) with the verified settings and firewall policy. Then start a new Copilot chat and look for a new `processing task` line in `sudo journalctl -fu cluster-controller`.

Reconnect the cable during a maintenance window, then reboot one node at a time. After each change, confirm a fresh Ethernet login and repeat the two-GPU check. If either fails, [recover the affected node](RUNBOOK.md#recover-from-a-failure) before restarting the other.

**Watch for**

- A node can show a link and an address but pass no traffic. Check that the router replies and that a new SSH login works.
- If only one node loses Ethernet, reach it over USB4 through the other. For the controller:

  ```bash
  ssh -J worker -o HostName=CONTROLLER_USB4_ADDRESS \
    -o HostKeyAlias=CONTROLLER_ETHERNET_ADDRESS controller
  ```

  Replace both placeholders. SSH uses the second one to check the host key you already verified.
