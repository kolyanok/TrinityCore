# Retail 71263 repair flags: Alliance and Horde

Fresh Retail **12.1.7.71263**, ruRU captures directly confirm the repair bit for both Exile's Reach quartermasters. These are decoded CREATE snapshots, separate from the earlier local-server/database validation.

| NPC | Capture / packet | NpcFlags | NpcFlags2 | Repair bit |
| --- | --- | --- | --- | --- |
| Provisioner Jin'hake, 167213 (Horde) | capture-1 / 9413 | 4736 (`0x1280`) | 0 | `0x1000` present |
| Quartermaster Richter, 156800 (Alliance) | capture-1 / 19711 | 4736 (`0x1280`) | 0 | `0x1000` present |
| Quartermaster Richter, 156800 (Alliance) | capture-2 / 9159, 12318 | 4736 (`0x1280`) | 0 | `0x1000` present |

[proof.json](proof.json) contains the packet numbers, byte offsets, payload hashes, complete enclosing-packet framing results and decoded fields. [excerpts.txt](excerpts.txt) provides a short text extract. Only the first twelve UnitData bytes are included as raw bytes: little-endian DisplayID, NpcFlags and NpcFlags2. They contain no GUID or player identity.

```text
Jin'hake: 6c780100 80120000 00000000  -> DisplayID 96364, NpcFlags 4736, NpcFlags2 0
Richter: 0e5f0100 80120000 00000000  -> DisplayID 89870, NpcFlags 4736, NpcFlags2 0
```

The additive SQL in issue #32176 remains appropriate:

```sql
UPDATE `creature_template` SET `npcflag`=`npcflag`|4096 WHERE `entry` IN (156800,167213);
```

This adds only the missing repair bit. It does not replace the complete template value with a viewer-dependent snapshot: Richter's existing template gossip bit is preserved, so the audited local value becomes 4737 rather than the captured 4736.

## Reproduction

Keep the original captures private. The two capture aliases identify these exact complete-record prefixes:

| Alias | Analyzed bytes | Packets | SHA256 of analyzed prefix |
| --- | --- | --- | --- |
| capture-1 | 1934977 | 20558 | `2c2a08255c83e811759a9e6ba480951d50e6db4be3201ddc1d78d034a5dc64f5` |
| capture-2 | 1800621 | 15171 | `8a32c77d9f1e00a561ad4143dda9985b2bd952407536be9928b66177b9bb944a` |

The second recording continued after this snapshot. The parser reads only the documented prefix length and checks its SHA256; it also accepts a longer original file whose prefix matches. No incomplete record bytes are included.

```sh
python3 prefix_parser.py FIRST_CAPTURE.pkt SECOND_CAPTURE.pkt --output prefix-report.json
```

The self-contained standard-library parser exports decoded NPC fields and packet metadata only. It follows the update envelope, removal list, block sequence, supported movement branches including active splines, declared field length, entity fragments, ObjectData and the early UnitData create prefix. Creature GUID kind/entry, mover identity and ObjectData.EntryID must agree. All four cited enclosing packets are consumed completely; Jin'hake's packet contains 55 blocks. Raw GUIDs stay in memory and are not exported.

The observed `0x005e0000` update opcode was classified structurally from the new capture, scanning all server-message opcodes. The older WPP opcode table was not substituted for a 71263 table. The field-order/movement references and their hashes are in [parser-metadata.json](parser-metadata.json), including [WPP's early UnitData reader](https://github.com/TrinityCore/WowPacketParser/blob/62422dd148baffa340725acc952f136c3a8078a8/WowPacketParserModule.V12_0_0_65390/Parsers/UpdateFieldsHandler1215.cs#L844), [the core's create writer](https://github.com/TrinityCore/TrinityCore/blob/2ce3ec2216f642850f1aa6c9a7a93c99f07666e9/src/server/game/Entities/Object/Updates/UpdateFields.cpp#L985), and [the repair-bit definition](https://github.com/TrinityCore/TrinityCore/blob/2ce3ec2216f642850f1aa6c9a7a93c99f07666e9/src/server/game/Entities/Unit/UnitDefines.h#L332).

## Scope

This confirms the repair-service bit at these CREATE snapshots. The 598-byte later UnitData tail remains opaque, and subsequent VALUES updates are not reconstructed. Six other update-shaped packets fail the supported decoder and are excluded. No direct repair request or successful durability restoration is claimed from these prefixes. The raw captures, full payloads, player/account names, original GUIDs and private paths are not distributed.
