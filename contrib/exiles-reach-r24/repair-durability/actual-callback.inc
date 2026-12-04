class quest_who_lurks_in_the_pit : public QuestScript
{
public:
    explicit quest_who_lurks_in_the_pit(char const* name) : QuestScript(name) { }
    void OnQuestStatusChange(Player* player, Quest const* /*quest*/, QuestStatus oldStatus, QuestStatus status) override
    {
        if (status == QUEST_STATUS_INCOMPLETE)
        {
            if (oldStatus == QUEST_STATUS_NONE)
                ClearPitCocoonUseState(player);
            player->CastSpell(player, PitAmbience, true);
            PitUpdatePhases(player);
            PitConversation(player, GetPitData(player), false);
            EnsurePitDruid(player);
            StartPitDruidRecovery(player);
        }
        else if (status == QUEST_STATUS_COMPLETE)
            PitUpdatePhases(player); // Objective callbacks run before CompleteQuest changes the status.
        else if (status == QUEST_STATUS_NONE)
        {
            ClearPitCocoonUseState(player);
            player->GetSceneMgr().CancelSceneBySceneId(PitAlliance.Scene);
            player->GetSceneMgr().CancelSceneBySceneId(PitHorde.Scene);
            PitClearEscape(player);
            player->RemoveAura(PitAmbience);
            PitRemoveActors(player, true);
            if (oldStatus == QUEST_STATUS_INCOMPLETE || oldStatus == QUEST_STATUS_COMPLETE)
                SchedulePitAbandonReset(player);
        }
    }
    void OnQuestObjectiveChange(Player* player, Quest const*, QuestObjective const& objective, int32 oldAmount, int32 newAmount) override
    {
        PitQuestData const& data = GetPitData(player);
        if (newAmount <= oldAmount)
            return;
        if (objective.ID == data.Cocoons && oldAmount < 5 && newAmount >= 5)
        {
            if (!player->GetQuestObjectiveData(data.Quest, data.Boss))
                PitConversation(player, data, true);
            EnsurePitDruid(player); // Hrun may have been defeated before the last cocoon.
        }
        else if (objective.ID == data.Boss)
        {
            player->RemoveAura(321692); // Captured Hrun ritual beam disappears on rescue.
            PitUpdatePhases(player);
            // Retail damages equipment on Hrun credit, before releasing the druid.
            // The native objective counter persists this once-per-attempt transition.
            if (oldAmount == 0 && player->GetMapId() == 2175
                && player->GetQuestStatus(data.Quest) == QUEST_STATUS_INCOMPLETE
                && !player->GetQuestRewardStatus(data.Quest))
                player->CastSpell(player, PitEquipmentDamage, true);
            EnsurePitDruid(player, true);
        }
        else if (objective.ID == data.Ride)
        {
            PitRemoveActors(player, false);
            PitUpdatePhases(player);
            SchedulePitReturnToCamp(player);
        }
    }
};
class player_pit_recovery : public PlayerScript
{
public:
    player_pit_recovery() : PlayerScript("player_pit_recovery") { }
    void OnLogin(Player* player, bool) override
    {
        if (player->GetMapId() != 2175)
            return;
        player->RemoveAura(PitAmbience);
        player->GetSceneMgr().CancelSceneBySceneId(2380);
        PitClearEscape(player);
        EnsurePitDruid(player);
        StartPitDruidRecovery(player);
    }
    void OnUpdateZone(Player* player, uint32, uint32) override
    {
        if (player->GetMapId() == 2175)
        {
            EnsurePitDruid(player);
            StartPitDruidRecovery(player);
        }
    }
    void OnLogout(Player* player) override { PitRemoveActors(player, true); }
    void OnMapChanged(Player* player) override
    {
        if (player->GetMapId() == 2175)
        {
            EnsurePitDruid(player);
            StartPitDruidRecovery(player);
        }
        else if (player->HasAura(PitAlliance.Escape) || player->HasAura(PitHorde.Escape))
            PitClearEscape(player);
    }
};
