# Configure notifications and scans

Enable update proposals, vulnerability alerts and upstream release notifications for your repository. Use this guide after copying the kit, or when checking that an existing installation still receives updates. Each repository needs its own service activation.

## 1. Put the configuration on the default branch

In an adopting project, copy or merge `template/_github/renovate.json` and `template/_github/dependabot.yml` from the kit into your project's `.github/`. If Renovate already uses another configuration file, merge into that active configuration. Disable automatic merging for kit updates, including in any package rules that override the top-level setting, so a maintainer reviews changes before they reach the release workflows.

In the original kit repository, use the top-level `.github/renovate.json`. It scans the nested `template/_github/workflows/` as well as ordinary `.github/workflows/` files. The nested `dependabot.yml` is only an installation template, so Renovate handles the nested workflows' action updates. Renovate’s [file matching documentation](https://docs.renovatebot.com/modules/manager/github-actions/) describes how it locates workflows.

Keep `minimumReleaseAge` set to `7 days` and `internalChecksFilter` set to `strict` for routine updates to GitHub Actions, uv, `cyclonedx-bom` and `pypi-attestations`. Renovate waits until a timestamped release is at least seven days old before creating an update branch. The GitHub Actions rule covers action references in `uses:` steps. Versions passed as action inputs follow their own rules.

Renovate handles vulnerability alerts separately and normally removes this proposal delay for security fixes. Review those proposals promptly and retain the workflow's lock checks. See [Renovate's minimum release age policy](https://docs.renovatebot.com/key-concepts/minimum-release-age/).

The native `pep621` manager updates the release-tool manifest and adjacent uv lock together. During lock resolution, uv filters individual distribution uploads using `[tool.uv].exclude-newer = "7 days"`, so transitive candidates must age before entering a new lock. This upload cooldown is separate from Renovate's proposal gate. The committed lock replaces the fixed `TOOLS_EXCLUDE_NEWER` date. Follow [Update tool pins](update-pins.md#review-the-release-tool-lock) when reviewing or regenerating it.

Dependabot groups action updates monthly with a seven-day cooldown for version updates. See [Dependabot cooldown behaviour](https://docs.github.com/en/code-security/reference/supply-chain-security/dependabot-options-reference#cooldown). The package's build cooldown is a separate policy. Keep it unchanged during routine maintenance unless deliberately changing policy, as described in [Configuration and pins](../reference/configuration.md).

## 2. Enable the bots and check what they find

1. Install the [Mend Renovate GitHub App](https://github.com/apps/renovate). Select your repository and review the requested permissions, which include writing workflow files on update branches, opening pull requests and creating dashboard issues. If installation needs an organisation administrator, have them grant that access. The [Renovate permissions reference](https://docs.renovatebot.com/security-and-permissions/) explains this access.
2. Complete Renovate onboarding. If it opens a **Configure Renovate** PR, check that it retains your merged kit configuration before merging it. A recognised configuration already on the default branch can onboard the repository without that PR. The [Renovate onboarding guide](https://docs.renovatebot.com/getting-started/installing-onboarding/) covers both paths.
3. After a run, inspect Renovate's Dependency Dashboard **Detected dependencies** section or repository job log. Check `build.yml`, `release.yml` and your CI workflow under `.github/workflows/`, or `template/_github/workflows/` when maintaining the original kit. Also check the adjacent `release-tools/pyproject.toml` and `uv.lock`, and require update proposals to contain a regenerated lock without artifact-generation errors. Match the extracted dependencies against the table below. Investigate configuration warnings, failed lookups and missing files even if there are no update PRs.
4. In an adopting project, open **Insights → Dependency graph → Dependabot** after its first run. Inspect the `github-actions` job and its monitored files. Check its job logs if anything is missing. Both bots can propose updates to deployed action pins. See how to [check Dependabot's monitored dependencies](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/manage-your-dependency-security/list-configured-dependencies).

| Pin | Expected Renovate discovery | Manual source when reviewing updates or advisories |
| --- | --- | --- |
| External actions | The action repository and current commit for every external `uses:` line. | The action publisher's release tags and security advisories. |
| Release Python | No automated update in `build.yml` or `release.yml`. Update both manually using the [Python maintenance procedure](update-pins.md#update-release-python-manually). | [Python releases](https://www.python.org/downloads/) and security announcements. |
| uv | `astral-sh/uv` for both workflow environment values and the repeated literal in the CI setup step. | [uv releases](https://github.com/astral-sh/uv/releases). Both custom uv managers use bare release tags. Check successful release lookup as well as extraction. |
| SBOM generator | `cyclonedx-bom` from the tool manifest’s `sbom` group, using native `pep621` support and the PyPI data source. | [PyPI release history](https://pypi.org/project/cyclonedx-bom/#history) and publisher advisories. |
| Attestation verifier | `pypi-attestations` from the tool manifest’s `verify` group, using native `pep621` support and the PyPI data source. | [PyPI release history](https://pypi.org/project/pypi-attestations/#history) and publisher advisories. |

The release Python exclusion covers `build.yml`, `release.yml` and the tool manifest’s `requires-python` constraint. Native `pep621` updates are enabled only for the release-tool project, rather than the package’s root manifest. Browser and documentation Python versions can still be discovered by the GitHub Actions manager. Give those interpreters their own update policy when adopting the configuration.

The custom uv manager owns all three pipeline literals, including CI, so they are updated together. Native uv-input updates are disabled only for the supplied CI paths to avoid a second PR changing that same literal. The kit’s documentation uv pin remains independently discoverable.

If you adapted CI, check that Renovate still finds its uv version. The supplied custom manager matches the literal and comment used in `ci.yml`, so changing that form can require a matching configuration change.

To check the shipped patterns locally, run this optional check from the kit checkout:

```bash
python3 -m unittest discover -s tests -p test_maintenance_config.py -v
```

It checks the custom uv matches, native tool-manager scope, manual Python exclusions and action file patterns. A successful service run is still needed to establish that the app can read your repository and look up those releases.

## 3. Enable alerts and select delivery

In repository **Settings → Advanced Security** (or **Code security and analysis**), enable the dependency graph and Dependabot alerts. Open **Security → Dependabot alerts** (the tab may be labelled **Security and quality**) and review the recognised dependencies under **Insights → Dependency graph**. See how to [enable Dependabot alerts](https://docs.github.com/en/code-security/how-tos/secure-your-supply-chain/secure-your-dependencies/configure-dependabot-alerts).

If you maintain the project alone, set the repository's **Watch → Custom → Security alerts** subscription and save it. In your account **Settings → Notifications**, choose a delivery channel for Dependabot alerts, such as **On GitHub** or **Email**. If someone else will respond, have them check the same access and settings in their account. See [Security notification settings](https://docs.github.com/en/subscriptions-and-notifications/how-tos/managing-security-notifications).

An empty alerts page does not mean these workflows have complete vulnerability coverage. GitHub only generates action alerts for semantic versions, while the kit pins actions by commit. It recognises workflow dependencies under `.github/workflows/`, so the original kit's nested `template/_github/workflows/` also needs separate advisory review. Python and uv versions embedded in workflow environment strings are outside its supported Python manifests. Update PRs for these pins do not establish advisory coverage. GitHub documents these limits under [Dependency graph coverage](https://docs.github.com/en/code-security/reference/supply-chain-security/dependency-graph-supported-package-ecosystems).

The release-tool manifest and lock give the dependency graph a versioned inventory of the SBOM and verification tools and their dependencies. Confirm that both direct tools and the transitive packages in `.github/release-tools/uv.lock` appear in your repository's graph. Check the nested `template/_github/release-tools/uv.lock` in the original kit. This coverage was observed in the kit and Tarn deployment, but each adopter should verify its own graph after installation or changes to the lock.

When reviewing a release combination, check the publishers' security notices and the [GitHub Advisory Database](https://github.com/advisories) for each action and tool in the table. Include transitive packages changed in the release-tool lock.

## 4. Subscribe to upstream kit releases

Open the upstream kit repository and choose **Watch → Custom → Releases**. GitHub's [watch settings guide](https://docs.github.com/en/subscriptions-and-notifications/get-started/configuring-notifications) covers delivery options.

When a notice arrives, identify the installed revision and affected pin. Keep the current combination for ordinary version notices until you choose an update. If a known vulnerability applies, pause deployment and make an explicit decision about how to resolve it. For the update procedure, follow [Update tool pins](update-pins.md) or [Apply upstream kit changes](update-kit.md).

??? note "Agent checks"

    An AI agent must confirm the saved service configuration, alert access and notification delivery. Report any service run or dependency lookup that remains untested. Ask the maintainer how to resolve an applicable vulnerability, and change pins only within the requested scope.
