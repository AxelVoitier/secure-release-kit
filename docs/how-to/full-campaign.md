# Run kit regression on TestPyPI

Use this optional campaign when maintaining the kit and checking hosted behaviour that local tests cannot establish, such as permissions, approval gates, trusted publishing and immutable releases. Normal adoption follows [Install the pipeline](../tutorials/install.md), then validates an [intended first release](../tutorials/first-release.md). You do not need to run these regression cases to finish installation.

## Choose the cases and accept their cost

Before changing the test repository, choose the cases you need for the proposed kit revision. Include their prerequisites, temporary fixture changes and cleanup in that scope. Agree the scope with the repository owner before starting. Finishing the selected cases is the stopping point, even when other cases on this page remain untested.

Use a dedicated dummy repository and a separate TestPyPI package identity, rather than your project's release identities. The campaign creates real tags, packages and GitHub releases. Published versions consume index names and versions, and immutable GitHub releases permanently retain their assets. Refusal cases also leave tags and workflow runs. Reserve fresh versions for the selected cases and obtain the owner's authorisation for those changes. A rerun normally reuses a tag and version, but a fixture that stops after its first upload may require a fresh version.

| Selected work | Audience and cost |
| --- | --- |
| Environment probes | Kit maintainers checking deployment-ref restrictions. Adds a test workflow and a non-release tag, with no package upload. |
| Initial test publication | Kit maintainers needing a hosted baseline for the selected reruns. Consumes a version, signed tag and release, with a deployment approval. |
| Refusals and reruns | Kit maintainers checking the named control. The case table below distinguishes local checks, reused releases and fresh tags or versions. |
| Partial-upload fixture | Kit maintainers checking same-job completion and immutable-release verification. Adds a temporary workflow change and consumes a fresh version and immutable release. |

You control these actions through the test repository's normal process. The release signer creates release tags, the designated reviewer decides each deployment and the administrator controls repository and index settings. Use a branch or PR if your project requires one. Review the concrete diff before applying it.

## Prepare the isolated deployment

For maintenance of the original kit, reuse its existing test repository with the owner's permission. Preserve its tags, releases and history. For an independent deployment, choose your own dummy repository and package name. Set `REPO` to its `OWNER/REPO` and `PROJECT` to its distribution name.

1. Run the [local checks](test.md) against the proposed revision. From the kit root, prepare a disposable copy:

    ```bash
    scratch=$(mktemp -d)
    python3 tools/prepare_testpypi_only.py "$scratch/hosted"
    diff -ru template/_github/workflows "$scratch/hosted/.github/workflows"
    diff -ru template/_github/release-tools "$scratch/hosted/.github/release-tools"
    ```

    Expect a diff in `release.yml` only. Both staging jobs have `if: false`. The gated `publish-pypi` job depends on origin, build and release-tool preflight, checks the CI wheel and uploads to `https://test.pypi.org/legacy/`. Its verifier reads `https://test.pypi.org`. A diff exit status of 1 is normal when it shows these changes. The tool manifest and lock must match their sources exactly, with no diff. Lint the generated copy using the [narrow TestPyPI-only allowance](test.md#lint-a-generated-testpypi-only-copy). That allowance covers these deliberately false conditions, not unrelated lint findings or the normal template.

2. Install the generated workflows under `.github/workflows/` and both generated tool files, `pyproject.toml` and `uv.lock`, under `.github/release-tools/` in the test repository. Preflight, SBOM generation and provenance verification require these tool inputs. For a new dummy package, start with `tests/fixture/`. Its supplied licence is MIT. Choose the licence for your test package and make its `project.license`, source/test SPDX headers and bundled `LICENSE` text agree. Change `project.name` and the distribution lookup in `src/release_pipeline_dummy/__init__.py` to your TestPyPI name. In `pyproject.toml`, set `packages = ["src/release_pipeline_dummy"]` under `[tool.hatch.build.targets.wheel]` so Hatchling still includes that module. Keep the installed-wheel test. Adjust CI's branch trigger if the default branch differs from `main`.
3. Configure the [initial signer](../tutorials/install.md#4-add-your-public-signing-key) and both protected environments. Read back each environment and confirm exactly one deployment-ref policy, of type `tag` and named `v*`, with no branch policy or extra tag policy. The environment **named `pypi` in GitHub** needs a reviewer and administrator bypass disabled. On **TestPyPI**, register the GitHub owner, repository, `release.yml` and that `pypi` environment as the trusted publisher. An existing project owner can add the publisher. For a new name, use a pending publisher and verify ownership after the first successful publish. Keep production PyPI out of this fixture. See [Pending trusted publishers](https://docs.pypi.org/trusted-publishers/creating-a-project-through-oidc/).
4. Have the administrator review the changes, apply them through the test repository's normal process and run `python3 tools/check_repo.py --repo "$REPO"` from the kit checkout. Inspect default-branch protections and both tag rulesets, including their bypass lists. Confirm that default-branch CI builds the sdist, wheel and SBOM and passes its wheel tests. CI skips the three attestation jobs. Inspect the built sdist and wheel to confirm that their licence metadata and bundled text match your chosen licence.

!!! note "What passes through the gate"
    CI and release each call the reusable builder. In release, all six builder jobs run, including attestations for the sdist, wheel and SBOM. After approval, `publish-pypi`, `verify-pypi` and `github-release` run. This topology tests the gated jobs against TestPyPI. It skips `publish-testpypi` and `verify-testpypi`, so the ordinary staging-to-gate dependency and the production PyPI service remain untested.

!!! warning "SBOM links retain the production index"
    The generated TestPyPI-only copy keeps the builder's `https://pypi.org/project/.../#files` SBOM distribution links. Treat this as a known test-adaptation mismatch and inspect the links when checking the SBOM. The upload and verification targets above remain TestPyPI. A production-oriented link does not establish a production upload, and generating this copy does not repair the link mismatch.

## Run the selected baseline checks

Before issuing any release tag, inspect the administrator audit and CI job logs. Confirm that CI calls the builder in this repository. Run the [portable step cases](test.md) with valid and invalid inputs. Proceed only when the checks for your selected cases pass. If your scope ends at deployment preparation, stop here and report it as prepared, with hosted publication untested.

### Check which refs the environments reject

If you selected environment probes, copy `tests/hosted/environment-probe.yml` to `.github/workflows/environment-probe.yml` in the dedicated test repository. Have its owner review and apply it through the repository's normal process. The probe has no publishing permissions. If either environment admits the ref, the job's first step emits an error and fails.

Set `branch` to the test repository's default branch. Create a lightweight tag such as `environment-probe-1` at a commit containing the probe. Use an unused name outside `v*` and have the authorised maintainer push it. Set `probe_tag` to that name. Dispatch the probe for both refs.

```bash
gh workflow run environment-probe.yml --repo "$REPO" --ref "$branch"
gh workflow run environment-probe.yml --repo "$REPO" --ref "$probe_tag"
```

Open both runs. Each job must fail before any step runs, with a message that its environment does not allow the ref. If a job asks for approval, leave it unapproved and stop. If a job reaches its error step, correct the environment policy and rerun the probe before testing releases.

### Publish the first test release

Run this publication only if it is in your selected scope or is a prerequisite for a selected rerun. For each fresh release case use a fresh canonical version. Set `TAG` to `v` followed by the version. Check both destinations before signing:

```bash
git ls-remote --tags origin "refs/tags/$TAG"
curl -sS -o /dev/null -w '%{http_code}\n' \
  "https://test.pypi.org/pypi/$PROJECT/${TAG#v}/json"
```

On a successful remote query, expect no matching ref and HTTP 404. An API or network error leaves availability unknown. In the test checkout, confirm that `origin` points to `$REPO` and that the selected commit is on the protected default branch. Use a prerelease for this baseline. If you selected mutable-release cases, run them before enabling immutability, with the owner's authorisation. If immutability is already enabled, leave it enabled and skip the mutable cases. The signer runs:

```bash
git tag -s "$TAG" -m "$TAG"
git -c gpg.ssh.allowedSignersFile="$PWD/.github/release-signers" verify-tag "$TAG"
git push origin "refs/tags/$TAG"
```

Open the release run for that tag. Confirm that origin checked the signature, protections and successful **tag-push CI** at its SHA. The release builder must verify the attested sdist before building the wheel. While `publish-pypi` waits, inspect the pending deployment and its target. Only the designated reviewer approves it.

After approval, check the publisher's environment recheck, CI wheel comparison and per-file selection. The verifier must match the downloaded digests, verify both kinds of attestation for each distribution, install the project wheel and finish `pip check`. Inspect the release:

```bash
gh api "repos/$REPO/releases/tags/$TAG" \
  --jq '{draft,prerelease,immutable,body,assets:[.assets[]|{name,digest}]}'
```

Expect a published prerelease, excluded from latest, with the [eight expected assets](../reference/workflows.md#github-release-assets). Inspect the SBOM's root package and build components against the **current fixture's** declared licences. Runtime components retain declared version constraints without a resolved version or licence.

## Exercise the selected refusals and reruns

Run only the cases you selected before starting. These are kit regression checks, rather than further installation requirements. Use a separate tag for each case that changes inputs. Wait for each refusal and inspect the **specific failed step**. If an earlier check fails, that attempt has not tested the intended control. The operator can rerun a reviewed job from the run page or select its numeric database ID:

```bash
gh run view "$RUN_ID" --repo "$REPO" --json jobs \
  --jq '.jobs[] | [.databaseId,.name,.conclusion] | @tsv'
gh run rerun "$RUN_ID" --repo "$REPO" --job "$JOB_ID"
```

Use the run ID and job ID from this attempt in the test repository. Each rerun uses the same tagged workflow revision. See [GitHub CLI job reruns](https://cli.github.com/manual/gh_run_rerun).

| Case | Cost | Action | Pass condition |
| --- | --- | --- | --- |
| Mutable release rerun | Reuses the baseline release. | Rerun `github-release` on the successful mutable prerelease. Exercise a changed asset digest in the local release-step test. | The hosted rerun leaves assets and notes alone. The local mismatch fails. |
| Immutable final with notes | Fresh final version, signed tag, approval and permanently retained release assets. | Have the owner enable immutable releases. Prepare one draft with notes for an unused final tag, then sign and approve the release. | Notes survive. The final uses GitHub's legacy latest-selection rule. Fresh immutable verification succeeds inside the publishing job. |
| Tag form and trust | Three fresh tags, including a disposable signing key. | With distinct unused test versions, have the signer supply an unsigned annotated tag, a lightweight tag and a tag signed by a disposable key outside the signer list. | Origin refuses each at its respective annotation or signature check. No release build or upload follows. |
| Name mismatch | Local disposable refs only. | Run the [local tag-object recipe](test.md#check-the-tag-object-name), including its matching-name control. | The matching name passes. The renamed ref fails with `replayed signed tag`. This isolated check does not verify a signature. |
| Failed CI | Temporary test change, fresh signed tag and restoration commit. | Use a fixture commit with a deliberately failing installed-wheel assertion and sign a new tag on that commit. Restore the test in a new reviewed commit afterwards. | Origin refuses the failed tag-push CI. |
| Rejected approval | Fresh signed tag and a rejected deployment. | Reject a pending `pypi` deployment for a fresh tag. | No fixture package or release appears. Use a new tag for another attempt. |
| Protection drift | Local fixtures only. | From the kit root run `python3 -m unittest discover -s tests -p test_portable_steps.py -v`. The fixtures run the actual origin checks with valid rules, a missing reviewer and a tag exclusion. | The valid inputs pass. The invalid inputs fail with the expected reviewer or exclusion message. These checks run locally. |
| Repeat upload | Reuses a completed release, with a fresh approval. | On an ordinary completed release, rerun `publish-pypi`. | A fresh approval is required. Each existing file matches, the upload action is skipped and verification passes. |
| Conflicting drafts | Local fixtures only. | From the kit root run `python3 tools/check_release_drafts.py`. It supplies two drafts for the same tag through the local GitHub CLI double. | Expect `PASS visible duplicates`. The real release step refuses the list before upload or publication. |
| Second signature format | Temporary signer trust, fresh signed tag, version and release. | If both formats are available, authorise a test signer in the other format, refresh the checksum and sign a fresh tag. | Origin accepts the configured format. Remove temporary trust through the [signer rotation procedure](signers.md). |

For the hidden-duplicate case run `python3 tools/check_release_drafts.py` locally. In the hidden case the fixture expects the by-ID asset check to stop the release before publication. The printed `PASS` means it observed the refusal. Report this separately from the visible-draft case.

## Complete a partial upload within one publishing job

If you selected this fixture, use an unused version, immutable releases enabled and a dedicated **test-only** revision of the generated workflow. A matching hash establishes file identity, but verification also requires the expected publisher's PEP 740 attestation. An sdist uploaded manually cannot establish this result.

1. In the generated `publish-pypi` job, insert the following shell step after `*check-ci-wheel` and before `*hash-rule`. Set `FIXTURE_VERSION` in this step's YAML `env:` to the **literal unused version** chosen for this test. The step must refuse all other versions.

    ```bash
    set -eu
    test "$INDEX" = https://test.pypi.org
    test "$UPLOAD_URL" = https://test.pypi.org/legacy/
    test "$VERSION" = "$FIXTURE_VERSION"
    name=${SDIST%-"$VERSION".tar.gz}
    status=$(curl -sSL --max-time 15 -o /dev/null -w '%{http_code}' \
      "$INDEX/pypi/$name/$VERSION/json")
    test "$status" = 404
    mkdir partial-upload
    cp "dist/$SDIST" partial-upload/
    ```

2. Immediately after this step, copy the normal publisher's exact pinned `uses:` line into a new step. Give it `repository-url: https://test.pypi.org/legacy/`, `packages-dir: partial-upload/` and `attestations: true` under `with:`. Omit the normal publisher's condition on the hash-rule output, since that step runs later. This upload of the sdist uses the same workflow identity and protected environment as the eventual wheel upload.
3. Add one shell step to wait for that specific file. It must see exactly the sdist and its expected SHA-256 before the ordinary hash rule runs.

    ```bash
    set -eu
    name=${SDIST%-"$VERSION".tar.gz}
    url="$INDEX/pypi/$name/$VERSION/json"
    json="$RUNNER_TEMP/partial-index.json"
    deadline=$((SECONDS + 300))
    while (( SECONDS < deadline )); do
      remaining=$((deadline - SECONDS))
      (( remaining > 0 )) || break
      limit=$((remaining < 10 ? remaining : 10))
      status=$(curl -sSL --max-time "$limit" -o "$json" -w '%{http_code}' "$url")
      case "$status" in
        200)
          if jq -e --arg name "$SDIST" --arg sha "$SDIST_SHA256" \
            '(.urls | length) == 1 and .urls[0].filename == $name
             and .urls[0].digests.sha256 == $sha' "$json"; then
            exit 0
          fi
          ;;
        404) ;;
        *) echo "TestPyPI returned HTTP $status"; exit 1 ;;
      esac
      remaining=$((deadline - SECONDS))
      (( remaining > 0 )) || break
      sleep "$((remaining < 5 ? remaining : 5))"
    done
    echo "The expected sdist did not become visible within five minutes"
    exit 1
    ```

4. Leave the existing `*hash-rule` and `*publish` steps in place. Review the whole fixture diff against the generated workflow before the owner deploys it. The signer tags this revision. At the gate the reviewer authorises both TestPyPI uploads. Expect the normal hash rule to skip the identical sdist and select only the missing wheel. Require successful file and publisher verification for **both** distributions.
5. Check that `github-release` publishes and verifies the immutable release inside its 300-second deadline. Read the release metadata and asset digests, then rerun only `github-release`. Expect the rerun to compare the eight digests and verify the immutable release with its own workflow token. Compare the metadata and digests afterwards. Notes and assets must still match.

If the fixture stops after uploading the sdist, do not rerun its publisher unchanged. Its initial absence check rejects the existing version before the normal recovery rule runs. Inspect the TestPyPI file and the failed step, and report this case as incomplete. Obtain authorisation to repeat it with a fresh fixture version and signed tag. The [ordinary partial-upload rerun procedure](recover.md#when-an-upload-fails-partway) applies to the generated workflow without these extra fixture steps.

An uninterrupted run demonstrates selection of a missing wheel when the sdist already exists within the same publishing job. It does not demonstrate recovery from an interrupted publisher job. If immutable verification expires after publication, the release may already be public. Follow [Recover a failed release](recover.md#when-only-the-github-release-fails). A later verification on a workstation cannot establish that the hosted attempt passed.

## Return the test repository to its baseline

Remove any temporary fixture changes and signer trust introduced by your selected cases through the test repository's normal review process. Compare its four workflows with a newly generated TestPyPI-only copy, accounting for intentional local adaptations. Read back the protected environments, signer checksum and tag rulesets. Keep test-only workflows confined to the test repository and temporary copy. Preserve published versions and tags.

## Interpret the results

A case passes only if it reaches and exercises its intended control. An earlier failure leaves that case incomplete. Record the kit revision, installed files, fixture adaptations and case results so later maintainers can tell which hosted behaviour was tested.

A passing gated TestPyPI upload establishes the publisher identity for this repository and environment. Production PyPI, the ordinary staging-to-gate sequence and private or cross-repository deployments remain untested by this topology. A selected campaign's completion does not establish release readiness. If any known unresolved issues affect the kit or deployment, review them separately before deciding whether to release.

??? note "Agent checks"

    Preserve existing signers and unrelated project settings when preparing the fixture. Stop after the selected cases and their cleanup. Report cases that passed, failed or remained incomplete, distinguishing preparation from exercised publication. Obtain a new scope decision from the owner before adding cases, fixture changes or releases. An evidence archive is not required.
