"""Deploy the desk to Fly.io.

Ask before running anything that could spend Fly credit.
"""

from __future__ import annotations

import subprocess
import sys


def main() -> int:
    print('Deploying desk to Fly.io...')
    return subprocess.run(['fly', 'deploy'], check=False).returncode


if __name__ == '__main__':
    sys.exit(main())
