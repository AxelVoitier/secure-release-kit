# Run the portable checks

Start with quick checks for each update, add targeted cases for the control you
changed, and use hosted checks when the claim depends on GitHub or a package
index. [Test a pipeline change](../docs/how-to/test.md) has the detailed recipes
and completion checks for each level.

## Run the quick checks

From the kit's Git checkout root on Linux, use Python 3.11 or later, Bash, Git,
GNU coreutils, `patch` and `uv`:

```bash
uv sync --locked --group docs
source .venv/bin/activate
python3 tools/quick_checks.py
```

The locked environment supplies PyYAML. Expect three template workflows to
parse and all local unit and step tests to pass. Missing linters print `SKIP`,
which means they were not checked. For workflow changes, install `actionlint`
and `zizmor` on `PATH`, then require both:

```bash
python3 tools/quick_checks.py --require-linters
```

The command checks raw templates with the `$/` compatibility exception,
checks an expanded disposable deployment copy without that exception, and runs
zizmor offline. See the [quick-check procedure](../docs/how-to/test.md#run-the-quick-checks)
for reviewing the actionlint exception, Python tool checks and pin comparisons.

These checks target the kit's templates. For an adopting project, also lint and
exercise the actual installed workflows. Follow
[Check the installed files as well](../docs/how-to/test.md#check-the-installed-files-as-well),
including any files across which the project split its CI. `expand_anchors.py`
rewrites its argument in place, so expand disposable copies.

## Exercise a changed control

With the kit environment active, run the portable step cases from the kit root:

```bash
python3 -m unittest discover -s tests -p test_portable_steps.py -v
```

The suite exercises tag validation, CI wheel comparison and environment guards,
and checks preparation of the hosted TestPyPI copy. Add an accepted input and a
rejected input for each changed control, checking the specific output or error.
Use the [targeted recipes](../docs/how-to/test.md#exercise-the-changed-control)
for installed workflows, repository settings, draft selection, index hashes and
signer checks.

Workflow-step cases use the suite's local `gh` double and fixtures.
`tools/runstep.py` executes one shell step with supplied inputs, rather than a
complete Actions job. `tools/miniindex.py DIR PORT` serves local version listings
and downloads but has no Integrity API for PEP 740 verification. These helpers
cannot establish OIDC, attestation identity, approval gates, runner permissions
or actual publication. See [Tool interfaces](../docs/reference/tools.md) for
their inputs and limits.

## Select hosted checks

Run an authorised hosted check for the affected service behaviour. For broader
kit-maintainer regression, choose cases from the optional
[TestPyPI campaign](../docs/how-to/full-campaign.md) before starting. Use separate
dummy repository and package identities. Hosted publication consumes tags and
versions, and immutable releases permanently retain their assets.

The campaign uses `tools/prepare_testpypi_only.py` to prepare a new local copy,
without deploying it. In that copy, the gated `publish-pypi` job targets TestPyPI
through the GitHub environment named `pypi`, while the separate staging jobs are
skipped. Both protected environments are still required. This checks the gated
leg against TestPyPI, leaving the ordinary staging-to-gate dependency and
production PyPI untested. Follow the campaign's setup and known-limit guidance,
including its SBOM link mismatch, and the
[generated-copy lint recipe](../docs/how-to/test.md#lint-a-generated-testpypi-only-copy).
Keep test-only patches and signer files out of `template/_github/`.

Installation or an update does not automatically start a full campaign.

<details>
<summary>Agent checks</summary>

Stop at the agreed scope and report what passed, failed or remains untested.
An evidence archive is not required.

</details>
