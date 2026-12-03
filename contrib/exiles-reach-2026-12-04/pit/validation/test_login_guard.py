import os
from pathlib import Path
import subprocess,tempfile,json
r=Path(__file__).resolve().parent
s=((Path(os.environ.get('TC_SOURCE_ROOT', '.')).resolve() / 'src/server/scripts/ExilesReach/zone_exiles_reach.cpp')).read_text()
def body(text,start):
 a=text.index('{',text.index(start));n=0
 for i in range(a,len(text)):
  if text[i]=='{':n+=1
  elif text[i]=='}':
   n-=1
   if n==0:return text[a:i+1]
cls='struct spell_pit_ambience_login_guard : public AuraScript '+body(s,'class spell_pit_ambience_login_guard')+';'
recovery=s[s.index('class player_pit_recovery'):]
login='void ProductionOnLogin(Player* player, bool) '+body(recovery,'void OnLogin(')
code=r'''
#include <cassert>
#include <set>
#include <cstdint>
#include <iostream>
using uint32=std::uint32_t;
using AuraEffectHandleModes=int;struct AuraEffect{};
[[maybe_unused]] constexpr int EFFECT_0=0,SPELL_AURA_PLAY_SCENE=430,AURA_EFFECT_HANDLE_REAL=1;
#define AuraEffectApplyFn(...) 0
struct Player;
struct Unit{virtual ~Unit()=default;virtual Player* ToPlayer(){return nullptr;}};
struct Session{bool loading=true;bool PlayerLoading()const{return loading;}};
struct SceneMgr{std::set<int> active{2380,2379,42};void CancelSceneBySceneId(int n){active.erase(n);}};
struct Player:Unit{Session session;SceneMgr scenes;bool world=false;uint32 map=2175;std::set<int> auras{312605,12345};
 Player*ToPlayer()override{return this;} bool IsInWorld()const{return world;} Session*GetSession(){return &session;}
 uint32 GetMapId()const{return map;} void RemoveAura(int n){auras.erase(n);} SceneMgr&GetSceneMgr(){return scenes;}
};
struct AuraScript{Unit*target=nullptr;bool prevented=false;int OnEffectApply=0;virtual~AuraScript()=default;virtual void Register(){};Unit*GetTarget(){return target;}void PreventDefaultAction(){prevented=true;}};
constexpr int PitAmbience=312605;int clearCalls=0,recoverCalls=0,eventCalls=0;
void PitClearEscape(Player*){++clearCalls;}void EnsurePitDruid(Player*){++recoverCalls;}void StartPitDruidRecovery(Player*){++eventCalls;}
'''+cls+login+r'''
int main(){Player p;spell_pit_ambience_login_guard guard;guard.target=&p;
// Saved-aura REAL apply before AddToMap must not queue PLAY_SCENE.
p.world=false;p.session.loading=true;guard.HandleApply(nullptr,1);assert(guard.prevented);
// Initial area autocast runs in world but while session is still loading.
guard.prevented=false;p.world=true;guard.HandleApply(nullptr,1);assert(guard.prevented);
// Even an unexpected out-of-world apply after flag cleanup stays suppressed.
guard.prevented=false;p.world=false;p.session.loading=false;guard.HandleApply(nullptr,1);assert(guard.prevented);
// Ordinary post-login quest/area casts retain default scene playback.
guard.prevented=false;p.world=true;guard.HandleApply(nullptr,1);assert(!guard.prevented);
Unit npc;guard.target=&npc;guard.prevented=false;guard.HandleApply(nullptr,1);assert(!guard.prevented);
ProductionOnLogin(&p,false);assert(!p.auras.count(312605)&&p.auras.count(12345));
assert(!p.scenes.active.count(2380)&&p.scenes.active.count(2379)&&p.scenes.active.count(42));
assert(clearCalls==1&&recoverCalls==1&&eventCalls==1);
Player outside;outside.map=1;ProductionOnLogin(&outside,false);assert(outside.auras.count(312605)&&outside.scenes.active.count(2380));assert(clearCalls==1);
std::cout<<"PASS actual aura handler: saved-load and in-world loading autocast suppressed; normal casts allowed; actual login cleanup scoped to312605/2380; unrelated aura/scenes unchanged\n";
}
'''
with tempfile.TemporaryDirectory(prefix='pit-login-') as tmp:
 p=Path(tmp);(p/'test.cpp').write_text(code)
 subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 out=subprocess.check_output([str(p/'test')],text=True);print(out,end='')
 (r/'login-guard-test.log').write_text(out)
report={'actualProductionAuraHandlerCompiled':True,'savedAuraLoadSuppressed':True,'areaAutocastWhileSessionLoadingSuppressed':True,'ordinaryInWorldCastAllowed':True,'scopedLoginCleanup':True,'unrelatedScenesAndAuraUnchanged':True,'gameplayTest':'Not performed'}
(r/'login-guard-tests.json').write_text(json.dumps(report,indent=2)+'\n')
