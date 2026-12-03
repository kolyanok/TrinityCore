import os
from pathlib import Path
import subprocess,tempfile,json
root=Path(os.environ.get('TC_SOURCE_ROOT', '.')).resolve()
s=(root/'src/server/scripts/ExilesReach/zone_exiles_reach.cpp').read_text()
a=s.index('constexpr std::array<std::pair<uint64, uint32>, 22> PitAbandonSpawns')
b=s.index('class PitAbandonResetEvent',a)
production=s[a:b]
prelude=r'''
#include <array>
#include <vector>
#include <map>
#include <set>
#include <cstdint>
#include <cassert>
#include <iostream>
using uint32=std::uint32_t;using uint64=std::uint64_t;using ObjectGuid=uint64;
constexpr int SPAWN_TYPE_CREATURE=0;
struct CreatureData{uint32 id=0,mapId=2175;unsigned char phaseUseFlags=0;std::uint16_t phaseId=0;uint32 phaseGroup=0;};
struct ObjectMgr{std::map<uint64,CreatureData> data;
 CreatureData const* GetCreatureData(uint64 id)const{auto i=data.find(id);return i==data.end()?nullptr:&i->second;}
}mgr;
auto*sObjectMgr=&mgr;
struct Creature{bool alive=false,combat=false,looted=true;uint32 respawns=0;std::set<ObjectGuid> taps;
 bool IsAlive()const{return alive;}bool IsInCombat()const{return combat;}bool IsFullyLooted()const{return looted;}
 auto const& GetTapList()const{return taps;}void Respawn(bool force){assert(force);++respawns;alive=true;}
};
struct Player;struct MapReference{Player*player;Player*GetSource()const{return player;}};
struct Map{std::vector<MapReference> players;std::multimap<uint64,Creature*> store;std::set<uint64> scheduled;uint32 resets=0;
 auto const& GetPlayers()const{return players;}auto const& GetCreatureBySpawnIdStore()const{return store;}
 uint32 GetCreatureRespawnTime(uint64 id)const{return scheduled.count(id);}
 void Respawn(int type,uint64 id){assert(type==SPAWN_TYPE_CREATURE);++resets;scheduled.erase(id);}
};
struct Player{Map*map;ObjectGuid guid=1;uint32 mapId=2175;std::uint16_t phase=1;bool world=true;
 uint32 GetMapId()const{return mapId;}Map*GetMap()const{return map;}ObjectGuid GetGUID()const{return guid;}bool IsInWorld()const{return world;}
};
struct PhasingHandler{static bool InDbPhaseShift(Player const*p,unsigned char,std::uint16_t phase,uint32){return phase==0||phase==p->phase;}};
'''
tests=r'''
struct Fixture{
 Map map;Player owner{&map};Player other{&map,2,2175,99};Creature one,two,three;
 Fixture(){mgr.data.clear();for(auto [spawn,entry]:PitAbandonSpawns)mgr.data[spawn]={entry,2175,0,0,0};
  map.players={{&owner}};map.store.emplace(PitAbandonSpawns[0].first,&one);map.store.emplace(PitAbandonSpawns[1].first,&two);
  map.scheduled.insert(PitAbandonSpawns[2].first);
 }
};
int main(){
 {Fixture f;assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==1&&f.two.respawns==1&&f.map.resets==1);}
 // Different owner/player phases still see unphased shared creatures: defer all.
 {Fixture f;f.map.players.push_back({&f.other});assert(!RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==0&&f.two.respawns==0&&f.map.resets==0);}
 // An unrelated phase cannot see any of the explicitly phased creatures.
 {Fixture f;for(auto&[_,data]:mgr.data)data.phaseId=1;f.map.players.push_back({&f.other});assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==1&&f.map.resets==1);}
 // Preserve unlooted corpses tapped by another player, even after logout.
 {Fixture f;f.one.looted=false;f.one.taps={99};assert(!RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==0&&f.map.resets==0);}
 {Fixture f;f.one.looted=false;f.one.taps={1};assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==1);}
 {Fixture f;f.one.looted=true;f.one.taps={99};assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==1);}
 // Never reset living or combat actors, including a mixed spawn-store incarnation.
 {Fixture f;f.one.alive=true;f.two.combat=true;assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==0&&f.two.respawns==0);}
 {Fixture f;f.three.alive=true;f.map.store.emplace(PitAbandonSpawns[0].first,&f.three);assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==0&&f.three.respawns==0);}
 // Entry/map validation protects stale IDs and leaving the map makes this a no-op.
 {Fixture f;mgr.data[PitAbandonSpawns[0].first].id=999;assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==0);}
 {Fixture f;f.owner.mapId=1;assert(RestoreAbandonedPitSpawns(&f.owner));assert(f.one.respawns==0&&f.map.resets==0);}
 std::cout<<"PASS: production abandon restoration, shared phase safety/other taps/living-combat guards/scoped IDs\n";
}
'''
with tempfile.TemporaryDirectory(prefix='pit-abandon-')as t:
 p=Path(t);(p/'test.cpp').write_text(prelude+production+tests)
 subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
Path(__file__).with_name('abandon-respawn-result.json').write_text(json.dumps({'actualProductionFunctionCompiled':True,'soloDeadAndScheduledRestoration':'passed','differentPlayerPhaseStillProtectsSharedUnphasedSpawns':'passed','unrelatedSpawnPhaseAllowed':'passed','offlineUnlootedTapProtection':'passed','livingCombatAndMixedIncarnationsPreserved':'passed','entryMapScope':'passed','scope':'Isolated C++ fixture; not a map-thread integration or multiplayer gameplay replay.'},indent=2)+'\n')
