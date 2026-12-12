# Install the pipeline

Install the kit in your own Python project on GitHub.com. You will copy the workflows, connect your package and signing key, then configure GitHub and both package indexes. At the end, ordinary CI will build and test your wheel, and the repository will be ready for its first release.

The instructions use files and GitHub settings you can edit directly. Optional scripts automate the same settings changes or audit them without changing anything, so you can use the manual route throughout. If an AI agent helps with installation, the collapsed **Agent checks** require it to verify its own actions against files and saved settings. They are mandatory for the agent. You can leave them closed when installing the kit yourself.

These are the files you will add or merge:

| In your project | What it does |
| --- | --- |
| `.github/workflows/build.yml` | Builds the source distribution, wheel and software bill of materials (SBOM). |
| `.github/workflows/release.yml` | Checks a signed release tag, publishes and verifies the files on TestPyPI and PyPI, then creates the GitHub release. |
| Your CI workflow, using `ci.yml` as an example | Calls the same builder and tests the installed wheel. |
| `.github/release-signers` or `.github/release-signers.asc` | Lists the public keys allowed to sign release tags. |
| `.github/renovate.json` and `.github/dependabot.yml` | Configure update proposals for workflow dependencies. |

Later, a release follows this path:

```mermaid
flowchart LR
  T["You push a signed v* tag"] --> C["Origin checks and CI"]
  C --> B["Build and attest"]
  B --> S["TestPyPI upload and verification"]
  S --> A["You approve"]
  A --> P["PyPI upload and verification"]
  P --> R["GitHub release"]
```

!!! warning "Keep release tags for the release"

    Pushing a `v*` tag starts the release workflow and can upload to TestPyPI before the approval gate. Use branch pushes for installation checks.

## Before you start

Use a project that already has `pyproject.toml`, working tests and a GitHub repository. You need permission to change its repository settings and configure its package on TestPyPI and PyPI. The examples use `OWNER/REPO` and a default branch named `main`. Substitute your own values.

!!! info "Project and platform limits"

    The default builder targets pure-Python packages. GitHub feature availability also depends on repository visibility and plan. Check the [project and platform limits](../explanation/trust.md#project-and-platform-limits) before installing, including how to prepare a repository that will become public later.

The commands below use Bash on Linux, Git and GNU `sha256sum`. Choose SSH signing with OpenSSH, or GPG signing with GnuPG. For the optional checks in step 8, install [actionlint](https://github.com/rhysd/actionlint/blob/main/docs/install.md) and [zizmor](https://docs.zizmor.sh/installation/). The optional GitHub scripts additionally need Python 3.11+ and GitHub CLI signed in with access to the repository settings.

## 1. Get the kit and copy its files

In a terminal, set these paths to your project and a separate, new kit checkout. Replace the example paths and repository name with yours. Keep this shell open for the later commands.

```bash
project="/absolute/path/to/your-project"
kit="/absolute/path/to/secure-release-kit"
repo="OWNER/REPO"
branch="main"
git clone https://github.com/AxelVoitier/secure-release-kit.git "$kit"
```

Open the kit's [Releases](https://github.com/AxelVoitier/secure-release-kit/releases), choose the latest published release, and set `kit_release` to its tag:

```bash
kit_release="REPLACE_WITH_THE_RELEASE_TAG"
git -C "$kit" switch --detach "$kit_release"
```

Install from **`template/_github/`** in that checkout. Its contents become **`.github/` in your project**. The kit's own top-level `.github/` runs the kit repository's CI and releases: do not copy it into your project.

Create `.github/workflows/` in your project, then use this file map:

| From the kit's `template/_github/` | Destination and action |
| --- | --- |
| `workflows/build.yml` | Copy to `.github/workflows/build.yml`, or merge with an existing file at that path. |
| `workflows/release-tools.yml` | Copy to `.github/workflows/release-tools.yml`. CI and releases both call this preflight. |
| `release-tools/` | Copy the directory, including `pyproject.toml` and `uv.lock`, to `.github/release-tools/`. |
| `workflows/release.yml` | Copy to `.github/workflows/release.yml`, or merge with an existing file at that path. |
| `workflows/ci.yml` | Use as the example for step 3. Adapt its test dependencies, package layout and Python matrix even if you have no existing CI. |
| `renovate.json` | Copy to `.github/renovate.json`, or merge into the Renovate configuration your project already uses. |
| `dependabot.yml` | Copy or merge into `.github/dependabot.yml` alongside any existing update managers and schedules. |

Use [Adapt project CI](../how-to/adapt.md#adapt-project-ci) for layouts and test setups that differ from the example. For a version derived from Git, follow [Version from Git](../how-to/adapt.md#version-from-git) when configuring the builder in step 2. Configure kit updates as reviewable pull requests, with automatic merging off.

The installed workflows run their commands inline. The kit's `tools/` directory and fixture package are not installation files.

??? info "Agent checks — target and baseline"

    Read this and every other **Agent checks** section. Confirm the absolute kit and target paths, GitHub `OWNER/REPO`, default branch, visibility and intended installation checkpoint. Inspect existing target changes before writing and preserve unrelated work. Resolve the kit's full commit ID and check the files at that revision.

    Record only the source URL/revision, installed file mapping and intentional adaptations/reasons in the project's existing configuration notes or a short deployment note. No evidence archive, logs or validation report is required. Follow the project's own commit/review process. A review branch or PR is not a kit prerequisite.

## 2. Connect your package to the builder

The builder resolves your build dependencies into `build-constraints.txt`, a lock file containing exact versions and hashes. It generates this file afresh in CI, then includes it in your source distribution (sdist), so the wheel built from that archive uses the same dependencies. The file must be absent from your committed checkout and included by your backend when CI creates the sdist.

Edit your project's `pyproject.toml` using the tab matching its backend. Merge entries into existing tables. See the [packaging metadata guidance](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#license-and-license-files) for licence fields.

=== "Hatchling"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["hatchling>=1.27.0"]
    build-backend = "hatchling.build"
    ```

    Default sdist selection includes `build-constraints.txt`. If you customise `include` or `only-include`, add the filename to that selection. Check exclusions and VCS ignore rules too. See [Hatchling file selection](https://hatch.pypa.io/latest/config/build/) for custom selections.

=== "setuptools"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["setuptools>=77.0.3"]
    build-backend = "setuptools.build_meta"
    ```

    Add this line to `MANIFEST.in` at the project root:

    ```text title="MANIFEST.in"
    include build-constraints.txt
    ```

=== "Flit"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["flit_core>=3.12,<4"]
    build-backend = "flit_core.buildapi"

    [tool.flit.sdist]
    include = ["build-constraints.txt"]
    ```

    Append to an existing `include` list and ensure `exclude` does not match the file. See [Flit sdist settings](https://flit.pypa.io/en/3.12.0/pyproject_toml.html#sdist-section) for selection rules.

=== "PDM"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["pdm-backend>=2.4.0"]
    build-backend = "pdm.backend"

    [tool.pdm.build]
    source-includes = ["build-constraints.txt"]
    ```

    Append to existing `source-includes`. See [PDM file selection](https://backend.pdm-project.org/build_config/) for selection rules.

=== "Poetry"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["poetry-core>=2.2.0"]
    build-backend = "poetry.core.masonry.api"

    [tool.poetry]
    include = [{ path = "build-constraints.txt", format = "sdist" }]
    ```

    Append to an existing `include` list. See [Poetry include settings](https://python-poetry.org/docs/pyproject/#exclude-and-include) for selection rules.

An in-tree `backend-path` is unsupported. By default, build requirements and runtime dependencies must have compatible wheels. If CI identifies a source-only dependency, first check whether a suitable wheel exists. The [supported adaptations](../how-to/adapt.md) give the exact build/runtime edits and their costs.

In `[project]`, set `license` to your package's SPDX expression, for example `license = "MIT"` for an MIT-licensed package, and include its licence files. The SBOM reports that declared licence for your package.

The build dependency cooldown excludes newly published versions, giving the community time to discover malicious or broken releases before your build uses them. The default is seven days. To set it explicitly or choose another delay, add:

```toml title="pyproject.toml"
[tool.release-pipeline]
build-cooldown-days = 7
```

The cutoff is measured back from the commit time. `0` removes the age delay and emits a warning. A fully pinned `==` or `===` build requirement can receive a package-specific age exemption with a warning. A lower bound does not. See [uv dependency cooldowns](https://docs.astral.sh/uv/concepts/resolution/#dependency-cooldowns) for the security rationale.

If you derive versions from Git, check how your version plugin handles a checkout without release tags and an sdist without Git metadata. Some plugins infer a development version before the first tag, while others need a fallback. Follow [Version from Git](../how-to/adapt.md#version-from-git) for your plugin’s settings. The release tag must supply the intended release version.

## 3. Make CI test the installed wheel

CI needs to test the package that users will install. It calls `build.yml`, downloads the resulting wheel, verifies its digest and runs your tests against that installed wheel. Later, the release workflow compares its wheel with the one from successful tag CI, tying publication to the bytes your tests exercised.

Open the kit's `template/_github/workflows/ci.yml` alongside your CI workflow. The integration needs a call to the installed `build.yml` with `attest: false`, a test job depending on that call, and a `v*` tag trigger. Add these jobs under `jobs:`:

```yaml title=".github/workflows/ci.yml"
release-tools:
  uses: $/.github/workflows/release-tools.yml
  permissions:
    contents: read

build:
  needs: release-tools
  uses: $/.github/workflows/build.yml
  permissions:
    contents: read
    id-token: write
    attestations: write
  with:
    attest: false
```

These caller permissions are needed even with `attest: false`: GitHub validates the reusable workflow's permission ceiling before it runs. Set top-level `permissions: {}` and assign permissions to each job that needs them.

Add this `test` job beside `build`, under `jobs:`. It downloads the wheel, checks its digest, installs it and runs pytest. This example uses a `src/` package layout:

```yaml title=".github/workflows/ci.yml"
test:
  needs: build
  runs-on: ubuntu-latest
  permissions: {}
  strategy:
    matrix:
      python: ["3.10", "3.14"]
  env:
    WHEEL: ${{ needs.build.outputs.wheel-name }}
    WHEEL_SHA256: ${{ needs.build.outputs.wheel-sha256 }}
    PYTHON: ${{ matrix.python }}
  steps:
    - uses: actions/checkout@3d3c42e5aac5ba805825da76410c181273ba90b1 # v7.0.1
      with:
        persist-credentials: false
    - uses: actions/download-artifact@9000827ccba6bdab643e8b6fd33ac0654aef8333 # v8.0.2
      with:
        name: wheel
        path: wheelhouse
    - uses: astral-sh/setup-uv@36300bab3f61b84e19f32b6bd26b7897f3c7e951 # v10.4.2
      with:
        version: "0.13.12" # keep in sync with UV_VERSION in build.yml / release.yml
        enable-cache: false
    # Proves: the wheel build.yml produced (checked by digest) passes the test suite once installed.
    - name: Test the built wheel
      run: |
        echo "$WHEEL_SHA256  wheelhouse/$WHEEL" | sha256sum -c -

        uv venv --python "$PYTHON" .venv
        uv pip install --python .venv "wheelhouse/$WHEEL" pytest

        # Test the installed wheel, not the checkout.
        rm -rf src
        .venv/bin/python -m pytest -q tests
```

Set the matrix to your project's supported Python versions. Replace `pytest` in the install command with your test dependencies, and use your actual test command on the last line. The `rm -rf src` command runs only on the disposable CI runner: it removes the checkout's package so tests must import the installed wheel. For another layout, remove or move the corresponding package directory there instead. The tests must remain available, and their configuration must not put checkout code back on the import path. See [Adapt project CI](../how-to/adapt.md#adapt-project-ci) for other layouts and test runners.

Add `tags: ["v*"]` under `push` alongside your branch filters. For the example's `main` branch, the trigger section is:

```yaml title=".github/workflows/ci.yml"
on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:
```

Use your actual default branch in place of `main`. CI must run on the release tag because the origin check waits for successful tag CI that called `build.yml`. Any other workflow triggered by that tag must succeed too. Avoid path filters that would skip required tag CI.

When you commit and push these files in step 4, branch CI should show a successful builder, a `wheel` artifact, and tests passing against its installed wheel. It must not publish or attest. You can finish the remaining settings while CI runs.

## 4. Add your public signing key

The kit defaults to signed release tags and checks them against public keys listed on your default branch. This makes the release an explicit act by a trusted signer. For unsigned tags, use [Release without signed tags](../how-to/adapt.md#release-without-signed-tags) instead of the signer setup below. Your private key stays on your machine or hardware token. Use an existing signing key you control, or create one in the matching tab below. Enter any passphrase yourself.

From your project root in the same Bash shell, select one format:

```bash
cd "$project"
mkdir -p .github
```

=== "SSH"

    If you need a new key, run the following, choosing an unused filename and your own email. Keep the private file and passphrase safe:

    ```bash
    ssh-keygen -t ed25519 -f "$HOME/.ssh/release-signing" -C "you@example.org"
    ```

    Set `pubkey` to your **public** key's absolute path and `principal` to your identifying email. Check the displayed fingerprint against your key. Append the allowed-signers entry once:

    ```bash
    pubkey="$HOME/.ssh/release-signing.pub"
    principal="you@example.org"
    ssh-keygen -lf "$pubkey"
    printf '%s %s\n' "$principal" "$(cat "$pubkey")" >> .github/release-signers
    git config --local gpg.format ssh
    git config --local user.signingkey "$pubkey"
    ```

    Load the matching private key into your SSH agent. For the `.pub` path above, the private key is the same path without `.pub`:

    ```bash
    ssh-add "${pubkey%.pub}"
    ```

    Enter the key's passphrase yourself. If `ssh-add` reports that it cannot connect to an agent, start one for this terminal with `eval "$(ssh-agent -s)"`, then repeat `ssh-add`. An existing agent or hardware key may already provide the key. Inspect `.github/release-signers`: it should contain your principal followed by the public key type and data.

=== "GPG"

    If you need a new key, run `gpg --full-generate-key` and follow its prompts to create a signing-capable key with your name and email. Find your signing key's full fingerprint with `gpg --list-secret-keys --keyid-format long`. Replace the value below with it, then export only that key's public material:

    ```bash
    fingerprint="REPLACE_WITH_YOUR_FULL_FINGERPRINT"
    gpg --armor --export "$fingerprint" > .github/release-signers.asc
    gpg --show-keys --with-fingerprint --with-subkey-fingerprint .github/release-signers.asc
    git config --local gpg.format openpgp
    git config --local user.signingkey "$fingerprint"
    ```

    Check the displayed primary key and signing subkeys. The file must contain only keys you intend to trust.

Use `.github/release-signers` for SSH keys or `.github/release-signers.asc` for GPG keys. If someone else supplies a key, verify its fingerprint over a channel you already trust.

The workflow reads the trusted signer files from your default branch and requires each `v*` release tag to point to a commit in that branch's history. It compares their checksums with `RELEASE_SIGNERS_SHA256`, a repository variable stored separately in your project's GitHub settings. To replace a trusted signing key and pass this check, an attacker would need to change both the files on that branch and the variable.

The same collaborator can have access to both, so this check does not by itself require two independent people. See [repository variable permissions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables#creating-configuration-variables-for-a-repository) for who can change the variable.

Print the checksum for the public signer file you selected:

=== "SSH"

    ```bash
    sha256sum .github/release-signers
    ```

=== "GPG"

    ```bash
    sha256sum .github/release-signers.asc
    ```

If you use both formats, run both commands. On GitHub, open **your project's repository**, then **Settings → Secrets and variables → Actions → Variables → New repository variable**. Enter `RELEASE_SIGNERS_SHA256` in **Name**. In **Value**, paste one output line per file, including the digest, two spaces and `.github/` path.

For a project using both SSH and GPG signing, the value looks like this, with illustrative digests:

```text title="RELEASE_SIGNERS_SHA256 — example value"
f9710974be1f2176e5e5bf9bdc7b0f936e5916918f61899efc76b53856e39492  .github/release-signers
2e2f7ba93b949dc6b96c4d65469875e9d5c75b742d88b6c6304276317864c7ca  .github/release-signers.asc
```

Use your own checksum output, then click **Add variable**. If you use only one signing format, the value contains only its line.

Commit and push the installation files to your default branch through your project's usual process before releasing. The published public signer files must be the same files you hashed. This push starts ordinary CI from step 3. Your private key and its passphrase stay on your machine or hardware token.

??? info "Agent checks — signer files and remote checksums"

    Verify the selected public keys and signer-file format. Only `.github/release-signers` and `.github/release-signers.asc` are accepted. Other filenames beginning `release-signers` cause the release check to fail.

    Check `git remote -v` against the intended repository. After the authorised default-branch push, fetch and compute the checksums from the remote files:

    ```bash
    (
      set -eo pipefail
      git fetch origin "refs/heads/$branch"
      files=$(git ls-tree --name-only FETCH_HEAD .github/ | grep '^\.github/release-signers')
      while IFS= read -r file; do
        case "$file" in
          .github/release-signers|.github/release-signers.asc) ;;
          *) printf 'Unexpected signer file: %s\n' "$file" >&2; exit 1 ;;
        esac
        digest=$(git show "FETCH_HEAD:$file" | sha256sum)
        printf '%s  %s\n' "${digest%% *}" "$file"
      done <<< "$files"
    )
    ```

    The whole command must succeed. Read back `RELEASE_SIGNERS_SHA256` and compare every line with this output. A local checksum alone does not establish that the matching file reached the default branch. If the push or variable readback is unavailable, report it as pending.

## 5. Protect the branch, tags and approval gate

These settings control who can start a release and stop a published tag being replaced. Apply them to your target repository in GitHub. If an organisation ruleset already supplies a control, inspect that effective rule before adding another.

### Protect the default branch

In **Settings → Rules → Rulesets → New ruleset → New branch ruleset**, name the rule, choose **Active**, and under target branches choose **Include default branch**. Enable **Restrict deletions** and **Block force pushes**. Leave the bypass list empty and save. This allows ordinary commits directly to the branch.

For a team, also require a pull request and code-owner approval for changes to `.github/`. Add `.github/CODEOWNERS` with an entry such as `/.github/ @your-org/release-team`, replacing the team with yours. This covers the ownership file itself. Review any bypass permissions your existing process needs. See [GitHub ruleset setup](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository).

### Create two tag rulesets

Under the same **Rulesets** page, create two **New tag ruleset** entries. For each, set enforcement to **Active**, select **Add target → Include by pattern**, enter `v*`, and leave exclusions empty. The saved API pattern is `refs/tags/v*`.

| Ruleset | Enabled rules | Bypass list |
| --- | --- | --- |
| `release tags: creation` | **Restrict creations** | One maintainer: add **Repository admin**, with **Always allow**. Team: use only your intended release team. |
| `release tags: immutable` | **Restrict updates**, **Restrict deletions**, **Block force pushes** | Empty, including administrators and apps. |

These names let the optional setup tool recognise the pair. The release workflow checks their controls, not their names.

Separate creation from immutability so permission to create a tag never permits changing an existing one. Also decide who may create tags outside `v*`. If those need restrictions, add a separate all-tags creation rule with the appropriate bypass list. The release rules do not govern other names. See [what each rule restricts](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets).

### Create the two environments

In **Settings → Environments → New environment**, create `testpypi`, then `pypi`. In each, choose **Selected branches and tags** under deployment branches. Click **Add deployment branch or tag rule**, select **Tag** and enter `v*`. Save exactly one rule, with no branch rules or other tag patterns.

| Setting | `testpypi` | `pypi` |
| --- | --- | --- |
| Required reviewers | Off | On, with your own GitHub login for a project you maintain alone. |
| Prevent self-review | Off | Off for one-maintainer operation, on when another person can approve. |
| Allow administrators to bypass configured protection rules | No bypass needed | **Unchecked**. |
| Wait timer and custom deployment rules | Off | Off, unless deliberately part of your process. |

Click **Save protection rules** after changing the reviewers or bypass option. Self-review makes the production gate a deliberate pause you can approve yourself. For a team, select the intended reviewers and prevent self-review. No PyPI API-token secret is needed. See [GitHub environment controls](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments).

In **Settings → General → Releases**, enable release immutability unless you need published tags or assets to remain editable. This recommended setting freezes them when a release is published. A correction then needs a new version. The workflow detects this setting automatically. See [Enable immutable releases](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/establish-provenance-and-integrity/prevent-release-changes).

??? tip "Optional shortcut — preview, apply and audit GitHub settings"

    These scripts automate the tag rulesets, environments and signer variable described above. Run them from the separate kit checkout. Python 3.11+ and an authenticated GitHub CLI account with repository admin access are required. The account needs that access to read bypass lists and, for `apply`, change settings. No script handles your private signing key or configures PyPI.

    Set `reviewer` to your GitHub login. Preview is read-only:

    ```bash
    reviewer="YOUR_GITHUB_LOGIN"
    python3 "$kit/tools/repo_settings.py" preview --repo "$repo" --reviewer "$reviewer"
    ```

    Inspect the proposed changes, especially replacement reviewers/bypass lists and deletion of conflicting environment policies. The tool identifies its managed tag rulesets by the exact names `release tags: creation` and `release tags: immutable`, as used above. Other names cause it to propose another pair. If you already use different names, inspect existing and inherited rules and the preview, then decide which rulesets and team identities the resulting configuration should use. The tool also manages the environments and signer variable. It does not set default-branch protection. For a team, repeat `--reviewer LOGIN` as needed and add `--prevent-self-review`. A new creation ruleset defaults to the admin bypass, so set a named team manually if needed.

    To apply that reviewed plan, set `plan_id` to its printed ID and run:

    ```bash
    plan_id="REPLACE_WITH_THE_PREVIEW_PLAN_ID"
    python3 "$kit/tools/repo_settings.py" apply --repo "$repo" --reviewer "$reviewer" --approved-plan "$plan_id"
    ```

    Use identical reviewer/self-review options in both commands. If the plan changes, preview again. A partial failure needs a fresh audit and preview before another apply. Never reuse an environment serving another deployment without resolving its conflicting settings.

    You can run the read-only audit after either manual or scripted setup:

    ```bash
    python3 "$kit/tools/check_repo.py" --repo "$repo"
    ```

    Resolve `FAIL` lines and read `NOT RUN`. Manually check the people in bypass/reviewer lists, self-review policy, staging's absence of reviewers, wait timers/custom rules and default-branch policy strength. The audit cannot replace these checks, inspect trusted publishers or validate a release.

??? info "Agent checks — complete saved-state readback"

    With authorised admin access, run the read-only audit and inspect its skipped checks. Read back both environments, every deployment policy, both tag rulesets including exclusions and bypass actors, the effective default-branch rules and the signer variable against remote files. Confirm the intended identities and one-maintainer/team policy. An unreadable field is pending, not a pass. Ask before settings mutations, credential entry or other actions outside the agreed authority.

## 6. Connect TestPyPI and PyPI

Sign in to [TestPyPI](https://test.pypi.org/) and [PyPI](https://pypi.org/) separately. They use separate accounts, but your distribution must have the **same name on both indexes**: the name in your `[project].name`. The pipeline sends the same built files to both.

On **each** site, use the appropriate route:

- **Existing project you own:** open **Your projects → Manage → Publishing**, then add a GitHub trusted publisher. If someone else owns the name, resolve that before releasing. See [existing-project setup](https://docs.pypi.org/trusted-publishers/adding-a-publisher/).
- **New project:** open account **Publishing** at [TestPyPI account publishing](https://test.pypi.org/manage/account/publishing/) or [PyPI account publishing](https://pypi.org/manage/account/publishing/). Add a pending GitHub publisher and enter your intended project name. This permits its first upload to create the project. See [pending-publisher setup](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

For `OWNER/REPO`, enter these fields. Replace `DISTRIBUTION_NAME` with your `[project].name`, which can differ from the repository name:

| Field | TestPyPI | PyPI |
| --- | --- | --- |
| PyPI project name, for a pending publisher | `DISTRIBUTION_NAME` | `DISTRIBUTION_NAME` |
| GitHub repository owner | `OWNER` | `OWNER` |
| GitHub repository name | `REPO` | `REPO` |
| Workflow name / filename | `release.yml` | `release.yml` |
| Environment name | `testpypi` | `pypi` |

Click **Add** on each site. Include the environment even though the index's form permits omitting it. Do not enter `.github/workflows/` in the workflow field.

A pending publisher does not reserve the project name. Recheck availability before your first release. You do not need a preliminary upload to claim it during installation. The normal release creates the TestPyPI project, verifies staging, waits for your approval and only then creates the PyPI project. A staging failure blocks production. See [first-upload behaviour](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

??? info "Agent checks — trusted publishers"

    Read back both saved publishers and compare owner, repository, workflow filename and environment against the table. Confirm the same distribution name on both indexes. For a new project, report its pending publisher as configured, not as evidence of a successful upload. An unreadable publisher or unavailable name is pending.

## 7. Turn on maintenance notifications

Renovate proposes updates to action and uv pins in your workflows and to the release-tool manifest and lock. Release Python follows a [manual maintenance procedure](../how-to/update-pins.md#update-release-python-manually). Dependabot proposes action updates and reports known vulnerabilities in dependencies it can identify. The configuration files from step 1 tell these services what to look for, but you also need to enable them for your repository. Their proposals still need review and CI before merging.

1. Install the [Mend Renovate GitHub App](https://github.com/apps/renovate) for your repository and complete its onboarding. It needs access to create update branches and pull requests. If it opens a **Configure Renovate** PR, merge your kit configuration into it before merging the PR. A recognised configuration already on the default branch can onboard without that PR. See [Renovate onboarding](https://docs.renovatebot.com/getting-started/installing-onboarding/) and the [activation procedure](../how-to/notifications.md#2-enable-the-bots-and-check-what-they-find) for checking what it discovers.
2. In **Settings → Advanced Security** (or **Code security and analysis**), enable the dependency graph and Dependabot alerts. The copied `dependabot.yml` schedules monthly grouped action-update proposals with a seven-day cooldown. Choose who receives security alerts through repository **Watch → Custom → Security alerts** or **All Activity**, and choose the delivery channel in that person's account **Settings → Notifications**. See [Configure Dependabot alerts](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-dependabot-alerts) for these settings.
3. Open the [upstream kit repository](https://github.com/AxelVoitier/secure-release-kit), choose **Watch → Custom → Releases**, and save to hear about kit updates.
4. Add or update your project's `SECURITY.md` with supported versions, how long they receive fixes, and a private reporting route. To receive reports through GitHub, enable **Private vulnerability reporting** in **Settings → Advanced Security**. See [Configure private reporting](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository), or supply an email address you monitor instead.

Automated alerts have coverage gaps, including commit-pinned actions and versions held in workflow environment strings. Use the [maintenance notification guide](../how-to/notifications.md) to check detection and the remaining upstream security notices.

??? info "Agent checks — freshness and notification coverage"

    Check Renovate's Dependency Dashboard or repository job log for action SHAs across all four workflows, both workflow uv settings and CI's repeated uv version. Check that it discovers `cyclonedx-bom` and `pypi-attestations` in `.github/release-tools/pyproject.toml` and regenerates the adjacent `uv.lock` with tool updates. Release Python and the tool manifest's `requires-python` constraint are maintained manually. Report missing dependencies, failed lookups and lock-generation errors. Confirm Dependabot's job and the intended alert recipient/delivery settings. Check the project's private reporting route, including the GitHub reporting form or monitored email address.

    Report a dated comparison of installed action, Python, uv, SBOM and verification pins against upstream releases and advisories. Check existing update proposals and their base branches. Include duplicated values and the direct and transitive changes in `.github/release-tools/uv.lock`. Require the manifest and lock to agree and the release-tool preflight to pass. Verify candidate action SHAs against their claimed release tags. Preserve the minimum tool age and build cooldown policies unless the human chooses a change.

    Keep installed pins unless an update is requested. A known applicable vulnerability requires a human decision before proceeding. Report unavailable checks and service-discovery gaps explicitly. Do not treat copying update configuration or a bot's PR as service activation or validation. Full agent maintenance sessions run on request, not automatically when an alert arrives.

## 8. Optionally check the installation

These checks are optional when you install the kit yourself. They can catch integration mistakes before the first release:

- **Workflow lint:** run `actionlint` and `zizmor --offline` on the installed `build.yml`, `release.yml`, `release-tools.yml` and your CI workflow. They check workflow syntax and security configuration.
- **Branch CI:** a successful run should build an sdist containing `build-constraints.txt` beside its root `PKG-INFO`, build the wheel from that archive and test the installed wheel. Its package metadata should declare your licence.
- **One-time wheel comparison:** download the `wheel` artifact from a successful branch CI run, rerun all jobs at the same commit with unchanged tag history, and compare the two wheel files with `cmp first/package.whl second/package.whl`, using their actual filenames. Matching bytes give you an early check that the release's CI-wheel comparison can succeed.

If the wheels differ, investigate timestamps or other unstable build inputs. If the project cannot produce reproducible wheels, choose the [CI-wheel comparison adaptation](../how-to/adapt.md#when-ci-and-release-builds-produce-different-wheels). CI still tests a wheel from the tagged commit, but this adaptation removes the claim that it tested the exact bytes shipped.

??? info "Agent checks — installed files, CI and reproducibility"

    These checks are mandatory for an AI agent. Check the actual installed files, not only the kit's templates. Account for each intentional adaptation and its lost guarantee. Review the installed permission separation, pinned actions, digest checks and no-cache behaviour.

    Run both linters on the installed workflows, adding any separate CI files you changed. Use the actual CI filename:

    ```bash
    cd "$project"
    workflows=(.github/workflows/{build,ci,release,release-tools}.yml)
    actionlint "${workflows[@]}"
    zizmor --offline "${workflows[@]}"
    ```

    Expect no unresolved findings. For actionlint versions that reject only the `$/` reusable-workflow syntax, use this compatibility check. It checks the originals with a narrow exception, then checks disposable copies after expanding the relative calls. Python 3.11+ is required:

    ```bash
    actionlint -ignore 'reusable workflow call "\$/' "${workflows[@]}"
    lint_copy=$(mktemp -d)
    git init --quiet "$lint_copy"
    mkdir -p "$lint_copy/.github/workflows"
    cp "${workflows[@]}" "$lint_copy/.github/workflows/"
    for workflow in "$lint_copy"/.github/workflows/*.yml; do
      python3 "$kit/tools/expand_anchors.py" "$workflow"
    done
    (cd "$lint_copy" && actionlint .github/workflows/*.yml)
    ```

    Expect no findings. The expansion rewrites its argument in place, so use it only on these copies. The deployed workflow call stays `$/`. Resolve every other finding normally.

    Confirm branch CI passed and tested the installed wheel. Download and extract its `sdist` artifact. Check that `build-constraints.txt` sits directly beside the root `PKG-INFO`, the licence metadata matches the project and the wheel build from the sdist succeeded.

    Check reproducibility using two comparable CI attempts: download a successful run's `wheel` artifact into an empty `first/` directory, rerun all jobs for the same commit with unchanged tag history, then download the new wheel into an empty `second/` directory. From their parent directory, run:

    ```bash
    (
      set -e
      shopt -s nullglob
      first=(first/*.whl)
      second=(second/*.whl)
      [[ ${#first[@]} == 1 && ${#second[@]} == 1 ]]
      [[ ${first[0]##*/} == "${second[0]##*/}" ]]
      cmp "${first[0]}" "${second[0]}"
      sha256sum "${first[0]}" "${second[0]}"
    )
    ```

    Success prints the same digest for both paths. Report the result, or the explicitly accepted CI-wheel comparison adaptation. That adaptation removes only the comparison and staging's `actions: read` permission. All other release checks still apply.

    Compare saved settings with the read-only audit, including skipped checks and unavailable controls. Stop at the agreed installation checkpoint. Do not continue into fixture changes, negative tests, hosted campaigns, signing, tag pushes or releases without separate authorisation. An installation does not authorise settings mutations, commits or pushes beyond the scope already agreed with the human.

## Installation complete

Your project now has a shared builder, CI that tests its wheel, and the signing, approval and publishing configuration for a release. When you are ready to publish an intended version, continue with [Publish your first release](first-release.md). It takes the package through TestPyPI staging, your approval and production publication.

??? info "Agent checks — installation handoff"

    Report the installation as **prepared** only when files and packaging are installed, CI tests the wheel, reproducibility passed or its specific adaptation was accepted, and signing, GitHub protections, both publishers and maintenance setup were checked. A configured pending publisher is sufficient for a new index project. List pending items individually, including controls awaiting public visibility and services awaiting their first scan.

    **Prepared** means ready to attempt a release, not evidence that publication worked. **TestPyPI validated** means this deployment uploaded to TestPyPI and verified the files and provenance served there. **Production validated** means an authorised release also passed PyPI publication, verification and the final GitHub release checks.
