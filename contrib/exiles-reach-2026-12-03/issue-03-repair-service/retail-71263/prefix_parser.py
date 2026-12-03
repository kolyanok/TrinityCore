#!/usr/bin/env python3
# SPDX-License-Identifier: GPL-2.0-or-later
"""Recheck the sanitized Retail 71263 NPC repair-flag evidence.

Reads only the documented, SHA256-pinned complete-record prefixes. A later,
longer original capture is accepted if its analyzed prefix matches. No GUID,
player data, complete payload, or opaque UnitData tail is exported.
"""
import argparse
from pathlib import Path
import collections
import hashlib
import json
import math
import struct

EXPECTED = {
    'capture-1': (1934977, '2c2a08255c83e811759a9e6ba480951d50e6db4be3201ddc1d78d034a5dc64f5'),
    'capture-2': (1800621, '8a32c77d9f1e00a561ad4143dda9985b2bd952407536be9928b66177b9bb944a'),
}
SPLINE_STATS = collections.Counter()


class R:
 def __init__(self,b): self.b=b;self.o=0;self.bit=0
 def read(self,f):
  self.bit=0;size=struct.calcsize('<'+f)
  if self.o+size>len(self.b):raise ValueError('bounds')
  v=struct.unpack_from('<'+f,self.b,self.o);self.o+=size
  return v[0] if len(v)==1 else v
 def bits(self,n):
  v=0
  for _ in range(n):
   if not self.bit:self.cur=self.read('B');self.bit=8
   self.bit-=1;v=(v<<1)|((self.cur>>self.bit)&1)
  return v
 def guid(self):
  mask=self.read('H');raw=bytearray(16)
  for i in range(16):
   if mask>>i&1:raw[i]=self.read('B')
  lo,hi=struct.unpack('<QQ',raw)
  return bytes(raw),hi>>58,(hi>>6)&0x7fffff
 def take(self,n):
  self.bit=0
  if n<0 or self.o+n>len(self.b):raise ValueError('bounds')
  b=self.b[self.o:self.o+n];self.o+=n;return b

def transport(r):
 r.guid();r.read('4fBI');prev,vehicle=r.bits(1),r.bits(1)
 if prev:r.read('I')
 if vehicle:r.read('i')

def read_spline_move(r):
    # WPP UpdateHandler.ReadMovementUpdateBlock, 1210+ active-spline branch.
    r.read('I')
    face = r.read('B')
    r.read('iIff')
    if face == 1:
        r.read('fff')
    elif face == 2:
        r.guid()
    elif face == 3:
        r.read('f')
    elif face != 0:
        raise ValueError('unsupported spline face')
    special = r.bits(1)
    points = r.bits(16)
    filtered, spell, jump, turn, tier, visual = [r.bits(1) for _ in range(6)]
    if points > 4096:
        raise ValueError('spline point bound')
    if special:
        r.read('I')
    if filtered:
        keys = r.read('I')
        if keys > 4096:
            raise ValueError('spline key bound')
        for _ in range(keys):
            r.read('ff')
        r.bits(2)
    for _ in range(points):
        if not all(math.isfinite(x) for x in r.read('fff')):
            raise ValueError('nonfinite spline point')
    if spell:
        r.guid()
        r.read('IIIf')
    if jump:
        r.read('fII')
    if turn:
        r.read('fff')
    if tier:
        r.read('iBii')
    if visual:
        raise ValueError('unsupported spline spell visual data')
    SPLINE_STATS['activeSplineMovesDecoded'] += 1
    SPLINE_STATS['pointsDecoded'] += points

def move(r,guid):
 names=['positionFragment','noBirth','portals','hover','you','living','transport','stationary','victim','time','vehicle','animkit','rotation','gameobject','smooth','scene','player','conversation','room','decor','mesh']
 flags={n:r.bits(1) for n in names};pause=r.read('I')
 if pause>256:raise ValueError('pause count')
 result={'flags':[n for n,v in flags.items() if v]}
 if flags['living']:
  mover=r.guid();assert mover[0]==guid[0]
  r.read('Q');r.read('I');result['position']=r.read('fff');result['orientation']=r.read('f')
  r.read('ff');count=r.read('i');r.read('i');r.read('f')
  if not 0<=count<=256:raise ValueError('force-removal count')
  for _ in range(count):r.guid()
  f=[r.bits(1) for _ in range(9)]
  if f[0]:r.guid()
  if f[1]:transport(r)
  if f[2]:
   r.read('If')
   if r.bits(1):r.read('fff')
  if f[6]:r.read('ifffI')
  if f[7]:r.read('ff')
  if f[8]:
   r.read('ff');r.bits(1);r.bits(1)
  speeds=r.read('9f');forces=r.read('I');r.read('f');r.read('17f')
  if forces:raise ValueError('unsupported movement forces')
  if r.bits(1):
   r.read('ifff')
   if r.bits(1):read_spline_move(r)
  if not all(math.isfinite(x) for x in speeds):raise ValueError('invalid speeds')
 if flags['transport']:transport(r)
 if flags['stationary']:
  result['position']=r.read('fff');result['orientation']=r.read('f')
 if flags['victim']:r.guid()
 if flags['time']:r.read('I')
 if flags['vehicle']:r.read('if')
 if flags['animkit']:r.read('HHH')
 if flags['rotation']:r.read('Q')
 if flags['gameobject']:
  r.read('I');a,b,c=[r.bits(1) for _ in range(3)]
  if b:r.read('II');r.bits(3)
  if a:r.read('I')
  if c:r.read('f')
 if flags['smooth']:
  r.bits(1);r.bits(1)
  if r.bits(1):r.guid()
 if flags['scene']:
  local,battle=r.bits(1),r.bits(1)
  if local:r.bit=0;r.take(r.bits(7))
  if battle:raise ValueError('unsupported pet battle create')
 if flags['player']:
  scene,runes=r.bits(1),r.bits(1)
  if scene:
   count=r.read('I')
   if count>10000:raise ValueError('scene count')
   for _ in range(count):r.read('i')
  if runes:
   r.read('BB');count=r.read('I')
   if count>100:raise ValueError('rune count')
   r.take(count)
 if flags['conversation'] and r.bits(1):r.read('I')
 if flags['room']:r.guid()
 if flags['decor']:r.guid()
 if flags['mesh']:r.guid();r.read('8fB')
 for _ in range(pause):r.read('I')
 return result

def digest(b):
    return hashlib.sha256(b).hexdigest()

def unit_prefix(fields, guid_entry):
    r = R(fields)
    visibility = r.read('B')
    fragments = []
    while True:
        value = r.read('B')
        if value == 255:
            break
        fragments.append(value)
        if len(fragments) > 20:
            raise ValueError('too many fragments')
    if fragments[:1] != [3] and fragments[:2] != [2,3]:
        raise ValueError('unsupported leading fragments')
    if r.read('B') != 1:
        raise ValueError('CGObject not active')
    entry, dynamic, scale = r.read('iIf')
    if entry != guid_entry or not math.isfinite(scale) or not 0 < scale < 100:
        raise ValueError('ObjectData invariant failed')
    start = r.o
    display, npc, npc2, visual, anim, animkit, effects, objective, override = r.read('i7Ii')
    if display <= 0 or effects > 1000:
        raise ValueError('UnitData prefix invariant failed')
    for _ in range(effects):
        r.read('I')
    return {'visibility':visibility, 'fragments':fragments, 'objectEntry':entry,
        'objectDynamicFlags':dynamic, 'objectScale':scale, 'displayId':display,
        'npcFlags':npc, 'npcFlagsHex':hex(npc), 'npcFlags2':npc2,
        'npcFlags2Hex':hex(npc2), 'repairBit0x1000':bool(npc & 0x1000),
        'unitPrefixOffsetInFields':start, 'unitPrefixFirst12BytesHex':fields[start:start+12].hex(),
        'decodedInitialBytes':r.o, 'opaqueTailBytes':len(fields)-r.o}

def envelope(p):
    r = R(p)
    mapid, count = r.read('HI')
    flags = r.read('B')
    if mapid > 30000 or count > 10000 or flags & 0x3f:
        raise ValueError('not update header')
    removed = 0
    if flags & 0x40:
        destroyed, removed = r.read('hI')
        if destroyed < 0 or destroyed > removed or removed > 10000:
            raise ValueError('bad removed counts')
        for _ in range(removed):
            r.guid()
    declared = r.read('I')
    if declared != len(p)-r.o or (count and not declared):
        raise ValueError('declared data size mismatch')
    return r, mapid, count, flags, removed, declared

def parse_blocks(p, meta):
    r, mapid, count, flags, removed, declared = envelope(p)
    records = []
    types = collections.Counter()
    for i in range(count):
        begin = r.o
        kind = r.read('B')
        guid = r.guid()
        types[str(kind)] += 1
        if kind == 0:
            length = r.read('I')
            r.take(length)
        elif kind in (1,2):
            object_type = r.read('B')
            if object_type > 20:
                raise ValueError('invalid object type')
            movement_begin = r.o
            movement = move(r, guid)
            movement_end = r.o
            length = r.read('I')
            fields_begin = r.o
            fields = r.take(length)
            if guid[2] in (156800,167213):
                if object_type != 5 or guid[1] != 8:
                    raise ValueError('target not creature unit')
                records.append({**meta, 'entry':guid[2], 'map':mapid, 'blockIndex':i,
                    'blockStart':begin, 'blockType':kind, 'objectType':object_type,
                    'movementStart':movement_begin, 'movementBytes':movement_end-movement_begin,
                    'movementFlags':movement['flags'], 'fieldsStart':fields_begin,
                    'fieldsBytes':length, **unit_prefix(fields,guid[2])})
        else:
            raise ValueError('unsupported update type')
    if r.o != len(p):
        raise ValueError('trailing packet bytes')
    for record in records:
        record.update(completePacketFramingConsumed=True, enclosingBlocks=count,
            enclosingRemovedObjects=removed, enclosingDeclaredDataBytes=declared,
            headerFlags=hex(flags), packetRemainingBytes=0)
    return records, types

def scan(path, label):
    size, expected_sha = EXPECTED[label]
    with path.open('rb') as stream:
        raw = stream.read(size)
    if len(raw) != size or digest(raw) != expected_sha:
        raise ValueError(f'{label}: analyzed prefix size or SHA256 does not match')
    if raw[:3] != b'PKT' or struct.unpack_from('<H',raw,3)[0] != 0x301:
        raise ValueError('wrong PKT format')
    build = struct.unpack_from('<I',raw,6)[0]
    if build != 71263:
        raise ValueError('unexpected capture build')
    locale = raw[10:14].decode('ascii')
    base_tick = struct.unpack_from('<I',raw,58)[0]
    offset = 66+struct.unpack_from('<I',raw,62)[0]
    packet = 0
    candidate_counts = collections.Counter()
    complete_counts = collections.Counter()
    errors = collections.defaultdict(collections.Counter)
    records = []
    while offset < len(raw):
        begin = offset
        if offset+20 > len(raw):
            raise ValueError('truncated record header')
        direction,connection,tick,extra,size = struct.unpack_from('<4sIIII',raw,offset)
        offset += 20+extra
        if direction not in (b'CMSG',b'SMSG') or size < 4 or offset+size > len(raw):
            raise ValueError('invalid record framing')
        opcode = struct.unpack_from('<I',raw,offset)[0]
        payload_offset = offset+4
        payload = raw[payload_offset:offset+size]
        offset += size
        packet += 1
        if direction != b'SMSG':
            continue
        try:
            envelope(payload)
        except (ValueError,IndexError,AssertionError,struct.error):
            continue
        op = hex(opcode)
        candidate_counts[op] += 1
        meta = {'capture':label, 'packet':packet, 'recordOffset':begin,
            'payloadOffset':payload_offset, 'opcode':op,
            'elapsedMs':(tick-base_tick)&0xffffffff, 'payloadBytes':len(payload),
            'payloadSha256':digest(payload)}
        try:
            selected, types = parse_blocks(payload,meta)
            complete_counts[op] += 1
            records.extend(selected)
        except (ValueError,IndexError,AssertionError,struct.error) as e:
            errors[op][str(e) or type(e).__name__] += 1
    assert offset == len(raw)
    return {'capture':label, 'analyzedPrefixSha256':digest(raw), 'analyzedPrefixBytes':len(raw),
        'build':build, 'locale':locale, 'packetCount':packet, 'completeCaptureRecordFraming':True,
        'opcodeDiscovery':{'allSmsGScanned':True, 'headerAndDeclaredSizeMatches':dict(candidate_counts),
            'completeUpdateFramingMatches':dict(complete_counts),
            'unsupportedOrRejectedEnvelopes':{k:dict(v) for k,v in errors.items()}},
        'acceptedCreates':records}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('capture_1', type=Path, help='Original first capture or its documented complete-record prefix')
    parser.add_argument('capture_2', type=Path, help='Original second capture or its documented complete-record prefix')
    parser.add_argument('--output', type=Path, help='Optional sanitized JSON output path')
    args = parser.parse_args()
    SPLINE_STATS.clear()
    report = {'method': 'Structural discovery across all SMSG; exact PKT build 71263; only target creates with complete enclosing packet framing are accepted.',
              'captures': [scan(args.capture_1, 'capture-1'), scan(args.capture_2, 'capture-2')],
              'activeSplineDecodingStats': dict(SPLINE_STATS)}
    output = json.dumps(report, indent=2) + '\n'
    if args.output:
        args.output.write_text(output)
    else:
        print(output, end='')

if __name__ == '__main__':
    main()
