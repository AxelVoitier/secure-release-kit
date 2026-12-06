# release-pipeline-dummy

This minimal package exercises the secure release pipeline's build, installed-wheel
test and publication checks. Its distribution name is `release-pipeline-dummy`,
and its Python module is `release_pipeline_dummy`.

Hosted tests use a dedicated test repository and TestPyPI package identity, so
their tags, packages and releases stay separate from a real project's releases.
The supplied name is a fixture identity, not a production package name. Do not
upload this dummy package to production PyPI.

The fixture's `LICENSE`, `project.license` in `pyproject.toml` and source/test SPDX
headers declare MIT. This is separate from the kit's MPL-2.0 licence. A package
using the pipeline has its own licence choice. Its `LICENSE` text, packaging
metadata and SPDX headers must agree with that choice, including the licence
metadata and bundled text in the built sdist and wheel.

The [TestPyPI campaign](../../docs/how-to/full-campaign.md#prepare-the-isolated-deployment)
describes the identity and packaging adaptations needed for a hosted test copy.
