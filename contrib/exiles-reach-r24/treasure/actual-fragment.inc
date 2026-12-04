// Exile's Reach treasures: retain native personal loot and character tracking.
struct go_exiles_reach_treasure : public GameObjectAI
{
    explicit go_exiles_reach_treasure(GameObject* gameObject) : GameObjectAI(gameObject) { }

    bool OnGossipHello(Player* player) override
    {
        if (me->GetMapId() != 2175)
            return false;

        uint32 trackingQuest;
        switch (me->GetEntry())
        {
            case 329918: trackingQuest = 56579; break;
            case 329919: trackingQuest = 56581; break;
            default: return false;
        }

        // Preserve uncollected personal loot; never generate a second reward
        // after collection, relog or restart. The marker is Vignette DB2 data.
        if (player->IsQuestRewarded(trackingQuest))
        {
            Loot const* loot = me->GetLootForPlayer(player);
            return !loot || loot->isLooted();
        }
        if (!player->IsAlive())
            return true;

        uint8 rewardLevel = player->GetLevel();
        if (Optional<ContentTuningLevels> levels = sDB2Manager.GetContentTuningData(me->GetGOInfo()->ContentTuningId,
            player->m_playerData->CtrOptions->ConditionalFlags))
            rewardLevel = uint8(std::clamp<int16>(rewardLevel, levels->MinLevel, levels->MaxLevel));

        if (QuestXPEntry const* row = sQuestXPStore.LookupEntry(rewardLevel))
        {
            uint32 xp = row->Difficulty[5] / 2;
            xp = uint32(float(xp) * player->GetTotalAuraMultiplier(SPELL_AURA_MOD_XP_PCT)
                * sWorld->getRate(RATE_XP_EXPLORE));
            player->GiveXP(xp, nullptr);
        }

        // Native GameObject::Use generates and retains each player's loot.
        player->SetRewardedQuest(trackingQuest);
        return false;
    }
};
