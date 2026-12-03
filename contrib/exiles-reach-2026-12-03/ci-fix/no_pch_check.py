import json
import shlex
import subprocess
from pathlib import Path

build=Path('/build')
source=Path('/src/TrinityCore/src/server/game/Handlers/QuestHandler.cpp')
targets=['Conditions/ConditionMgr.cpp','Handlers/QuestHandler.cpp','Server/Packets/QuestPackets.cpp','Server/Protocol/Opcodes.cpp']
def command(relative):
    target='src/server/game/CMakeFiles/game.dir/'+relative+'.o'
    lines=subprocess.check_output(['ninja','-C',str(build),'-t','commands',target],text=True).splitlines()
    raw=next(line for line in reversed(lines) if ' -c ' in line and line.endswith('/'+relative))
    args=shlex.split(raw)
    clean=[]
    i=0
    while i<len(args):
        value=args[i]
        if value=='-Xclang' and args[i+1] in ('-include-pch','-include'):
            assert args[i+2]=='-Xclang'
            i+=4
        elif value in ('-o','-c','-MF','-MT','-MQ','-include','-include-pch'):
            i+=2
        elif value in ('-MD','-MMD','-MP','-Winvalid-pch'):
            i+=1
        else:
            clean.append(value);i+=1
    assert not any('pch' in a for a in clean)
    return clean+['-Wall','-Wextra','-Werror','-fsyntax-only','/src/TrinityCore/src/server/game/'+relative]

fixed=source.read_text()
assert '#include "Map.h"' in fixed
try:
    source.write_text(fixed.replace('#include "Map.h"\n','',1))
    before=subprocess.run(command('Handlers/QuestHandler.cpp'),cwd=build,text=True,capture_output=True)
    assert before.returncode!=0 and "incomplete type 'Map'" in before.stderr, before.stderr
    print('REPRODUCED missing Map include without PCH',flush=True)
finally:
    source.write_text(fixed)
for relative in targets:
    print('Checking without PCH: '+relative,flush=True)
    subprocess.run(command(relative),cwd=build,check=True)
print('PASS all four changed translation units without PCH, warnings as errors',flush=True)
