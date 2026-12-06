# Publish your first release

Take an intended project version through TestPyPI, your approval and production publication. By the end, PyPI will serve your source distribution and wheel, and GitHub will carry the same files with their SBOM and provenance. You will see how the staging result gives you a concrete release to approve.

Continue after [Install the pipeline](install.md), with its **prepared** checkpoint complete. This tutorial uses the same solo project, `mira/weather-report`. Replace its paths, repository, package name and version with yours. Choose a version you actually want people to install. No disposable production release is needed.

Use Bash, Git, Python 3 and your configured SSH or GPG signing key. Keep the same terminal open throughout. You need permission to create the release tag and to review the `pypi` deployment. In a team with self-review disabled, another designated reviewer performs the approval.

## 1. Choose the remote commit and version

From your project checkout, inspect the actual remote and its default branch:

```bash
cd "$HOME/src/weather-report"
repo="mira/weather-report"
package="weather-report"
version="0.1.0"
tag="v$version"
git remote -v
git ls-remote --symref origin HEAD
```

Both `origin` URLs must identify your intended GitHub repository. The second command should show a line such as `ref: refs/heads/main HEAD`. Set `branch` to that branch name, rather than assuming it is `main`.

The tag must be lowercase `v` followed by the exact canonical PEP 440 version. For example, `0.1.0` becomes `v0.1.0`, and `1.4rc1` becomes `v1.4rc1`. Use suffixes such as `a1`, `b1`, `rc1`, `.post1` or `.dev1`, with no leading zeroes in numbers. Spellings such as `1.4-rc1` and local versions such as `1.4+local` are rejected.

If your package has a static version, set it to your selected version in its normal metadata location and put that change on the default branch through your project's usual process. For a Git-derived version, the signed tag will supply it. The release builder checks that the sdist's `Version` field matches exactly.

Fetch the branch and select its current remote commit:

```bash
branch="main"
git fetch origin "refs/heads/$branch:refs/remotes/origin/$branch"
commit=$(git rev-parse "origin/$branch^{commit}")
git show --no-patch --format=fuller "$commit"
git show "$commit:pyproject.toml"
```

Check that this is the commit and package metadata you intend to release. Use this full commit ID in the remaining steps. Uncommitted files in your checkout will not be released.

Check for an existing local or remote tag:

```bash
git tag --list "$tag"
git ls-remote --tags origin "refs/tags/$tag"
```

Both should print no match. Stop if either command fails. Open the release history on [TestPyPI](https://test.pypi.org/project/weather-report/#history) and [PyPI](https://pypi.org/project/weather-report/#history), replacing `weather-report` in the address with your package name. Your intended version must be unused on both indexes. For a new name, a missing project page is expected.

Do not reuse a version you previously uploaded and deleted: uploaded filenames cannot be reused. For a new project, confirm the pending publisher still names this package, repository, `release.yml` and the matching environment. A pending publisher does not reserve the project name. [Pending publishers create the project on first use](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).

??? info "Agent checks — release scope and identity"

    Read every collapsed **Agent checks** section. Resolve the actual checkout, fetch/push origin URLs, repository identity, remote default branch and full selected commit. Check that the commit belongs to the fetched default-branch history and that the package metadata or VCS version configuration produces the intended version. Account for installed adaptations and pending preparation items.

    Obtain the owner's explicit authorisation for this repository, commit, version and release scope before a tag push or publication. Installation authorisation does not cover a first release. Leave signing and passphrase entry to the authorised signer, and deployment approval to the designated reviewer. Do not start a hosted regression campaign or create extra releases.


    Run the following machine checks as part of this section. Require successful commands, no matching tag and an HTTP 404 from each index. A network or API error leaves availability unknown.

    Now check for an existing local or remote tag:

    ```bash
    (
      set -e
      if git show-ref --verify --quiet "refs/tags/$tag"; then
        echo "Local tag already exists: $tag" >&2
        exit 1
      fi
      remote_tag=$(git ls-remote --tags origin "refs/tags/$tag")
      test -z "$remote_tag" || { echo "Remote tag already exists: $tag" >&2; exit 1; }
      echo "Tag is unused: $tag"
    )
    ```

    Check the version on **both** indexes. This only reads their APIs:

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

    Continue only when the tag check succeeds and both index checks print `Version absent`. The checks do not establish that a previously deleted filename is reusable.

## 2. Optionally prepare release notes

On your repository's **Releases** page, choose **Draft a new release**. Under **Choose a tag**, enter the exact tag name, such as `v0.1.0`, and select **Create new tag**. Set **Target** to your default branch. Add your title and notes, then choose **Save draft**. Leave it unpublished and attach no assets. The next step creates and pushes the signed Git tag.

You can skip this step. The workflow preserves a matching draft's notes or starts with an empty body. Release notes remain editable text. The tag signature covers the tag message, rather than this GitHub release body.

## 3. Sign and push the tag

Check the local signing configuration saved during installation:

```bash
git config --get gpg.format
git config --get user.signingkey
git show --no-patch --oneline "$commit"
```

For SSH, expect `ssh` and your public signing-key path. For GPG, expect `openpgp` and your signing-key fingerprint. Confirm they identify the key whose public material is in the pinned default-branch signer file.

If your SSH agent does not already hold the signing key, load its matching private file before signing. For the key generated during installation:

```bash
ssh-add "$HOME/.ssh/release-signing"
```

Use your actual private-key path if different. If no agent is available in this terminal, run `eval "$(ssh-agent -s)"` first, then repeat `ssh-add`. Enter any passphrase yourself. With your signing key available, create the signed, annotated tag:

```bash
git tag -s -m "Release $tag" "$tag" "$commit"
```

Verify it with the matching format:

=== "SSH"

    ```bash
    git -c gpg.ssh.allowedSignersFile="$PWD/.github/release-signers" verify-tag "$tag"
    ```

    Expect a good signature for your allowed-signers principal and the expected key fingerprint.

=== "GPG"

    ```bash
    git verify-tag "$tag"
    ```

    Expect a good signature from the expected fingerprint. This local check uses your public keyring.

Local SSH verification uses this checkout's allowed-signers file. The workflow independently verifies either format against the pinned default-branch signer files.

Check the target once more:

```bash
git rev-parse "$tag^{commit}"
```

The printed ID must equal `commit`. Stop if signature verification fails or the IDs differ.

!!! warning "The push starts a real staging upload"

    The next command starts tag CI and the release workflow. It can publish this version to TestPyPI before asking for production approval. Your release-tag rules prevent replacing or deleting the pushed tag. Check the version and commit now. Different release bytes require a new version and tag.

Push only this tag:

```bash
git push origin "refs/tags/$tag"
```

Expect Git to report a new tag. Open **Actions** on the repository identified by `repo`.

## 4. Watch staging complete

Find the CI push run and the `release` run for your tag. Open each run and check its tag and commit against your selected values. CI must pass its wheel tests. The release's `origin-check` may wait for CI, then the attested `build` creates the source distribution, wheel and SBOM.

In the release run, wait for `publish-testpypi` and `verify-testpypi` to pass. With the default configuration, staging first compares the release wheel with the bytes tested by CI. The upload then uses your `testpypi` publisher. **For a new project, this ordinary upload creates the TestPyPI project through its pending publisher.** No bootstrap upload is needed.

Open `https://test.pypi.org/project/NAME/VERSION/`, replacing `NAME` with `package` and `VERSION` with `version`. Its files should include one `.tar.gz` and one `.whl`, with the names shown in the run's `sdist` and `wheel` artifacts.

Open the successful `verify-testpypi` job. Its steps check the downloaded files against the builder digests, verify GitHub build attestations and PEP 740 publisher provenance, then install the index wheel with dependencies from PyPI and run `pip check`. This is the **TestPyPI validated** checkpoint. If a job fails, stop and use [Recover a failed release](../how-to/recover.md) before approving anything.

??? info "Agent checks — staging result"

    Match the CI and release run IDs to this repository, tag and full source commit. Inspect the executed job results, rather than inferring success from a package page. Confirm the expected distribution names and SHA-256 values, the CI-wheel comparison or its accepted adaptation, GitHub builder identity and PEP 740 repository/workflow/environment identity. State unavailable or skipped checks explicitly. Report the staging result to the owner before the production decision.

## 5. Approve this production deployment

After staging verification, `publish-pypi` waits for the `pypi` environment review. In this **same release run**, choose **Review deployments**. Before approving, compare the repository, tag, full commit, version and successful staging jobs with the release you intended.

!!! warning "Approval permits production publication"

    Approving this deployment lets the workflow upload to PyPI and publish the GitHub release. [Uploaded filenames cannot be reused](https://docs.pypi.org/publishing/troubleshooting/), even after deletion. If [release immutability](https://docs.github.com/en/code-security/concepts/supply-chain-security/immutable-releases) is enabled, publication also freezes the GitHub tag and assets. Approve only a version you intend to distribute.

Select `pypi`, then choose **Approve and deploy**. For the solo configuration you can approve your own run. With self-review disabled, the other designated reviewer does this. Reject the deployment if it should not ship. Do not bypass the gate or replace the tag.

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

Your release is **production validated** when PyPI publication, its verification and the final GitHub release checks have passed. If PyPI succeeded but the GitHub job failed, say exactly that and follow recovery. For the next intended version, use the shorter [release checklist](../how-to/release.md).
