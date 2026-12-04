void Player::SetQuestObjectiveData(QuestObjective const& objective, int32 data)
{
    if (objective.StorageIndex < 0)
    {
        TC_LOG_ERROR("entities.player.quest", "Player::SetQuestObjectiveData: called for quest {} with invalid StorageIndex {} (objective data is not tracked)",
            objective.QuestID, objective.StorageIndex);
        return;
    }

    auto itr = m_QuestStatus.find(objective.QuestID);
    if (itr == m_QuestStatus.end())
    {
        TC_LOG_ERROR("entities.player.quest", "Player::SetQuestObjectiveData: player '{}' ({}) doesn't have quest status data (QuestID: {})",
            GetName(), GetGUID().ToString(), objective.QuestID);
        return;
    }

    QuestStatusData& status = itr->second;

    if (uint8(objective.StorageIndex) >= MAX_QUEST_COUNTS)
    {
        TC_LOG_ERROR("entities.player.quest", "Player::SetQuestObjectiveData: player '{}' ({}) quest {} out of range StorageIndex {}",
            GetName(), GetGUID().ToString(), objective.QuestID, objective.StorageIndex);
        return;
    }

    if (status.Slot >= MAX_QUEST_LOG_SIZE)
        return;

    // No change
    int32 oldData = GetQuestSlotObjectiveData(status.Slot, objective);
    if (oldData == data)
        return;

    // Add to save
    m_QuestStatusSave[objective.QuestID] = QUEST_DEFAULT_SAVE_TYPE;

    // Update quest fields
    if (!objective.IsStoringFlag())
        SetQuestSlotCounter(status.Slot, objective.StorageIndex, data);
    else if (data)
        SetQuestSlotObjectiveFlag(status.Slot, objective.StorageIndex);
    else
        RemoveQuestSlotObjectiveFlag(status.Slot, objective.StorageIndex);

    if (Quest const* quest = sObjectMgr->GetQuestTemplate(objective.QuestID))
        sScriptMgr->OnQuestObjectiveChange(this, quest, objective, oldData, data);
}
void Player::_LoadQuestStatusObjectives(PreparedQueryResult result)
{

    ////                                                       0        1       2
    //QueryResult* result = CharacterDatabase.PQuery("SELECT quest, objective, data FROM character_queststatus_objectives WHERE guid = '{}'", GetGUIDLow());

    if (result)
    {
        do
        {
            Field* fields = result->Fetch();

            uint32 questID = fields[0].GetUInt32();
            Quest const* quest = sObjectMgr->GetQuestTemplate(questID);
            if (!quest)
                continue;

            auto itr = m_QuestStatus.find(questID);
            if (itr != m_QuestStatus.end() && itr->second.Slot < MAX_QUEST_LOG_SIZE)
            {
                QuestStatusData& questStatusData = itr->second;
                uint8 storageIndex = fields[1].GetUInt8();
                auto objectiveItr = std::find_if(quest->Objectives.begin(), quest->Objectives.end(), [=](QuestObjective const& objective) { return uint8(objective.StorageIndex) == storageIndex; });
                if (objectiveItr != quest->Objectives.end())
                {
                    int32 data = fields[2].GetInt32();
                    if (!objectiveItr->IsStoringFlag())
                        SetQuestSlotCounter(questStatusData.Slot, storageIndex, data);
                    else if (data)
                        SetQuestSlotObjectiveFlag(questStatusData.Slot, storageIndex);
                }
                else
                    TC_LOG_ERROR("entities.player", "Player::_LoadQuestStatusObjectives: Player '{}' ({}) has quest {} out of range objective index {}.", GetName(), GetGUID().ToString(), questID, storageIndex);
            }
            else
                TC_LOG_ERROR("entities.player", "Player::_LoadQuestStatusObjectives: Player {} ({}) does not have quest {} but has objective data for it.", GetName(), GetGUID().ToString(), questID);
        }
        while (result->NextRow());
    }
}
