# Ask an agent to help build the cluster

Copy one block at a time. Use `controller` and `worker` as local aliases for machines you own or administer. Give the agent access only to the stage you're working on. If it can't inspect a machine, ask for commands you can run yourself and return a redacted summary. Never paste credentials or private keys into a prompt.

**Contents**

- [Identify the hardware](#identify-the-hardware)
- [Protect Ethernet access](#protect-ethernet-access)
- [Bring up the USB4 cable](#bring-up-the-usb4-cable)
- [Measure the direct link](#measure-the-direct-link)
- [Establish the single-node baseline](#establish-the-single-node-baseline)
- [Prove the worker contributed](#prove-the-worker-contributed)
- [Connect the GitHub Copilot app](#connect-the-github-copilot-app)
- [Compare models on the same task](#compare-models-on-the-same-task)
- [Recover after a disconnect or reboot](#recover-after-a-disconnect-or-reboot)

## Identify the hardware

```text
Check two Ubuntu machines for a split language model. Use read-only checks
on the designated controller and worker. Provide a physical checklist for
power, cooling, Ethernet, console access, USB4 ports and cable rating.
List what the operator needs to confirm at each console.

Compare installed memory, Linux-visible memory, graphics reservation,
free space on the model filesystem, drive health, kernel and Vulkan devices
as the intended non-root user. Flag software rendering and overlapping memory
figures. Record any inference software already installed, running or listening.
Separate measured values from estimates. Return a table by role,
omit identifiers and list anything you couldn't verify. Don't install
packages, change firmware, resize disks or reboot.
```

## Protect Ethernet access

```text
Plan management access for the controller and worker. Make no changes. Show
how to verify host keys against the consoles, test a new SSH connection
to each host and confirm Ethernet owns the default route. Keep working
addresses if possible. For stable addresses, compare router reservations
with static addresses and identify what the router owner must confirm.

Draft a one-node-at-a-time plan with a local, boot-persistent rollback,
a rehearsal away from the live machines, a deadline and explicit conditions
for cancellation. Include recovery steps if SSH never returns. Stop if the
peer or console is unavailable. Don't weaken login checks or grant permanent
administrator rights. Return the plan using role names only.
```

## Bring up the USB4 cable

```text
Add a private USB4 link without changing Ethernet. Read docs/RUNBOOK.md
and the two network profiles in examples/. Identify the new interface and
driver on each machine by comparing the cable-out and cable-in inventories.
Check the existing network manager and overlap with all local and tunnel
routes.

Stage a proposed overlay outside the live network directory for one node
only. Use a private /30, MTU 1500 and no default route or forwarding.
Compare generated Ethernet settings and service-account readability in
isolation. Show the change and rollback before asking for approval.

Do not install, reload or reboot without explicit approval for this node
and a tested local rollback already armed. After an approved change, require
a different boot ID, fresh Ethernet login, unchanged default route and the
expected local link address. Check peer traffic once both ends are configured.
Stop on failure and leave rollback armed. Wait for separate approval before
touching the other node. Keep private values out of the shared report.
```

## Measure the direct link

```text
Measure throughput between the two USB4 interfaces. Verify
the peer route and source at both ends, then check non-fragmenting pings
at the configured MTU. Don't change routes or firewall rules. Stop if test
traffic could leave over Ethernet or the listener wouldn't be restricted
to the intended peer and interface.

After approval for a bounded test, use a fresh one-shot iperf3 listener
bound to the worker's USB4 address for each run. Measure one stream for
15 seconds in each direction, then four streams for 60 seconds forward.
Report receiver rates, retransmissions and interface error deltas by role.
Separate the negotiated link rate from measured throughput. Save the result
for later comparison. The figures in this repository are for reference only.
Don't guess why a result is slow. Test one possible cause at a time. Verify
the test listener exited. Don't add traffic from both ends of the same cable.
```

## Establish the single-node baseline

```text
Choose a chat model that fits the controller alone. Show the memory
and disk budget including cache, context, staging and operating-system room.
Label estimates. Check the model license, trusted source, digest and runtime
flags before requesting approval for any download or installation.

Propose a non-root, loopback-only llama.cpp server with Vulkan, one slot
and a private credential file. Never print or request the secret. If a
server is already running, check it first and don't replace it. After approval, verify unauthorized
requests are rejected with scripts/check-chat.py. It asks for the shipping
cost at 49, 50 and 51 and expects [5, 0, 0]. Repeat it through the SSH
tunnel. Report the exact answer, GPU placement, input and cached tokens,
time to first content if streamed, and generation rate if available.
Separate cold and warm runs. Save the restore command without embedding
local paths or credentials in the report.
```

## Prove the worker contributed

```text
Compare the working single-GPU baseline with a temporary layer split.
Keep the same weights, context, slot count, prompt and sampling settings.
Check that the builds match, both GPUs are visible and the worker port
is restricted to the controller on USB4. If any check fails, stop.

Show the proposed commands and rollback. Ask whether to keep the split
afterwards and record what is running now. Wait for approval before interrupting
the baseline or opening a listener. Use a time-limited worker and keep the
client server on loopback. After loading, record buffers per GPU, establish
idle link traffic and observe both GPUs during a fresh request. Count USB4
bytes at one end only. Report reachability, answer correctness and evidence
of remote work separately. Mark missing evidence as unknown.

If I approved keeping the split, leave it running and say when the worker
will stop. Otherwise stop the split controller, then the worker, confirm
the listener closed and restore what was running before. Repeat the request
if a server is running. Compare the results without claiming a general
speedup.
```

## Connect the GitHub Copilot app

```text
Connect the GitHub Copilot app to the running model. Read the Copilot
section of docs/INSTALL.md. Identify the loaded model, its exact ID, the
server's context per request and whether it uses one GPU or two. Confirm
that I want to keep that setup. Say whether I need the direct connection
or the Qwen4 adapter, and why.

Check the tunnel without printing the key. Give me the provider settings,
prompt limit, output limit and supported reasoning levels to enter myself.
The two limits together must fit the server's context.

After I save them, start a new chat with the local model selected. Confirm
that its request appears in the server or adapter log, the reply streams
and a file read works. If the server restarts with different settings,
check again.
For Qwen4, confirm the reasoning level in the adapter log. Report what
passed, what failed and what you could not check.
```

## Compare models on the same task

```text
Use results/reference.json and results/schema.json to compare models on
this cluster. Read results/REPRODUCE.md for the prompts and pass rules.
The numbers come from one pair of machines, so don't present them as what
other hardware will do. Work from recorded measurements only. Don't start
a benchmark or download a model. Start with the task, the expected answer and the rule
for a pass. For example, did the model return all three codes in order,
without a lookup tool, and how long did the user wait?

Compare the same input and tool rules within each test harness. Separate
GitHub Copilot app turns from direct server requests. Flag differences in
quantization, context scaling, hardware layout, cache state or retry policy.
If the runs aren't comparable, explain the difference instead of ranking
them. Don't combine coding, retrieval and speech into one score.

Link the first mention of each model to the Hugging Face page for the
weights used in that run. Use the recorded revision and quantization if
available. If only the base model is known, label it as such. Never guess
which file was tested.

For each task, show model, outcome, elapsed time and sample count first.
Include time to first output, peak input per call, total input, cached and
uncached input, generated tokens, prompt and generation rates when measured.
Keep failed attempts visible. Never treat a missing value as zero or a
timeout as a completed answer.

Draft a GitHub Markdown comparison locally. Use zero-based horizontal bars
for time to a correct answer, columns for scores with the same denominator,
and lines only for an ordered series such as increasing input lengths
under the same settings. Leave gaps where measurements are missing.
Label input processing and output generation separately. Use tok/s for
tokens per second and seconds for elapsed time. For multiple series, give
each one a distinct color and a matching line or fill sample in the legend.
Use spacing instead of dot dividers. Include alt text and keep the exact
table beside each chart. Explain the tradeoff for someone choosing a model
for that task. Don't publish anything or include private prompts or logs.
```

## Recover after a disconnect or reboot

```text
Diagnose a two-node inference setup that stopped answering. Start read-only.
Identify the last working stage: management access, USB4 route, worker,
controller, authenticated generation or client. Report which checks
passed and what you couldn't inspect. Keep logs and identifiers private.

Propose the smallest reversible fix. Don't restart services, cycle Ethernet,
unplug a cable, reboot or cancel a rollback without approval. Preserve
the healthy peer. If the worker is unavailable, explain whether the tested
single-node profile can run instead. Don't treat a floating address or a
model list as proof that generation recovered.

After an approved repair, require fresh management access and a correct
answer with evidence from both GPUs and USB4 before declaring the split
restored. Show how to rehearse a reconnect and sequential reboots in a
maintenance window, with a stop condition after each event.
```

[Back to the runbook](RUNBOOK.md)
