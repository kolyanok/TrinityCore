import os
from pathlib import Path
import subprocess
import tempfile
import json

ROOT = Path(os.environ.get('TC_SOURCE_ROOT', '.')).resolve()
SOURCE = ROOT / 'src/server/scripts/ExilesReach/zone_exiles_reach.cpp'
s = SOURCE.read_text()
start = s.index('struct PitCocoonQuestData')
end = s.index('void ClearPitCocoonUseState', start)
helper = s[start:end]
start = s.index('struct go_pit_once_per_attempt_cocoon')
end = s.index('} // namespace', start)
ai = s[start:end]
prelude = r'''
#include <cstdint>
#include <map>
#include <set>
#include <tuple>
#include <cassert>
#include <iostream>
using uint32=std::uint32_t;
using uint64=std::uint64_t;
using ObjectGuid=uint64;
enum TeamId { TEAM_ALLIANCE, TEAM_HORDE };
enum QuestStatus { QUEST_STATUS_NONE, QUEST_STATUS_INCOMPLETE, QUEST_STATUS_COMPLETE };
enum class SpawnTrackingState { None, Active, Complete };
constexpr int SPAWN_TYPE_GAMEOBJECT=1;
struct GameObject {
 uint32 entry; uint64 spawn;
 uint32 GetEntry()const{return entry;}
 uint64 GetSpawnId()const{return spawn;}
};
struct Tracking { uint32 SpawnTrackingId; };
struct SpawnMetadata { Tracking* spawnTrackingData; };
struct ObjectMgr {
 std::map<uint64,SpawnMetadata> metadata;
 SpawnMetadata const* GetSpawnMetadata(int type,uint64 spawn)const {
  assert(type==SPAWN_TYPE_GAMEOBJECT);auto i=metadata.find(spawn);
  return i==metadata.end()?nullptr:&i->second;
 }
};
ObjectMgr mgr; ObjectMgr* sObjectMgr=&mgr;
struct Player {
 ObjectGuid guid;TeamId team;bool alive=true;QuestStatus status=QUEST_STATUS_INCOMPLETE;uint32 amount=0;
 std::set<std::pair<uint32,uint32>> persistedQuestSpawns;
 bool visible=true;uint32 visibilityUpdates=0;
 bool IsAlive()const{return alive;}
 TeamId GetTeamId()const{return team;}
 ObjectGuid GetGUID()const{return guid;}
 QuestStatus GetQuestStatus(uint32 quest)const{
  return quest==(team==TEAM_ALLIANCE?55639u:59949u)?status:QUEST_STATUS_NONE;
 }
 uint32 GetQuestObjectiveData(uint32 quest,uint32 objective)const{
  assert(quest==(team==TEAM_ALLIANCE?55639u:59949u));
  assert(objective==(team==TEAM_ALLIANCE?391939u:397290u));return amount;
 }
 SpawnTrackingState GetSpawnTrackingStateByObjective(uint32 tracking,uint32 objective)const{
  if(status==QUEST_STATUS_NONE)return SpawnTrackingState::None;
  if(amount>=5||persistedQuestSpawns.count({tracking,objective}))return SpawnTrackingState::Complete;
  return SpawnTrackingState::Active;
 }
 void UpdateVisibilityOf(GameObject* go){
  ++visibilityUpdates;auto metadata=mgr.GetSpawnMetadata(1,go->spawn);
  visible=!metadata||GetSpawnTrackingStateByObjective(metadata->spawnTrackingData->SpawnTrackingId,
    team==TEAM_ALLIANCE?391939:397290)!=SpawnTrackingState::Complete;
 }
 void NativeCredit(GameObject const& go){
  auto metadata=mgr.GetSpawnMetadata(1,go.spawn);assert(metadata);++amount;
  persistedQuestSpawns.insert({metadata->spawnTrackingData->SpawnTrackingId,team==TEAM_ALLIANCE?391939:397290});
 }
};
std::map<ObjectGuid,Player*> players;
namespace ObjectAccessor { Player* GetPlayer(GameObject const&,ObjectGuid guid){auto i=players.find(guid);return i==players.end()?nullptr:i->second;} }
struct CastSpellExtraArgs{};
void ConfigurePitCocoonSummonDestination(GameObject const*,void*,uint32,CastSpellExtraArgs&){}
using Unit=void;
struct GameObjectAI {
 explicit GameObjectAI(GameObject* go):me(go){}
 virtual ~GameObjectAI()=default;
 virtual void ModifyUseSpellCast(Unit*,uint32,CastSpellExtraArgs&){}
 virtual bool OnGossipHello(Player*){return false;}
 virtual bool OnQuestObjectiveCredit(Player*){return true;}
 virtual void UpdateAI(uint32){}
 GameObject* me;
};
'''
main = r'''
int main(){
 Tracking aTrack{1},hTrack{2};GameObject a{339568,8000022},h{350796,8000023},missing{339568,123};
 mgr.metadata.emplace(a.spawn,SpawnMetadata{&aTrack});mgr.metadata.emplace(h.spawn,SpawnMetadata{&hTrack});
 Player first{1,TEAM_ALLIANCE},second{2,TEAM_ALLIANCE},horde{3,TEAM_HORDE};
 players={{1,&first},{2,&second},{3,&horde}};
 go_pit_once_per_attempt_cocoon aAI(&a),hAI(&h),missingAI(&missing);
 assert(!aAI.OnGossipHello(&first));
 assert(aAI.OnQuestObjectiveCredit(&first));first.NativeCredit(a);
 assert(aAI.OnGossipHello(&first));assert(!aAI.OnQuestObjectiveCredit(&first));assert(first.amount==1);
 assert(first.visible);aAI.UpdateAI(1);assert(!first.visible&&first.visibilityUpdates==1);
 // Group recipients are evaluated independently. Used first stays at1; fresh second gets1.
 assert(!aAI.OnQuestObjectiveCredit(&first));assert(aAI.OnQuestObjectiveCredit(&second));second.NativeCredit(a);
 assert(first.amount==1&&second.amount==1);aAI.UpdateAI(1);assert(!second.visible);
 // A new player object restores only native quest tracking; no script-local persistence is needed.
 Player relogged=first;players[1]=&relogged;assert(aAI.OnGossipHello(&relogged));
 // Native abandon deletes the quest's tracking list; fresh acceptance allows this cocoon again.
 relogged.status=QUEST_STATUS_NONE;relogged.persistedQuestSpawns.clear();relogged.amount=0;
 assert(aAI.OnGossipHello(&relogged));relogged.status=QUEST_STATUS_INCOMPLETE;assert(!aAI.OnGossipHello(&relogged));
 assert(hAI.OnGossipHello(&relogged));assert(aAI.OnGossipHello(&horde));
 assert(!hAI.OnGossipHello(&horde));assert(hAI.OnQuestObjectiveCredit(&horde));horde.NativeCredit(h);
 assert(hAI.OnGossipHello(&horde));hAI.UpdateAI(1);assert(!horde.visible);
 // Guards fail closed when metadata is absent or the recipient is ineligible.
 assert(missingAI.OnGossipHello(&relogged));assert(!missingAI.OnQuestObjectiveCredit(&relogged));
 assert(aAI.OnGossipHello(nullptr));relogged.alive=false;assert(aAI.OnGossipHello(&relogged));
 relogged.alive=true;relogged.amount=5;assert(aAI.OnGossipHello(&relogged));
 relogged.amount=0;relogged.status=QUEST_STATUS_COMPLETE;assert(aAI.OnGossipHello(&relogged));
 std::cout<<"PASS: actual production native cocoon helper/AI, solo/group/relog/abandon/both factions/guards\n";
}
'''
with tempfile.TemporaryDirectory(prefix='pit-native-cocoon-') as tmp:
    cpp=Path(tmp)/'test.cpp';binary=Path(tmp)/'test';cpp.write_text(prelude+helper+ai+main)
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-Wno-missing-field-initializers',str(cpp),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
result={'actualProductionCodeExtracted':True,'nativeCocoonGateAndAI':'passed','scenarios':['solo rapid duplicate','group recipient independence','native persisted quest tracking after relog','abandon then fresh acceptance','Alliance and Horde','native visibility refresh','missing metadata fail closed','null/dead/wrong faction/complete objective/complete quest guards'],'scope':'Isolated C++ fixture with native quest tracking represented by a stub; not an in-game replay or database persistence test.'}
Path(__file__).with_name('native-cocoon-result.json').write_text(json.dumps(result,indent=2)+'\n')
