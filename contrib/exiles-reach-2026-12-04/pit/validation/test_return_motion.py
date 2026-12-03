import os
"""Exercise the production companion AI with the verified core tick ordering.

This is an isolated regression model, not a live game or full core test.
Root separately compiles the complete translation unit.
"""
from pathlib import Path
import subprocess
import tempfile

root = Path(__file__).resolve().parent
source = ((Path(os.environ.get('TC_SOURCE_ROOT', '.')).resolve() / 'src/server/scripts/ExilesReach/zone_exiles_reach.cpp')).read_text()
core = (Path(os.environ.get('TC_SOURCE_ROOT', '.')).resolve() / 'src/server/game')
motion = (core / 'Movement/MotionMaster.cpp').read_text()
idle = (core / 'Movement/MovementGenerators/IdleMovementGenerator.cpp').read_text()
unit = (core / 'Entities/Unit/Unit.cpp').read_text()
creature = (core / 'Entities/Creature/Creature.cpp').read_text()

# Ground the deferred idle model in the installed core implementation.
assert 'void MotionMaster::MoveIdle()\n{\n    Add(GetIdleMovementGenerator(), MOTION_SLOT_DEFAULT);' in motion
direct_add = motion[motion.index('void MotionMaster::DirectAdd('):motion.index('void MotionMaster::Delete(')]
assert 'MOTIONMASTER_FLAG_STATIC_INITIALIZATION_PENDING' in direct_add
update = motion[motion.index('void MotionMaster::Update('):motion.index('void MotionMaster::Add(')]
assert 'HasFlag(MOTIONMASTER_FLAG_STATIC_INITIALIZATION_PENDING)' in update
assert 'top->Initialize(_owner)' in update
assert 'bool IdleMovementGenerator::Initialize(Unit* owner)\n{\n    owner->StopMoving();' in idle
assert 'UpdateSplineMovement(p_time);\n    i_motionMaster->Update(p_time);' in unit
alive = creature[creature.index('        case ALIVE:'):creature.index('        case ALIVE:') + 4000]
assert alive.index('Unit::Update(diff);') < alive.index('Unit::AIUpdateTick(diff);')


def block(text, start):
    """Extract a simple C++ brace-delimited declaration/function unchanged."""
    begin = text.index(start)
    first = text.index('{', begin)
    depth = 1
    end = first + 1
    while depth:
        depth += (text[end] == '{') - (text[end] == '}')
        end += 1
    if text[end:end + 1] == ';':
        end += 1
    return text[begin:end] + '\n'


routes = block(source, 'std::array<std::vector<PitCapturedSegment>, 3> const PitReturnRoutes')
playable = block(source, 'std::vector<G3D::Vector3> PitPlayablePath(')
actual = block(source, 'struct npc_pit_return_companion : public ScriptedAI')
assert 'me->GetMotionMaster()->MoveIdle();' not in actual, 'Production AI still installs pending idle before its spline'
launch_anchor = '        Movement::MoveSplineInit movement(me);'
assert actual.count(launch_anchor) == 1
old = actual.replace(launch_anchor, '        me->GetMotionMaster()->MoveIdle();\n' + launch_anchor)
old = old.replace('npc_pit_return_companion', 'npc_pit_return_companion_old')

stub = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <vector>
using uint32=std::uint32_t;
using int32=std::int32_t;
using ObjectGuid=std::uint64_t;
using Milliseconds=std::chrono::milliseconds;
using namespace std::chrono_literals;
namespace G3D {
struct Vector3 {
    float x=0,y=0,z=0;
    Vector3 operator-(Vector3 const& b)const{return {x-b.x,y-b.y,z-b.z};}
    Vector3 operator+(Vector3 const& b)const{return {x+b.x,y+b.y,z+b.z};}
    Vector3 operator*(float k)const{return {x*k,y*k,z*k};}
    float squaredLength()const{return x*x+y*y+z*z;}
};
}
struct PitCapturedSegment { std::vector<G3D::Vector3> Points; float Speed; uint32 PauseAfterMs; };
constexpr uint32 PitActorTag=556390, PitReturnCompanionScriptId=42;
constexpr uint32 UNIT_NPC_FLAG_QUESTGIVER=1,UNIT_NPC_FLAG_GOSSIP=2,UNIT_NPC_FLAG_SPELLCLICK=4;
constexpr uint32 REACT_PASSIVE=0,QUEST_STATUS_NONE=0;
struct EventMap {
    uint32 event=0; std::int64_t remaining=0;
    void ScheduleEvent(uint32 id,Milliseconds delay){event=id;remaining=delay.count();}
    void Update(uint32 diff){if(event)remaining-=diff;}
    uint32 ExecuteEvent(){if(!event||remaining>0)return 0;uint32 id=event;event=0;return id;}
};
struct Player { bool horde=false; bool IsInWorld()const{return true;} uint32 GetQuestStatus(uint32)const{return 1;} };
struct Creature;
struct MotionMaster {
    Creature* owner; bool pendingIdle=false;
    void Clear(){pendingIdle=true;}
    void MoveIdle(){pendingIdle=true;} // DirectAdd sets STATIC_INITIALIZATION_PENDING.
    void Update();
};
struct LaunchRecord { float speed; bool walk; int32 duration; uint32 display; };
struct DisplayChange { uint32 display; std::size_t launchedSegments; bool moving; G3D::Vector3 position; };
struct Creature {
    MotionMaster motion{this};
    bool moving=false,visible=true,despawned=false,questgiver=false;
    uint32 stoppedSplines=0;
    float traveled=0;
    int32 remaining=0;
    G3D::Vector3 position,end;
    uint32 display=50000;
    std::vector<LaunchRecord> launches;
    std::vector<DisplayChange> displayChanges;
    MotionMaster* GetMotionMaster(){return &motion;}
    void SetReactState(uint32){} void RemoveNpcFlag(uint32){}
    void SetNpcFlag(uint32){questgiver=true;}
    void SetVisible(bool v){visible=v;}
    void SetDisplayId(uint32 id,bool native){assert(native);if(display!=id){display=id;displayChanges.push_back({id,launches.size(),moving,position});}}
    void DespawnOrUnsummon(){despawned=true;}
    void StopMoving(){if(moving){moving=false;++stoppedSplines;}}
    void UpdateSpline(uint32 diff){
        if(!moving)return;
        uint32 elapsed=std::min<uint32>(diff,remaining);
        traveled+=float(elapsed)*launches.back().speed/1000;
        remaining-=elapsed;
        if(!remaining){moving=false;position=end;}
    }
};
void MotionMaster::Update(){if(pendingIdle){pendingIdle=false;owner->StopMoving();}}
namespace ObjectAccessor { Player owner; Player* GetPlayer(Creature&,ObjectGuid){return &owner;} }
struct PitQuestData{uint32 Quest,BearDisplay,HumanoidDisplay;};
PitQuestData const& GetPitData(Player* player){
    static PitQuestData alliance{55639,73350,91010},horde{59949,64984,96317};
    return player->horde?horde:alliance;
}
struct ScriptedAI {
    Creature* me;
    ScriptedAI(Creature* c,uint32 id):me(c){assert(id);}
    virtual ~ScriptedAI()=default;
    virtual uint32 GetData(uint32)const{return 0;}
    virtual void InitializeAI(){} virtual void UpdateAI(uint32){}
};
namespace Movement {
struct MoveSplineInit {
    Creature* owner;std::vector<G3D::Vector3> path;bool walk=false;float speed=0;
    explicit MoveSplineInit(Creature* c):owner(c){}
    void MovebyPath(std::vector<G3D::Vector3> p){path=std::move(p);}
    void SetWalk(bool v){walk=v;} void SetVelocity(float v){speed=v;}
    int32 Launch(){
        assert(path.size()>=2&&speed>0);
        path.front()=owner->position; // Actual MoveSplineInit::Launch corrects vertex0.
        float length=0;
        for(std::size_t i=1;i<path.size();++i)length+=std::sqrt((path[i]-path[i-1]).squaredLength());
        int32 duration=std::max<int32>(1,std::ceil(length/speed*1000));
        owner->remaining=duration;owner->moving=true;owner->end=path.back();
        owner->launches.push_back({speed,walk,duration,owner->display});return duration;
    }
};
}
'''
tests = r'''
template<class AI> void Tick(Creature& c,AI& ai,uint32 diff){
    // Creature::Update ALIVE -> Unit::Update(spline then MotionMaster) -> AI.
    c.UpdateSpline(diff);c.motion.Update();ai.UpdateAI(diff);
}
int main(){
    for(bool horde:{false,true})for(uint32 role=0;role<3;++role){
        ObjectAccessor::owner.horde=horde;
        auto const& data=GetPitData(&ObjectAccessor::owner);
        Creature oldCreature;oldCreature.position=PitReturnRoutes[role].front().Points.front();
        npc_pit_return_companion_old oldAI(&oldCreature,3,role);oldAI.InitializeAI();
        for(int tick=0;tick<51;++tick)Tick(oldCreature,oldAI,100);
        assert(oldCreature.launches.size()==1&&oldCreature.moving);
        Tick(oldCreature,oldAI,1);
        assert(!oldCreature.moving&&oldCreature.stoppedSplines==1);
        Tick(oldCreature,oldAI,1);assert(!oldCreature.moving);

        for(bool replacement:{true}){
            Creature c;c.position=PitReturnRoutes[role].front().Points.front();
            uint32 initialDisplay=role==0?data.HumanoidDisplay:50000+role;
            c.display=initialDisplay;
            npc_pit_return_companion ai(&c,3,role);ai.InitializeAI();
            assert(c.display==(role==0?data.BearDisplay:initialDisplay));
            for(int tick=0;tick<51;++tick)Tick(c,ai,100);
            assert(c.launches.size()==1&&c.moving);
            float before=c.traveled;
            Tick(c,ai,1);assert(c.moving&&c.traveled>before);
            Tick(c,ai,1);assert(c.moving&&c.traveled>before&&c.stoppedSplines==0);
            for(int tick=0;tick<20000&&!c.despawned&&!c.questgiver;++tick){
                Tick(c,ai,50);
                if(!c.despawned&&!c.questgiver){
                    uint32 expected=role==0?(c.launches.size()<=1?data.BearDisplay:data.HumanoidDisplay):initialDisplay;
                    assert(c.display==expected);
                }
            }
            assert(c.launches.size()==PitReturnRoutes[role].size());
            for(std::size_t i=0;i<c.launches.size();++i){
                assert(c.launches[i].speed==PitReturnRoutes[role][i].Speed);
                assert(c.launches[i].walk==(PitReturnRoutes[role][i].Speed<5));
                assert(c.launches[i].duration>0);
                assert(c.launches[i].display==(role==0?(i==0?data.BearDisplay:data.HumanoidDisplay):initialDisplay));
            }
            assert(!c.moving&&c.stoppedSplines==0);
            assert((c.position-PitReturnRoutes[role].back().Points.back()).squaredLength()<0.0001f);
            assert(replacement?c.despawned&&!c.visible:c.questgiver&&!c.despawned);
            if(role==0){
                assert(c.displayChanges.size()==2);
                assert(c.displayChanges[0].display==data.BearDisplay&&c.displayChanges[0].launchedSegments==0);
                assert(c.display==data.HumanoidDisplay);
                auto const& change=c.displayChanges.back();
                assert(change.display==data.HumanoidDisplay&&!change.moving);
                assert(change.launchedSegments==1); // Transform after first walk, before second run.
                assert((change.position-PitReturnRoutes[role].front().Points.back()).squaredLength()<0.0001f);
            }else
                assert(c.displayChanges.empty()&&c.display==initialDisplay);
        }
    }
}
'''
with tempfile.TemporaryDirectory(prefix='pit-return-motion-') as temp:
    temp=Path(temp)
    (temp/'test.cpp').write_text(stub+routes+playable+actual+old+tests)
    subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror',str(temp/'test.cpp'),'-o',str(temp/'test')],check=True)
    subprocess.run([str(temp/'test')],check=True)
print('PASS production companion AI: old MoveIdle cancels on next core-ordered tick; fixed roles0/1/2 traverse every captured segment at its velocity; both factions use role0 bear model for first walk and transform at its endpoint before second run, remaining human afterwards; other roles unchanged. Linked personal-clone path passes. Isolated model; not an in-game test.')
