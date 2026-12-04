
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <memory>
#include <set>
#include <string>
#include <utility>
#include <vector>
using uint8=std::uint8_t; using uint16=std::uint16_t; using uint32=std::uint32_t; using int32=std::int32_t;
constexpr uint16 MAX_QUEST_LOG_SIZE=35, MAX_QUEST_COUNTS=32;
constexpr uint8 QUEST_DEFAULT_SAVE_TYPE=1;
enum Team { HORDE=67, ALLIANCE=469 };
#define TC_LOG_ERROR(...) ((void)0)
enum QuestStatus : uint8
{
    QUEST_STATUS_NONE           = 0,
    QUEST_STATUS_COMPLETE       = 1,
    //QUEST_STATUS_UNAVAILABLE    = 2,
    QUEST_STATUS_INCOMPLETE     = 3,
    //QUEST_STATUS_AVAILABLE      = 4,
    QUEST_STATUS_FAILED         = 5,
    QUEST_STATUS_REWARDED       = 6,        // Not used in DB
    MAX_QUEST_STATUS
};
struct PitQuestData
{
    uint32 Quest, Cocoons, Boss, Ride, Druid, Freed, Escape, Scene;
    uint32 AcceptConversation, LastCocoonConversation, ReturnConversation;
    std::array<uint32, 2> AcceptEntries, AcceptActorIds;
    std::array<uint32, 3> ReturnEntries, ReturnActorIds;
    uint32 Trapped, HumanoidDisplay, BearDisplay;
};
PitQuestData const PitAlliance = { 55639, 391939, 391940, 393740, 156929, 160964, 312463, 2379,
    12121, 12120, 12124, { 156891, 156803 }, { 71500, 71501 },
    { 156932, 154300, 156803 }, { 73029, 71505, 71504 }, 156902, 91010, 73350 };
PitQuestData const PitHorde = { 59949, 397290, 397291, 397292, 167254, 167244, 325531, 2491,
    14538, 14540, 14557, { 167225, 167226 }, { 76370, 76371 },
    { 166575, 167258, 167259 }, { 76387, 76388, 76389 }, 167250, 96317, 64984 };
constexpr uint32 PitAmbience = 312605;
constexpr uint32 PitPhaseSpell = 82238;
constexpr uint32 PitEquipmentDamage = 292656;

struct Player;
struct QuestObjective
{
    uint32 ID=0,QuestID=0;
    int32 StorageIndex=0;
    bool flag=false;
    bool IsStoringFlag() const { return flag; }
};
struct Quest
{
    uint32 id;
    std::vector<QuestObjective> Objectives;
};
struct QuestStatusData { uint16 Slot=MAX_QUEST_LOG_SIZE; QuestStatus Status=QUEST_STATUS_NONE; };
struct Field
{
    int32 value;
    uint32 GetUInt32() const { return value; }
    uint8 GetUInt8() const { return value; }
    int32 GetInt32() const { return value; }
};
struct QueryResult
{
    std::vector<std::array<Field,3>> rows;
    unsigned index=0;
    Field* Fetch() { return rows.at(index).data(); }
    bool NextRow() { return ++index<rows.size(); }
};
using PreparedQueryResult=std::shared_ptr<QueryResult>;
struct ObjectMgr
{
    std::map<uint32,Quest> quests;
    Quest const* GetQuestTemplate(uint32 id) const { auto i=quests.find(id); return i==quests.end()?nullptr:&i->second; }
};
ObjectMgr objectMgr; ObjectMgr* sObjectMgr=&objectMgr;
struct QuestScript
{
    explicit QuestScript(char const*) { }
    virtual ~QuestScript()=default;
    virtual void OnQuestStatusChange(Player*,Quest const*,QuestStatus,QuestStatus) { }
    virtual void OnQuestObjectiveChange(Player*,Quest const*,QuestObjective const&,int32,int32) { }
};
struct PlayerScript
{
    explicit PlayerScript(char const*) { }
    virtual ~PlayerScript()=default;
    virtual void OnLogin(Player*,bool) { }
    virtual void OnLogout(Player*) { }
    virtual void OnUpdateZone(Player*,uint32,uint32) { }
    virtual void OnMapChanged(Player*) { }
};
struct ScriptMgr
{
    QuestScript* script=nullptr;
    void OnQuestObjectiveChange(Player*,Quest const*,QuestObjective const&,int32,int32);
};
ScriptMgr scriptMgr; ScriptMgr* sScriptMgr=&scriptMgr;
struct SceneMgr { void CancelSceneBySceneId(uint32) { } };
struct Player
{
    Team team;
    uint32 mapId=2175;
    unsigned callbacks=0,damageCasts=0;
    std::set<uint32> rewarded;
    std::map<uint32,QuestStatusData> m_QuestStatus;
    std::map<uint32,uint8> m_QuestStatusSave;
    std::map<std::pair<uint16,uint8>,int32> counters;
    std::vector<std::string> trace;
    SceneMgr scene;
    explicit Player(Team t):team(t) { }
    Team GetTeam() const { return team; }
    uint32 GetMapId() const { return mapId; }
    bool GetQuestRewardStatus(uint32 id) const { return rewarded.contains(id); }
    QuestStatus GetQuestStatus(uint32 id) const { auto i=m_QuestStatus.find(id);return i==m_QuestStatus.end()?QUEST_STATUS_NONE:i->second.Status; }
    int32 GetQuestSlotObjectiveData(uint16 slot,QuestObjective const& o) const { auto i=counters.find({slot,uint8(o.StorageIndex)});return i==counters.end()?0:i->second; }
    int32 GetQuestObjectiveData(uint32 quest,uint32 objective) const
    {
        auto i=m_QuestStatus.find(quest); if(i==m_QuestStatus.end())return 0;
        for(auto const& o:objectMgr.quests.at(quest).Objectives)if(o.ID==objective)return GetQuestSlotObjectiveData(i->second.Slot,o);
        return 0;
    }
    void SetQuestSlotCounter(uint16 slot,uint8 index,int32 data) { counters[{slot,index}]=data;trace.push_back("store"); }
    void SetQuestSlotObjectiveFlag(uint16 slot,uint8 index) { SetQuestSlotCounter(slot,index,1); }
    void RemoveQuestSlotObjectiveFlag(uint16 slot,uint8 index) { SetQuestSlotCounter(slot,index,0); }
    void CastSpell(Player* target,uint32 spell,bool triggered)
    {
        assert(target==this && triggered);
        trace.push_back("cast:"+std::to_string(spell));
        if(spell==292656)++damageCasts;
    }
    void RemoveAura(uint32 id) { trace.push_back("remove:"+std::to_string(id)); }
    bool HasAura(uint32) const { return false; }
    SceneMgr& GetSceneMgr() { return scene; }
    void SetQuestObjectiveData(QuestObjective const&,int32);
    void _LoadQuestStatusObjectives(PreparedQueryResult);
};
void ClearPitCocoonUseState(Player* p) { p->trace.push_back("clear-cocoons"); }
void PitConversation(Player* p,PitQuestData const&,bool last) { p->trace.push_back(last?"last-conversation":"accept-conversation"); }
void EnsurePitDruid(Player* p,bool rescue=false) { p->trace.push_back(rescue?"druid-rescue":"druid-ensure"); }
void StartPitDruidRecovery(Player* p) { p->trace.push_back("recovery"); }
void PitClearEscape(Player* p) { p->trace.push_back("clear-escape"); }
void PitRemoveActors(Player* p,bool) { p->trace.push_back("remove-actors"); }
void SchedulePitAbandonReset(Player* p) { p->trace.push_back("abandon-reset"); }
void SchedulePitReturnToCamp(Player* p) { p->trace.push_back("return-to-camp"); }
PitQuestData const& GetPitData(Player const* player)
{
    return player->GetTeam() == ALLIANCE ? PitAlliance : PitHorde;
}
void PitUpdatePhases(Player* player)
{
    player->CastSpell(player, PitPhaseSpell, true);
}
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

void ScriptMgr::OnQuestObjectiveChange(Player* p,Quest const* q,QuestObjective const& o,int32 oldAmount,int32 newAmount)
{
    ++p->callbacks;
    assert(p->GetQuestObjectiveData(o.QuestID,o.ID)==newAmount);
    script->OnQuestObjectiveChange(p,q,o,oldAmount,newAmount);
}
void initializeProfile(PitQuestData const& d)
{
    objectMgr.quests.emplace(d.Quest,Quest{d.Quest,{{d.Cocoons,d.Quest,0},{d.Boss,d.Quest,1},{d.Ride,d.Quest,2}}});
}
void acceptStorage(Player& p,uint32 quest,uint16 slot=0)
{
    p.m_QuestStatus[quest]={slot,QUEST_STATUS_INCOMPLETE};
    for(uint8 i=0;i<3;++i)p.counters[{slot,i}]=0;
}
QuestObjective const& objective(PitQuestData const& d,uint32 id)
{
    for(auto const& o:objectMgr.quests.at(d.Quest).Objectives)if(o.ID==id)return o;
    std::abort();
}
void update(Player& p,PitQuestData const& d,uint32 id,int32 value) { p.SetQuestObjectiveData(objective(d,id),value); }
void assertBossOrder(Player const& p)
{
    auto pos=[&](std::string const& s){auto i=std::find(p.trace.begin(),p.trace.end(),s);assert(i!=p.trace.end());return i-p.trace.begin();};
    assert(pos("store")<pos("remove:321692"));
    assert(pos("remove:321692")<pos("cast:82238"));
    assert(pos("cast:82238")<pos("cast:292656"));
    assert(pos("cast:292656")<pos("druid-rescue"));
}
int main()
{
    initializeProfile(PitAlliance);initializeProfile(PitHorde);
    quest_who_lurks_in_the_pit script("fixture");scriptMgr.script=&script;
    unsigned cases=0;
    for(Team team:{ALLIANCE,HORDE})
    {
        Player identity(team);auto const& d=GetPitData(&identity);auto const& other=team==ALLIANCE?PitHorde:PitAlliance;
        { Player p(team);acceptStorage(p,d.Quest);update(p,d,d.Boss,1);assert(p.damageCasts==1&&p.callbacks==1);assertBossOrder(p);++cases;
          update(p,d,d.Boss,1);assert(p.damageCasts==1&&p.callbacks==1);++cases;
          script.OnQuestObjectiveChange(&p,&objectMgr.quests.at(d.Quest),objective(d,d.Boss),1,2);assert(p.damageCasts==1);++cases;
          update(p,d,d.Boss,0);assert(p.damageCasts==1&&p.callbacks==2);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);update(p,d,d.Cocoons,1);update(p,d,d.Ride,1);assert(p.damageCasts==0);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);acceptStorage(p,other.Quest,1);update(p,other,other.Boss,1);assert(p.damageCasts==0);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);p.mapId=1;update(p,d,d.Boss,1);assert(p.damageCasts==0);++cases; }
        for(QuestStatus status:{QUEST_STATUS_NONE,QUEST_STATUS_COMPLETE,QUEST_STATUS_REWARDED,QUEST_STATUS_FAILED})
        { Player p(team);acceptStorage(p,d.Quest);p.m_QuestStatus.at(d.Quest).Status=status;update(p,d,d.Boss,1);assert(p.damageCasts==0);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);p.rewarded.insert(d.Quest);update(p,d,d.Boss,1);assert(p.damageCasts==0);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);update(p,d,d.Boss,1);assert(p.damageCasts==1);update(p,d,d.Cocoons,5);assert(p.damageCasts==1);assert(std::count(p.trace.begin(),p.trace.end(),"druid-rescue")==1);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);update(p,d,d.Cocoons,5);assert(p.damageCasts==0);assert(std::count(p.trace.begin(),p.trace.end(),"last-conversation")==1);update(p,d,d.Boss,1);assert(p.damageCasts==1);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);auto rows=std::make_shared<QueryResult>();rows->rows={{{Field{int32(d.Quest)},Field{1},Field{1}}},{{Field{int32(d.Quest)},Field{0},Field{5}}}};
          p._LoadQuestStatusObjectives(rows);assert(p.GetQuestObjectiveData(d.Quest,d.Boss)==1&&p.callbacks==0&&p.damageCasts==0);
          player_pit_recovery login;login.OnLogin(&p,false);login.OnUpdateZone(&p,0,0);login.OnMapChanged(&p);assert(p.damageCasts==0&&p.callbacks==0);
          update(p,d,d.Boss,1);assert(p.callbacks==0&&p.damageCasts==0);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);update(p,d,d.Boss,1);assert(p.damageCasts==1);
          p.m_QuestStatus.at(d.Quest).Status=QUEST_STATUS_NONE;script.OnQuestStatusChange(&p,&objectMgr.quests.at(d.Quest),QUEST_STATUS_INCOMPLETE,QUEST_STATUS_NONE);
          p.m_QuestStatus.erase(d.Quest);acceptStorage(p,d.Quest);script.OnQuestStatusChange(&p,&objectMgr.quests.at(d.Quest),QUEST_STATUS_NONE,QUEST_STATUS_INCOMPLETE);
          assert(p.damageCasts==1);update(p,d,d.Boss,1);assert(p.damageCasts==2);++cases; }
        { Player p(team);acceptStorage(p,d.Quest);script.OnQuestStatusChange(&p,&objectMgr.quests.at(d.Quest),QUEST_STATUS_NONE,QUEST_STATUS_INCOMPLETE);assert(p.damageCasts==0);++cases; }
    }
    // The group boundary dispatches each recipient's native objective write.
    { Player a(ALLIANCE),h(HORDE),foreign(HORDE),inactive(ALLIANCE);
      acceptStorage(a,PitAlliance.Quest);acceptStorage(h,PitHorde.Quest);acceptStorage(foreign,PitAlliance.Quest);acceptStorage(inactive,PitAlliance.Quest);inactive.m_QuestStatus.at(PitAlliance.Quest).Status=QUEST_STATUS_NONE;
      update(a,PitAlliance,PitAlliance.Boss,1);update(h,PitHorde,PitHorde.Boss,1);update(foreign,PitAlliance,PitAlliance.Boss,1);update(inactive,PitAlliance,PitAlliance.Boss,1);
      assert(a.damageCasts==1&&h.damageCasts==1&&foreign.damageCasts==0&&inactive.damageCasts==0);
      update(a,PitAlliance,PitAlliance.Boss,1);update(h,PitHorde,PitHorde.Boss,1);assert(a.damageCasts==1&&h.damageCasts==1);++cases; }
    std::cout<<"{\"passed\":true,\"cases\":"<<cases<<"}\n";
}
