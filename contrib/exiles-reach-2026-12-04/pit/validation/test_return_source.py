import os
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
source = ((Path(os.environ.get('TC_SOURCE_ROOT', '.')).resolve() / 'src/server/scripts/ExilesReach/zone_exiles_reach.cpp')).read_text()
production = source[source.index('struct PitReturnActorSource'):source.index('// The native teleport effect', source.index('struct PitReturnActorSource'))]
assert 'GetCreatureListWithOptionsInGrid' not in production
assert 'player->SummonCreature' not in production

stub = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdint>
#include <map>
#include <memory>
#include <set>
#include <variant>
#include <vector>
using uint32=std::uint32_t;using int32=std::int32_t;using uint64=std::uint64_t;
using namespace std::chrono_literals;
struct Position{float x=0,y=0;float GetPositionX()const{return x;}float GetPositionY()const{return y;}};
struct CreatureData{uint32 id=0,mapId=2175;Position spawnPoint;};
struct ConversationActorWorldObjectTemplate{uint64 SpawnId=0;};
struct ConversationActorNoObjectTemplate{};
struct ConversationActorTemplate{int32 Id=0;uint32 Index=0;std::variant<ConversationActorWorldObjectTemplate,ConversationActorNoObjectTemplate> Data;};
struct ConversationTemplate{std::vector<ConversationActorTemplate> Actors;};
struct ConversationStore{
    uint32 id=0;ConversationTemplate data;
    ConversationTemplate const* GetConversationTemplate(uint32 entry)const{return entry==id?&data:nullptr;}
} conversationStore;
auto* sConversationDataStore=&conversationStore;
struct ObjectMgr{
    std::map<uint64,CreatureData> data;
    CreatureData const* GetCreatureData(uint64 id)const{auto i=data.find(id);return i==data.end()?nullptr:&i->second;}
} objectMgr;
auto* sObjectMgr=&objectMgr;
struct Map;struct Player;struct TempSummon;
struct Creature{
    Map* map=nullptr;CreatureData const* data=nullptr;uint64 guid=0;
    Creature* original=nullptr;bool inWorld=true,hidden=false,despawned=false;
    CreatureData const* GetCreatureData()const{return data;}
    bool IsInWorld()const{return inWorld;}
    uint32 GetEntry()const{return data?data->id:0;}
    uint64 GetGUID()const{return guid;}
    template<class AI>void AIM_Initialize(AI* ai){delete ai;}
    void DespawnOrUnsummon(){despawned=true;if(original)original->hidden=false;}
    TempSummon* SummonPersonalClone(Position const&,int,std::chrono::milliseconds,uint32,uint32,Player*);
    virtual ~Creature()=default;
};
struct TempSummon:Creature{};
struct Map{
    std::multimap<uint64,Creature*> store;
    std::vector<std::unique_ptr<Creature>> owned;
    std::vector<TempSummon*> clones;
    std::set<uint64> suppressed;
    uint64 failClone=0;uint32 gridLoads=0;
    auto& GetCreatureBySpawnIdStore(){return store;}
    Creature* Add(uint64 guid){
        auto existing=store.find(guid);if(existing!=store.end())return existing->second;
        auto c=std::make_unique<Creature>();c->map=this;c->guid=guid;c->data=sObjectMgr->GetCreatureData(guid);
        auto* raw=c.get();owned.push_back(std::move(c));store.emplace(guid,raw);return raw;
    }
    void LoadGrid(float x,float y){
        ++gridLoads;
        for(auto const& [id,data]:sObjectMgr->data)
            if(data.spawnPoint.x==x&&data.spawnPoint.y==y&&!suppressed.count(id))Add(id);
    }
};
struct Player:Position{
    Map* map=nullptr;bool horde=false;
    uint32 GetMapId()const{return 2175;}Map* GetMap(){return map;}uint64 GetGUID()const{return 3;}
};
TempSummon* Creature::SummonPersonalClone(Position const&,int,std::chrono::milliseconds,uint32,uint32,Player*){
    if(map->failClone==guid)return nullptr;
    auto clone=std::make_unique<TempSummon>();clone->map=map;clone->original=this;
    clone->guid=900000000+map->clones.size();hidden=true;
    auto* raw=clone.get();map->clones.push_back(raw);map->owned.push_back(std::move(clone));return raw;
}
struct PitQuestData{uint32 ReturnConversation;std::array<uint32,3> ReturnEntries,ReturnActorIds;};
PitQuestData const alliance{12124,{156932,154300,156803},{73029,71505,71504}};
PitQuestData const horde{14557,{166575,167258,167259},{76387,76388,76389}};
PitQuestData const& GetPitData(Player* player){return player->horde?horde:alliance;}
Creature* PitOwnedActor(Player*,uint32){return nullptr;}
std::array<Position,3> const PitReturnStart={{{1,1},{2,2},{3,3}}};
constexpr int TEMPSUMMON_TIMED_DESPAWN=1;
struct npc_pit_return_companion{npc_pit_return_companion(Creature*,uint64,uint32){}};
struct Conversation{
    std::map<uint32,std::pair<int32,uint64>> actors;bool started=false;uint32 creates=0;
    static Conversation instance;
    static Conversation* CreateConversation(uint32,Player*,Position const&,uint64,void*,bool){++instance.creates;return &instance;}
    void AddActor(int32 id,uint32 index,uint64 guid){actors[index]={id,guid};}
    bool Start(){started=true;return true;}
};
Conversation Conversation::instance;
struct Fixture{
    Map map;Player player;std::array<uint64,3> sources;std::vector<uint64> wrong;
    explicit Fixture(bool isHorde){
        objectMgr.data.clear();conversationStore.data.Actors.clear();Conversation::instance=Conversation{};
        player.map=&map;player.horde=isHorde;auto const& data=GetPitData(&player);conversationStore.id=data.ReturnConversation;
        sources=isHorde?std::array<uint64,3>{11810001,11810002,11810003}:std::array<uint64,3>{1051891,1051893,1051892};
        for(uint32 role=0;role<3;++role){
            objectMgr.data[sources[role]]={data.ReturnEntries[role],2175,{float(role+10),float(role+20)}};
            uint32 index=isHorde&&role>0?4-role:role+1;
            conversationStore.data.Actors.push_back({int32(data.ReturnActorIds[role]),index,ConversationActorWorldObjectTemplate{sources[role]}});
        }
        conversationStore.data.Actors.push_back({0,0,ConversationActorNoObjectTemplate{}});
        std::reverse(conversationStore.data.Actors.begin(),conversationStore.data.Actors.end());
        wrong=isHorde?std::vector<uint64>{7001,7002,7003}:std::vector<uint64>{1051887,1051889,8000028,1051888,8000025};
        for(std::size_t i=0;i<wrong.size();++i){
            uint32 entry=isHorde?data.ReturnEntries[(i%2)+1]:(i<3?156803:154300);
            objectMgr.data[wrong[i]]={entry,2175,{float(i+100),float(i+200)}};map.Add(wrong[i]);
        }
    }
    void CheckNoWrongHidden(){for(uint64 id:wrong)assert(!map.store.find(id)->second->hidden);}
};
'''
tests = r'''
int main(){
    for(bool isHorde:{false,true}){
        Fixture f(isHorde);auto const& data=GetPitData(&f.player);
        PitReturnToCamp(&f.player);
        assert(f.map.gridLoads==3&&f.map.clones.size()==3&&Conversation::instance.started);
        for(uint32 role=0;role<3;++role){
            auto* clone=f.map.clones[role];assert(clone->original->guid==f.sources[role]&&clone->original->hidden);
            uint32 index=isHorde&&role>0?4-role:role+1;
            auto actor=Conversation::instance.actors.at(index);
            assert(actor.first==int32(data.ReturnActorIds[role])&&actor.second==clone->guid);
        }
        f.CheckNoWrongHidden();
    }
    for(int failure=0;failure<5;++failure){
        Fixture f(false);auto& actors=conversationStore.data.Actors;
        auto role0=std::find_if(actors.begin(),actors.end(),[](auto const& a){return a.Id==73029;});
        if(failure==0)f.map.suppressed.insert(f.sources[1]); // Correct original stays unavailable after LoadGrid.
        if(failure==1)actors.push_back(*role0); // Ambiguous actor ID.
        if(failure==2)role0->Data=ConversationActorNoObjectTemplate{};
        if(failure==3)objectMgr.data[f.sources[0]].id=999;
        if(failure==4)objectMgr.data[f.sources[0]].mapId=1;
        PitReturnToCamp(&f.player);
        assert(f.map.clones.empty()&&Conversation::instance.creates==0);f.CheckNoWrongHidden();
    }
    {
        Fixture f(false);f.map.failClone=f.sources[1];PitReturnToCamp(&f.player);
        assert(f.map.clones.size()==1&&f.map.clones.front()->despawned);
        assert(!f.map.clones.front()->original->hidden&&Conversation::instance.creates==0);f.CheckNoWrongHidden();
    }
}
'''
with tempfile.TemporaryDirectory(prefix='pit-return-source-') as temp:
    temp=Path(temp)
    (temp/'test.cpp').write_text(stub+production+tests)
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror',str(temp/'test.cpp'),'-o',str(temp/'test')],check=True)
    subprocess.run([str(temp/'test')],check=True)
print('PASS staged source binding: exact camp originals despite shuffled actors/multiple same-entry phases; synchronous preload; Alliance/Horde native actor indices; correct replacement hiding; missing/invalid originals cannot create unlinked duplicates; partial creation cleans up. Isolated model, not gameplay.')
