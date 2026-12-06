# Install with an agent

Use this entry when installing the kit in another project. The [installation tutorial](docs/tutorials/install.md) is the procedure for both people and agents. Follow it in order, including **every collapsed “Agent checks” section**. Read those sections in the raw Markdown if your reader hides them. Collapsing them changes their presentation, not your obligations.

## Follow the installation tutorial

1. Read the target project's agent instructions. Identify the separate kit checkout, its source URL and resolved full commit ID, the target checkout, GitHub repository and default branch. Confirm these identities before copying files or using a service. Follow the tutorial's fresh-checkout selection rather than assuming a previous checkout is current.
2. Perform each tutorial step and its adjacent agent checks. Compare the installed files with the selected kit revision, account for merges and adaptations, and read back every required saved setting from the named service. Target checks at the **installed files**, not merely the kit template. Scripts are optional equivalents to the manual checks. Inspect their skipped conditions and report failures or unavailable access explicitly.
3. Complete the tutorial's dated freshness inventory for action, Python, uv and verification/SBOM pins. Compare installed versions with current upstream releases and advisories, report release ages and compatibility constraints, and inspect existing bot proposals and their base branches. Verify candidate action SHAs as directed. Report unavailable checks. This inventory does not authorise pin changes or a full maintenance update. Retain the selected pins unless an update is chosen. If a known vulnerability affects them, pause deployment for the owner's decision.
4. Check the maintenance setup in the tutorial, including alert delivery, support and reporting information, and the owner's CRA assessment. Keep a short maintenance baseline in the project's existing documentation where possible: kit source URL and full revision, source-to-installed file map, and intentional adaptations with their reasons. Put extra check detail in the handoff, without requiring a separate report or evidence archive.

## Respect the owner's authority

Work within the owner's explicit authorisation. Before applying a service-setting change, show its concrete scope against the named repository or index and obtain approval unless that exact change is already authorised. Re-read the saved state after applying it.

Leave credential and passphrase entry to their holder, signing to the authorised person, and deployment approval to the designated reviewer. Commits, pushes, release tags, hosted tests and publication require explicit authorisation. Follow the target project's actual review process. A branch or PR is not an installation prerequisite.

If a project constraint conflicts with a safeguard, review the [supported adaptations](docs/how-to/adapt.md) with the owner before changing it. A freshness finding alone is not a request to [update pins](docs/how-to/update-pins.md) or [reconcile upstream kit changes](docs/how-to/update-kit.md).

## Stop at installation complete

Stop at the tutorial's **Installation complete** checkpoint. In the handoff, state what changed, which checks passed or failed, and what remains pending or untested. Use the tutorial's status criteria honestly:

- **Prepared:** installation requirements are checked, including any accepted adaptation. This makes no publication claim.
- **TestPyPI validated:** this deployment published to TestPyPI and verified the served result. State which jobs ran and any redirected test leg.
- **Production validated:** a separately authorised release passed PyPI publication, verification and the final GitHub release checks.

If preparation is incomplete, name the outstanding items rather than calling it prepared. End the installation handoff there. A first release, full campaign, negative tests, fixture changes or extra releases require a separate scope choice. Installation does not establish that the kit itself is release ready.
