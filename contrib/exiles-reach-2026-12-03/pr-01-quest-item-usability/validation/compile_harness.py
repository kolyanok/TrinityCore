"""Compile the actual production quest packet methods against builder flags."""
from pathlib import Path
import shlex,subprocess,sys,json
scratch=Path('/scratch');build=Path('/build')
commands=subprocess.check_output(['ninja','-C',str(build),'-t','commands','game'],text=True)
command=next(x for x in commands.splitlines() if 'QuestPackets.cpp' in x and ' -c ' in x)
args=shlex.split(command)
for flag in ['-o','-c','-MF','-MT','-MQ','-include']:
 while flag in args:
  i=args.index(flag);del args[i:i+2]
args=[x for x in args if x not in ['-MD','-MMD','-MP','-Winvalid-pch'] and not x.startswith('-Wp,')]
# Quote includes select staged production QuestPackets.h before the builder header.
args+=['-iquote','/scratch/production','-ffunction-sections','-fdata-sections','-O1','-g0']
sources=[scratch/'harness.cpp']+[scratch/'production'/name for name in ['QuestPackets.cpp','Packet.cpp','PacketUtilities.cpp','ByteBuffer.cpp','guid_codec.cpp']]
objects=[]
for source in sources:
 obj=scratch/(source.stem+'.o');objects.append(obj)
 print('Compiling '+source.name,flush=True)
 subprocess.run([*args,'-c',str(source),'-o',str(obj)],cwd=build,check=True)
common=next(build.rglob('libcommon.a'));fmt=next(build.rglob('libfmt.a'),None)
# All dependency sources are compiled by this script. In particular no game
# library or server bootstrap is linked; --gc-sections drops unrelated methods.
link=[*args,*map(str,objects),'-Wl,--gc-sections','-o','/tmp/quest-packet-harness',str(common)]
if fmt:link.append(str(fmt))
link+=['-lboost_filesystem','-lboost_system','-lssl','-lcrypto','-lpthread','-ldl','-lz']
print('Linking production codec harness',flush=True)
subprocess.run(link,cwd=build,check=True)
subprocess.run(['/tmp/quest-packet-harness','/scratch/fixtures-sanitized.bin'],check=True)
