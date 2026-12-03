#!/usr/bin/env python3
"""Run production codec validation in an existing TrinityCore compiler image."""
import argparse
import io
from pathlib import Path
import subprocess
import tarfile
import sys

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('checkout', type=Path)
parser.add_argument('--image', required=True, help='Image containing the corresponding configured /build and /src/TrinityCore')
args = parser.parse_args()
out = Path(__file__).resolve().parent
subprocess.run([sys.executable, str(out / 'stage_sources.py'), str(args.checkout), '--out', str(out)], check=True)
files = ['harness.cpp', 'compile_harness.py', 'fixtures-sanitized.bin', 'fixtures.json', 'source-manifest.json', 'production']
payload = io.BytesIO()
with tarfile.open(fileobj=payload, mode='w') as archive:
    for name in files:
        archive.add(out / name, arcname=name)
command = ['docker', 'run', '--rm', '-i', '--network', 'none', '--entrypoint', 'sh', args.image,
           '-c', 'mkdir -p /scratch && tar -xf - -C /scratch && python3 /scratch/compile_harness.py']
subprocess.run(command, input=payload.getvalue(), check=True)
