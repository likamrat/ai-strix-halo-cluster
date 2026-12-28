# Contributing

Corrections, hardware notes and benchmark results are all welcome. Failed runs help too, especially if you say where the setup stopped and how you got it working again.

**Contents**

- [Report a setup problem](#report-a-setup-problem)
- [Share a benchmark](#share-a-benchmark)
- [Submit a change](#submit-a-change)

## Report a setup problem

Open an issue with the step that failed, the expected behavior and the result. Include the workstation model, installed memory, operating system, kernel, runtime build and whether one or both nodes were involved. Use `controller` and `worker` in place of hostnames. For a possible security issue, follow the [private reporting guidance](SECURITY.md).

## Share a benchmark

Follow the [results format](results/README.md#publish-a-comparison). Use a new collection for a different machine or runtime. Keep the reference data intact. Save local drafts under `results/private/` and move only the reviewed collection to a new folder under `results/`.

Describe the task, the exact prompt and the rule for a correct answer, as in the [benchmark recipes](results/REPRODUCE.md). Link to the exact model weights, list the settings and identify the client, such as the GitHub Copilot app or a direct server request. Separate cold and warm runs. Say which machines the numbers came from. Include failed attempts and omit unknown measurements.

From the repository root, validate a draft in a Python virtual environment:

```bash
python3 -m venv .venv
.venv/bin/python -m pip install "jsonschema>=4.18,<5"
.venv/bin/python results/publish.py results/private/collection.json
```

If you change the charts, regenerate them locally with `.venv/bin/python results/publish.py results/reference.json --out results/preview` and compare them with the existing charts. Check units, legend labels and readability at README width.

## Submit a change

Use role names and documentation addresses in examples. Describe the settings that produced a result instead of referring to a particular chat or the state of a live machine. Avoid em dashes. Use common acronyms such as SSH, GPU and MTU without spelling them out. Refer to a section by its name, not a step number, so prompts and links survive edits. Keep the starter prompt identical in `README.md` and `docs/INSTALL.md`. Draw app illustrations with example values and never include a real screenshot. Give each table of contents entry one link. In prose, keep links together only when readers need them for the same action.

1. Create a branch for one change. Keep setup instructions reversible. Say which steps require administrator access and how to confirm recovery.
2. Run the checks relevant to the change. For shell edits, run `bash -n scripts/preflight.sh`. For service files, run `systemd-analyze verify` on Ubuntu. For Python edits, run `python3 -m py_compile scripts/*.py results/publish.py`. Passing these checks doesn't mean the setup works on real hardware, so say what you ran.
3. Review `git diff --cached` and the files listed by `git status --short` before committing. Remove real addresses, device identifiers, credentials, private prompts, raw logs and model files. Ignore rules don't protect files already tracked by Git.
4. Open a pull request with the reason for the change and what you verified. Distinguish simulated checks from hardware runs. Link to upstream projects and keep their license notices intact.

Submit only work you have the right to share under the [MIT License](LICENSE).
