# Exile’s Reach: rescue, rewards and repair follow-up

Base: TrinityCore/master `2ce3ec2216f642850f1aa6c9a7a93c99f07666e9`.

The separate proposals cover both Harpy Roost factions, owner-scoped reset/replay and totems, companion combat/healing/animation/departure, native localized speech, creature loot, both treasure rewards and collection, Repair Yourself, and the missing Horde repair translation. Existing issues/PRs are referenced instead of duplicated.

The 40-metre companion combat bound, nonlethal 1-HP companion protection, and introduction voice priority are server implementation policies. Captures do not prove Retail’s exact chase limit, immortality, or a rule suppressing harpy voices. Native speech packets do overlap the introduction; the policy protects a locally reported interruption while preserving text and combat timing. Ready pose 333 persists through the native victory/return interval; bleed 317561 is removed at victory.

Loot source/item/count observations are evidence. Proposed drop chances, class completion and money envelopes are identified in the SQL/body; they are not measured Retail distributions. Treasure XP fits four captured opening windows, but modifier category, rate category and native XP notification reason remain unresolved.

Full captures, player identifiers, character databases, audio resources, encryption material, and machine paths are excluded. Numeric packet/offset references and hashes allow the extracted observations to be checked against privately retained source captures. No fresh client playthrough of the clean PR refactors is claimed.
