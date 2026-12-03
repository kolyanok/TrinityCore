-- Restore UNIT_NPC_FLAG_REPAIR while preserving the existing vendor/gossip bits.
-- Quartermaster Richter (Alliance) and Provisioner Jin'hake (Horde).
UPDATE `creature_template` SET `npcflag`=`npcflag`|4096 WHERE `entry` IN (156800,167213);
