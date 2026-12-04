
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <concepts>
#include <cstdint>
#include <iostream>
#include <map>
#include <memory>
#include <optional>
#include <string>
#include <string_view>
#include <type_traits>
#include <vector>
using uint8 = std::uint8_t; using uint32 = std::uint32_t; using uint64 = std::uint64_t;
using Milliseconds = std::chrono::milliseconds;
using namespace std::chrono_literals;
#define TC_COMMON_API
#define ASSERT assert
template<class T> using Optional = std::optional<T>;
Milliseconds randtime(Milliseconds low, Milliseconds) { return low; }
struct ObjectGuid { uint64 value = 0; bool operator==(ObjectGuid const&) const = default; };
class EventProcessor;
class TC_COMMON_API BasicEvent
{
        friend class EventProcessor;

        enum class AbortState : uint8
        {
            STATE_RUNNING,
            STATE_ABORT_SCHEDULED,
            STATE_ABORTED
        };

    public:
        BasicEvent()
          : m_abortState(AbortState::STATE_RUNNING), m_addTime(0), m_execTime(0) { }

        virtual ~BasicEvent() { }                           // override destructor to perform some actions on event removal

        // this method executes when the event is triggered
        // return false if event does not want to be deleted
        // e_time is execution time, p_time is update interval
        virtual bool Execute(uint64 /*e_time*/, uint32 /*p_time*/) { return true; }

        virtual bool IsDeletable() const { return true; }   // this event can be safely deleted

        virtual void Abort(uint64 /*e_time*/) { }           // this method executes when the event is aborted

        // Aborts the event at the next update tick
        void ScheduleAbort();

    private:
        void SetAborted();
        bool IsRunning() const { return (m_abortState == AbortState::STATE_RUNNING); }
        bool IsAbortScheduled() const { return (m_abortState == AbortState::STATE_ABORT_SCHEDULED); }
        bool IsAborted() const { return (m_abortState == AbortState::STATE_ABORTED); }

        AbortState m_abortState;                            // set by externals when the event is aborted, aborted events don't execute

        // these can be used for time offset control
        uint64 m_addTime;                                   // time when the event was added to queue, filled by event handler
        uint64 m_execTime;                                  // planned time of next execution, filled by event handler
};
template<typename T>
class LambdaBasicEvent : public BasicEvent
{
public:
    explicit LambdaBasicEvent(T&& callback) : BasicEvent(), _callback(std::move(callback)) { }

    bool Execute(uint64, uint32) override
    {
        _callback();
        return true;
    }

private:
    T _callback;
};
class TC_COMMON_API EventProcessor
{
    public:
        EventProcessor() : m_time(0) { }
        EventProcessor(EventProcessor const&) = delete;
        EventProcessor(EventProcessor&&) = delete;
        EventProcessor& operator=(EventProcessor const&) = delete;
        EventProcessor& operator=(EventProcessor&&) = delete;
        ~EventProcessor();

        void Update(uint32 p_time);
        void KillAllEvents(bool force);

        void AddEvent(BasicEvent* event, Milliseconds e_time, bool set_addtime = true);
        template<std::invocable<> T>
        void AddEvent(T&& event, Milliseconds e_time, bool set_addtime = true) { AddEvent(new LambdaBasicEvent<T>(std::forward<T>(event)), e_time, set_addtime); }
        void AddEventAtOffset(BasicEvent* event, Milliseconds offset) { AddEvent(event, CalculateTime(offset)); }
        void AddEventAtOffset(BasicEvent* event, Milliseconds offset, Milliseconds offset2) { AddEvent(event, CalculateTime(randtime(offset, offset2))); }
        template<std::invocable<> T>
        void AddEventAtOffset(T&& event, Milliseconds offset) { AddEventAtOffset(new LambdaBasicEvent<T>(std::forward<T>(event)), offset); }
        template<std::invocable<> T>
        void AddEventAtOffset(T&& event, Milliseconds offset, Milliseconds offset2) { AddEventAtOffset(new LambdaBasicEvent<T>(std::forward<T>(event)), offset, offset2); }
        void ModifyEventTime(BasicEvent* event, Milliseconds newTime);
        Milliseconds CalculateTime(Milliseconds t_offset) const { return Milliseconds(m_time) + t_offset; }
        std::multimap<uint64, BasicEvent*> const& GetEvents() const { return m_events; }

    protected:
        uint64 m_time;
        std::multimap<uint64, BasicEvent*> m_events;
};
void BasicEvent::ScheduleAbort()
{
    ASSERT(IsRunning()
           && "Tried to scheduled the abortion of an event twice!");
    m_abortState = AbortState::STATE_ABORT_SCHEDULED;
}

void BasicEvent::SetAborted()
{
    ASSERT(!IsAborted()
           && "Tried to abort an already aborted event!");
    m_abortState = AbortState::STATE_ABORTED;
}

EventProcessor::~EventProcessor()
{
    KillAllEvents(true);
}

void EventProcessor::Update(uint32 p_time)
{
    // update time
    m_time += p_time;

    // main event loop
    std::multimap<uint64, BasicEvent*>::iterator i;
    while (((i = m_events.begin()) != m_events.end()) && i->first <= m_time)
    {
        // get and remove event from queue
        BasicEvent* event = i->second;
        m_events.erase(i);

        if (event->IsRunning())
        {
            if (event->Execute(m_time, p_time))
            {
                // completely destroy event if it is not re-added
                delete event;
            }
            continue;
        }

        if (event->IsAbortScheduled())
        {
            event->Abort(m_time);
            // Mark the event as aborted
            event->SetAborted();
        }

        if (event->IsDeletable())
        {
            delete event;
            continue;
        }

        // Reschedule non deletable events to be checked at
        // the next update tick
        AddEvent(event, CalculateTime(1ms), false);
    }
}

void EventProcessor::KillAllEvents(bool force)
{
    for (auto itr = m_events.begin(); itr != m_events.end();)
    {
        // Abort events which weren't aborted already
        if (!itr->second->IsAborted())
        {
            itr->second->SetAborted();
            itr->second->Abort(m_time);
        }

        // Skip non-deletable events when we are
        // not forcing the event cancellation.
        if (!force && !itr->second->IsDeletable())
        {
            ++itr;
            continue;
        }

        delete itr->second;

        if (force)
            ++itr; // Clear the whole container when forcing
        else
            itr = m_events.erase(itr);
    }

    if (force)
        m_events.clear();
}

void EventProcessor::AddEvent(BasicEvent* event, Milliseconds e_time, bool set_addtime)
{
    if (set_addtime)
        event->m_addTime = m_time;
    event->m_execTime = e_time.count();
    m_events.insert(std::pair<uint64, BasicEvent*>(e_time.count(), event));
}

void EventProcessor::ModifyEventTime(BasicEvent* event, Milliseconds newTime)
{
    for (auto itr = m_events.begin(); itr != m_events.end(); ++itr)
    {
        if (itr->second != event)
            continue;

        event->m_execTime = newTime.count();
        m_events.erase(itr);
        m_events.insert(std::pair<uint64, BasicEvent*>(newTime.count(), event));
        break;
    }
}
enum class FindCreatureAliveState : uint8
{
    Alive               = 0, // includes feign death
    Dead                = 1, // excludes feign death
    EffectivelyAlive    = 2, // excludes feign death
    EffectivelyDead     = 3, // includes feign death

    Max
};
struct FindCreatureOptions
{
    Optional<uint32> CreatureId;
    Optional<std::string_view> StringId;

    Optional<FindCreatureAliveState> IsAlive;
    Optional<bool> IsInCombat;
    Optional<bool> IsSummon;

    bool IgnorePhases = false;
    bool IgnoreNotOwnedPrivateObjects = true;
    bool IgnorePrivateObjects = false;

    Optional<uint32> AuraSpellId;
    Optional<ObjectGuid> OwnerGuid;
    Optional<ObjectGuid> CharmerGuid;
    Optional<ObjectGuid> CreatorGuid;
    Optional<ObjectGuid> DemonCreatorGuid;
    Optional<ObjectGuid> PrivateObjectOwnerGuid;
};

enum QuestStatus { QUEST_STATUS_NONE, QUEST_STATUS_INCOMPLETE, QUEST_STATUS_COMPLETE };
struct Quest { };
struct Player;
struct Creature;
constexpr uint32 HarpyDepartureMode = 557633;
constexpr uint32 TEMPSUMMON_TIMED_DESPAWN = 1;
struct Position { float x, y, z, o; };
struct SmoothPhasingInfo { ObjectGuid guid; bool a, b; };
struct CreatureAIBase
{
    virtual ~CreatureAIBase() = default;
    virtual uint32 GetData(uint32) const { return 0; }
    bool _intro = false, _started = false;
    void SetData(uint32, uint32 value) { _started = true; _intro = value == 1; }
};
struct TestAI : CreatureAIBase
{
uint32 GetData(uint32 id) const override
    {
        return id == HarpyDepartureMode && _started ? (_intro ? 1 : 2) : 0;
    }

};
struct Creature
{
    uint32 entry;
    ObjectGuid guid, owner;
    std::string role;
    bool world = true, priv = false, spawn = true;
    TestAI ai;
    bool IsInWorld() const { return world; }
    bool IsPrivateObject() const { return priv; }
    void const* GetCreatureData() const { return spawn ? this : nullptr; }
    uint32 GetEntry() const { return entry; }
    ObjectGuid GetGUID() const { return guid; }
    ObjectGuid GetPrivateObjectOwner() const { return owner; }
    CreatureAIBase* AI() { return &ai; }
    void DespawnOrUnsummon() { world = false; }
    Creature* SummonPersonalClone(Creature const&, uint32, Milliseconds, uint32, uint32, Player*);
};
std::vector<std::unique_ptr<Creature>> creatures;
struct HarpyRoostProfile
{
    uint32 IntroQuest, RescueQuest, CullingQuest, TotemQuest;
    std::array<uint32, 2> IntroEntries, MissionEntries;
    std::array<std::string_view, 2> IntroSpawnRoles, MissionSpawnRoles;
    uint32 IntroCount, MissionConversation = 1, ApproachConversation = 2;
    std::array<uint32, 2> MissionActors{1,2}, ApproachActors{3,4};
};
HarpyRoostProfile profiles[2] = {
    {55196,55763,55764,55881,{156833,156804},{156859,156860},{"introA0","introA1"},{"missionA0","missionA1"},2},
    {59943,59944,59945,59946,{167290,0},{167290,167291},{"introH0",""},{"missionH0","missionH1"},1}
};
struct Map
{
    Creature* SummonCreature(uint32 entry, Position const&, void*, Milliseconds, Player*, uint32, uint32, ObjectGuid owner, SmoothPhasingInfo*);
};
struct Player
{
    ObjectGuid guid{1};
    unsigned faction = 0;
    uint32 mapId = 2175;
    bool world = true, alive = true, rewarded = false, atApproach = false;
    std::map<uint32, QuestStatus> quests;
    EventProcessor m_Events;
    Map map;
    ObjectGuid GetGUID() const { return guid; }
    uint32 GetMapId() const { return mapId; }
    bool IsInWorld() const { return world; }
    bool IsAlive() const { return alive; }
    bool IsQuestRewarded(uint32) const { return rewarded; }
    QuestStatus GetQuestStatus(uint32 quest) const { auto i = quests.find(quest); return i == quests.end() ? QUEST_STATUS_NONE : i->second; }
    bool IsWithinDist3d(float,float,float,float) const { return atApproach; }
    Map* GetMap() { return &map; }
    void GetCreatureListWithOptionsInGrid(std::vector<Creature*>& output, float, FindCreatureOptions const& options)
    {
        for (auto const& c : creatures)
            if (c->world && (!options.CreatureId || c->entry == *options.CreatureId)
                && (!options.StringId || c->role == *options.StringId)
                && (!options.IgnorePrivateObjects || !c->priv)
                && (!options.PrivateObjectOwnerGuid || c->owner == *options.PrivateObjectOwnerGuid))
                output.push_back(c.get());
    }
};
Player* connected = nullptr;
namespace ObjectAccessor { Player* FindConnectedPlayer(ObjectGuid id) { return connected && connected->guid == id ? connected : nullptr; } }
HarpyRoostProfile const& HarpyProfile(Player const* p) { return profiles[p->faction]; }
Creature* spawn(uint32 entry, bool priv = false, ObjectGuid owner = {}, std::string role = "")
{
    auto c = std::make_unique<Creature>(); c->entry=entry; c->guid={100+creatures.size()}; c->owner=owner; c->priv=priv; c->spawn=!priv; c->role=role;
    auto result=c.get(); creatures.push_back(std::move(c)); return result;
}
Creature* Creature::SummonPersonalClone(Creature const&, uint32, Milliseconds, uint32, uint32, Player* ownerPlayer) { return ::spawn(entry,true,ownerPlayer->guid); }
Creature* Map::SummonCreature(uint32 entry, Position const&, void*, Milliseconds, Player*, uint32, uint32, ObjectGuid owner, SmoothPhasingInfo*) { return spawn(entry,true,owner); }
struct Conversation
{
    static inline unsigned starts=0;
    static Conversation* CreateConversation(uint32, Player*, Player&, ObjectGuid, void*, bool) { static Conversation c; return &c; }
    void AddActor(uint32,uint32,ObjectGuid) { }
    void Start() { ++starts; }
};
struct QuestScript
{
    explicit QuestScript(char const*) { }
    virtual ~QuestScript() = default;
    virtual void OnQuestStatusChange(Player*, Quest const*, QuestStatus, QuestStatus) { }
};
bool HarpyIntroActive(Player const* player);
Creature* HarpyStaticActor(Player* player, std::string_view role, uint32 entry)
{
    if (role.empty())
        return nullptr;

    // Every caller is near the relevant intro or mission actors. Resolve the
    // static role in loaded nearby cells without coupling scripts to DB GUIDs.
    std::vector<Creature*> candidates;
    player->GetCreatureListWithOptionsInGrid(candidates, 100.0f,
        { .CreatureId = entry, .StringId = role, .IgnorePhases = true, .IgnorePrivateObjects = true });

    Creature* actor = nullptr;
    for (Creature* candidate : candidates)
    {
        if (!candidate->IsInWorld() || candidate->IsPrivateObject() || !candidate->GetCreatureData())
            continue;
        if (actor)
            return nullptr;
        actor = candidate;
    }
    return actor;
}
class HarpyDepartureEvent : public BasicEvent
{
public:
    HarpyDepartureEvent(ObjectGuid owner, bool intro) : _owner(owner), _intro(intro) { }
    void CancelDeparture(bool intro)
    {
        if (_intro == intro && !_cancelled)
        {
            _cancelled = true;
            ScheduleAbort();
        }
    }
    bool Execute(uint64, uint32) override
    {
        Player* player = ObjectAccessor::FindConnectedPlayer(_owner);
        if (_cancelled || !player || !player->IsInWorld() || player->GetMapId() != 2175
            || (_intro && !HarpyIntroActive(player)))
            return true;
        HarpyRoostProfile const& data = HarpyProfile(player);
        std::array<uint32, 2> entries = _intro ? data.IntroEntries : data.MissionEntries;
        std::array<std::string_view, 2> const& roles = _intro ? data.IntroSpawnRoles : data.MissionSpawnRoles;
        uint32 count = _intro ? data.IntroCount : 2;
        std::array<Creature*, 2> originals{}, clones{};
        for (uint32 i = 0; i < count; ++i)
            if (!(originals[i] = HarpyStaticActor(player, roles[i], _intro && data.IntroCount == 1 ? 167219 : entries[i])))
                return true;
        for (uint32 i = 0; i < count; ++i)
        {
            if (originals[i]->GetEntry() == entries[i])
                clones[i] = originals[i]->SummonPersonalClone(*originals[i], TEMPSUMMON_TIMED_DESPAWN, 30s, 0, 0, player);
            else
            {
                SmoothPhasingInfo replacement{originals[i]->GetGUID(), true, true};
                Position const position = { 257.230987549f, -2337.550048828f, 80.973602295f, 4.147569180f };
                clones[i] = player->GetMap()->SummonCreature(entries[i], position, nullptr, 30s, player, 0, 0, player->GetGUID(), &replacement);
            }
            if (!clones[i])
            {
                for (Creature* clone : clones)
                    if (clone)
                        clone->DespawnOrUnsummon();
                return true;
            }
            clones[i]->AI()->SetData(HarpyDepartureMode, _intro ? 1 : 2);
        }
        if (!_intro)
            if (Conversation* conversation = Conversation::CreateConversation(data.MissionConversation, player, *player, player->GetGUID(), nullptr, false))
            {
                conversation->AddActor(data.MissionActors[0], 0, clones[0]->GetGUID());
                conversation->AddActor(data.MissionActors[1], 1, clones[1]->GetGUID());
                conversation->Start();
            }
        return true;
    }
private:
    ObjectGuid _owner;
    bool _intro;
    bool _cancelled = false;
};

bool HarpyIntroActive(Player const* player)
{
    if (!player || !player->IsInWorld() || player->GetMapId() != 2175 || player->IsQuestRewarded(HarpyProfile(player).IntroQuest))
        return false;
    QuestStatus status = player->GetQuestStatus(HarpyProfile(player).IntroQuest);
    return status == QUEST_STATUS_INCOMPLETE || status == QUEST_STATUS_COMPLETE;
}

class HarpyApproachEvent : public BasicEvent
{
public:
    explicit HarpyApproachEvent(ObjectGuid owner) : _owner(owner) { }
    void Cancel()
    {
        if (!_cancelled)
        {
            _cancelled = true;
            ScheduleAbort();
        }
    }
    bool IsCancelled() const { return _cancelled; }
    bool Execute(uint64 time, uint32) override
    {
        Player* player = ObjectAccessor::FindConnectedPlayer(_owner);
        if (_cancelled || !HarpyIntroActive(player))
            return true;
        if (player->IsAlive() && player->IsWithinDist3d(392.494781f, -2440.421875f, 125.495239f, 25.0f))
        {
            HarpyRoostProfile const& data = HarpyProfile(player);
            Creature* keela = HarpyStaticActor(player, data.MissionSpawnRoles[1], data.MissionEntries[1]);
            Creature* henry = HarpyStaticActor(player, data.MissionSpawnRoles[0], data.MissionEntries[0]);
            if (keela && henry)
            {
                if (Conversation* conversation = Conversation::CreateConversation(data.ApproachConversation, player, *player, player->GetGUID(), nullptr, false))
                {
                    conversation->AddActor(data.ApproachActors[0], 0, keela->GetGUID());
                    conversation->AddActor(data.ApproachActors[1], 1, henry->GetGUID());
                    conversation->Start();
                }
                return true;
            }
        }
        player->m_Events.AddEvent(this, Milliseconds(time) + 500ms, false);
        return false;
    }
private:
    ObjectGuid _owner;
    bool _cancelled = false;
};

void ScheduleHarpyApproach(Player* player)
{
    for (auto const& [time, event] : player->m_Events.GetEvents())
        if (auto* approach = dynamic_cast<HarpyApproachEvent*>(event); approach && !approach->IsCancelled())
            return;
    player->m_Events.AddEventAtOffset(new HarpyApproachEvent(player->GetGUID()), 500ms);
}

void HarpyCancelIntroDeparture(Player* player)
{
    for (auto const& [time, event] : player->m_Events.GetEvents())
        if (auto* departure = dynamic_cast<HarpyDepartureEvent*>(event))
            departure->CancelDeparture(true);
        else if (auto* approach = dynamic_cast<HarpyApproachEvent*>(event))
            approach->Cancel();
    if (player->GetMapId() != 2175)
        return;
    for (uint32 entry : HarpyProfile(player).IntroEntries)
    {
        if (!entry)
            continue;
        std::vector<Creature*> departures;
        player->GetCreatureListWithOptionsInGrid(departures, 1000.0f,
            { .CreatureId = entry, .IgnorePhases = true, .PrivateObjectOwnerGuid = player->GetGUID() });
        for (Creature* departure : departures)
            if (departure->IsPrivateObject() && departure->GetPrivateObjectOwner() == player->GetGUID()
                && departure->AI() && departure->AI()->GetData(HarpyDepartureMode) == 1)
                departure->DespawnOrUnsummon();
    }
}

void HarpyCancelMissionDeparture(Player* player)
{
    if (player->GetMapId() != 2175)
        return;
    // Cancel old delayed departures as well as clones already in the world.
    for (auto const& [time, event] : player->m_Events.GetEvents())
        if (auto* departure = dynamic_cast<HarpyDepartureEvent*>(event))
            departure->CancelDeparture(false);
    for (uint32 entry : HarpyProfile(player).MissionEntries)
    {
        std::vector<Creature*> departures;
        player->GetCreatureListWithOptionsInGrid(departures, 1000.0f,
            { .CreatureId = entry, .IgnorePhases = true, .PrivateObjectOwnerGuid = player->GetGUID() });
        for (Creature* departure : departures)
            if (departure->IsPrivateObject() && departure->GetPrivateObjectOwner() == player->GetGUID()
                && departure->AI() && departure->AI()->GetData(HarpyDepartureMode) == 2)
                departure->DespawnOrUnsummon();
    }
}

void HarpyMissionFreshAccept(Player* player, QuestStatus oldStatus, QuestStatus status)
{
    if (status == QUEST_STATUS_NONE)
        HarpyCancelMissionDeparture(player);
    if (player->GetMapId() != 2175 || oldStatus != QUEST_STATUS_NONE
        || (status != QUEST_STATUS_INCOMPLETE && status != QUEST_STATUS_COMPLETE))
        return;
    for (uint32 quest : { HarpyProfile(player).RescueQuest, HarpyProfile(player).CullingQuest, HarpyProfile(player).TotemQuest })
    {
        QuestStatus questStatus = player->GetQuestStatus(quest);
        if (player->IsQuestRewarded(quest)
            || (questStatus != QUEST_STATUS_INCOMPLETE && questStatus != QUEST_STATUS_COMPLETE))
            return;
    }
    // Only the last fresh acceptance of the trio can pass this gate.
    player->m_Events.AddEventAtOffset(new HarpyDepartureEvent(player->GetGUID(), false), 400ms);
}

class quest_harpy_problem : public QuestScript
{
public:
    quest_harpy_problem() : QuestScript("quest_harpy_problem") { }
    void OnQuestStatusChange(Player* player, Quest const*, QuestStatus oldStatus, QuestStatus status) override
    {
        if (status == QUEST_STATUS_NONE)
            HarpyCancelIntroDeparture(player);
        if (player->GetMapId() == 2175 && oldStatus == QUEST_STATUS_NONE
            && (status == QUEST_STATUS_INCOMPLETE || status == QUEST_STATUS_COMPLETE))
        {
            HarpyCancelIntroDeparture(player);
            player->m_Events.AddEventAtOffset(new HarpyDepartureEvent(player->GetGUID(), true), 500ms);
            ScheduleHarpyApproach(player);
        }
    }
};

unsigned activeClones(Player const& player, unsigned mode)
{
    return std::count_if(creatures.begin(), creatures.end(), [&](auto const& c){return c->world && c->priv && c->owner==player.guid && c->ai.GetData(HarpyDepartureMode)==mode;});
}
void setup(Player& p, unsigned faction)
{
    creatures.clear(); connected=&p; p.faction=faction; auto const& data=HarpyProfile(&p);
    for(unsigned i=0;i<data.IntroCount;++i) spawn(faction?167219:data.IntroEntries[i],false,{},std::string(data.IntroSpawnRoles[i]));
    for(unsigned i=0;i<2;++i) spawn(data.MissionEntries[i],false,{},std::string(data.MissionSpawnRoles[i]));
}
void transition(quest_harpy_problem& script, Player& p, QuestStatus status)
{
    uint32 id=HarpyProfile(&p).IntroQuest; QuestStatus old=p.GetQuestStatus(id); p.quests[id]=status;
    script.OnQuestStatusChange(&p,nullptr,old,status);
}
int main()
{
    unsigned cases=0;
    for(unsigned faction=0;faction<2;++faction)
    {
        quest_harpy_problem script;
        { Player p; setup(p,faction); transition(script,p,QUEST_STATUS_INCOMPLETE); p.m_Events.Update(100);
          transition(script,p,QUEST_STATUS_NONE); transition(script,p,QUEST_STATUS_NONE); transition(script,p,QUEST_STATUS_INCOMPLETE);
          p.m_Events.Update(400); assert(activeClones(p,1)==0); p.m_Events.Update(100);
          assert(activeClones(p,1)==HarpyProfile(&p).IntroCount); ++cases;
          unsigned approaches=0; for(auto const& [time,event]:p.m_Events.GetEvents()) if(dynamic_cast<HarpyApproachEvent*>(event)) ++approaches;
          assert(approaches==1); ++cases;
          auto* mission=spawn(HarpyProfile(&p).MissionEntries[0],true,p.guid); mission->ai.SetData(HarpyDepartureMode,2);
          auto* foreign=spawn(HarpyProfile(&p).IntroEntries[0],true,ObjectGuid{2}); foreign->ai.SetData(HarpyDepartureMode,1);
          transition(script,p,QUEST_STATUS_NONE); assert(activeClones(p,1)==0 && mission->world && foreign->world); ++cases;
        }
        { Player p; setup(p,faction); p.m_Events.AddEventAtOffset(new HarpyDepartureEvent(p.guid,true),500ms);
          p.m_Events.Update(500); assert(activeClones(p,1)==0); ++cases; }
        { Player p; setup(p,faction); transition(script,p,QUEST_STATUS_INCOMPLETE); p.m_Events.Update(500);
          auto const& d=HarpyProfile(&p); auto* mission=spawn(d.MissionEntries[0],true,p.guid); mission->ai.SetData(HarpyDepartureMode,2);
          HarpyCancelMissionDeparture(&p); assert(!mission->world && activeClones(p,1)==d.IntroCount); ++cases; }
        { Player p; setup(p,faction); auto const& d=HarpyProfile(&p);
          p.quests[d.RescueQuest]=QUEST_STATUS_INCOMPLETE; HarpyMissionFreshAccept(&p,QUEST_STATUS_NONE,QUEST_STATUS_INCOMPLETE);
          p.quests[d.CullingQuest]=QUEST_STATUS_INCOMPLETE; HarpyMissionFreshAccept(&p,QUEST_STATUS_NONE,QUEST_STATUS_INCOMPLETE);
          p.quests[d.TotemQuest]=QUEST_STATUS_INCOMPLETE; HarpyMissionFreshAccept(&p,QUEST_STATUS_NONE,QUEST_STATUS_INCOMPLETE);
          HarpyCancelIntroDeparture(&p); p.m_Events.Update(400); assert(activeClones(p,2)==2 && activeClones(p,1)==0); ++cases; }
        { Player p; setup(p,faction); transition(script,p,QUEST_STATUS_INCOMPLETE); p.mapId=1; transition(script,p,QUEST_STATUS_NONE);
          p.mapId=2175; transition(script,p,QUEST_STATUS_INCOMPLETE); p.m_Events.Update(500);
          assert(activeClones(p,1)==HarpyProfile(&p).IntroCount); ++cases; }
    }
    std::cout<<"{\"passed\":true,\"cases\":"<<cases<<"}\n";
}
