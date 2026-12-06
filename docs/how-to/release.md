# Publish a release

For an installed pipeline, use this repeat-release checklist. For a guided walkthrough, follow [Publish your first release](../tutorials/first-release.md).

**Pushing the tag starts a real TestPyPI upload.** Uploaded filenames cannot be reused for different bytes, even after deletion. Approving the later `pypi` deployment permits production publication to PyPI and GitHub.

## Choose the commit and version

Work in your project checkout:

- Select the reviewed commit you want to release from the remote default branch.
- Confirm that the package metadata or Git-derived version produces the exact intended version. Use its [canonical tag spelling](../reference/workflows.md#tag-and-version), such as `v1.4rc1` for `1.4rc1`.
- Check that the tag is unused locally and on the remote, and that the version is unused on both TestPyPI and PyPI. Never reuse a deleted version. For a new project, confirm its pending publisher settings.
- To prepare release notes in advance, save one GitHub draft for this tag, without assets. Leave it unpublished so the workflow can attach and check the files before publication. Notes remain editable, unsigned administrative text. Without a draft, the release body starts empty.

## Sign and push one tag

Set `tag` and `commit` to the chosen tag name and full commit ID. With your [configured signing key](signers.md), run:

```bash
git tag -s -m "Release $tag" "$tag" "$commit"
```

If a tool supplies a Markdown tag message, replace the tag creation command with:

```bash
git tag -s --cleanup=verbatim -F notes.md "$tag" "$commit"
```

`--cleanup=verbatim` preserves lines beginning with `#`. Enter any signing passphrase yourself. Push the release ref:

```bash
git push origin "refs/tags/$tag"
```

Your release-tag rules prevent replacing or deleting the pushed tag. Different release bytes require a new version and tag.

??? note "Agent checks"

    Before pushing, an AI agent must verify `origin`, fetch the remote default branch and tags, confirm the selected full commit ID and check tag and version availability. After the authorised signer creates the tag, verify its signature and peeled commit:

    ```bash
    git -c gpg.ssh.allowedSignersFile="$PWD/.github/release-signers" verify-tag "$tag"
    git rev-parse "$tag^{commit}"
    ```

    SSH uses this checkout's allowed-signers file. GPG uses the local public keyring. Confirm the approved signer and exact commit. The workflow independently verifies against the pinned default-branch signer files. Stop on a mismatch. Tag creation, pushes and deployment approval require the maintainer's authorisation.

## Inspect staging and approve this run

1. Open Actions and find the tag's CI push run and release run. Check their repository, tag and full commit. CI must pass its wheel tests.
2. Follow `origin-check`, the attested `build`, `publish-testpypi` and `verify-testpypi`. Confirm successful digest, build-attestation, publisher-provenance and installation checks. Compare TestPyPI's distribution filenames with the run. For a new project, this upload creates it through its pending publisher.
3. When `publish-pypi` waits for review, recheck the repository, tag, full commit, version and successful staging jobs in **this release run**. Select `pypi` and **Approve and deploy** if you intend to publish those files. If self-review is allowed, you can approve your own run. With self-review disabled, another reviewer must approve.

Reject a deployment that should not ship. If any job fails, use [Recover a failed release](recover.md) before approving or retrying.

## Confirm both destinations

Wait for `publish-pypi`, `verify-pypi` and `github-release` to pass:

- On PyPI, compare the version, both filenames and SHA-256 digests with builder outputs. Confirm `verify-pypi` passed its digest, build-attestation, publisher-provenance and installation checks.
- On GitHub, check the [eight expected assets](../reference/workflows.md#github-release-assets): the sdist, wheel, SBOM, three Sigstore bundles and two PyPI provenance files. Confirm that the asset-digest check and final publication step passed. For an immutable release, the final step must also pass `gh release verify`.

Check the expected [prerelease and latest flags](../reference/workflows.md#github-release-assets).

If PyPI succeeded but GitHub verification failed, follow [recovery](recover.md).

??? note "Agent checks"

    Report the version, publication destinations and any failed or unavailable checks. Distinguish a successful PyPI publication from a failed GitHub release verification.
