# DB/Loot: Exile's Reach creature loot and Quilboar Treasures observations

This is an evidence-only issue draft. It records the Retail observations behind earlier local loot and treasure-XP changes. It does not propose a complete Retail loot table, exact drop chances, or a ready-to-apply SQL fix.

Branch: `master`  
Core revision: `2ce3ec2216f642850f1aa6c9a7a93c99f07666e9`  
Baseline used by the original audit: `TDB 1210.26091`  
Observed Retail version: `12.1.7.71240`, locale `ruRU`.

## Creature loot

The original baseline audit found `LootID=0` for these entries in difficulty rows 0 and 1. Preparation reproduced the same rows on pristine TDB 1210.26091 plus all 104 current master updates. Retail supplied the following items:

| Creature | Loot responses | Observed item/count pairs | Responses containing the item |
| --- | ---: | --- | ---: |
| [156716](https://www.wowhead.com/npc=156716) | 21 | [771](https://www.wowhead.com/item=771) ×1 | 12 |
| 156716 | 21 | [2295](https://www.wowhead.com/item=2295) ×1 | 9 |
| [165727](https://www.wowhead.com/npc=165727) | 5 | [5118](https://www.wowhead.com/item=5118) ×1 | 5 |
| [165730](https://www.wowhead.com/npc=165730) | 3 | 5118 ×1 | 2 |
| 165730 | 3 | [5566](https://www.wowhead.com/item=5566) ×1 | 1 |

These are observed counts. They do not establish 12/21, 9/21, 2/3, 1/3, or 100% as the actual Retail probabilities. They also do not exclude other possible items. The previous local implementation used equal alternatives or a guaranteed known item to fill otherwise empty tables; those choices are not part of this upstream evidence submission.

All 29 responses in this table were decoded again from the original packet bytes. Each item award was checked against the corresponding loot-slot removal and subsequent item-push packet, including the item ID and quantity. The earlier full audit covered 63 loot responses, 61 removals, 66 item pushes, 27 coin payouts, and 72 kill notifications, with no decoding errors. All 61 creature-loot responses in that audit matched an exact killed-creature identity. The sanitized attachment records packet numbers, offsets, opcodes, and payload hashes without publishing those raw identities.

## Coin lower-bound conflicts

The captured payouts include amounts below the original database minimum:

| Creature | Original `GoldMin` | Captured payout | Captured payout values in the sample |
| --- | ---: | ---: | --- |
| [150229](https://www.wowhead.com/npc=150229) | 2 | 1 copper | 1, 2 |
| [150237](https://www.wowhead.com/npc=150237) | 4 | 3 copper | 3, 4, 5, 6, 7, 8 |
| [150238](https://www.wowhead.com/npc=150238) | 4 | 2 copper | 2, 3, 4, 5, 7 |

Each highlighted payout was checked again against the corresponding `LOOT_MONEY_NOTIFY`. At `Rate.Drop.Money=1`, the existing [money-generation code](https://github.com/TrinityCore/TrinityCore/blob/2ce3ec2216f642850f1aa6c9a7a93c99f07666e9/src/server/game/Loot/Loot.cpp#L845) cannot produce those amounts from the stated minimums. This supports allowing payouts as low as the captured values; it does not prove that these are the true Retail minimums. The sample does not establish upper bounds. No `GoldMax` change is proposed here.

## Quilboar Treasures loot

[Quilboar Treasures, gameobject 329918](https://www.wowhead.com/object=329918) uses personal-loot ID `97512` in the fully decoded Retail gameobject cache (`Data30`); `Data1=0` is not evidence that this object lacks loot. The original database audit found the corresponding treasure loot table empty; this was also reproduced on the updated pristine preparation database.

Two independent captures contain an opening of this chest. Both responses contain [169819](https://www.wowhead.com/item=169819) ×1 and [174805](https://www.wowhead.com/item=174805) ×1, with zero coins. The chest responses are capture 1 packet `35800` and capture 3 packet `34259`. Both loot payloads were fully decoded again.

Both observations contain the mail bracers. The cloth/leather/plate alternatives `174803`, `174804`, and `174806`, and the class conditions used by the earlier local implementation, were inferred from client DB2 item variants and existing equipment rules. Those variants were not observed dropping from this chest in these captures. Two openings also cannot establish guaranteed drops or complete class and specialization behavior.

## Treasure XP: observed values and unresolved rules

The opening windows include these fully decoded XP notifications:

| Capture | XP packet | Chest loot packet | Decoded `Original` | `Reason` | `Amount` | `GroupBonus` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 | 35798 | 35800 | 480 | 10 | 0 | 1.0 |
| 3 | 34195 | 34259 | 332 | 10 | 0 | 1.0 |

The XP notifications have a zero source GUID. Their attribution to opening this chest follows the event timing, not an explicit chest entry in the XP payload. The accompanying bracer item modification of type 9 is 6 in capture 1 and 4 in capture 3.

Client `QuestXP` rows 4 and 6 contain values 605 and 875 in `Difficulty[5]` (the exported column is named `Difficulty6`). The local formula `floor(floor(value / 2) × 1.1)` produces 332 and 480. Matching those two values is evidence for a candidate model, not proof of the complete Retail formula or its behavior at other levels.

Both captures show anniversary spell `455020` active at the opening. Its client DB2 effects include **both** general XP aura `200` and quest XP aura `291`, each at +10%. The packets therefore cannot distinguish which modifier this treasure uses. The previous local code chose the general XP modifier and an exploration-rate setting; neither choice is established by these two captures. A capture where those aura categories differ, plus awards without the anniversary buff and at additional levels, is needed before presenting an upstream XP implementation as verified.

The client `Vignette` row `3752` has `VisibleTrackingQuestID=56579` and `RewardQuestID=0`. Using quest `56579` as a persistent character collection marker was a local inference from this DB2 mapping. These captures do not directly establish the Retail quest-reward state, reopen behavior, relog/restart persistence, or account-wide collection rules. The local test confirming that opening and looting worked does not resolve those Retail questions.

## Evidence attachment and remaining work

`evidence.json` contains the sanitized primary packet references, exact observed item/count pairs, coin correlations, XP fields, aura context, and selected client DB2 rows. Both capture hashes and the gameobject-cache hash were verified during preparation. Capture SHA-256 values are:

```text
5bda371d4e7d152cc192fdebacabb871cb58815d57cd61d3da0e79781eb6844b
5de9a83ca13ec0b378b536495b4dfba7cf4cc38f2acda037c0f5944ec79778a9
```

The attachment excludes raw captures, raw GUIDs, player names, and local machine paths. No gameplay SQL is attached. Maintainer review and additional Retail observations are needed to turn the unresolved loot probabilities, class handling, XP modifier, and persistent tracking behavior into an upstream implementation. `CONTRIBUTING.md` requests a ticket for SQL-only fixes; any later C++ treasure behavior should be proposed separately with its supporting SQL and validation.
