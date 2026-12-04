
#include <array>
#include <cassert>
#include <cstdint>
#include <iostream>
#include <map>
#include <vector>
using uint8=uint8_t;using uint16=uint16_t;using uint32=uint32_t;
constexpr uint8 EQUIPMENT_SLOT_START=0,INVENTORY_SLOT_ITEM_START=23,INVENTORY_SLOT_BAG_START=19,INVENTORY_SLOT_BAG_END=23,MAX_BAG_SIZE=36,INVENTORY_SLOT_BAG_0=255;
constexpr uint32 EFFECT_0=0,SPELL_AURA_PERIODIC_TRIGGER_SPELL=23;
enum QuestStatus{QUEST_STATUS_NONE,QUEST_STATUS_INCOMPLETE,QUEST_STATUS_COMPLETE,QUEST_STATUS_REWARDED};
template<class T> struct Field {T value;T operator*()const{return value;}};
struct ItemData {Field<uint32> Durability;Field<uint32> MaxDurability;};
struct Item {ItemData data;ItemData* m_itemData=&data;explicit Item(uint32 current=100,uint32 maximum=100):data{{current},{maximum}}{}Item(Item const& x):data(x.data),m_itemData(&data){}Item& operator=(Item const&x){data=x.data;return *this;}};
struct Player;
struct Unit {virtual ~Unit()=default;virtual Player* ToPlayer(){return nullptr;}};
struct Player:Unit {
 std::map<uint16,Item> items;std::map<uint32,QuestStatus> quests;std::vector<uint32> credits;bool aura=false;uint32 casts=0,removes=0;
 Player* ToPlayer()override{return this;}
 uint8 GetInventorySlotCount()const{return 16;}
 Item* GetItemByPos(uint16 pos)const{auto i=items.find(pos);return i==items.end()?nullptr:const_cast<Item*>(&i->second);}
 QuestStatus GetQuestStatus(uint32 q)const{auto i=quests.find(q);return i==quests.end()?QUEST_STATUS_NONE:i->second;}
 bool HasAura(uint32 spell)const{assert(spell==470045);return aura;}
 void CastSpell(Player* target,uint32 spell,bool triggered){assert(target==this&&spell==470045&&triggered);aura=true;++casts;}
 void RemoveAurasDueToSpell(uint32 spell){assert(spell==470045);aura=false;++removes;}
 void KilledMonsterCredit(uint32);
};
struct AuraEffect {};
struct FakeHook{FakeHook& operator+=(int){return *this;}};
struct AuraScript {
 Unit* target=nullptr;bool removed=false,defaultPrevented=false;FakeHook OnEffectPeriodic;
 virtual ~AuraScript()=default;virtual void Register(){}
 Unit* GetTarget(){return target;}
 void PreventDefaultAction(){defaultPrevented=true;}
 void Remove(){removed=true;if(Player*p=target->ToPlayer())p->aura=false;}
};
#define AuraEffectPeriodicFn(Fn, Effect, Aura) ((void)(&Fn), ((Effect) + (Aura)))
struct Quest{};
struct QuestScript{explicit QuestScript(char const*){}virtual ~QuestScript()=default;virtual void OnQuestStatusChange(Player*,Quest const*,QuestStatus,QuestStatus){}};
struct PlayerScript{explicit PlayerScript(char const*){}virtual ~PlayerScript()=default;virtual void OnLogin(Player*,bool){}};

#include "actual-fragment.inc"

void Player::KilledMonsterCredit(uint32 entry){
 credits.push_back(entry);uint32 quest=entry==156800?85678:85679;
 assert(entry==156800||entry==167213);assert(GetQuestStatus(quest)==QUEST_STATUS_INCOMPLETE);
 quests[quest]=QUEST_STATUS_COMPLETE;quest_repair_yourself callback;callback.OnQuestStatusChange(this,nullptr,QUEST_STATUS_INCOMPLETE,QUEST_STATUS_COMPLETE);
}
struct Fixture {
 Player p;spell_repair_yourself_periodic aura;
 Fixture(){p.quests[85678]=QUEST_STATUS_INCOMPLETE;p.aura=true;p.items.emplace((255<<8)|0,Item(100,100));aura.target=&p;}
 void tick(){aura.CheckInventory(nullptr);assert(aura.defaultPrevented);}
 void damaged(uint8 bag,uint8 slot){p.items.insert_or_assign((bag<<8)|slot,Item(99,100));}
};
int main(){
 {Fixture f;f.tick();assert(f.p.credits==std::vector<uint32>{156800}&&!f.p.aura);f.tick();assert(f.aura.removed&&f.p.credits.size()==1);}
 {Fixture f;f.p.quests.clear();f.p.quests[85679]=QUEST_STATUS_INCOMPLETE;f.tick();assert(f.p.credits==std::vector<uint32>{167213});}
 {Fixture f;f.p.quests[85679]=QUEST_STATUS_INCOMPLETE;f.tick();assert((f.p.credits==std::vector<uint32>{156800,167213})&&!f.p.aura);}
 {Fixture f;f.damaged(255,0);f.tick();assert(f.p.credits.empty()&&f.p.aura);}
 {Fixture f;f.damaged(255,38);f.tick();assert(f.p.credits.empty());}
 {Fixture f;f.damaged(255,19);f.tick();assert(f.p.credits.empty());}
 {Fixture f;f.damaged(19,0);f.tick();assert(f.p.credits.empty());}
 {Fixture f;f.damaged(22,35);f.tick();assert(f.p.credits.empty());}
 {Fixture f;f.damaged(255,39);f.tick();assert(f.p.credits.size()==1);}
 {Fixture f;f.damaged(255,74);f.tick();assert(f.p.credits.size()==1);}
 {Fixture f;f.p.items.insert_or_assign((255<<8)|1,Item(0,0));f.tick();assert(f.p.credits.size()==1);}
 {Fixture f;f.p.items.clear();f.tick();assert(f.p.credits.size()==1);}
 {Fixture f;f.p.quests.clear();f.tick();assert(f.aura.removed&&f.p.credits.empty());}
 {Fixture f;f.p.quests[85678]=QUEST_STATUS_COMPLETE;f.tick();assert(f.aura.removed&&f.p.credits.empty());}
 {Fixture f;f.p.quests[85678]=QUEST_STATUS_REWARDED;f.tick();assert(f.aura.removed&&f.p.credits.empty());}
 {Fixture f;f.damaged(255,0);f.tick();assert(f.p.credits.empty());f.p.items.at((255<<8)|0).data.Durability.value=100;f.tick();assert(f.p.credits.size()==1);f.p.quests[85678]=QUEST_STATUS_INCOMPLETE;quest_repair_yourself q;q.OnQuestStatusChange(&f.p,nullptr,QUEST_STATUS_NONE,QUEST_STATUS_INCOMPLETE);assert(f.p.aura);f.tick();assert(f.p.credits.size()==2);}
 {Fixture f;f.p.quests.clear();quest_repair_yourself q;q.OnQuestStatusChange(&f.p,nullptr,QUEST_STATUS_INCOMPLETE,QUEST_STATUS_NONE);assert(!f.p.aura&&f.p.credits.empty());}
 {Fixture f;f.p.aura=false;player_repair_yourself_recovery login;login.OnLogin(&f.p,false);assert(f.p.aura&&f.p.casts==1&&f.p.credits.empty());f.tick();assert(f.p.credits.size()==1);}
 {Fixture f;f.p.quests.clear();player_repair_yourself_recovery login;login.OnLogin(&f.p,false);assert(!f.p.aura&&f.p.casts==0);}
 {Unit unit;spell_repair_yourself_periodic aura;aura.target=&unit;aura.CheckInventory(nullptr);assert(aura.removed&&aura.defaultPrevented);}
 {Fixture f;RepairYourselfSyncAura(&f.p);assert(f.p.casts==0&&f.p.aura);}
 std::cout<<"21 actual periodic repair script cases passed\n";
}
