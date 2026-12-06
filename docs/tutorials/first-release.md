# Publish your first release

Take an intended project version through TestPyPI, your approval and production publication. By the end, PyPI will serve your source distribution and wheel, and GitHub will carry the same files with their SBOM and provenance. You will see how the staging result gives you a concrete release to approve.

Continue after [Install the pipeline](install.md). Replace `OWNER/REPO`, `/absolute/path/to/your-project`, the package name and the version below with your own values. Choose a version you actually want people to install. No disposable production release is needed.

Use Bash, Git, Python 3 and the SSH or GPG signing key configured during installation. Keep the same terminal open throughout. The `pypi` environment has an approval gate: one of its configured reviewers must approve the deployment before the workflow can publish to PyPI. If self-review is disabled, another reviewer must approve your run.

Collapsed **Agent checks** are optional for a human following the tutorial. An **AI agent** must read and complete them to verify its own actions against the intended repository, release and approval scope.

## 1. Choose the commit and version

Start on your up-to-date default branch. The usual choice is to release its current commit, `HEAD`, which the commands below will tag.

```bash
cd /absolute/path/to/your-project
repo="OWNER/REPO"
package="your-package"
version="0.1.0"
tag="v$version"
```

For a static package version, update it in your project's metadata and merge that change first. For a Git-derived version, the signed tag supplies it. The builder checks that the source distribution's version matches the version from the tag.

PyPI requires package versions to follow [PEP 440](https://peps.python.org/pep-0440/). The kit's default tag is lowercase `v` followed by the canonical version, such as `v0.1.0` or `v1.4rc1`. PyPI does not accept local versions such as `1.4+local`. If your project uses a different tag spelling, see [Use a different tag format](../how-to/adapt.md#use-a-different-tag-format).

Choose an unused tag and a version you have never uploaded to either TestPyPI or PyPI, including uploads you later deleted. For a new project, your pending publishers should name the package, repository, `release.yml` and matching environment configured during installation. They create the project on its first upload but do not reserve its name. See [PyPI's pending publisher guide](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/) for how this works.

??? info "Agent checks — release scope and identity"

    Read every collapsed **Agent checks** section. Resolve the actual checkout, fetch/push origin URLs, repository identity, remote default branch and full selected commit. Account for installed adaptations and pending preparation items.

    Obtain the owner's explicit authorisation for this repository, commit, version and release scope before a tag push or publication. Installation authorisation does not cover a first release. Leave signing and passphrase entry to the authorised signer, and deployment approval to the designated reviewer. Do not start a hosted regression campaign or create extra releases.

    Inspect the remote URLs and default branch:

    ```bash
    git remote -v
    git ls-remote --symref origin HEAD
    ```

    Both `origin` URLs must identify `repo`. Read the branch name from `ref: refs/heads/BRANCH HEAD`, then set `branch` below to that name. Fetch its history and capture the full commit ID selected for release:

    ```bash
    branch="main"
    git fetch origin "refs/heads/$branch:refs/remotes/origin/$branch"
    commit=$(git rev-parse 'HEAD^{commit}')
    git merge-base --is-ancestor "$commit" "origin/$branch"
    git show --no-patch --format=fuller "$commit"
    git show "$commit:pyproject.toml"
    ```

    Require each command to succeed. Confirm the selected commit and package metadata with the owner. Check that the metadata or VCS version configuration produces the intended version. By default, the tag must be `v` plus the exact canonical PEP 440 version. Normalised spellings such as `1.4-rc1` are rejected in favour of `1.4rc1`, and local versions are rejected.

    Check for an existing local or remote tag. Require successful commands and no match:

    ```bash
    (
      set -e
      local_tags=$(git tag --list "$tag")
      test -z "$local_tags" || { echo "Local tag already exists: $tag" >&2; exit 1; }
      remote_tag=$(git ls-remote --tags origin "refs/tags/$tag")
      test -z "$remote_tag" || { echo "Remote tag already exists: $tag" >&2; exit 1; }
      echo "Tag is unused: $tag"
    )
    ```

    Check version availability on **both** indexes. Require HTTP 404 from each API. A network or API error leaves availability unknown:

    ```bash
    python3 - "$package" "$version" <<'PY'
    import sys
    from urllib.error import HTTPError
    from urllib.parse import quote
    from urllib.request import urlopen

    package, version = map(lambda value: quote(value, safe=""), sys.argv[1:])
    for host in ("test.pypi.org", "pypi.org"):
        url = f"https://{host}/pypi/{package}/{version}/json"
        try:
            with urlopen(url, timeout=30):
                raise SystemExit(f"STOP: version already exists: {url}")
        except HTTPError as error:
            if error.code != 404:
                raise
            print(f"Version absent: {url}")
    PY
    ```

    Continue only when the tag check succeeds and both index checks print `Version absent`. An absent version does not establish that a previously deleted filename is reusable. For a new project, also confirm both pending-publisher tuples.

## 2. Optionally prepare release notes

You can draft your release notes in advance. On your repository's **Releases** page, choose **Draft a new release**. Under **Choose a tag**, enter the exact tag name, such as `v0.1.0`, and select **Create new tag**. Set **Target** to your default branch, then add your title and notes.

Choose **Save draft**, and leave the assets empty. In an unpublished draft, **Create new tag** only selects the proposed tag name. It does not create or push the Git ref. You will create the signed tag in the next step.

!!! warning "Save the draft, do not publish it"

    The workflow adds and checks the release assets before publishing. Publishing the draft yourself would bypass that sequence. With immutable releases enabled, publication freezes the tag and assets, preventing the workflow from completing them.

You can skip this step. The workflow preserves a matching draft's notes or starts with an empty body. Release notes remain editable text. The tag signature covers the tag message, rather than this GitHub release body. See [GitHub's release guide](https://docs.github.com/en/repositories/releasing-projects-on-github/managing-releases-in-a-repository) for the draft controls.

## 3. Sign and push the tag

Use the signing key configured during installation.

??? info "If your SSH signing key is not available"

    Load its private key into your SSH agent before signing. For the key generated during installation, run `ssh-add "$HOME/.ssh/release-signing"`, using your actual private-key path if different. If no agent is running in this terminal, run `eval "$(ssh-agent -s)"` first. Enter any passphrase yourself.

Create a signed, annotated tag on `HEAD`:

```bash
git tag -s -m "Release $tag" "$tag" HEAD
```

??? info "Agent checks — signature and target before pushing"

    Inspect `git config --get gpg.format` and `git config --get user.signingkey`. Confirm the configured key matches the public material in the pinned default-branch signer files. For SSH, expect `ssh` and the public signing-key path. For GPG, expect `openpgp` and the key fingerprint.

    Verify the tag with the matching format:

    === "SSH"

        ```bash
        git -c gpg.ssh.allowedSignersFile="$PWD/.github/release-signers" verify-tag "$tag"
        ```

        Expect a good signature for the allowed-signers principal and expected key fingerprint. This local check uses the checkout's allowed-signers file.

    === "GPG"

        ```bash
        git verify-tag "$tag"
        ```

        Expect a good signature from the expected fingerprint. This local check uses the public keyring.

    The workflow independently verifies the signature against the pinned default-branch signer files. Check the target against the full commit ID captured in step 1:

    ```bash
    git rev-parse "$tag^{commit}"
    ```

    Stop if signature verification fails or the printed ID differs from `commit`. Confirm the push is within the owner's explicit release authorisation.

!!! warning "The push starts a real staging upload"

    Pushing starts tag CI and the release workflow, which can upload to TestPyPI before production approval. Once a filename has been uploaded, TestPyPI will not accept different bytes under that name, even if you never approve PyPI publication. The kit rejects a rerun whose files differ from those already staged. An identical rerun can continue, but changed distributions need a new version and tag. Your release-tag rules also prevent replacing or deleting the pushed tag.

Push only this tag:

```bash
git push origin "refs/tags/$tag"
```

Expect Git to report a new tag. Open **Actions** on the repository identified by `repo`.

## 4. Watch staging complete

Find the CI push run and the `release` run for your tag. Open each run and check its tag and commit against your selected values. CI must pass its wheel tests. The release's `origin-check` may wait for CI, then the attested `build` creates the source distribution, wheel and SBOM.

In the release run, wait for `publish-testpypi` and `verify-testpypi` to pass. With the default configuration, staging first compares the release wheel with the bytes tested by CI. The upload then uses your `testpypi` publisher. **For a new project, this ordinary upload creates the TestPyPI project through its pending publisher.** No bootstrap upload is needed.

Open `https://test.pypi.org/project/NAME/VERSION/`, replacing `NAME` with `package` and `VERSION` with `version`. Its files should include one `.tar.gz` and one `.whl`, with the names shown in the run's `sdist` and `wheel` artifacts.

Open the successful `verify-testpypi` job. Its steps check the downloaded files against the builder digests, verify GitHub build attestations and PEP 740 publisher provenance, then install the index wheel with dependencies from PyPI and run `pip check`. If a job fails, stop and use [Recover a failed release](../how-to/recover.md) before approving anything.

??? info "Agent checks — staging result"

    Match the CI and release run IDs to this repository, tag and full source commit. Inspect the executed job results, rather than inferring success from a package page. Confirm the expected distribution names and SHA-256 values, the CI-wheel comparison or its accepted adaptation, GitHub builder identity and PEP 740 repository/workflow/environment identity. State unavailable or skipped checks explicitly. Report the staging result to the owner before the production decision.

## 5. Approve this production deployment

After staging verification, `publish-pypi` waits for the `pypi` environment review. In this **same release run**, choose **Review deployments**. Before approving, compare the repository, tag, full commit, version and successful staging jobs with the release you intended.

!!! warning "Approval permits production publication"

    Approving this deployment lets the workflow upload to PyPI and publish the GitHub release. [Uploaded filenames cannot be reused](https://docs.pypi.org/publishing/troubleshooting/), even after deletion. If [release immutability](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) is enabled, publication also freezes the GitHub tag and assets. Approve only a version you intend to distribute.

Select `pypi`, then choose **Approve and deploy**. If self-review is enabled, you can approve your own run. Otherwise, another configured reviewer does this. Reject the deployment if it should not ship. Do not bypass the gate or replace the tag.

## 6. Check the published result

Wait for `publish-pypi`, `verify-pypi` and `github-release` to pass. A new PyPI project is created through its pending publisher at this production upload. Open `https://pypi.org/project/NAME/VERSION/` and your repository's GitHub release for `tag`.

On PyPI, check the exact version and both distribution filenames. In `verify-pypi`, check the successful file-digest, build-attestation, publisher-provenance and installation steps. These checks cover what PyPI actually serves. On GitHub, expect these eight attached assets, where `<sdist>` and `<wheel>` are the complete distribution filenames, including extensions:

| Asset | Purpose |
| --- | --- |
| `<sdist>` | Source distribution, ending in `.tar.gz`. |
| `<wheel>` | Installable wheel, ending in `.whl`. |
| `sbom.cdx.json` | Software bill of materials. |
| `<sdist>.sigstore.json` | Source distribution's build-attestation bundle. |
| `<wheel>.sigstore.json` | Wheel's build-attestation bundle. |
| `sbom.cdx.json.sigstore.json` | SBOM's build-attestation bundle. |
| `<sdist>.pypi-provenance.json` | Source distribution's verified PyPI provenance. |
| `<wheel>.pypi-provenance.json` | Wheel's verified PyPI provenance. |

In `github-release`, check that **Check every asset against the producing jobs' digests** and the final publication step passed. The job compares all eight names and SHA-256 digests with the producing jobs before publication. For an immutable release, that final step also requires `gh release verify` to succeed. Alpha, beta, release candidate and development versions appear as prereleases.

??? info "Agent checks — final handoff"

    Compare the final PyPI filenames and served digests with the release builder outputs. Check all eight GitHub asset names and digests against their producers, both distributions' verified provenance identities, and immutable-release verification where enabled. State the actual run/version/destinations checked and any unavailable checks in the handoff. No separate evidence archive is required.

Once these jobs pass, your release is published on PyPI and GitHub with its verified assets. If PyPI succeeded but the GitHub job failed, follow [Recover a failed release](../how-to/recover.md) to finish publication. For the next intended version, use the shorter [release checklist](../how-to/release.md).
