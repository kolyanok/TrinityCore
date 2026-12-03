"""Run inside the matching review build image: python3 no_pch_check.py pit|jaina."""
import shlex
import subprocess
import sys
from pathlib import Path

build = Path('/build')
source_root = Path('/src/TrinityCore/src/server')
targets = {
    'pit': ['game/Entities/GameObject/GameObject.cpp', 'scripts/ExilesReach/zone_exiles_reach.cpp'],
    'jaina': ['game/Spells/SpellMgr.cpp'],
}
if len(sys.argv) != 2 or sys.argv[1] not in targets:
    raise SystemExit('Usage: no_pch_check.py pit|jaina (inside the matching review image)')
commands = subprocess.check_output(['ninja', '-C', str(build), '-t', 'commands', 'worldserver'], text=True).splitlines()
for relative in targets[sys.argv[1]]:
    source = str(source_root / relative)
    matches = [shlex.split(line) for line in commands if ' -c ' in line and source in line]
    args = next((args for args in reversed(matches) if args[args.index('-c') + 1] == source), None)
    if args is None:
        raise RuntimeError('No actual ninja compile command for ' + relative)
    clean, i = [], 0
    while i < len(args):
        value = args[i]
        if value == '-Xclang' and i + 1 < len(args) and args[i + 1] in ('-include-pch', '-include'):
            assert args[i + 2] == '-Xclang'
            i += 4
        elif value in ('-o', '-c', '-MF', '-MT', '-MQ', '-include', '-include-pch'):
            i += 2
        elif value in ('-MD', '-MMD', '-MP', '-Winvalid-pch') or value.startswith(('-fpch-', '-fno-pch-')):
            i += 1
        else:
            clean.append(value)
            i += 1
    assert not any('pch' in arg for arg in clean), clean
    print('Checking without PCH: ' + relative, flush=True)
    subprocess.run(clean + ['-fsyntax-only', '-Wall', '-Wextra', '-Werror', '-Wno-missing-field-initializers', source], cwd=build, check=True)
print('PASS: actual changed translation units without PCH, warnings as errors', flush=True)
