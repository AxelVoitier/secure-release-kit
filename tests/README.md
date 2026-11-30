# Run the portable checks

Run these commands from the kit repository root with Python 3.11 or later,
PyYAML, Bash, Git, GNU coreutils and `patch` available. Workflow-step tests
use the suite's own `gh` double and local fixtures, so they can exercise API
responses without contacting GitHub or a package index. For help choosing
checks for a particular change, see [Test a pipeline change](../docs/how-to/test.md).

## Check each update

```bash
python3 tools/quick_checks.py
```

Exit status 0 means that the three template workflows parse and all local
unit and step tests pass. Missing linters print `SKIP`. To require both
linters, install `actionlint` and `zizmor`, then run:

```bash
python3 tools/quick_checks.py --require-linters
```

Actionlint checks the templates with the current `$/` syntax exception,
then an expanded temporary deployment copy without that exception. The
command also runs `zizmor --offline`. Review the exception when actionlint
gains support for the self-repository workflow form. A skipped linter does
not count as a passed lint check.

For changes to the Python tools or tests, also run the following checks.
Pyright uses the project's `.venv`, which must contain PyYAML.

```bash
ruff check tools tests
ruff format --check tools tests
pyright
```

## Test a changed step

```bash
python3 -m unittest tests/test_portable_steps.py -v
```

These cases execute the template's tag validation and CI wheel comparison
through `tools/runstep.py`. A canonical prerelease tag and a matching CI
wheel pass. A noncanonical tag and a different wheel fail with the
workflow's error. The tests also check that preparing a hosted TestPyPI
copy leaves the template intact. Add an accepted and a rejected input for
each control you change.

For index behaviour, serve test distributions from `DIR` with
`python3 tools/miniindex.py DIR PORT`. This stand-in implements version
listings and downloads, but has no Integrity API for PEP 740 verification.

## Prepare a TestPyPI-only hosted copy

Use a new output directory. The command refuses to overwrite one:

```bash
python3 tools/prepare_testpypi_only.py /tmp/kit-testpypi-only
diff -u template/_github/workflows/release.yml /tmp/kit-testpypi-only/.github/workflows/release.yml
```

The command copies the three workflows and applies
`tests/hosted/testpypi-only.patch`. In that copy, the gated `publish-pypi`
job uploads to TestPyPI and the staging jobs are skipped. The preparation
checks cover the upload and index URLs, job dependencies and CI wheel
comparison. A patch mismatch exits nonzero and removes the attempted copy.
Review the diff before installing it in an authorised test repository.

Register that repository's `pypi` environment as the TestPyPI trusted
publisher. Keep both protected environments because the workflow checks
both, even though this copy skips staging. The kit leaves the choice of
test repository and TestPyPI project to the maintainer. Follow
[Run the full TestPyPI campaign](../docs/how-to/full-campaign.md) for setup,
release cases and recovery tests.

Hosted tests establish whether OIDC, environment approval, runner
permissions, attestations and publication work on the real services. Run
an authorised hosted test when a change affects those behaviours, and
keep the test-only patch and signer files out of `template/_github/`.
