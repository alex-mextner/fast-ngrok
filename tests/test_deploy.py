"""Exercise the real release script with observable, inert external commands."""
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TOOLS = ('ssh', 'npm', 'git', 'sleep', 'bun', 'fast-ngrok')


class DeployTest(unittest.TestCase):
    def run_deploy(self, host, ssh_status):
        with tempfile.TemporaryDirectory() as directory:
            scratch = Path(directory)
            log = scratch / 'events'
            log.touch()
            for tool in TOOLS:
                mock = scratch / tool
                mock.write_text('''#!/bin/bash
name=${0##*/}
printf '%s\\n' "$name $*" >> "$EVENTS"
if [[ $name == ssh ]]; then
    [[ $* == *'StrictHostKeyChecking=yes'* && $* == *'ForwardAgent=no'* && $* == *'root@deploy.example'* ]] || exit 13
    exit "$SSH_STATUS"
fi
''')
                mock.chmod(0o700)
            env = dict(os.environ, DEPLOY_HOST=host, EVENTS=str(log),
                       SSH_STATUS=str(ssh_status), PATH=f'{scratch}:{os.environ["PATH"]}')
            completed = subprocess.run(['bash', 'scripts/deploy.sh'], cwd=ROOT,
                                       env=env, capture_output=True, timeout=10)
            return completed.returncode, log.read_text().splitlines()

    def test_invalid_destination_has_no_side_effects(self):
        for host in ('', '-oProxyCommand'):
            with self.subTest(host=host):
                self.assertEqual(self.run_deploy(host, 0), (2, []))

    def test_ssh_failure_has_no_publish_or_version_side_effects(self):
        status, commands = self.run_deploy('deploy.example', 255)
        self.assertEqual(status, 255)
        self.assertEqual([line.split()[0] for line in commands], ['ssh'])
        self.assertTrue(commands[0].endswith(' true'))

    def test_verified_connection_precedes_publication_and_update(self):
        status, commands = self.run_deploy('deploy.example', 0)
        self.assertEqual(status, 0)
        self.assertEqual([line.split()[0] for line in commands],
                         ['ssh', 'npm', 'npm', 'git', 'sleep', 'bun', 'fast-ngrok', 'ssh'])
        self.assertTrue(commands[0].endswith(' true'))
        self.assertTrue(commands[-1].endswith('fast-ngrok update-service'))


if __name__ == '__main__':
    unittest.main()
