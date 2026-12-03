import os
from pathlib import Path
import ast,json,subprocess,tempfile
ROOT=Path(__file__).resolve().parent
source=((Path(os.environ.get('TC_SOURCE_ROOT', '.')).resolve() / 'src/server/scripts/ExilesReach/zone_exiles_reach.cpp')).read_text()
a=source.index('struct npc_pit_hrunthe_exiled : public ScriptedAI');b=source.index('\n};',a)+len('\n};');ai=source[a:b]
variables={'stub': '\n#include <cassert>\n#include <cstdint>\n#include <vector>\nusing uint32=std::uint32_t;\nenum DamageEffectType { DIRECT_DAMAGE };\nenum SpellCastResult { SPELL_CAST_OK, SPELL_FAILED_ERROR };\nstruct SpellInfo { uint32 Id; };\nstruct WorldObject { virtual ~WorldObject()=default; };\nstruct Unit:WorldObject {};\nstruct Creature:Unit {\n uint32 health=100; uint32 casts=0; std::vector<uint32> speech;\n SpellCastResult result=SPELL_CAST_OK;\n uint32 GetHealth()const {return health;}\n void RemoveAura(uint32){} void InterruptNonMeleeSpells(bool){}\n};\nstruct ScriptedAI {\n Creature* me;\n explicit ScriptedAI(Creature* c):me(c){}\n virtual ~ScriptedAI()=default;\n virtual void Reset(){} virtual void JustEngagedWith(Unit*){}\n virtual void DamageTaken(Unit*,uint32&,DamageEffectType,SpellInfo const*){}\n virtual void SpellHit(WorldObject*,SpellInfo const*){}\n virtual void UpdateAI(uint32){}\n SpellCastResult DoCastSelf(uint32 spell){ assert(spell==322352);++me->casts;return me->result; }\n void Talk(uint32 id,Unit* =nullptr){me->speech.push_back(id);}\n bool UpdateVictim(){return true;}\n};\n', 'test': '\nint main(){\n Creature boss;Unit player;npc_pit_hrunthe_exiled ai(&boss);ai.Reset();\n ai.JustEngagedWith(&player);assert(boss.speech==std::vector<uint32>{0});\n uint32 hit=25;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==25&&boss.casts==0);\n boss.health=217;hit=500;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);\n assert(hit==216&&boss.casts==1&&boss.speech==std::vector<uint32>({0,1}));boss.health-=hit;assert(boss.health==1);\n for(int i=0;i<100;++i){hit=100;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==0&&boss.casts==1);}\n SpellInfo wrong{1};ai.SpellHit(&boss,&wrong);hit=100;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==0);\n SpellInfo sacrifice{322352};ai.SpellHit(&boss,&sacrifice);hit=100;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==100&&boss.casts==1);\n ai.Reset();boss.health=91;hit=500;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==90&&boss.casts==2);boss.health=1;\n ai.UpdateAI(5999);hit=1;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==0);\n ai.UpdateAI(1);hit=1;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==1);\n ai.Reset();boss.health=100;boss.result=SPELL_FAILED_ERROR;hit=500;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==500);\n}\n'}
stub=variables['stub'].replace('#include <vector>','#include <vector>\n#include <chrono>\nusing namespace std::chrono_literals;')
stub=stub.replace('uint32 health=100;', '''uint32 display=92803,native=92803,despawnMs=0,nativeChanges=0;bool transformAura=false;
 void SetDisplayId(uint32 id,bool setNative=false){display=id;if(setNative){native=id;++nativeChanges;}}
 void RestoreDisplayId(){display=native;}
 void DespawnOrUnsummon(std::chrono::milliseconds ms){despawnMs=ms.count();}
 uint32 health=100;''')
stub=stub.replace('void RemoveAura(uint32){}', 'void RemoveAura(uint32 id){assert(id==322352);if(transformAura){transformAura=false;RestoreDisplayId();}}')
stub=stub.replace('virtual void Reset(){}','virtual void JustDied(Unit*){} virtual void Reset(){}')
stub=stub.replace('++me->casts;return me->result;', '++me->casts;if(me->result==SPELL_CAST_OK){me->transformAura=true;me->SetDisplayId(11686);}return me->result;')
test=variables['test'];insert=test.rfind('}')
extra=r'''
 // Native Unit::setDeathState removes the transform aura BEFORE JustDied.
 ai.Reset();boss.health=100;boss.result=SPELL_CAST_OK;hit=200;
 ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==99);boss.health-=hit;
 ai.SpellHit(&boss,&sacrifice);hit=200;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==200);
 // The actual player final hit is still unmodified; emulate engine kill bookkeeping.
 boss.health=0;boss.RemoveAura(322352);assert(boss.display==92803&&!boss.transformAura);
 ai.JustDied(&player);assert(boss.display==11686&&boss.native==92803&&boss.nativeChanges==0&&boss.despawnMs==500);
 // Aura was already removed on death: explicit RestoreDisplayId in Reset is required.
 ai.Reset();assert(boss.display==92803&&boss.native==92803&&boss.nativeChanges==0&&!boss.transformAura);
 // Evade reset while Last Sacrifice is active also restores the native model.
 boss.health=100;hit=200;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(boss.display==11686&&boss.transformAura);
 ai.Reset();assert(boss.display==92803&&!boss.transformAura&&boss.native==92803);
 // Failed-cast fallback remains killable and death/reset follow the same visual policy.
 boss.health=100;boss.result=SPELL_FAILED_ERROR;hit=200;ai.DamageTaken(&player,hit,DIRECT_DAMAGE,nullptr);assert(hit==200);
 ai.JustDied(&player);assert(boss.display==11686&&boss.native==92803&&boss.despawnMs==500);
 ai.Reset();assert(boss.display==92803&&boss.native==92803&&boss.nativeChanges==0);
'''
test=test[:insert]+extra+test[insert:]
assert 'KillSelf'not in ai and 'KillCredit'not in ai and 'JustDied' in ai
with tempfile.TemporaryDirectory(prefix='hrun-r8-visual-')as tmp:
 p=Path(tmp);(p/'test.cpp').write_text(stub+ai+test)
 subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror',str(p/'test.cpp'),'-o',str(p/'test')],check=True)
 subprocess.run([str(p/'test')],check=True)
result={'actualProductionAICompiled':True,'allPreviousCombatCases':'passed','engineAuraCleanupRestoresHumanoidBeforeJustDied':'reproduced','JustDiedFinalDisplay':11686,'nativeDisplayPreserved':92803,'nativeDisplayMutations':0,'explicitResetAfterAuraAlreadyRemoved':'passed','evadeResetDuringTransform':'passed','failedCastFallback':'passed','normalFinalPlayerHitUnmodified':True,'corpseRemovalMilliseconds':500}
(ROOT/'hrun-death-tests.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
