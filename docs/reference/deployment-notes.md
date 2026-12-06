# Deployment notes

A short note in the adopting project's existing documentation can provide the baseline for later kit updates. The pipeline does not read it, and there is no required filename or format. These notes are optional for people. The [agent installation wrapper](https://github.com/AxelVoitier/secure-release-kit/blob/main/INSTALL-AGENT.md) requires agents to keep this maintenance baseline.

## Maintenance baseline

| Item | Contents |
| --- | --- |
| Kit source | Repository URL and full Git commit ID used as the comparison baseline. A moving branch or tag name alone is insufficient. |
| File map | Each kit source path and its installed destination, including CI and service configuration merged into existing files. Mark intentionally omitted files. |
| Intentional adaptations | Local edits and omitted upstream changes, their reasons, and the checks or guarantees they change. This includes pins updated only in the deployment. |

Project configuration already belongs in files such as `pyproject.toml`, workflows and existing service documentation. Refer to those locations where needed rather than copying their settings into the note. [Configuration and pins](configuration.md) describes the kit's configuration. Keep private keys, tokens and passphrases outside these notes.

## Small example

Replace the bracketed values and adjust the paths and adaptations to match the deployment. This example merges the CI contract into an existing workflow and retains both update-service configurations.

```markdown title="Release pipeline notes"
Kit: [repository URL] at [full Git commit ID]

| Kit path | Installed destination |
| --- | --- |
| template/_github/workflows/build.yml | .github/workflows/build.yml |
| template/_github/workflows/release.yml | .github/workflows/release.yml |
| template/_github/workflows/ci.yml | merged into .github/workflows/ci.yml |
| template/_github/renovate.json | merged into .github/renovate.json |
| template/_github/dependabot.yml | merged into .github/dependabot.yml |

Adaptations: CI retains our Python matrix and wheel tests in ci.yml.
The kit's CI wheel artefact contract is retained for release comparison.
Other local adaptations or omissions: none.
```

Advance the baseline revision only after every upstream change has been reconciled, either applied or recorded as an intentional difference. For a partial update, retain the original baseline and note the individual changes carried forward. The [upstream update guide](../how-to/update-kit.md) covers that comparison.

Deployment notes do not require a separate test report, full regression suite or evidence archive.

??? note "Agent checks"

    State which checks actually ran and what remains untested when handing the installation or update back to the maintainer.
