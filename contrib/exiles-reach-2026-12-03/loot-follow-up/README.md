# Exile's Reach loot follow-up

The SQL is a focused proposal for review: permit three captured lower corpse-coin amounts, and reuse the existing Wandering Boar table 164826 for missing entry 156716. Reusing a matching existing table is an inference; its existing 55/45 chances are not measurements from this capture.

The SQL passed transaction application, repeat application and rollback on pristine TDB 1210.26091 plus 104 master updates at 2ce3ec2216f642850f1aa6c9a7a93c99f07666e9. Only the six GoldMin values and two LootID fields changed. GoldMax, existing loot items/chances, and doe/stag entries remained unchanged. No production database or game service was modified.

The packet evidence in ../research/evidence.json establishes the observed source/item/count pairs and the pre-distribution coin amounts. The complete creature candidate is in full-creature-fix.sql, with its own full-sql-verification.json. It adds a proposed guaranteed doe tooth and an equal-choice stag group. Those are provisional review parameters, not measured Retail probabilities; the item/count observations remain separate from these choices. Treasure reward data is reported without a speculative loot/XP implementation. No new gameplay run of the shared-table proposal is claimed.
