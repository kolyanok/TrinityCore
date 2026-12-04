#include <algorithm>
#include <cassert>
#include <cstdint>
#include <map>
#include <optional>
#include <set>
#include <vector>
using uint8=std::uint8_t;using uint32=std::uint32_t;using uint64=std::uint64_t;using int16=std::int16_t;
template<class T>using Optional=std::optional<T>;
constexpr int SPELL_AURA_MOD_XP_PCT=200;constexpr int RATE_XP_EXPLORE=4;
struct ContentTuningLevels {int16 MinLevel=1;int16 MaxLevel=30;};
struct DB2Manager {Optional<ContentTuningLevels> GetContentTuningData(uint32 id,int)const{assert(id==683);return ContentTuningLevels{};}} sDB2Manager;
struct QuestXPEntry {uint32 Difficulty[10]={};};
struct QuestXPStore {std::map<unsigned,QuestXPEntry> rows;QuestXPEntry const* LookupEntry(unsigned n)const{auto i=rows.find(n);return i==rows.end()?nullptr:&i->second;}} sQuestXPStore;
struct World {float rate=1;float getRate(int kind)const{assert(kind==RATE_XP_EXPLORE);return rate;}} world;auto sWorld=&world;
struct PlayerData {struct Options{int ConditionalFlags=0;}options;Options* CtrOptions=&options;};
struct Player {PlayerData data;PlayerData* m_playerData=&data;unsigned level=4;float bonus=1;bool alive=true;std::set<uint32> rewarded;std::vector<uint32> xp;
 bool IsQuestRewarded(uint32 id)const{return rewarded.contains(id);}bool IsAlive()const{return alive;}uint8 GetLevel()const{return level;}
 float GetTotalAuraMultiplier(int type)const{assert(type==200);return bonus;}void GiveXP(uint32 value,void*){xp.push_back(value);}void SetRewardedQuest(uint32 id){rewarded.insert(id);}};
struct Loot {bool taken=false;bool isLooted()const{return taken;}};
struct GameObjectInfo {uint32 ContentTuningId=683;};
struct GameObject {GameObjectInfo info;unsigned entry=329919;unsigned map=2175;std::map<Player const*,Loot*> loot;unsigned GetEntry()const{return entry;}unsigned GetMapId()const{return map;}GameObjectInfo const* GetGOInfo()const{return &info;}Loot* GetLootForPlayer(Player const* player)const{auto i=loot.find(player);return i==loot.end()?nullptr:i->second;}};
struct GameObjectAI {GameObject* me;explicit GameObjectAI(GameObject* o):me(o){}virtual ~GameObjectAI()=default;virtual bool OnGossipHello(Player*){return false;}};


#include "actual-fragment.inc"
int main(){
 unsigned cases=0;
 sQuestXPStore.rows[4].Difficulty[5]=605;sQuestXPStore.rows[6].Difficulty[5]=875;
 sQuestXPStore.rows[7].Difficulty[5]=1010;sQuestXPStore.rows[30].Difficulty[5]=4001;
 for(auto [entry,marker]:std::map<unsigned,unsigned>{{329918,56579},{329919,56581}}){
  for(auto [level,award]:std::map<unsigned,unsigned>{{4,332},{6,480},{7,555}}){
   GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player player;player.level=level;player.bonus=1.1f;
   assert(!ai.OnGossipHello(&player));assert(player.xp==std::vector<uint32>{award});assert(player.rewarded.contains(marker));
   Loot pending;go.loot[&player]=&pending;assert(!ai.OnGossipHello(&player));assert(player.xp.size()==1);
   pending.taken=true;assert(ai.OnGossipHello(&player));assert(player.xp.size()==1);++cases;
  }
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player p;p.level=7;assert(!ai.OnGossipHello(&p));assert(p.xp==std::vector<uint32>{505});++cases;}
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player p;p.alive=false;assert(ai.OnGossipHello(&p));assert(p.xp.empty()&&p.rewarded.empty());++cases;}
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player p;p.rewarded.insert(marker);assert(ai.OnGossipHello(&p));assert(p.xp.empty());++cases;}
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player p;p.level=40;assert(!ai.OnGossipHello(&p));assert(p.xp==std::vector<uint32>{2000});++cases;}
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);world.rate=2;Player p;p.level=7;p.bonus=1.1f;assert(!ai.OnGossipHello(&p));assert(p.xp==std::vector<uint32>{1111});world.rate=1;++cases;}
  {GameObject go;go.entry=entry;go.map=1;go_exiles_reach_treasure ai(&go);Player p;assert(!ai.OnGossipHello(&p));assert(p.xp.empty()&&p.rewarded.empty());++cases;}
  {GameObject go;go.entry=1;go_exiles_reach_treasure ai(&go);Player p;assert(!ai.OnGossipHello(&p));assert(p.xp.empty()&&p.rewarded.empty());++cases;}
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player p;p.level=7;p.rewarded.insert(12345);assert(!ai.OnGossipHello(&p));assert(p.xp==std::vector<uint32>{505});++cases;}
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player p;p.level=2;assert(!ai.OnGossipHello(&p));assert(p.xp.empty()&&p.rewarded.contains(marker));++cases;}
  {GameObject go;go.entry=entry;go_exiles_reach_treasure ai(&go);Player a,b;a.level=b.level=7;assert(!ai.OnGossipHello(&a));assert(!ai.OnGossipHello(&b));assert(a.xp==std::vector<uint32>{505}&&b.xp==std::vector<uint32>{505});++cases;}
 }
 for(unsigned firstEntry:{329918,329919}){
  GameObject first,second;first.entry=firstEntry;second.entry=firstEntry==329918?329919:329918;
  go_exiles_reach_treasure firstAI(&first),secondAI(&second);Player p;p.level=7;
  assert(!firstAI.OnGossipHello(&p));assert(!secondAI.OnGossipHello(&p));
  assert((p.xp==std::vector<uint32>{505,505}));assert(p.rewarded.contains(56579)&&p.rewarded.contains(56581));
  assert(firstAI.OnGossipHello(&p)&&secondAI.OnGossipHello(&p));assert(p.xp.size()==2);++cases;
 }
 assert(cases==28);
}
