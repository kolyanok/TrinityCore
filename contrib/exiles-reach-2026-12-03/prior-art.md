# Prior work and overlap check

Checked on 2026-12-03 against TrinityCore master `2ce3ec2216f642850f1aa6c9a7a93c99f07666e9`.

[PR 31803](https://github.com/TrinityCore/TrinityCore/pull/31803), "Core/PacketIO: Implement CMSG_QUERY_QUEST_ITEM_USABILITY and SMSG_QUEST_ITEM_USABILITY_RESPONSE", was closed without merging on 2026-04-28. Its five-file patch was inspected during preparation. It is prior art and should be acknowledged in the new proposal.

Both proposals use the same broad response layout: target GUID, two item counts, a GUID array and a usability bit array. The new candidate does not claim that this layout was first proposed here. Its sanitized Retail fixtures validate 133 single-item structures; multi-item ordering is still independently unconfirmed by Retail captures.

The older eligibility handler accepts only creatures and infers usability from spell-click data or from the quest's source item and monster/kill-credit objectives. This candidate uses Unit/GameObject target identity, a bounded query count, owned usable inventory/equipment items, client visibility, explicit spell target rules, and ordinary Source17 conditions. It does not use kill credit as proof that an item spell can target the creature. Scripted and reference conditions are conservatively rejected.

Focused open issue/PR searches covered Resizer, Giant Boar, QUEST_ITEM_USABILITY, Torgok and numeric entries/properties 156800, 167213, 329918, 4693, 4694. No matching open proposal was found. The numeric search returned unrelated [Dalaran issue 19948](https://github.com/TrinityCore/TrinityCore/issues/19948). This is a focused check, not a guarantee that no broader Exile's Reach report exists. Search again immediately before submission; use an existing relevant issue if one is found.

Contribution rules used: [CONTRIBUTING.md](https://github.com/TrinityCore/TrinityCore/blob/2ce3ec2216f642850f1aa6c9a7a93c99f07666e9/CONTRIBUTING.md), [PR template](https://github.com/TrinityCore/TrinityCore/blob/2ce3ec2216f642850f1aa6c9a7a93c99f07666e9/pull_request_template.md), and [issue template](https://github.com/TrinityCore/TrinityCore/blob/2ce3ec2216f642850f1aa6c9a7a93c99f07666e9/issue_template.md). SQL-only contributions go through issues; each C++ fix has its own branch. The accompanying quest-item SQL uses an impossible date and should be renamed by maintainers when integrated.
