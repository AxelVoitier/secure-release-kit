# Secure Release Kit

The kit gives Python package maintainers a set of GitHub Actions workflows to copy into their own repository. Your CI tests a wheel. When an authorised signer pushes a release tag, the release workflow checks the tag and the CI result, builds the source distribution and wheel, and stages them on TestPyPI. It verifies the files that TestPyPI serves before asking a reviewer to approve publication. After approval, it publishes and verifies the same files on PyPI, then publishes a GitHub release with the distributions and their supporting evidence.

Each release includes signed build attestations, verified index publisher provenance and a software bill of materials (SBOM). The attestations identify the build and publishing workflows responsible for the files. The SBOM lists the package, its locked build dependencies and its declared runtime requirements.

Jobs that execute package code run separately from jobs with publishing or attestation-signing credentials. When files cross job boundaries, consumers check their bytes against producer hashes carried separately as job outputs. With the default CI-wheel comparison, the published wheel must also match the exact bytes CI tested. Pinned tools and hash-locked build dependencies support repeatable builds, while the comparison establishes byte equality for this release. These checks do not prove that every rebuild will match or that a build backend is harmless. Attestations establish identity, not code quality. See [Trust and limits](explanation/trust.md) for the guarantees, assumptions and hosted test coverage.

Your project owns its copy. You choose who can sign a tag and who can approve publication. You also decide when to bring an upstream change into your workflows.

## Where to start

For a new deployment, follow these tutorials in order:

1. [Install the pipeline](tutorials/install.md) in your own package repository.
2. [Publish your first release](tutorials/first-release.md), from a signed tag through staging, approval and publication.

| If you want to… | Start here |
| --- | --- |
| Audit the pipeline | Follow a file through the [release architecture](explanation/architecture.md), then find the checks behind each claim in [Safeguards](reference/safeguards.md). |
| Operate an installed pipeline | [Publish a release](how-to/release.md) walks through tagging and approval. If a job stops, use [Recover a failed release](how-to/recover.md). |

The kit uses the [Mozilla Public License 2.0](https://www.mozilla.org/MPL/2.0/). Only the latest kit release receives security fixes. Each adopting project sets its own support policy.
