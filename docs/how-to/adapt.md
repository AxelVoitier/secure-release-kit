# Adapt the workflows to your project

Adapt the builder and CI to your package's layout, version source and tests. The kit also makes policy choices, including signed tags and a `v` version prefix, which you can deliberately change. Apply the recipes below to the deploying project's copies of the workflows and record the reason alongside the upstream kit revision. A change to a release check changes what a successful release establishes.

## Adapt project CI {#adapt-project-ci}

CI must test the installed wheel that `build.yml` produces. Testing an editable install or rebuilding the package in the test job would test a different input. The supplied `ci.yml` implements this contract for a `src/` layout with `pytest`, a `tests/` directory and Python 3.10/3.14. Adapt those assumptions even if your project has no existing CI.

If you already have CI, copy the `release-tools` job from the supplied `ci.yml` and make your build job depend on it. This checks both release tools before package checks run. Then add a reusable-workflow job calling the copied `.github/workflows/build.yml`, with `attest: false`, and make your wheel-test job depend on it. Use the `build` job in the supplied `ci.yml` as the starting point, including its permission grants: GitHub checks the called workflow's requested permissions even when its attestation jobs are skipped. The call selects the builder at the caller's commit. Run this CI on release tag pushes as well as the branches and pull requests you normally test.

Connect the test job to the builder as follows. Here `build` is the caller's job ID:

```yaml title=".github/workflows/ci.yml — test job inputs"
needs: build
env:
  WHEEL: ${{ needs.build.outputs.wheel-name }}
  WHEEL_SHA256: ${{ needs.build.outputs.wheel-sha256 }}
```

Download the workflow artifact named `wheel` into `wheelhouse`, as the supplied test job does. It contains the wheel file named by `WHEEL`. Before installing it, compare the actual file's SHA-256 with the builder output:

```bash title=".github/workflows/ci.yml — start of the test command"
echo "$WHEEL_SHA256  wheelhouse/$WHEEL" | sha256sum -c -
```

Create a fresh environment for each test version, install `wheelhouse/$WHEEL` and the test dependencies, then run your tests in that environment. Avoid commands such as `pip install .`, `pip install -e .` or a test runner's automatic project installation, which replace the wheel under test. The release's origin check waits for every other workflow started by the tag push to succeed and requires at least one run that called `build.yml`. Its optional wheel comparison downloads the `wheel` artifact from each such run and compares it with the release wheel, so give the test job a required dependency on the builder and let test failures fail CI.

Choose the changes that match your project:

| Project setup | CI edit |
| --- | --- |
| A different default branch | Change the example's `on.push.branches: [main]` to your branch. This does not replace the release-tag trigger. |
| Different Python support | Change `strategy.matrix.python` to versions supported by the package and its test tools. Each matrix job installs the same built wheel. A wheel needing separate builds for each Python or platform needs a broader builder adaptation. |
| Extra test dependencies | Replace or extend the `pytest` installation with your test tools and plugins. If they are listed in a requirements file, install that file without an entry that reinstalls the project. |
| `unittest` or another runner | Replace the last command with the actual runner, for example `.venv/bin/python -m unittest discover -s tests`. Configure tools such as tox to use the supplied wheel rather than build or install the checkout. |
| A `src/` layout | The example removes `src` on the disposable runner before running tests. Adjust this if test data or tests also live there. |
| A package at the repository root | Replace `rm -rf src` with removal or relocation of the checkout's package directory on the runner. Alternatively, copy the tests, their configuration and required data outside the checkout and run them there. Remove test settings that add checkout code to the import path. |
| No test suite yet | Replace the example test step with a meaningful installed-wheel smoke test, such as exercising a public API or command, and describe that limited coverage. If you choose a packaging-only check instead, say so: a matching wheel digest establishes byte identity, not that tests ran. Remove claims that the release wheel was tested from your deployment documentation and workflow comments. |

For a local check, install a freshly built wheel in a clean environment and run the adapted command with the source package unavailable. For a regular package, an import's `__file__` should resolve inside that environment. Check namespace packages through their `__path__` instead. A deliberately failing test should fail the command. The supplied workflow does real testing only after these project-specific assumptions match your package.

## Version from Git {#version-from-git}

Check which **version source** your project uses, rather than choosing a fallback by build-backend name alone. A backend can read a static version, a file or a VCS plugin. Only the VCS case depends on Git history. The builder fetches full history and tags for its source checkout, then builds the wheel from the sdist without a `.git` directory. Your version source must therefore export enough version information into the sdist for that second build.

Try a build from a checkout before its first release tag. Some plugins infer a development version there without extra configuration. If version detection fails, add the fallback supported by your actual plugin. The following entries belong in the project's `pyproject.toml` and assume that plugin is already configured as a build requirement with a dynamic project version:

=== "Hatch with hatch-vcs"

    ```toml title="pyproject.toml"
    [tool.hatch.version]
    source = "vcs"
    fallback-version = "0.0.0"
    ```

    The [hatch-vcs version-source options](https://github.com/ofek/hatch-vcs#version-source-options) define `fallback-version` for failed version detection. This is a plugin setting, not a general Hatchling setting.

=== "Setuptools with setuptools-scm"

    ```toml title="pyproject.toml"
    [tool.setuptools_scm]
    fallback_version = "0.0.0"
    ```

    See the [setuptools-scm configuration](https://setuptools-scm.readthedocs.io/en/latest/config/) for `fallback_version` and the plugin's version-export settings.

=== "PDM's SCM version source"

    ```toml title="pyproject.toml"
    [tool.pdm.version]
    source = "scm"
    fallback_version = "0.0.0"
    ```

    The [PDM backend's SCM version settings](https://backend.pdm-project.org/metadata/#read-from-scm-tag-supporting-git-and-hg) provide `fallback_version` for unavailable SCM information.

Flit's built-in dynamic version comes from the module's `__version__`, so it needs that value in the source files rather than a VCS fallback. See [Flit's project metadata settings](https://flit.pypa.io/en/stable/pyproject_toml.html#project-metadata). Poetry normally uses a static version. If you have added a dynamic-version plugin, follow that plugin's rules for tag detection and source archives: there is no universal Poetry VCS fallback option. The [Poetry version setting](https://python-poetry.org/docs/pyproject/#version) distinguishes static and plugin-supplied versions.

Build both an sdist and a wheel from that sdist in a disposable copy, first without release tags and then at a representative release tag. Check their metadata versions. The tagged build must produce the canonical version the release workflow extracts from the tag. If the tagged sdist falls back to `0.0.0` instead, the builder's `expected-version` comparison rejects it. Check the wheel metadata too: building from the sdist must preserve the same version. Resolve a version detection or export problem rather than publishing the fallback as that release.

## Release without signed tags {#release-without-signed-tags}

The kit defaults to checking a release tag's signature against an administratively pinned list of signing keys. If your project chooses to authorise releases through GitHub's tag creation restrictions instead, remove these **two complete steps** from `origin-check.steps` in your copied `release.yml`, including their `env` and `run` blocks:

1. `Check the signer files against RELEASE_SIGNERS_SHA256`
2. `Verify the tag signature against the pinned signers`

The preceding step, `Check the tag is annotated, points to the built commit, and is on the default branch`, still applies. It checks the annotated tag object's own name, its commit and the commit's default-branch ancestry. Change its diagnostic that says `release tags must be annotated and signed` to `release tags must be annotated`. Adjust the nearby signed-tag comments and release instructions to describe the new policy, without removing those object and ancestry checks.

Create an unsigned **annotated** tag with:

```bash
git -c tag.gpgSign=false tag -a v1.2.3 -m "Release 1.2.3"
```

Use your actual version and selected release commit. The per-command setting overrides automatic tag signing. A lightweight tag made with `git tag v1.2.3` still fails the annotated-tag check.

This adaptation removes the guarantee that a holder of a pinned signing key authorised the release tag. GitHub tag rulesets now carry that authorisation policy. The CI checks, digest comparisons, protected environments and production approval gate operate as before. Artifact attestations are still cryptographically signed and produced independently of the Git tag's signature. They identify the workflow and artifact bytes, rather than supplying the missing human signing-key authorisation.

The optional `repo_settings.py` and `check_repo.py` tools assume the shipped signed-tag policy and still require signer files and `RELEASE_SIGNERS_SHA256`. They have no unsigned-tag flag. Configure and check GitHub settings manually for this adaptation, or deliberately adapt the tools in your project to the chosen policy before using them. Removing the workflow steps does not remove any signer files or repository variable. Decide separately whether those existing public configuration files and settings still serve a purpose.

## Use a different tag format {#use-a-different-tag-format}

A different Git tag spelling is compatible with PyPI publishing if you map it to a valid package version. For example, `rel-1.2.3` can map to `1.2.3`. PyPI still requires a public PEP 440 version and disallows local version labels. See the [Python packaging version specification](https://packaging.python.org/en/latest/specifications/version-specifiers/#public-version-identifiers) for those constraints. Removing the kit's regular-expression check cannot make an arbitrary Git tag into a publishable package version.

For a `rel-` prefix, coordinate these edits in the deploying project before creating a release tag:

1. In both `ci.yml` and `release.yml`, change `on.push.tags` from `["v*"]` to `["rel-*"]`, so the same tag push starts CI and the release.
2. In `release.yml`'s `Validate the tag (canonical PEP 440, no local part)` step, change the ref guard and version extraction:

    ```bash title=".github/workflows/release.yml — tag validation"
    [[ "$GITHUB_REF" == refs/tags/rel-* ]] || fail "not a rel-* tag push"
    VERSION=${TAG#rel-}
    ```

    Apply the existing canonical PEP 440 check to `VERSION`. Update the error message and prefix comments to describe `rel-`.

3. Change both saved GitHub release-tag rulesets to include `refs/tags/rel-*`: the creation restriction and the rule blocking update, deletion and force-push. In the origin step currently named `Check the v* tag rulesets exist`, change the literal `index("refs/tags/v*")` filter to `index("refs/tags/rel-*")`, together with its step name, diagnostics and comments. The rules must still apply without tag exclusions, with the same intended bypass policy.
4. Change the saved deployment tag policy on **both** `testpypi` and `pypi` environments to `rel-*`. In the shared `&check-envs` step, change `.name == "v*"` to `.name == "rel-*"` and update its diagnostics and comments. This anchored step also runs in `publish-pypi`, so the edit covers both checks. The policies must allow tags only, and the production reviewer and no-admin-bypass rules still apply.
5. If versions come from Git, configure your version source to extract `1.2.3` from `rel-1.2.3`. For hatch-vcs, use `tag-pattern = '^rel-(?P<version>.+)$'` in `[tool.hatch.version]`. For setuptools-scm, use its tag-matching configuration. PDM exposes `tag_filter` and `tag_regex`. Check the plugin's documentation linked in [Version from Git](#version-from-git), then compare the versions in the tagged sdist and wheel with the workflow's `VERSION` output.

Use the actual Git tag, `rel-1.2.3`, wherever a command or provenance check refers to the source ref. The workflow's `TAG` continues to mean the full tag name. Only package metadata and index operations use the extracted `VERSION`.

The settings tools hard-code `v*` in both configuration and checks. Use the manual GitHub configuration route or adapt those tools explicitly to `rel-*`. Running the unmodified `repo_settings.py apply` would configure the default tag policy, not this one.

For tag names that require more than stripping a fixed prefix, implement an explicit mapping to a canonical public PEP 440 `VERSION` and make the package's version source produce exactly the same value. Update prerelease classification if your mapping changes how that is determined. Test the mapping with valid and invalid tag names before using it in a release. Tag spelling does not change the required package version, tagged commit or provenance identity.

## When CI and release builds produce different wheels

First check that CI tested the wheel from the shared `build.yml` at the tagged commit. Fix a reproducibility problem in the build if you can. If the project has to ship wheels whose bytes differ between builds, make these two edits in `release.yml`:

1. In `publish-testpypi.steps`, remove the whole step named `Check CI tested these wheel bytes`, including its `env` and `run` blocks. Stop before `Apply the hash rule against the index`.
2. In **that job's** `permissions` block, remove `actions: read`. The `origin-check` and `publish-pypi` jobs still need this permission.

CI must still run its wheel tests. The origin check still requires successful CI on the tagged commit and a run that used the builder. Subsequent hash checks still bind the release files to the release build. Remove any claim that CI tested those exact bytes.

## When a runtime dependency ships only a source distribution

In `release.yml`, find `Install the hash-pinned wheel from the index under test, dependencies from PyPI only` under `verify-testpypi`. Change only the **second** install command:

```diff
-          "$PIP" --isolated install --index-url https://pypi.org/simple --only-binary :all: "$NAME==$VERSION"
+          "$PIP" --isolated install --index-url https://pypi.org/simple "$NAME==$VERSION"
```

The first install must still use `"$INDEX/simple"`, `--no-deps`, `--only-binary :all:` and `--require-hashes`. It selects the project's wheel by its release digest. Run `pip check` after the second install to reject inconsistent dependencies.

The verifier steps are shared through the YAML anchor `&verify-steps`. This single edit permits dependency builds in **both** index verification jobs. A dependency's build backend can now execute there, after provenance capture. Name the dependency that needs the change in the deployment notes. The edit permits source builds for other runtime dependencies too.

## When a build dependency ships only a source distribution

Check whether a compatible wheel exists under the project's build cooldown. If the build must use the source distribution, edit both of these commands in `build.yml`:

1. In `build-sdist`, find `Check [build-system], generate the build lock`. Remove `--no-build` from the first line of the compile command. Preserve its continuation and the cooldown arguments on the following line.

    ```diff
    -          uv pip compile "$RUNNER_TEMP/build-requires.in" --generate-hashes --no-header --no-annotate --no-build \
    +          uv pip compile "$RUNNER_TEMP/build-requires.in" --generate-hashes --no-header --no-annotate \
    ```

2. In `sbom`, find `Generate the CycloneDX SBOM`. Remove the wheel-only restriction from the install of the build lock into the licence environment.

    ```diff
    -          uv pip install --python "$venv/bin/python" --no-deps --only-binary :all: --require-hashes \
    +          uv pip install --python "$venv/bin/python" --no-deps --require-hashes \
    ```

Resolution can now execute a dependency's build backend before the job records the lock digest. That digest still binds subsequent transfers to the recorded bytes, but it cannot establish what the lock contained before the backend ran. The SBOM job can also build dependencies while collecting licence metadata.

Update the nearby workflow comments and wheel-only error message to describe this behaviour. The resolver must still apply the cooldown, and later jobs must check the lock hashes and compare transfer digests.

## When a GitHub Enterprise Server runner needs the relative call

GitHub Enterprise Server does not support the artifact attestations required by this release pipeline. Changing the workflow call does not make a Server deployment supported. The relative form below is useful for evaluating the builder call separately. See the [pinned attestation action's availability note](https://github.com/actions/attest/blob/1e69f48acb82d1966a394da916b4c1698aa569d6/README.md).

In a disposable evaluation copy, edit the `build` job's `uses` line in **both** `ci.yml` and `release.yml`:

```yaml
uses: ./.github/workflows/build.yml
```

This replaces `$/.github/workflows/build.yml` and still selects the builder from the caller's commit. Check the syntax against your server version. A successful parse establishes only that the call is accepted, not that attestations or the full release pipeline can run. Check the [reusable-workflow call syntax](https://docs.github.com/en/actions/reference/workflows-and-actions/workflow-syntax#jobsjob_iduses) for the accepted forms.

## Check the deployed change

Review the exact diff from the deploying project root:

```bash
git diff HEAD -- .github/workflows/ci.yml .github/workflows/build.yml .github/workflows/release.yml
```

Exercise the changed behaviour in a disposable copy with the same Python version and dependency constraints as the project, using a fresh environment and lock output for each case. Point the affected commands at that copy. The kit's quick checks always exercise its own template, so they cannot validate edits that exist only in a deployment.

| Change | What to exercise |
| --- | --- |
| Adapt CI tests | Run the chosen test command against an installed builder wheel with checkout imports unavailable. A mismatched wheel digest must fail CI. If tests run, a failed test must fail CI too. |
| Add a version fallback | Build before the first release tag, then at a representative tag. Build the wheel from each sdist without Git metadata. Only the tagged case must equal the intended release version. |
| Remove tag signature checks | In a disposable local repository, exercise the remaining tag-object step with an unsigned annotated tag, a lightweight tag, a tag object under the wrong name and a commit outside the default branch. Only the first case should pass. Review the deployed diff to confirm exactly the two signature-related steps were removed. |
| Change tag format | Check the ref guard and extraction with `rel-1.2.3`, a prerelease, a wrong prefix and an invalid package version. Compare the workflow filters and saved GitHub policies with the chosen prefix. These local checks do not establish that a hosted release has passed. |
| Remove CI wheel comparison | On the unchanged template, run `python3 -m unittest tests/test_portable_steps.py -v` from the kit root. Matching bytes pass and differing bytes fail. In the deployed copy, confirm the step and its job-specific permission are absent. Exercise the origin check with failed CI and the staging digest check with a mismatched wheel. Both must still stop the release. |
| Allow source builds for runtime dependencies | Use a wheel with a dependency available as a wheel, then one whose dependency is available only as an sdist. With the default, the second install passes the first case and rejects the second. With the edit, both must install and pass `pip check`. A missing or wrong project wheel must still fail the first install. |
| Allow source builds for build dependencies | Try a wheel-backed build requirement, then an sdist-only one that needs its backend to obtain metadata. Default resolution must reject the latter. In the changed copy, resolve a fresh lock, build from it and generate the SBOM. Check that the licence environment accepts the locked sdist and rejects an incorrect hash. |
| Change the reusable-workflow call | Confirm both callers select the same builder at their commit. Record only the caller and builder behaviour exercised. This syntax check cannot establish support for the full release pipeline on Enterprise Server. |

In the deployment notes, record the affected job, the reason for the edit and the guarantee the project can still make. For the complete list of controls, see [Safeguards](../reference/safeguards.md).
