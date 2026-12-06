# Setup and validation tools

Run the commands from the kit checkout. The repository tools take an explicit GitHub target, even when the current directory belongs to another repository. The workflow tests read the templates inside the kit. Point a test at a deployment copy explicitly when checking an adaptation.

## Repository settings

The repository-settings scripts use Python 3.11 or later and the GitHub CLI (`gh`) on the invoking machine. They need network access and an authenticated administrator account for the target repository so the audit can read ruleset bypass lists. Both scripts use the Python standard library.

| Command | Reads or changes |
| --- | --- |
| `python3 tools/repo_settings.py preview --repo OWNER/REPO --reviewer LOGIN` | Reads settings and prints the proposed operations, any signer checksum change and the plan ID. Sends no changes. |
| `python3 tools/repo_settings.py apply --repo OWNER/REPO --reviewer LOGIN --approved-plan ID` | Recomputes the plan. If its ID matches the reviewed preview, applies those operations in order and audits the repository. A mismatch stops before any write. The audit also runs when no changes are needed. |
| `python3 tools/check_repo.py --repo OWNER/REPO` | Reads environment policies, active rulesets (including inherited rules), bypass lists, and signer files and checksum. Prints each failed control. |

### Settings inputs

| Input | Contract |
| --- | --- |
| `--repo OWNER/REPO` | Required for preview, apply and audit. The target is never inferred from Git. |
| `--reviewer LOGIN` | Required at least once for preview and apply. Repeat for individual GitHub users. This list replaces the configured `pypi` reviewers. Team names are not accepted. |
| `--prevent-self-review` | Sets `pypi` self-review prevention to true. Omission sets it to false. Enable it when another reviewer can approve. |
| `--approved-plan ID` | Required for apply and rejected for preview. The ID is the SHA-256 of the repository name and proposed operations printed by preview. |

The tool reads the default branch and hashes its committed public signer files, `.github/release-signers` and/or `.github/release-signers.asc`. At least one must exist. Other names beginning with `release-signers` are rejected. A local edit cannot supply this checksum.

The preview shows what would change in these GitHub settings:

* **Settings → Environments.** Each of `testpypi` and `pypi` gets a single deployment policy allowing tags matching `v*`. Apply deletes conflicting policies. The `pypi` environment also gets required reviewers and disables administrator bypass.
* **Settings → Rules → Rulesets.** The tool manages the tag rulesets named `release tags: creation` and `release tags: immutable`. A new creation ruleset allows the repository admin role to create `v*` tags. When updating that ruleset, the tool preserves supported team or admin bypass entries. An empty, unreadable or unsupported creation bypass list needs manual review. The second ruleset blocks updates, deletions and force pushes without a bypass.
* **Settings → Secrets and variables → Actions → Variables.** The tool sets `RELEASE_SIGNERS_SHA256` to one checksum line per public signer file on the default branch. The line includes the path.

The administrator sets default-branch protection separately. The audit checks whether GitHub reports any effective ruleset rules for the default branch. Inspect the rules yourself to make sure that they enforce your review policy. The audit checks that `pypi` has required reviewers and that administrator bypass is disabled. It does not compare the reviewer identities with an intended list or check self-review prevention. An audit also leaves trusted publishers, TestPyPI project ownership, local workflows and release execution unchecked. The final `NOT RUN` line lists the service and workflow checks left out.

| Exit | Meaning |
| --- | --- |
| 0 | The requested preview, apply or audit completed. A preview can show outstanding changes and still succeed. |
| 1 | The audit completed and printed one or more `FAIL` findings. |
| 2 | Invalid input, missing access, a failed prerequisite or command error. Apply also returns 2 if its final audit reports a failed control. |

Apply can stop after some writes have succeeded. Read the current state with `check_repo.py`, then preview the outstanding changes before deciding whether to retry. For settings that need a browser or a separate service, see [Install the pipeline](../tutorials/install.md).

## Test-only workflow helpers

These tools exercise or transform workflow copies. They do not configure repository settings or establish that a release works on GitHub, TestPyPI or PyPI. The testing guide distinguishes [local checks and hosted validation](../how-to/test.md).

Use a Linux shell with Python 3.11+, PyYAML, Bash, Git, GNU coreutils, `patch` and `jq`. The quick suite’s environment-check cases require `jq`. Individual recipes can also need `curl` or other commands named in their `run:` block. The quick check uses each linter it finds on `PATH`. `miniindex.py` and `expand_anchors.py` use only the Python standard library. The other helpers in this section also require PyYAML.

| Invocation | Inputs, outputs and limits |
| --- | --- |
| `python3 tools/quick_checks.py [--require-linters]` | Checks the kit's own templates. Parses all three workflows, runs tests discovered under `tests/`, then runs available copies of actionlint and offline zizmor. Actionlint checks both the templates with the `$/` exception and an expanded temporary deployment copy without it. Missing linters print `SKIP` by default. The option makes a missing linter an error. It has no argument for an installed workflow directory. A failed subprocess gives a nonzero exit. |
| `python3 tools/runstep.py WORKFLOW JOB STEP [KEY=VALUE ...]` | Runs one shell step matched uniquely by name or ID. Inherited environment, workflow/job/step environment, prior `GITHUB_ENV` entries, then command-line overrides supply its values. Supply literal values for unresolved expressions. Runs Bash in `WORKDIR` (default current directory) and returns its exit status. |
| `python3 tools/check_release_drafts.py [WORKFLOW]` | Uses the release step, temporary files, `jq` and the fixture `gh` to check draft selection, asset hashes and immutable-release retries. Defaults to the release template. Prints `PASS` for matching expectations, including expected step failures. |
| `python3 tools/miniindex.py DIR PORT` | Serves files directly from `DIR` on loopback until interrupted. Supports `/pypi/PROJECT/VERSION/json`, `/simple/PROJECT/` and `/packages/FILENAME`, using files directly inside `DIR`. Missing files return HTTP 404. No upload endpoint or Integrity API. |
| `python3 tools/expand_anchors.py WORKFLOW` | **Rewrites the named file in place.** Expands template step anchors and rewrites `uses: $/` self-repository workflow calls to `uses: ./` for act and actionlint. Run only on a disposable copy. |
| `python3 tools/prepare_testpypi_only.py OUTPUT_DIR` | Creates a new directory with the three deployed workflow paths. Statically checks the TestPyPI index and upload URLs, disabled staging jobs, publisher dependencies and presence of the CI wheel comparison. An existing output directory is rejected. A patch or validation failure removes the temporary candidate. It creates local files only, without deployment, settings changes, signing, pushes or workflow dispatch. |

`runstep.py` reads `STATE` from the process environment, defaulting to `/tmp/state`. Give each case a fresh absolute `STATE` directory. Steps in the same simulated job can share it. The runner writes outputs to `STATE/outputs`, environment updates to `STATE/github_env` and temporary files under `STATE/tmp`. It executes the step's shell code on your machine. It rejects unresolved `${{ ... }}` expressions in environment values and does not interpolate expressions inside the shell script. It does not evaluate job or step conditions, dispatch actions, honour workflow `working-directory` settings or provide a workflow token. Shell commands retain the access of the invoking process, including any network access and credentials.

For fixture-based tests that call GitHub, the suite prepends `tests/bin` to the test process's `PATH`. Its `gh` reads API responses from JSON files in `FIX`, serves downloaded artifacts from `FIX/run-ID-NAME/` and logs calls to `GHLOG`. Give it temporary paths and fixture values only. The test double implements the calls that its fixtures need. Use the real CLI for the live repository audit.

The [pipeline testing guide](../how-to/test.md) includes working step inputs, an act workflow listing and the expected failures. [Run the full TestPyPI campaign](../how-to/full-campaign.md) describes what the hosted copy exercises.
