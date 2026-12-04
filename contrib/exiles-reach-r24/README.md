# Exile’s Reach: rescue, rewards and repair follow-up

Base: TrinityCore/master `2ce3ec2216f642850f1aa6c9a7a93c99f07666e9`.

The separate proposals cover both Harpy Roost factions, owner-scoped reset/replay and totems, companion combat/healing/animation/departure, native localized speech, creature loot, both treasure rewards and collection, Repair Yourself, and the missing Horde repair translation. Existing issues/PRs are referenced instead of duplicated.

The 40-unit (yard) companion combat bound, nonlethal 1-HP companion protection, and introduction voice priority are server implementation policies. Captures do not prove Retail’s exact chase limit, immortality, or a rule suppressing harpy voices. Native speech packets do overlap the introduction; the policy protects a locally reported interruption while preserving text and combat timing. Ready pose 333 persists through the native victory/return interval; bleed 317561 is removed shortly after victory (within0–1124ms in these captures).

Loot source/item/count observations are evidence. Proposed drop chances, class completion and money envelopes are identified in the SQL/body; they are not measured Retail distributions. Treasure XP fits four captured opening windows, but modifier category, rate category and native XP notification reason remain unresolved.

Full captures, player identifiers, character databases, audio resources, encryption material, and machine paths are excluded. Original capture filenames and timestamps are omitted. Numeric packet/offset references and hashes allow the extracted observations to be checked against privately retained source captures. No fresh client playthrough of the clean PR refactors is claimed.

## Publications

- [Harpy Roost, both factions, reset/replay and speech](https://github.com/TrinityCore/TrinityCore/pull/32194).
- [Repair Yourself, both factions](https://github.com/TrinityCore/TrinityCore/pull/32192).
- [Both treasure rewards and collection](https://github.com/TrinityCore/TrinityCore/pull/32193).
- [Creature loot and coins](https://github.com/TrinityCore/TrinityCore/issues/32190).
- [Measured Herbert ruRU duration](https://github.com/TrinityCore/TrinityCore/issues/32191).
- [Additional Horde repair translation](https://github.com/TrinityCore/TrinityCore/issues/32189#issuecomment-7405749777).

[Coverage of all 48 inventory items](coverage.json) maps older fixes to their existing submissions and identifies superseded or environment-only work. Submitted/open does not mean merged. The full standalone Harpy worldserver link, three no-PCH changed translation units, native SQL checks for all six packages, and bounded behavior fixtures passed. Fresh standalone in-game replay remains unobserved; remote CI results are recorded separately.
