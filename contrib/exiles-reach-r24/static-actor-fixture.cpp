
#include <cassert>
#include <cstdint>
#include <iostream>
#include <optional>
#include <string>
#include <string_view>
#include <vector>
using uint8 = std::uint8_t;
using uint32 = std::uint32_t;
template<class T> using Optional = std::optional<T>;
struct ObjectGuid { uint32 value = 0; };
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

struct Creature
{
    uint32 id;
    uint32 entry = 156833;
    std::string role = "exiles_reach_harpy_intro_156833";
    bool inWorld = true;
    bool isPrivate = false;
    bool spawnBacked = true;
    bool samePhase = true;
    float distance = 10.0f;
    bool IsInWorld() const { return inWorld; }
    bool IsPrivateObject() const { return isPrivate; }
    void const* GetCreatureData() const { return spawnBacked ? this : nullptr; }
};
struct Player
{
    std::vector<Creature*> loaded;
    unsigned queries = 0;
    void GetCreatureListWithOptionsInGrid(std::vector<Creature*>& output, float range, FindCreatureOptions const& args)
    {
        ++queries;
        assert(range == 100.0f);
        assert(args.CreatureId == 156833);
        assert(args.StringId == "exiles_reach_harpy_intro_156833");
        assert(args.IgnorePhases);
        assert(args.IgnorePrivateObjects);
        for (Creature* c : loaded)
        {
            // Modeled loaded-cell predicate boundary. The resolver itself is
            // extracted verbatim, including its additional spawn-data guard.
            if (c->distance > range || (args.CreatureId && c->entry != *args.CreatureId))
                continue;
            if (args.StringId && c->role != *args.StringId)
                continue;
            if (!args.IgnorePhases && !c->samePhase)
                continue;
            if (args.IgnorePrivateObjects && c->isPrivate)
                continue;
            output.push_back(c);
        }
    }
};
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

int main()
{
    constexpr auto role = "exiles_reach_harpy_intro_156833";
    unsigned cases = 0;
    auto check = [&](std::vector<Creature*> loaded, Creature* expected)
    {
        Player player{loaded};
        assert(HarpyStaticActor(&player, role, 156833) == expected);
        assert(player.queries == 1);
        ++cases;
    };
    Creature valid{1};
    check({&valid}, &valid);
    Creature phase{2}; phase.samePhase = false;
    check({&phase}, &phase);
    Creature wrongEntry{3}; wrongEntry.entry = 1;
    check({&wrongEntry}, nullptr);
    Creature wrongRole{4}; wrongRole.role = "unrelated";
    check({&wrongRole}, nullptr);
    Creature privateClone{5}; privateClone.isPrivate = true;
    check({&privateClone, &valid}, &valid);
    Creature dynamic{6}; dynamic.spawnBacked = false;
    check({&dynamic, &valid}, &valid);
    Creature unloaded{7}; unloaded.inWorld = false;
    check({&unloaded, &valid}, &valid);
    Creature duplicate{8};
    check({&valid, &duplicate}, nullptr);
    check({}, nullptr);
    Creature distant{9}; distant.distance = 100.01f;
    check({&distant}, nullptr);
    Creature boundary{10}; boundary.distance = 100.0f;
    check({&boundary}, &boundary);
    Player emptyRole{{&valid}};
    assert(HarpyStaticActor(&emptyRole, "", 156833) == nullptr);
    assert(emptyRole.queries == 0);
    ++cases;
    // Database GUID allocation has no bearing on role lookup.
    valid.id = 8000051;
    check({&valid}, &valid);
    std::cout << "{\"passed\":true,\"cases\":" << cases << "}\n";
}
