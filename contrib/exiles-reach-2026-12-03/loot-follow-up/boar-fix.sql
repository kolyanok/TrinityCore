-- Wandering Boar: reuse the existing Exile's Reach Wandering Boar loot table.
UPDATE `creature_template_difficulty` SET `LootID`=164826
WHERE `Entry`=156716 AND `DifficultyID` IN (0,1) AND `LootID`=0;
