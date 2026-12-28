# Cluster runbook

If you're setting up a new cluster, start with the [installation guide](INSTALL.md). It links here for network rollback, server commands and recovery.

Manage both machines from a computer with OpenSSH.

- Node 1 runs [llama-server](https://github.com/ggml-org/llama.cpp/tree/master/tools/server) and answers chat requests.
- Node 2 runs the [RPC server](https://github.com/ggml-org/llama.cpp/tree/master/tools/rpc) for its share of the model.

These examples assume Ubuntu with [Netplan](https://netplan.readthedocs.io/en/stable/netplan-yaml/) and `systemd-networkd`, a trusted operator at each console, and Bash on the nodes. If NetworkManager owns the interfaces, keep it in charge and translate the link settings before proceeding. Don't change a machine's network manager to follow an example.

**Contents**

- [Check both machines](#check-both-machines)
- [Keep a way back](#keep-a-way-back)
- [Example rollback for a new overlay](#example-rollback-for-a-new-overlay)
- [Connect the USB4 link](#connect-the-usb4-link)
- [Measure the cable](#measure-the-cable)
- [Start with one GPU](#start-with-one-gpu)
- [Define the server function](#define-the-server-function)
- [Send a checkable request](#send-a-checkable-request)
- [Split the model](#split-the-model)
- [Prove the split](#prove-the-split)
- [Go back to one GPU](#go-back-to-one-gpu)
- [Compare models for your workload](#compare-models-for-your-workload)
- [Recover from a failure](#recover-from-a-failure)
- [Make startup repeatable](#make-startup-repeatable)

## Check both machines

Connect Ethernet to both nodes first. Leave the USB4 cable out. Label the ports and confirm you can log in locally if the network disappears. At each console, compare the SSH host key fingerprint with the one your client sees before accepting it. Keep the mapping private. Stop on a mismatch.

From the repository root, run the [read-only inventory](../scripts/preflight.sh) as the account that will run inference. The remaining commands display local details. Don't publish their output.

```bash
bash scripts/preflight.sh
lsblk -o TYPE,SIZE,FSTYPE,MOUNTPOINTS
df -h /
ip -br link
ip -4 route show table all
systemctl --failed --no-pager
```

On Ubuntu, `vulkan-tools` supplies `vulkaninfo` and `mesa-vulkan-drivers` supplies the Radeon driver. If a command is missing, review the package changes before installing it. Check drive health and temperatures with the vendor's tools or `smartctl` and `sensors`. Resolve storage errors, unexpected sleep and failed network units before testing under load.

Look for a hardware Radeon device under the inference account. A software renderer alone won't do. Check access to the render device if it works only as an administrator. Grant the account only the required device access and start a fresh session. Don't run inference as root.

> [!NOTE]
> Each HP Z2 Mini G1a had 64 GiB installed, about 45 GiB visible to Linux and 16 GiB reserved for graphics. Check your own firmware settings before you size a model.

The GPU can also use shared system memory. Adding every Vulkan heap to Linux's free memory counts some of it twice. Check space on the filesystem that will hold the model, including any staging copy. Unallocated disk space won't help a full filesystem.

## Keep a way back

Keep the working Ethernet configuration. If stable addresses are necessary, prefer router reservations through DHCP. Before assigning a static address, confirm the router excludes it from the pool and check for conflicts. A silent ping doesn't prove an address is free.

1. Make sure both nodes answer **new** SSH connections through Ethernet. Record each default route and the value of `cat /proc/sys/kernel/random/boot_id` locally. Keep the console available.
2. On the node you're changing, back up the working network files with permissions intact. Prepare a local rollback that survives a reboot. Test it on a disposable system before changing a remote machine. A client-side timeout can't bring a disconnected node back.
3. Stage a new, separate USB4 file. Compare the generated Ethernet configuration with the working one in an isolated test environment. Run `umask 022` first, then check that `systemd-network` can read the generated `.network` files. Stop if Ethernet settings or permissions change.
4. Arm and verify the rollback before installing the new file. Reboot only this node, with the peer still reachable. Don't reload all live interfaces. Check the new boot ID, fresh SSH login, Ethernet default route, and local USB4 configuration. Check the peer over USB4 too if its address is already configured.
5. Cancel the rollback only after those checks pass. Repeat on the peer. If a check fails, leave recovery armed and stop. Don't reboot the healthy node.

### Example rollback for a new overlay

This example applies **only** if `/etc/netplan/90-inference-link.yaml` does not exist and adding it is the only network change. Use unused unit names and check that the `.withdrawn` destination is also absent. An administrator should review and install both units under `/etc/systemd/system` on the target node. The timer can reboot that node without an active SSH session. Drain work first.

`inference-link-revert.service`:

```ini
[Unit]
Description=Withdraw an unconfirmed USB4 overlay
ConditionPathExists=/etc/netplan/90-inference-link.yaml

[Service]
Type=oneshot
ExecStart=/usr/bin/mv /etc/netplan/90-inference-link.yaml /etc/netplan/90-inference-link.yaml.withdrawn
ExecStart=/usr/bin/systemctl --no-block reboot
```

`inference-link-revert.timer`:

```ini
[Unit]
Description=Allow ten minutes to confirm the USB4 link

[Timer]
OnActiveSec=10min
AccuracySec=1s
Unit=inference-link-revert.service

[Install]
WantedBy=timers.target
```

Have the administrator reload the unit definitions, then run `systemctl enable --now inference-link-revert.timer`. Verify `systemctl is-enabled inference-link-revert.timer` and `systemctl list-timers inference-link-revert.timer` show an enabled timer with a future trigger. Check this again after boot. Each activation starts its own ten-minute window. If the timer already fired, don't install the overlay.

On success, the administrator runs `systemctl disable --now inference-link-revert.timer` and confirms it's inactive and disabled. After a rollback, confirm Ethernet access and disable the timer before another attempt. The file move prevents repeated reboots. This procedure can't fix a failed boot, damaged Ethernet configuration or physical link failure.

## Connect the USB4 link

Use USB4 ports on both machines and a cable rated for the data rate you want. A USB-C connector alone tells you little about the cable. Connect the nodes directly, without a dock. Compare `ip -br link` with the earlier inventory. On each node, check the new interface with `ethtool -i` followed by its name. Expect the `thunderbolt-net` driver. If no interface appears, check [Linux USB4 support and device authorization](https://docs.kernel.org/admin-guide/thunderbolt.html). Approve only the intended peer.

Edit the matching file for each host **outside** the active Netplan directory:

- [Controller overlay](../examples/controller.yaml)
- [Worker overlay](../examples/worker.yaml)

Replace `usb4lab0` with the verified local interface and the documentation addresses `192.0.2.1/30` and `192.0.2.2/30` with the two usable addresses of an unused private `/30`. Check routes on both machines, including VPNs and containers. Give USB4 no gateway, name servers, forwarding or bridge.

Follow [the guarded procedure](#keep-a-way-back) to install each adapted overlay as `90-inference-link.yaml`, owned by root with mode `0600`. Begin with an MTU of 1500. The link is optional at boot so a missing cable shouldn't hold up Ethernet.

Set `LINK`, `LOCAL` and `PEER` in each node's shell to the local USB4 interface, its address and the other node's address. Use addresses without the prefix length. Swap `LOCAL` and `PEER` on the opposite node.

```bash
ip -4 addr show dev "${LINK:?set LINK}"
ip -4 route show default
ip -4 route get "${PEER:?set PEER}" from "${LOCAL:?set LOCAL}"
ping -I "$LINK" -M do -s 1472 -c 5 -W 2 "$PEER"
ip -s link show dev "$LINK"
```

The default must still use Ethernet. The peer route must use the USB4 device and the expected local address. If either is wrong, stop. To try MTU 9000, repeat the guarded change on each end with a rollback that restores the previous file. Once both ends agree, repeat the no-fragment ping with `-s 8972`. Restore 1500 on both if large packets fail.

### Measure the cable

Use [iperf3](https://software.es.net/iperf/invoking.html) on a trusted, isolated link. First load the [worker port rule](INSTALL.md#restrict-the-worker-ports) so only the controller can reach the test port. Run this one-test listener on the worker:

```bash
timeout 90s iperf3 -s -1 -B "${LOCAL:?set worker USB4 address}"
```

On the controller, run the first command. Restart the worker listener before the second:

```bash
iperf3 -c "${PEER:?set worker USB4 address}" -B "${LOCAL:?set controller USB4 address}" -t 15 -O 2
iperf3 -c "$PEER" -B "$LOCAL" -t 15 -O 2 -R
```

Record each receiver's rate and the sender's retransmissions. Compare interface error counts before and after. To check sustained load, repeat with `-P 4 -t 60` in place of `-t 15`. Confirm the listener exited before removing only the temporary test rule. Save the results. Run the test again after you change the cable, port, MTU or kernel, and look into it if the speed drops. You can compare with [the results from the HP machines](../results/README.md#usb4-measurements), but yours don't have to match.

## Start with one GPU

Use matching, trusted llama.cpp builds with Vulkan and RPC support. Check the build identifiers and inspect `llama-server --help` and `ggml-rpc-server --help` on their respective hosts. Some builds call the worker `rpc-server`. Confirm device names with `llama-server --list-devices` on both nodes. The examples use the names from llama.cpp b13735. Stop if the flags or devices differ.

Choose a chat model that fits on the controller. Check the license, publisher, quantization and file digest before loading it. To repeat the published comparison:

- [One GPU versus two GPUs](../results/README.md#one-gpu-versus-two)
- [Qwen3-Coder 30B A3B Instruct](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF)
- [Exact Q4_K_M file on Hugging Face](https://huggingface.co/unsloth/Qwen3-Coder-30B-A3B-Instruct-GGUF/blob/b17cb02dd882d5b6ab62fc777ad2995f19668350/Qwen3-Coder-30B-A3B-Instruct-Q4_K_M.gguf)

Keep the weights on the controller. Set `MODEL` to the local GGUF file path and `KEY_FILE` to a private, owner-readable file containing one strong service key provisioned outside the repository. Don't put the key in a command, prompt or shell variable.

### Define the server function

On the controller, use this Bash function in a dedicated terminal. Keep it open for the one-GPU and split tests:

```bash
serve() {
  llama-server --host 127.0.0.1 --port 8080 \
    --api-key-file "${KEY_FILE:?set private key file path}" \
    --model "${MODEL:?set model file path}" --alias local-chat \
    --ctx-size 32768 --parallel 1 -ngl 99 --flash-attn on \
    --jinja --no-ui "$@"
}
serve --device Vulkan0
```

Check the startup report for layers on the intended GPU. If memory is tight, reduce the context size or choose smaller weights. Keep that choice fixed for the comparison.

For a remote client, use an SSH alias named `controller` that already points to the verified Ethernet host. Run this on the client and leave it open:

```bash
ssh -N -o ExitOnForwardFailure=yes -o StrictHostKeyChecking=yes \
  -L 127.0.0.1:18088:127.0.0.1:8080 controller
```

Point the client at `http://127.0.0.1:18088/v1` with model `local-chat`. For the [GitHub Copilot app](https://docs.github.com/en/copilot/how-tos/github-copilot-app/add-llm-models), choose an OpenAI-compatible provider. Use the client's secure credential store. Don't open the model port on Ethernet. Confirm a request without authorization to `/v1/chat/completions` is rejected. A successful health check or model list only proves the server answered.

### Send a checkable request

This quick check asks for the shipping cost at three order totals. Orders of 50 or more ship free, so there is one correct answer.

From another terminal on the controller, set `KEY_FILE` to the same **path**. Run the [Python 3 check](../scripts/check-chat.py) from the repository root. It uses the standard library and stays on loopback. It first checks that the server rejects an unauthenticated chat request, then checks the answer with authentication.

```bash
python3 scripts/check-chat.py "${KEY_FILE:?set private key file path}"
```

Repeat the prompt through the client: "Shipping costs 5 below 50 and 0 otherwise. For totals 49, 50, 51 return only a JSON array of the three shipping costs." Expect `[5, 0, 0]`. Check that the controller received it. Record the server's input, cached and generated token counts and timing. If the answer is malformed, the check failed even though the model finished. For the longer test behind the one-GPU and two-GPU speeds, use the [pricing function recipe](../results/REPRODUCE.md#fix-a-pricing-function-with-a-tool).

## Split the model

Use only two hosts you trust. Treat the RPC protocol as unauthenticated and unencrypted. Never expose it to a shared network. On the worker, have an administrator restrict inbound traffic to the chosen port **before** starting the process. The [worker port rule](INSTALL.md#restrict-the-worker-ports) requires the USB4 interface, the controller's exact source address and the worker's exact destination address together. Drop other traffic to that port, including IPv6. Verify the active policy. If you can't enforce the restriction, keep the single-node setup.

Start a bounded trial as the unprivileged worker account:

```bash
timeout 20m ggml-rpc-server --host "${LOCAL:?set worker USB4 address}" \
  --port 50123 --device Vulkan0
```

Use `ss -lnt` on the worker to confirm the process listens only on its USB4 address. On the controller, confirm the peer route again. Run `llama-server --rpc "${PEER:?set worker USB4 address}:50123" --list-devices` and check that it lists the local and remote GPUs. If either is absent, stop here.

Wait for the single-node request to finish. Stop the foreground server with Ctrl+C. In that same controller shell, run:

```bash
serve --rpc "${PEER:?set worker USB4 address}:50123" \
  --device Vulkan0,RPC0 --split-mode layer --tensor-split 1,1
```

The ratio requests a roughly equal split. The runtime assigns whole layers, so the buffer sizes can differ. Leave time to finish the check before the worker timeout. Don't replace an existing service for this trial.

## Prove the split

1. Check startup output for nonzero model buffers on both the local Vulkan device and the remote RPC device. Confirm the worker selected the intended GPU.
2. Wait for loading to finish. On the controller, use `ss -nt` to confirm the connection uses both USB4 addresses. Take a quiet reading with `ip -s link show dev "$LINK"`. Stop other traffic on that link.
3. Watch both GPUs with a local monitor such as [amdtop](https://github.com/lhl/amdtop).
4. Send the [same request](#send-a-checkable-request) and record the controller's receive and transmit counters again. Add the two deltas on **one** end. Counting both ends doubles the same transfer.
5. Require a completed answer, correct result, both allocations and activity during the request. If a short reply ends between samples, repeat with a longer synthetic prompt. Mark participation unconfirmed if the evidence is missing.

To keep the split for this session, leave both programs running until the worker reaches its time limit.

### Go back to one GPU

Stop the split controller first, then the worker. Verify the worker listener is gone before removing the trial firewall rule. Run `serve --device Vulkan0` again and repeat the request. The direct link should stay at its idle traffic level.

## Compare models for your workload

Pick a task with a checkable answer. For example, put three codes near the beginning, middle and end of a synthetic document. Ask each model to return the codes in order. Keep the document, tool permissions, hardware layout and cache conditions fixed. Record each attempt, including retries.

| What you want to know | Compare | Watch for |
| --- | --- | --- |
| Can it find all three codes? | Exact matches out of three at each input length | A timeout produced no answer. A lookup tool changes the task. |
| How long does a GitHub Copilot app turn take? | Full turn time for correct answers, including tools | A warm cache can cut the wait even when output speed barely changes. |
| Can it handle a bigger document? | Largest verified input in one request, with no truncation and a correct answer | A total across calls can include the same text many times. |

- [Read the cluster results](../results/README.md)
- [Ask a coding agent to compare the recorded runs](PROMPTS.md#compare-models-on-the-same-task)
- [Publish a new comparison](../results/README.md#publish-a-comparison)

## Recover from a failure

| Symptom | What to do |
| --- | --- |
| SSH stops working after a network change. | Use the console or the armed rollback. If the host fell back to DHCP, check the lease and host key before reconnecting. Check that the network service can read the generated files. Retry one host at a time. |
| Ethernet has an address, but missed frames increase and the gateway stops replying. | Check gateway and peer reachability. Confirm console access before restarting the affected interface. A single missed ping is not enough to justify an automatic reset. |
| The floating address responds, but the model stops generating when the worker goes offline. | Restore the direct link, start the worker, then reconnect the controller and repeat a real request. If the worker can't recover, go back to the single-node setup if the model fits. |
| The controller GPU resets during a long request. | Mark the request failed. Check driver errors and memory pressure, then retry a short request before increasing context. The driver may recover, but the answer is lost. |

### Make startup repeatable

The timed trial stops after 20 minutes. To keep the split running, adapt these examples:

- [Worker service](../examples/cluster-worker.service)
- [Controller service for Qwen4](../examples/cluster-controller.service)

They're based on services that ran on the HP machines, with generic names and paths. These edited versions haven't been tested on hardware, so try them before you rely on them. Each service accepts traffic only from the addresses it lists, waits for the USB4 route and restarts after a failure.

1. Stop the trial controller and worker. On both nodes, install the programs where a service account can read them:

   ```bash
   sudo install -d /opt/llama.cpp
   sudo cp -R --preserve=mode,links "$HOME/llama.cpp/build/bin/." /opt/llama.cpp/
   ```

2. On the controller, install the key and move both model files:

   ```bash
   sudo install -D -m 600 "$KEY_FILE" /etc/strix-halo/service.key
   sudo install -d /srv/strix-halo
   sudo mv "$HOME"/models/Qwen4-35B-A3B-UD-Q4_K_M-*.gguf /srv/strix-halo/
   sudo chown root:root /srv/strix-halo/*.gguf
   sudo chmod 644 /srv/strix-halo/*.gguf
   ```

3. In your copy of each service, replace `usb4lab0`, `192.0.2.1` and `192.0.2.2`. Install the worker first, then the controller. Set `UNIT` to `cluster-worker` or `cluster-controller`:

   ```bash
   sudo install -m 644 "$UNIT.service" /etc/systemd/system/
   echo "ACTION==\"add\", SUBSYSTEM==\"net\", KERNEL==\"${LINK:?set LINK}\", TAG+=\"systemd\", ENV{SYSTEMD_WANTS}+=\"$UNIT.service\"" |
     sudo tee /etc/udev/rules.d/90-strix-halo.rules
   sudo udevadm control --reload-rules
   sudo systemctl daemon-reload
   sudo systemctl enable --now "$UNIT"
   systemctl status "$UNIT" --no-pager
   ```

   The device rule starts the service again when the cable returns. `Restart=always` alone does not.

The [Qwen4 adapter](../scripts/qwen4-gateway.py) still runs in the foreground. Start it again after a controller reboot.

During a maintenance window, test a cable reconnect, then one reboot at a time with local recovery armed. Expect an in-flight request to fail. After each event, open fresh Ethernet sessions and repeat the full split check before touching the other machine. If you add a floating address, reserve it outside the DHCP pool, avoid taking it back mid-request and test the client through each owner. Both owners still need the same controller and worker.

For larger contexts, count the input the server processed, check for truncation and reserve room for output. Test retrieval with known values near the beginning, middle and end. Run the same check from your application: it may impose a smaller limit or add its own context. A request that works directly can still be too big for the app.

[Back to getting started](../README.md#getting-started)
