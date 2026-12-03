#!/usr/bin/env python3
"""Read an explicit checkout and stage only packet-codec sources for validation."""
import argparse
import hashlib
import json
from pathlib import Path

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('checkout', type=Path)
parser.add_argument('--out', type=Path, default=Path(__file__).resolve().parent)
args = parser.parse_args()
source = args.checkout.resolve()
out = args.out.resolve()
production = out / 'production'
production.mkdir(parents=True, exist_ok=True)
paths = {
    'QuestPackets.h': 'src/server/game/Server/Packets/QuestPackets.h',
    'QuestPackets.cpp': 'src/server/game/Server/Packets/QuestPackets.cpp',
    'Packet.cpp': 'src/server/game/Server/Packet.cpp',
    'PacketUtilities.cpp': 'src/server/game/Server/Packets/PacketUtilities.cpp',
    'ByteBuffer.cpp': 'src/server/shared/Packets/ByteBuffer.cpp',
}
manifest = {}
for name, relative in paths.items():
    data = (source / relative).read_bytes()
    (production / name).write_bytes(data)
    manifest[name] = {'path': relative, 'sha256': hashlib.sha256(data).hexdigest()}

text = (source / 'src/server/game/Entities/Object/ObjectGuid.cpp').read_text()
def extract(signature):
    start = text.index(signature)
    brace = text.index('{', start)
    depth, end = 1, brace + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    return text[start:end]
operators = [
    extract('ByteBuffer& operator<<(ByteBuffer& buf, ObjectGuid const& guid)'),
    extract('ByteBuffer& operator>>(ByteBuffer& buf, ObjectGuid& guid)'),
]
codec = '#include "ObjectGuid.h"\n#include "ByteBuffer.h"\n#include <bit>\n\n' + '\n\n'.join(operators) + '\n'
(production / 'guid_codec.cpp').write_text(codec)
manifest['guid_codec.cpp'] = {
    'path': 'src/server/game/Entities/Object/ObjectGuid.cpp',
    'extraction': 'two verbatim production operators',
    'sha256': hashlib.sha256(codec.encode()).hexdigest(),
}
(out / 'source-manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print('Staged production packet/ByteBuffer sources and verbatim GUID operators.')
