---
name: coding-loop
description: Use when the user explicitly requests a bounded coding loop that edits a selected local checkout and verifies the change with an approved check command.
---

# Coding loop

Agree on the change, acceptance criteria, and exact checkout. Use a disposable customer-owned checkout with any valuable uncommitted work saved. Choose a check that can fail for the requested regression and passes for the desired behavior. A trusted check outside the checkout can protect the acceptance criteria from incidental changes to tests. Review the exact editor and check argument lists and the workspace with the customer before enabling them. Approve the task and check logs for disclosure to the editor, including any remote processing it performs. Choose a check that keeps credentials out of its logs.

## Run

Activate the signed method in the customer harness. Use Python 3.12 on macOS or Linux, an absolute canonical workspace path, and trusted CLI commands given as JSON argument arrays starting with absolute executable paths. The editor adapter should read one UTF-8 JSON request from stdin, make scoped changes in its current directory, and exit. Configure fresh sessions and restrict the adapter to the authorized checkout. The check receives EOF on stdin, runs in the same directory, and reports through its exit status and logs. Authorizing the check permits it to execute the modified code as part of verification. Both programs run with your account's process privileges. The runner gives each call a fresh temporary home and a minimal environment. Any additional provider configuration is the customer's choice in the adapter.

```sh
fili-helper skill-run coding-loop \
  --allow-workspace /absolute/path/disposable-checkout \
  --allow-editor '["/absolute/path/edit-adapter"]' \
  --allow-check '["/absolute/path/test-runner","tests/test_feature.py"]' \
  --attempts 3 < task.txt
```

Provide the task and intended acceptance behavior in up to 32 KiB of UTF-8 input. The runner records a baseline check, then runs the editor and rechecks. Even a passing baseline leaves the requested edit pending for the first editor call. Each subsequent editor request carries the latest bounded check output as diagnostic data. The check and editor commands stay fixed. The loop stops after the first passing post-edit check or the attempt limit. Timeouts, oversized output, and editor failures halt the run. `--timeout` controls the deadline per call.

## Review

Inspect the resulting diff for scope, correctness, and unintended edits. Report the check run, what passed, and any acceptance criteria that remain unverified. After a failed run, review the remaining workspace changes before deciding to retry. Use separate customer authorization for commits, pushes, and deployment. If local execution is unavailable, give the customer the proposed edit and verification approach.
