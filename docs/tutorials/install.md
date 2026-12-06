# Install the pipeline

Install the kit in your own pure-Python project on GitHub.com. You will copy the workflows, connect your package and signing key, then configure GitHub and both package indexes. At the end, ordinary CI will build and test your wheel, and the repository will be **prepared** for its first release.

You control every change. The instructions use files and web settings you can inspect yourself. Optional scripts appear after the manual steps. Collapsed **Agent checks** add verification for an agent helping you install the kit. They are mandatory for the agent, but you can leave them closed when installing it yourself.

These are the files you will add or merge:

| In your project | What it does |
| --- | --- |
| `.github/workflows/build.yml` | Builds the source distribution, wheel and software bill of materials (SBOM). |
| `.github/workflows/release.yml` | Checks a signed release tag, publishes and verifies the files, then creates the GitHub release. |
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

    Pushing a `v*` tag starts the release workflow and can upload to TestPyPI before the approval gate. Use branch pushes for installation checks. This tutorial creates no release tag and publishes no package.

## Before you start

Use a project that already has `pyproject.toml`, working tests and a GitHub repository. You need to change its repository settings and configure its package on TestPyPI and PyPI. The worked example is a solo public repository, `mira/weather-report`, whose default branch is `main`.

Public repositories on current GitHub.com plans support the required features. **Private repositories on Free cannot run this kit.** A complete private or internal deployment needs Enterprise Cloud, including its artifact attestation support. Pro and Team do not provide the full combination. GitHub Enterprise Server is unsupported. [GitHub feature availability](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) · [Environment availability](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)

For a project that will become public, you can prepare files and run available CI now. Leave unavailable protections pending, then configure and recheck them after changing visibility and before pushing a release tag.

The commands below use Bash on Linux, Git and GNU `sha256sum`. Choose SSH signing with OpenSSH, or GPG signing with GnuPG. Install [actionlint](https://github.com/rhysd/actionlint/blob/main/docs/install.md) and [zizmor](https://docs.zizmor.sh/installation/) to check the installed workflows. The optional GitHub scripts additionally need Python 3.11+ and GitHub CLI signed in with access to the repository settings.

## 1. Get the kit and copy its files

In a terminal, set these paths to your project and a separate, new kit checkout. Replace the example paths and repository name with yours. Keep this shell open for the later commands.

```bash
project="$HOME/src/weather-report"
kit="$HOME/src/secure-release-kit"
repo="mira/weather-report"
branch="main"
git clone https://github.com/AxelVoitier/secure-release-kit.git "$kit"
```

Open the kit's [Releases](https://github.com/AxelVoitier/secure-release-kit/releases). If it has a published release, set `kit_release` to that release's tag and check it out:

```bash
kit_release="REPLACE_WITH_THE_RELEASE_TAG"
git -C "$kit" switch --detach "$kit_release"
```

Before the first published kit release, keep the cloned `main` branch instead. The files to install are under `template/_github/`. The kit's top-level `.github/` belongs to the kit itself.

In your project, create `.github/workflows/` and copy `build.yml` and `release.yml` from `"$kit/template/_github/workflows/"`. If either destination already exists, compare and merge it. Copy `ci.yml` only if you have no existing CI. Otherwise keep it open as the example for step 3. Before copying `renovate.json`, check whether Renovate already uses a configuration elsewhere in your project. Merge the kit settings into that active configuration if it does. Otherwise copy `renovate.json` into `.github/`. Copy or merge `dependabot.yml` into `.github/`, preserving existing managers, schedules and unrelated configuration. Keep automatic merging off for kit updates.

Check the resulting file map against the table above. No tool from `tools/`, fixture package or test-only patch belongs in the installed pipeline. Its workflow commands run inline.

??? info "Agent checks — target and baseline"

    Read this and every other **Agent checks** section. Confirm the absolute kit and target paths, GitHub `OWNER/REPO`, default branch, visibility and intended installation checkpoint. Inspect existing target changes before writing and preserve unrelated work. Resolve the kit's full commit ID and check the files at that revision.

    Record only the source URL/revision, installed file mapping and intentional adaptations/reasons in the project's existing configuration notes or a short deployment note. No evidence archive, logs or validation report is required. Follow the project's own commit/review process. A review branch or PR is not a kit prerequisite.

## 2. Connect your package to the builder

The builder generates a hash-pinned list of build dependencies, `build-constraints.txt`. It puts this **untracked** file in your source distribution (sdist), so the later wheel build uses the same dependencies. Do not commit the generated file or add an ignore rule that prevents your backend from including it.

Edit your project's `pyproject.toml`. Keep its existing metadata, package selection and build plugins. Use the tab matching its backend, merging entries into existing tables rather than creating duplicate tables. These minimum versions support SPDX licence expressions. [Packaging metadata guidance](https://packaging.python.org/en/latest/guides/writing-pyproject-toml/#license-and-license-files)

=== "Hatchling"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["hatchling>=1.27.0"]
    build-backend = "hatchling.build"
    ```

    Default sdist selection includes `build-constraints.txt`. If you customise `include` or `only-include`, add the filename to that selection. Make sure exclusions and VCS ignore rules do not remove it. [Hatchling file selection](https://hatch.pypa.io/latest/config/build/)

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

    Append to an existing `include` list. Keep the file out of `exclude`. [Flit sdist settings](https://flit.pypa.io/en/3.12.0/pyproject_toml.html#sdist-section)

=== "PDM"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["pdm-backend>=2.4.0"]
    build-backend = "pdm.backend"

    [tool.pdm.build]
    source-includes = ["build-constraints.txt"]
    ```

    Append to existing `source-includes`, preserving any test or build-script entries. [PDM file selection](https://backend.pdm-project.org/build_config/)

=== "Poetry"

    ```toml title="pyproject.toml"
    [build-system]
    requires = ["poetry-core>=2.2.0"]
    build-backend = "poetry.core.masonry.api"

    [tool.poetry]
    include = [{ path = "build-constraints.txt", format = "sdist" }]
    ```

    Append to an existing `include` list. [Poetry include settings](https://python-poetry.org/docs/pyproject/#exclude-and-include)

An in-tree `backend-path` is unsupported. By default, build requirements and runtime dependencies must have compatible wheels. If CI identifies a source-only dependency, first check whether a suitable wheel exists. The [supported adaptations](../how-to/adapt.md) give the exact build/runtime edits and their costs. Keep the default restrictions unless your project needs those changes.

In `[project]`, set `license` to your package's own SPDX expression, for example `license = "MIT"` for an MIT-licensed package, and include its actual licence files. Do not copy the fixture package's identity or licence.

Keep the default seven-day build dependency cooldown, or explicitly choose another value:

```toml title="pyproject.toml"
[tool.release-pipeline]
build-cooldown-days = 7
```

The cutoff is measured back from the commit time. `0` removes the age delay and emits a warning. A fully pinned `==` or `===` build requirement can receive a package-specific age exemption with a warning. A lower bound does not. This package-build policy is separate from the workflows' fixed `TOOLS_EXCLUDE_NEWER` cutoff for verification and SBOM tools.

If you derive versions from Git, retain the backend's version plugin in `build-system.requires` and configure its fallback for a repository with no tags. For hatch-vcs, keep `hatch-vcs` in that list, keep `version` in `[project].dynamic`, and use:

```toml title="pyproject.toml — hatch-vcs projects only"
[tool.hatch.version]
source = "vcs"
fallback-version = "0.0.0"
```

A fallback lets pre-release CI build. It does not choose the version for your first release. The wheel must also build from the sdist without Git metadata. Step 8 checks that build path through CI.

## 3. Make CI test the installed wheel

Open the kit's `template/_github/workflows/ci.yml` alongside your CI workflow. Its `build` job calls your installed builder:

```yaml title="Inside jobs: in your CI workflow"
build:
  uses: $/.github/workflows/build.yml
  permissions:
    contents: read
    id-token: write
    attestations: write
  with:
    attest: false
```

Keep these caller permissions even though `attest: false` skips signing. GitHub validates the reusable workflow's permission ceiling before it runs. Keep top-level `permissions: {}` and give other jobs only the permissions they need.

Add this `test` job beside `build`, under `jobs:`. It downloads the wheel, checks its digest, installs it and runs pytest. This example uses a `src/` package layout:

```yaml title="Inside jobs: beside the build job"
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
    - uses: astral-sh/setup-uv@68559e99cc807c1eb7e9238fd43a15bba460eec2 # v10.3.3
      with:
        version: "0.11.32" # keep in sync with UV_VERSION in build.yml / release.yml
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

Keep your project's supported Python versions in the matrix. Replace `pytest` in the install command with your test dependencies, and use your actual test command on the last line. The `rm -rf src` command runs only on the disposable CI runner: it removes the checkout's package so tests must import the installed wheel. For another layout, remove or move the corresponding package directory there instead. Keep the tests themselves, and check that editable installs or test configuration do not put checkout code back on the import path.

Preserve your existing checks and triggers. Add `tags: ["v*"]` under `push`, alongside your branch filters. For the example's `main` branch, the trigger section is:

```yaml title="At the top of your CI workflow"
on:
  push:
    branches: [main]
    tags: ["v*"]
  pull_request:
```

Use your actual default branch in place of `main`. CI must run on the release tag because the origin check waits for successful tag CI that called `build.yml`. Any other workflow triggered by that tag must succeed too. Avoid path filters that would skip required tag CI.

When you commit and push these files in step 4, branch CI should show a successful builder, a `wheel` artifact, and tests passing against its installed wheel. It must not publish or attest. You can finish the remaining settings while CI runs.

## 4. Add your public signing key

A release tag must carry a signature from a key listed on your default branch. Your private key stays on your machine or hardware token. Use an existing signing key you control, or create one in the matching tab below. Enter any passphrase yourself.

From your project root in the same Bash shell, select one format:

```bash
cd "$project"
mkdir -p .github
```

=== "SSH"

    If you need a new key, run the following, choosing an unused filename and your own email. Keep the private file and passphrase safe:

    ```bash
    ssh-keygen -t ed25519 -f "$HOME/.ssh/release-signing" -C "mira@example.org"
    ```

    Set `pubkey` to your **public** key's absolute path and `principal` to your identifying email. Check the displayed fingerprint against your key. Append the allowed-signers entry once:

    ```bash
    pubkey="$HOME/.ssh/release-signing.pub"
    principal="mira@example.org"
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

Only `.github/release-signers` and `.github/release-signers.asc` are accepted. Do not leave backups with names beginning `release-signers` in `.github/`. If someone else supplies a key, verify its fingerprint over a channel you already trust.

Commit and put the installation files on your default branch through your project's usual process. This can start ordinary CI, but must not push a release tag. The checksum below uses the files **on that remote branch**, rather than an uncommitted local copy.

In your project, run `git remote -v` and confirm `origin` points to the intended GitHub repository. Then fetch the branch and print one checksum line for each installed signer file:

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

Use the output only if the whole command succeeds. In **Settings → Secrets and variables → Actions → Variables → New repository variable**, create `RELEASE_SIGNERS_SHA256`. Paste the lines exactly, including each digest, two spaces and `.github/` path. Reopen the variable and compare it with the output.

The checksum protects against an unnoticed signer-file change only to the extent that access to the files and variable is controlled. GitHub lets repository collaborators/writers edit variables. Check actual access before treating a key change as requiring two independent people. [Repository variable permissions](https://docs.github.com/en/actions/how-tos/write-workflows/choose-what-workflows-do/use-variables#creating-configuration-variables-for-a-repository)

## 5. Protect the branch, tags and approval gate

These settings control who can start a release and stop a published tag being replaced. Apply them to your target repository in GitHub, then reopen each saved object to check it. If an organisation ruleset already supplies a control, inspect that effective rule before adding another.

### Protect the default branch

In **Settings → Rules → Rulesets → New ruleset → New branch ruleset**, name the rule, choose **Active**, and under target branches choose **Include default branch**. Enable **Restrict deletions** and **Block force pushes**. Leave the bypass list empty and save. This still lets a solo project push ordinary commits.

For a team, also require a pull request and code-owner approval for changes to `.github/`. Add `.github/CODEOWNERS` with an entry such as `/.github/ @your-org/release-team`, replacing the team with yours. This covers the ownership file itself. Review any bypass permissions your existing process needs. [GitHub ruleset setup](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/creating-rulesets-for-a-repository)

### Create two tag rulesets

Under the same **Rulesets** page, create two **New tag ruleset** entries. For each, set enforcement to **Active**, select **Add target → Include by pattern**, enter `v*`, and leave exclusions empty. The saved API pattern is `refs/tags/v*`.

| Ruleset | Enabled rules | Bypass list |
| --- | --- | --- |
| `release tags: creation` | **Restrict creations** | Solo: add **Repository admin**, with **Always allow**. Team: use only your intended release team. |
| `release tags: immutable` | **Restrict updates**, **Restrict deletions**, **Block force pushes** | Empty, including administrators and apps. |

These names let the optional setup tool recognise the pair. The release workflow checks their controls, not their names.

Keep creation separate so permission to create a tag never permits changing an existing one. Reopen both rulesets and check the pattern, exclusions, enabled rules and bypass lists. Also decide who may create tags outside `v*`. If those need restrictions, add a separate all-tags creation rule with the appropriate bypass list. The release rules do not govern other names. [What each rule restricts](https://docs.github.com/en/repositories/configuring-branches-and-merges-in-your-repository/managing-rulesets/available-rules-for-rulesets)

### Create the two environments

In **Settings → Environments → New environment**, create `testpypi`, then `pypi`. In each, choose **Selected branches and tags** under deployment branches. Click **Add deployment branch or tag rule**, select **Tag** and enter `v*`. Save exactly one rule, with no branch rules or other tag patterns.

| Setting | `testpypi` | `pypi` |
| --- | --- | --- |
| Required reviewers | Off | On, with your own GitHub login for a solo project. |
| Prevent self-review | Off | Off for solo operation, on when another person can approve. |
| Allow administrators to bypass configured protection rules | No bypass needed | **Unchecked**. |
| Wait timer and custom deployment rules | Off | Off, unless deliberately part of your process. |

Click **Save protection rules** after changing the reviewers or bypass option. Reopen both environments and inspect all saved rules. Solo self-review makes the production gate a deliberate pause you can approve yourself. For a team, select the intended reviewers and prevent self-review. No PyPI API-token secret is needed. [GitHub environment controls](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments)

In **Settings → General → Releases**, enable release immutability unless you need published tags or assets to remain editable. This recommended setting freezes them when a release is published. A correction then needs a new version. The workflow detects the setting, and you do not need an extra release to test it during installation. [Enable immutable releases](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/establish-provenance-and-integrity/prevent-release-changes)

??? tip "Optional shortcut — preview, apply and audit GitHub settings"

    These scripts run from the separate kit checkout. Python 3.11+ and an authenticated GitHub CLI account with repository admin access are required. The account needs that access to read bypass lists and, for `apply`, change settings. No script handles your private signing key or configures PyPI.

    Set `reviewer` to your GitHub login. Preview is read-only:

    ```bash
    reviewer="mira"
    python3 "$kit/tools/repo_settings.py" preview --repo "$repo" --reviewer "$reviewer"
    ```

    Inspect the proposed changes, especially replacement reviewers/bypass lists and deletion of conflicting environment policies. The tool identifies its managed tag rulesets by the exact names `release tags: creation` and `release tags: immutable`, as used above. Other names cause it to propose another pair. If you already use different names, inspect existing and inherited rules and the preview, then decide how to reconcile them while preserving the intended controls and team identities. Do not delete existing rulesets as an automatic cleanup. The tool also manages the environments and signer variable. It does not set default-branch protection. For a team, repeat `--reviewer LOGIN` as needed and add `--prevent-self-review`. A new creation ruleset defaults to the admin bypass, so set a named team manually if needed.

    Only to apply that reviewed plan, set `plan_id` to its printed ID and run:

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

    With authorised admin access, run the read-only audit and inspect its skipped checks. Read back both environments, every deployment policy, both tag rulesets including exclusions and bypass actors, the effective default-branch rules and the signer variable against remote files. Confirm the intended identities and solo/team policy. An unreadable field is pending, not a pass. Ask before settings mutations, credential entry or other actions outside the agreed authority.

## 6. Connect TestPyPI and PyPI

Sign in to [TestPyPI](https://test.pypi.org/) and [PyPI](https://pypi.org/) separately. They have separate accounts and project names. Both publishers must use the distribution name from your `[project].name`, because the same built files go to both indexes.

On **each** site, use the appropriate route:

- **Existing project you own:** open **Your projects → Manage → Publishing**, then add a GitHub trusted publisher. If someone else owns the name, resolve that before releasing. [Existing-project setup](https://docs.pypi.org/trusted-publishers/adding-a-publisher/)
- **New project:** open account **Publishing** at [TestPyPI account publishing](https://test.pypi.org/manage/account/publishing/) or [PyPI account publishing](https://pypi.org/manage/account/publishing/). Add a pending GitHub publisher and enter your intended project name. This permits its first upload to create the project. [Pending-publisher setup](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)

For `mira/weather-report`, enter these fields, substituting your actual owner and repository:

| Field | TestPyPI | PyPI |
| --- | --- | --- |
| PyPI project name, for a pending publisher | `weather-report` | `weather-report` |
| GitHub repository owner | `mira` | `mira` |
| GitHub repository name | `weather-report` | `weather-report` |
| Workflow name / filename | `release.yml` | `release.yml` |
| Environment name | `testpypi` | `pypi` |

Click **Add**, then compare all saved fields on both sites. Include the environment even though the index's form permits omitting it. Do not enter `.github/workflows/` in the workflow field.

A pending publisher does not reserve the project name. Recheck availability before your first release. You do not need a preliminary upload to claim it during installation. The normal release creates the TestPyPI project, verifies staging, waits for your approval and only then creates the PyPI project. A staging failure blocks production. [First-upload behaviour](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/)

## 7. Turn on maintenance notifications

The copied configuration needs its services enabled in this repository. These services propose changes and scan supported dependencies. They do not prove an updated combination works.

1. Install the [Mend Renovate GitHub App](https://github.com/apps/renovate), selecting your repository and reviewing its requested access. It can write update branches and open PRs. Complete its onboarding. If it opens a **Configure Renovate** PR, check that it retains your merged kit settings before merging it. A recognised configuration already on the default branch can onboard without that PR. Then inspect its Dependency Dashboard or repository job log. Confirm it detects your build, release and CI files, including action SHAs, Python, both uv settings and CI's repeated uv version, `cyclonedx-bom`, and `pypi-attestations`. Failed lookups or missing dependencies need investigation. [Renovate onboarding](https://docs.renovatebot.com/getting-started/installing-onboarding/) · [Full activation procedure](../how-to/notifications.md#2-enable-the-bots-and-check-what-they-find)
2. In **Settings → Advanced Security** (or **Code security and analysis**), enable the dependency graph and Dependabot alerts. The copied `dependabot.yml` adds monthly grouped action-update proposals with a seven-day cooldown. After a run, inspect **Insights → Dependency graph → Dependabot** for its job. Open **Security → Dependabot alerts**, and choose who will receive them. On this repository, select **Watch → Custom → Security alerts**, or **All Activity**. In that person's account **Settings → Notifications**, select the delivery channel for Dependabot alerts. For a solo project, this is you. [Alert setup](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-dependabot-alerts)
3. Open the upstream kit repository, choose **Watch → Custom → Releases**, and save. Before it publishes releases, watch repository activity or compare upstream changes when needed. A release-only subscription cannot notify you of unpublished changes.
4. Add or update your project's `SECURITY.md`: state supported versions, how long they receive fixes, and a private reporting route. For GitHub reporting, open **Settings → Advanced Security** and enable **Private vulnerability reporting**. Confirm **Security → Advisories → Report a vulnerability** is available. If you use email instead, check that the address reaches you. [Private reporting setup](https://docs.github.com/en/code-security/how-tos/report-and-fix-vulnerabilities/configure-vulnerability-reporting/configure-for-a-repository)
5. Have the package owner supply or arrange an assessment of whether and how the EU Cyber Resilience Act applies. Start with the European Commission’s [applicability FAQ](https://digital-strategy.ec.europa.eu/en/library/cyber-resilience-act-implementation-frequently-asked-questions) and [open-source guidance](https://digital-strategy.ec.europa.eu/en/policies/cra-open-source). Keep a short note in the existing project records: the owner’s conclusion, its basis or reference, and unresolved questions. If the assessment is unfinished, mark it pending in the installation handoff and name the question for the owner. An installation agent cannot decide applicability from the licence alone. The kit supplies release evidence, not a compliance determination.

An empty alerts page is not a complete scan of these workflows. Commit-pinned actions and Python/tool versions held in workflow environment strings have coverage gaps. Check action publishers' security notices, [Python security releases](https://www.python.org/downloads/), [uv releases](https://github.com/astral-sh/uv/releases), and the [GitHub Advisory Database](https://github.com/advisories) for the SBOM/verification packages as well. If a known vulnerability affects your selected combination, decide how to resolve it before deploying. Ordinary newer versions do not require changing the kit's pins during installation.

??? info "Agent checks — freshness and notification coverage"

    Report a dated comparison of installed action, Python, uv, SBOM and verification pins against upstream releases and advisories. Check existing update proposals and their base branches. Include duplicated values, `TOOLS_EXCLUDE_NEWER`, and transitive resolution changes when considering a new cutoff. Verify candidate action SHAs against their claimed release tags. Preserve the minimum tool age and build cooldown policies unless the human chooses a change.

    Keep installed pins unless an update is requested. A known applicable vulnerability requires a human decision before proceeding. Report unavailable checks and service-discovery gaps explicitly. Do not treat copying update configuration or a bot's PR as service activation or validation. Full agent maintenance sessions run on request, not automatically when an alert arrives.

## 8. Check the installed files and CI

From your **project root**, review the changes to your installed workflows, packaging and public keys. Keep the release's permission separation, pinned actions, digest checks and no-cache behaviour. Run both workflow linters on the installed files, adding any separate CI files you changed:

```bash
cd "$project"
workflows=(.github/workflows/{build,ci,release}.yml)
actionlint "${workflows[@]}"
zizmor --offline "${workflows[@]}"
```

Use your actual CI filename in the array. Expect no unresolved findings. If actionlint rejects only the `$/` reusable-workflow syntax, use the compatibility check below. Resolve all other findings normally.

??? tip "Compatibility check for actionlint versions without `$/` support"

    This checks the originals with a narrow exception, then checks the reusable-workflow calls on disposable copies without it. It needs Python 3.11+. From your project root in the same Bash shell, run:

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

    Expect no findings. The expansion rewrites its argument in place, so use it only on these copies. The deployed workflow call stays `$/`.

Confirm the branch CI from step 3 passed. Open the build log and its `sdist` artifact. Extract the archive and check that `build-constraints.txt` sits directly beside the root `PKG-INFO`. Check `License-Expression` in the package metadata against your licence and confirm the wheel build from that sdist succeeded.

The release normally checks that its wheel is byte-for-byte identical to the wheel CI tested. A build that embeds changing timestamps or other unstable data would fail that check despite passing tests. Check reproducibility once now, using two comparable CI attempts:

1. Open a successful branch CI run and download its `wheel` artifact. Extract it into an empty local directory named `first/`.
2. Choose **Re-run all jobs** for that same run, keeping the commit and tag history unchanged. When the new attempt succeeds, download its `wheel` artifact into a separate empty `second/` directory.
3. In Bash, from the directory containing `first/` and `second/`, compare their names and bytes:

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

Success prints the same digest for both paths. If they differ, investigate the build before releasing. If your project cannot produce reproducible wheels, explicitly choose the [CI-wheel comparison adaptation](../how-to/adapt.md#when-ci-and-release-builds-produce-different-wheels). It removes only that comparison and the staging job's `actions: read` permission. CI still has to test a wheel on the tagged commit, but you lose the claim that it tested the exact bytes shipped. Keep all other release checks.

??? info "Agent checks — installed checks and stopping point"

    Check the actual installed files, not only the kit's templates. Account for each intentional adaptation and its lost guarantee. Run deployment lint and checks relevant to changed behaviour. Compare the manual saved-state checks with the audit result, including every skipped check and unavailable control. Report the reproducibility result, or the explicitly accepted comparison adaptation.

    Stop at the agreed prepared checkpoint. Do not continue into fixture changes, negative tests, hosted campaigns, signing, tag pushes or additional releases without separate authorisation. An installation does not authorise settings mutations, commits or pushes beyond the scope already agreed with the human.

## Installation complete

Your installation is **prepared** when its files and packaging are installed, CI tests its wheel, the reproducibility check passes or you have accepted its specific adaptation, and signing, GitHub protections, both publishers and maintenance setup are checked. A configured pending publisher is sufficient for a new index project. List any pending item individually, including controls awaiting public visibility or services awaiting their first scan.

Prepared means ready to attempt a release. It makes no claim that publication has worked. **TestPyPI validated** means this deployment has uploaded to TestPyPI and verified the files and provenance served there. **Production validated** means an authorised release has also passed PyPI publication, verification and the final GitHub release checks.

Stop here until you are ready to publish an intended project version. Continue with [Publish your first release](first-release.md), which takes that version through staging, your approval and production. You do not need a disposable production release or the kit-maintainer regression campaign to finish installation.
