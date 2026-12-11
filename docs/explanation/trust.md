# Trust and limits

With the kit’s default controls, a successful release traces the file an index serves back to a particular build of a signed release tag and identifies the workflow that published it. A wheel can satisfy those checks and still contain a bug or malicious code. The tests, the people who review changes and the dependencies that produce the wheel still matter. For the path the file takes, see [How a release moves through the pipeline](architecture.md).

## Project and platform limits

### Package builds

The shipped and tested route builds one pure-Python wheel on an Ubuntu runner. That wheel can be installed across platforms without compiling a native extension. A platform-specific wheel may build on the runner too, but this has not established coverage for other operating systems or architectures. Publishing several platform wheels requires builders and tests for each target, plus separate digests, attestations and release assets. It is a pipeline adaptation, rather than a different test command.

The builder accepts an explicit PEP 517 build backend. An in-tree `backend-path` is rejected by the shipped checks. Build dependencies and runtime dependencies need compatible wheels by default, so dependency code does not execute during lock resolution or the verifier’s dependency installation. Source-only dependencies have documented adaptations. See [Adapt the pipeline to your project](../how-to/adapt.md) for CI, versioning and dependency changes, including what each edit changes about the resulting guarantees.

### GitHub features

The full pipeline uses GitHub rulesets, protected-environment approval and artifact attestations. Public GitHub.com repositories support the required features. Private or internal repositories need GitHub Enterprise Cloud for the complete combination. A private repository on Free, Pro or Team cannot run the full pipeline with those controls. See GitHub’s [attestation availability](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) and [environment availability](https://docs.github.com/en/actions/how-tos/deploy/configure-and-manage-deployments/manage-environments) for the current plan restrictions.

For a project that will become public, files and available CI can be prepared while private. Configure the remaining controls after the visibility change and before releasing. GitHub Enterprise Server lacks the required attestations. Changing the reusable-workflow call syntax permits a builder-only evaluation, not the complete attested release route.

### Project policy choices

Signed tags, the `v` prefix and the exact canonical version spelling are defaults chosen by this kit. Your project owns its installed workflows. See the [signature-policy adaptation](../how-to/adapt.md#release-without-signed-tags) and [tag-format adaptation](../how-to/adapt.md#use-a-different-tag-format) for deliberate changes and their consequences. PyPI package versions must still follow its public version scheme, even if the Git tag uses another spelling.

## Who can authorise a release?

The origin check verifies a signature over an annotated tag, including the name inside the signed object. It checks that the tag points to the expected commit and that the commit belongs to the default branch's history. A valid signature identifies a key on the project's current signer list. The project relies on its release signers to control those keys and on its branch protections and reviewers to control what reaches that history.

The workflow reads signer files from the default branch and checks their names and digests against the repository variable `RELEASE_SIGNERS_SHA256`. Changing only one side fails the check. The independence of those two controls depends on repository access. In an organisation repository, a user with write access can change an Actions repository variable. The digest comparison alone therefore cannot demonstrate approval by a second person. See [GitHub repository roles](https://docs.github.com/en/organizations/managing-user-access-to-your-organizations-repositories/managing-repository-roles/repository-roles-for-an-organization) for the permissions attached to each role.

The workflow can see which tag rules apply and whether the rules exclude any tags. A repository administrator must audit who can bypass them, because the workflow token cannot read the bypass lists. The workflow also checks for a required reviewer on the `pypi` environment. It rejects an explicit `can_admins_bypass: true`. A missing field passes that test.

These observations describe what the API exposes at the time of the check. Administrators still control the repository and its protections. In a project maintained by one person, the pause for approval can involve the same person who signed the tag.

## What happens if a build tool misbehaves?

A dependency that runs on a hosted runner can change the files and processes in that job. A later check in the same job can catch a packaging mistake, but cannot give independent assurance about that dependency. The kit gives publishing identities and signing permissions to separate jobs that handle files without executing package code. It relies on GitHub to isolate those jobs, enforce their token scopes and deliver job outputs. It also trusts the pinned actions that handle privileged operations.

The job token and the Actions runtime token have different permissions. Even a job with `permissions: {}` can write artifacts and caches through the runtime token. The template does not restore a build cache. When it transfers a file, the consumer hashes the downloaded bytes against a digest carried in a separate job output. An artifact's uploader-supplied digest alone would let the same party provide both the file and its description. A substituted artifact whose hash differs stops the release. A matching hash establishes agreement with the producer's output, including when the producer itself was faulty.

The build lock records exact versions and hashes. By default, the builder resolves it using wheels only and records its digest before any build dependency runs. A fresh wheel job checks the lock inside the sdist against that earlier value. Allowing source builds during resolution gives dependency code a chance to run before that value exists. Even with the default, a correctly locked backend can produce a compromised distribution. The distribution's digest records exactly what that backend produced.

The index verifier follows the same timing principle for publisher provenance. It fetches the provenance, checks its publisher identity and records its digest before running the third-party signature-verification tool. The GitHub release job checks the transferred provenance against that earlier digest. This preserves the provenance bytes selected before the tool ran, while still relying on the tool to verify their signatures correctly.

The build cooldown limits which uploads can enter the lock, using the tagged commit's timestamp as its reference. A newly uploaded dependency ordinarily has to age before a build can pick it up. An exact direct pin can exempt that package, and setting the cooldown to zero removes the waiting period. Neither age nor a matching hash measures the quality of the code. The SBOM and signature-verification tools have a separate committed uv lock. Its updates resolve with a rolling seven-day upload cooldown, and reruns install the locked versions and hashes using wheels only. The workflow still relies on those tools to report accurate results. See [Configuration and pins](../reference/configuration.md) for these policies.

The SBOM job needs `contents: read` to fetch the tool manifest and lock. The tool-consuming jobs sparsely check out only those two data files, with persisted Git credentials disabled, and copy them into a temporary project before installation. They use `github.workflow_sha`, which selects the workflow revision for the supplied same-repository calls. If adapting the kit to a separately pinned external reusable workflow, explicitly bind the tool-input repository and revision to that external workflow too. The supplied checkout context must not be assumed to select an external builder repository.

## What do the signatures say?

Two valid signatures over the same distribution answer different questions.

| Evidence | What the verifier checks |
| --- | --- |
| GitHub build attestation | The file digest belongs to a build by this repository's `build.yml` for this tag and commit on a GitHub-hosted runner. |
| Index provenance (PEP 740) | The provenance names this repository, `release.yml` and the expected publishing environment. The verifier checks the attestation signatures against the downloaded distribution. |

This distinction matters during recovery. An index can already hold the right file with the right digest. That lets the publisher skip uploading it again. If the file lacks the expected publisher provenance, however, index verification still fails. A matching digest cannot tell who uploaded it. See [Recover a failed release](../how-to/recover.md#when-an-upload-fails-partway) for the per-file decision after a partial upload.

Project CI tests the wheel from its own build. The default comparison hashes the wheel from each qualifying CI run and compares it with the release wheel. Equality establishes that CI tested the wheel bytes for **this release**. It leaves open whether a build elsewhere or at another time produces identical files. If the project removes that optional comparison, a successful tag CI run still establishes that the tested build passed. The release no longer checks whether it ships those same bytes.

The workflow also depends on services remaining available. For example, a failed CI run on a branch with the same name as the tag can block the poll if it has the same commit. Index outages can interrupt verification after an upload. Refusing to continue protects later steps, but cannot undo publication or guarantee that a release will finish.

## What has run on a hosted service?

Targeted hosted tests on 17 November 2026 used the predecessor workflow template. No corresponding maintained-kit revision is established, so these results describe the predecessor’s behaviour rather than validation of a current kit checkout. They exercised a pure-Python package in a public repository, with the gated `pypi` publisher redirected to TestPyPI and the separate staging jobs skipped. The publisher waited for human approval and compared the release wheel with CI’s wheel. A trusted-publisher fixture uploaded the matching sdist before the normal publisher selected and uploaded the missing wheel. Both files passed distribution and provenance verification. This demonstrated same-job partial-upload completion, not recovery after an interrupted job.

Those tests verified a fresh immutable GitHub release under its publishing job’s token. A rerun checked the existing eight assets and verified the release again. Earlier immediate checks failed for an unknown reason. Local tests cover deadline failure and rejection of a draft whose assets landed on a hidden duplicate.

On 3–4 December 2026, an installation from public kit revision [`e901be66488fe7c1073a1c1324927b275a662ffc`](https://github.com/AxelVoitier/secure-release-kit/commit/e901be66488fe7c1073a1c1324927b275a662ffc) exercised the same TestPyPI-only topology in a public dummy repository. The test copy adapted CI to the `validation-2026-12` default branch and used an MPL-2.0 fixture. Mutable and immutable publication, repeat uploads and release-job reruns passed. Repeating the publisher required fresh approval, skipped both matching distributions and passed verification.

In the [immutable final’s GitHub release job](https://github.com/AxelVoitier/release-pipeline-dummy/actions/runs/47199920808), the first verification call reported no attestations and the second succeeded within the configured deadline. Its release-job rerun succeeded on the first verification call and preserved the release metadata and eight assets. These observations establish neither a hosted verification latency guarantee nor behaviour at deadline exhaustion.

The December campaign also observed branch and non-release-tag environment refusals, rejected unsigned annotated tags, lightweight tags and an untrusted signer, and [refused a release whose tag CI failed](https://github.com/AxelVoitier/release-pipeline-dummy/actions/runs/47333959047). It did not repeat the earlier trusted partial-upload fixture or exercise rejected approval, a second signing format or maintenance-service activation.

Production PyPI publication, the separate staging-to-gate path, private-repository protections and a complete cross-repository package build remain untested. Hosted results apply to the stated revision, adaptations and paths. Compare those with your selected checkout and configuration before reusing a result. Completing selected tests does not establish release readiness.

Two source limitations remain relevant to adoption. The [environment-policy guard does not enforce the exactly-one count](../reference/workflows.md#release-jobs), so inspect the saved policies during installation. The TestPyPI-only adaptation retains [production PyPI distribution links in its SBOM](sbom.md#which-release-does-it-describe), which can lead readers to the wrong index. Correcting these limits requires source changes. The SBOM links do not demonstrate production uploads.


## What can a downstream user claim?

The kit targets SLSA Build L2, where a hosted platform generates signed build provenance that a consumer can verify. Build L3 adds stronger isolation and protection against a build influencing its own provenance. The project repository controls its copy of the builder. Moving that builder to a separately controlled repository and verifying its identity would change the trust boundary. The template makes no L3 or certification claim. See the [SLSA Build track](https://slsa.dev/spec/v1.2/build-track-basics) for the level requirements.

The release SBOM identifies the package, its locked build dependencies and its declared runtime requirements. Runtime version ranges do not tell a downstream user which versions or licences an installation will contain. Support commitments and vulnerability handling belong to the project that ships the package.

## Release evidence and the CRA

A release’s SBOM and provenance can support a product assessment. They do not determine whether the EU Cyber Resilience Act applies to a project, set its support period or show that vulnerabilities are handled throughout that period. The package owner supplies or arranges any applicability assessment separately from installing the kit.

For an assessment starting point, see the European Commission’s [CRA implementation FAQ](https://digital-strategy.ec.europa.eu/en/library/cyber-resilience-act-implementation-frequently-asked-questions) and [open-source guidance](https://digital-strategy.ec.europa.eu/en/policies/cra-open-source). An assessment record can state the owner’s conclusion, its basis and unresolved questions. The licence alone is insufficient to classify a project. The [CRA’s Article 13 and Annex I](https://eur-lex.europa.eu/eli/reg/2024/2847/2024-11-20/eng) describe obligations that release evidence may help address.
