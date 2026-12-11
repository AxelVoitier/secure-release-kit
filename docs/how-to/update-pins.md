# Update tool pins

Use this guide to review and update tool pins in the kit or an adopting project. Update proposals identify candidates, but each change needs review against the release pipeline. If an advisory affects an installed version, pause deployment while you decide how to resolve it.

## Choose the requested updates

Work from the kit root or the adopting project root. In Bash, set `wf=template/_github/workflows` in the original kit, or `wf=.github/workflows` in an adopting project. Adjust the CI path if the deployment uses its own workflow. List every occurrence before editing.

```bash
rg -n 'uses:|PYTHON_VERSION:|UV_VERSION:|keep in sync with UV_VERSION|DEFAULT_BUILD_COOLDOWN_DAYS:' \
  "$wf"/{build,ci,release,release-tools}.yml
cat "$wf/../release-tools/pyproject.toml"
```

Use existing update proposals as leads, checking their target branch and proposed versions against the files you are editing. Read the publisher's release notes and advisories, check the release date and choose a stable version at least seven days old. Check the action publisher's repository, Python release pages, uv's GitHub releases and both projects on PyPI as applicable. Review breaking changes against the actual runner, Python version and options used in the workflow. See [Configure notifications and scans](notifications.md) for update discovery and [Workflow pins](../reference/configuration.md#workflow-pins) for the current values.

## Update release Python manually

Renovate does not update the release pipeline's Python pin. Its Python datasource
has no release timestamp, and a Python release can precede its availability in
the pinned uv. Check the exact stable version's release date on
[Python.org](https://www.python.org/downloads/) and require at least seven full
days before adopting it. Record the source and date in the change description.

On the release runner's operating system and architecture, use the exact
`UV_VERSION` from the workflows to run the following in a fresh temporary
installation directory. Replace the example candidate with the version under
review and check `uv --version` against the workflow pin first.

```bash
candidate=3.14.6
uv --version
python_install_dir=$(mktemp -d)
UV_PYTHON_INSTALL_DIR="$python_install_dir" uv python install "$candidate"
UV_PYTHON_INSTALL_DIR="$python_install_dir" uv run --no-project \
  --python "$candidate" python -c 'import platform; print(platform.python_version())'
```

Require the reported version to equal the candidate. A local check on another
platform does not establish availability on the release runner. If the pinned uv
cannot install it, keep the current Python pin or review a uv update separately.
Change `PYTHON_VERSION` in `build.yml` and `release.yml` together. If the Python minor version changes, align `requires-python` in the release-tool manifest and regenerate its `uv.lock` with the pinned uv. Renovate leaves this constraint under manual maintenance too. Require the release-tool preflight to pass for the new combination. Keep browser,
documentation and supported-test-matrix interpreters under their own policy.

## Verify each action commit

For each proposed action SHA, look up the exact release tag in the publisher's repository. For example, these commands show how to review the kit's checkout pin. Substitute the action repository and the exact candidate release tag for an update.

```bash
action_repo=actions/checkout
tag=v7.0.1
git ls-remote --exit-code "https://github.com/$action_repo.git" \
  "refs/tags/$tag" "refs/tags/$tag^{}"
```

An annotated tag produces two lines. Use the commit on the line ending in `^{}`. A lightweight release tag pointing directly to a commit produces one line. Require a match with the full commit ID in the proposed `uses:` edit. Stop if the tag is missing or the IDs disagree. Review the changes between the old and new commits, particularly changes to inputs, outputs and permissions. Update every use of that action and the release tag in its adjacent comment.

## Change all copies of a pin

| When changing | Files to edit together |
| --- | --- |
| Python for the release pipeline | Set the same `PYTHON_VERSION` in `build.yml` and `release.yml`. The project's supported CI test matrix is a separate choice. |
| uv | Set `UV_VERSION` in both workflows and the literal `version:` input to `setup-uv` in `ci.yml`. The commit for the `setup-uv` action is a separate pin. |
| SBOM tool | Update `cyclonedx-bom==VERSION` in the tool manifest’s `sbom` group and regenerate the adjacent `uv.lock`. |
| Package attestation verifier | Update `pypi-attestations==VERSION` in the tool manifest’s `verify` group and regenerate the adjacent `uv.lock`. |

## Review the release-tool lock

The tool project is `template/_github/release-tools/` in the kit and
`.github/release-tools/` in an adopting repository. Renovate’s native `pep621` manager handles the tool manifest and generates the adjacent uv lock update in the same proposal. It is scoped to the release-tool project, leaving the package’s own dependency policy separate. Its Python constraint remains manual. Review both files together,
including added, removed and upgraded transitive dependencies. Each adopting
repository can review and merge its tool updates independently of an upstream
kit release.

For a manual update, use the workflow’s pinned uv version, edit the dependency
group in the manifest, then run `uv lock --directory "$wf/../release-tools"`.
Keep `[tool.uv].exclude-newer = "7 days"` when resolving updates. Do not edit the
generated lock by hand or restore the retired fixed cutoff.

Require release-tool preflight to pass. It checks manifest/lock consistency and
launches both tools using locked, wheel-only installations. Also exercise SBOM
generation and attestation verification when their tools or dependencies change.
Keep the package’s build cooldown and the builder’s fallback unchanged. Those
settings govern build dependencies relative to the package commit time.

## Check the changed files

Repeat the inventory command and compare the duplicate values. Check that the diff contains only the requested pin updates and their corresponding documentation.

When maintaining the original kit, update the pin table in the configuration reference alongside the workflow edits. Also update the installation tutorial’s pinned CI example whenever its action SHAs, release comments or uv version change. Keep the runtime-licence scanner example aligned with the kit’s `cyclonedx-bom` version and check that its command still works. Search the affected documentation for the old pin literals, for example:

```bash
rg -n --fixed-strings 'OLD_PIN_LITERAL' docs
```

Inspect matches before editing. The checkout tag used as an illustration in this guide and immutable action-documentation links in the rationale and adaptation guides can intentionally describe a particular revision. Keep those references when they still serve their purpose.

In an adopting project, note intentional pin differences in any existing [deployment notes](../reference/deployment-notes.md). Keep the upstream source revision as the comparison baseline for a local pin update.

In the original kit, run its quick suite on the changed templates. For an adopting project, run the upstream kit's suite, then lint and test the installed files using the [installed-file checks](test.md#check-the-installed-files-as-well). The quick suite always reads the kit's own templates.

Where an update changes a step's behaviour, exercise it with a valid input and one it must reject. For example, a verifier update needs an accepted file and a file with the wrong digest or identity. A local rejection exercises the corresponding check, while establishing that an index serves a valid attestation for a hosted release needs an authorised TestPyPI run.

For an independent deployment, use matching upstream checks where applicable and identify hosted behaviour you left untested. Run a targeted hosted check when the changed behaviour depends on GitHub or the package index. For the original kit, run the affected hosted path and relevant failure cases before distributing a newly validated combination. Select broader cases from the [full TestPyPI campaign](full-campaign.md) when needed. A pin update does not automatically require the entire campaign.

Follow the project's usual review process.

??? note "Agent checks"

    Change only the requested pins and their related documentation. Report candidates found outside that scope. Ask the maintainer how to resolve an applicable advisory before continuing deployment. Summarise the pins changed, checks run, failures and hosted paths left untested. A separate test report or evidence archive is not required.
