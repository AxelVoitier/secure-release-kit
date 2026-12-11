# This Source Code Form is subject to the terms of the Mozilla Public License, v. 2.0.
# If a copy of the MPL was not distributed with this file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise the release-tool preflight through its workflow and command seams."""

import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
WORKFLOWS = ROOT / 'template/_github/workflows'


class ReleaseToolTests(unittest.TestCase):
    def test_preflight_gates_ci_build_and_staging_publish(self) -> None:
        ci = yaml.safe_load((WORKFLOWS / 'ci.yml').read_text())['jobs']
        release = yaml.safe_load((WORKFLOWS / 'release.yml').read_text())['jobs']
        for jobs in (ci, release):
            self.assertEqual(jobs['release-tools']['uses'], '$/.github/workflows/release-tools.yml')
            self.assertEqual(jobs['release-tools']['permissions'], {'contents': 'read'})
        self.assertIn('release-tools', ci['build']['needs'])
        self.assertIn('release-tools', release['publish-testpypi']['needs'])
        self.assertEqual(release['release-tools']['needs'], 'origin-check')
        self.assertNotIn('needs', release['origin-check'])
        preflight = yaml.safe_load((WORKFLOWS / 'release-tools.yml').read_text())
        self.assertEqual(preflight['permissions'], {})
        job = preflight['jobs']['check']
        self.assertEqual(job['permissions'], {'contents': 'read'})
        self.assertNotIn('environment', job)
        self.assertNotIn('secrets', job)
        setup = next(step for step in job['steps'] if 'setup-uv@' in step.get('uses', ''))
        self.assertFalse(setup['with']['enable-cache'])

    def run_preflight(
        self, python: str = '3.13.5', *, inconsistent: bool = False
    ) -> subprocess.CompletedProcess[str]:
        workflow = yaml.safe_load((WORKFLOWS / 'release-tools.yml').read_text())
        with tempfile.TemporaryDirectory() as temp:
            work = Path(temp)
            sources = work / '.github/workflows'
            sources.mkdir(parents=True)
            for name in ('build', 'release'):
                source = yaml.safe_load((WORKFLOWS / f'{name}.yml').read_text())['env']
                source.update(PYTHON_VERSION=python)
                (sources / f'{name}.yml').write_text(
                    'env:\n' + ''.join(f'  {key}: "{value}"\n' for key, value in source.items())
                )
            inputs = work / 'release-tool-inputs/.github/release-tools'
            shutil.copytree(WORKFLOWS.parent / 'release-tools', inputs)
            if inconsistent:
                (inputs / 'uv.lock').write_text('inconsistent lock')
            binary = work / 'bin'
            binary.mkdir()
            uv = binary / 'uv'
            uv.write_text("""#!/bin/bash
printf '%s\\n' "$*" >> "$COMMAND_LOG"
if [[ "$*" == *3.99.0* ]]; then echo 'unsupported Python' >&2; exit 1; fi
if [[ "$1" == sync ]]; then
  if [[ "$(cat "$3/uv.lock")" == 'inconsistent lock' ]]; then
    echo 'lock needs update' >&2; exit 1
  fi
  mkdir -p "$UV_PROJECT_ENVIRONMENT/bin"
  executable="$UV_PROJECT_ENVIRONMENT/bin/cyclonedx-py"
  printf '#!/bin/sh\\necho cyclonedx-py --help pypi-attestations --help\\n' > "$executable"
  chmod +x "$UV_PROJECT_ENVIRONMENT/bin/cyclonedx-py"
  cp "$UV_PROJECT_ENVIRONMENT/bin/cyclonedx-py" "$UV_PROJECT_ENVIRONMENT/bin/pypi-attestations"
fi
""")
            uv.chmod(0o755)
            (binary / 'uvx').symlink_to(uv)
            environment = os.environ | {
                'PATH': f'{binary}:{os.environ["PATH"]}',
                'GITHUB_ENV': str(work / 'env'),
                'GITHUB_OUTPUT': str(work / 'output'),
                'COMMAND_LOG': str(work / 'commands'),
                'RUNNER_TEMP': str(work),
            }
            result = None
            for step in workflow['jobs']['check']['steps']:
                if 'run' not in step:
                    continue
                result = subprocess.run(
                    ['bash', '-eo', 'pipefail', '-c', step['run']],
                    cwd=work,
                    env=environment | workflow.get('env', {}),
                    text=True,
                    capture_output=True,
                    check=False,
                )
                if result.returncode:
                    return result
                if (work / 'env').exists():
                    for line in (work / 'env').read_text().splitlines():
                        key, value = line.split('=', 1)
                        environment[key] = value
            assert result is not None, 'preflight must execute its tools'
            commands = (work / 'commands').read_text()
            self.assertIn('python install 3.13.5', commands)
            self.assertIn('--locked --no-build --no-install-project', commands)
            self.assertIn('--no-default-groups --all-groups --python 3.13.5', commands)
            self.assertIn('cyclonedx-py --help', result.stdout)
            self.assertIn('pypi-attestations --help', result.stdout)
            return result

    def test_valid_pins_install_python_and_launch_both_tools(self) -> None:
        result = self.run_preflight()
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_incompatible_python_fails_with_pin_diagnostic(self) -> None:
        result = self.run_preflight(python='3.99.0')
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('::error::Release-tool preflight failed', result.stdout)
        self.assertIn('PYTHON_VERSION=3.99.0', result.stdout)

    def test_inconsistent_manifest_and_lock_fail_preflight(self) -> None:
        result = self.run_preflight(inconsistent=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('manifest and uv.lock together', result.stdout)
        self.assertIn('lock needs update', result.stderr)


if __name__ == '__main__':
    unittest.main()
