# Exile's Reach contribution evidence

Prepared on 2026-12-03 for TrinityCore master `2ce3ec2216f642850f1aa6c9a7a93c99f07666e9` and TDB 1210.26091 plus 104 subsequent master world updates.

This branch contains sanitized Retail observations, the packet codec review harness, source hashes, SQL and independent build/database results. Actual changes live in three separate PR branches; SQL-only fixes are supplied as issues per TrinityCore contribution rules.

- [Quest-item codec evidence and harness](pr-01-quest-item-usability/validation/README.md)
- [Resizer observations](pr-02-resizer/evidence.json)
- [Giant Boar observations](pr-03-boar-lifecycle/evidence.json)
- [Latest local gameplay confirmation and scope](latest-gameplay.json)
- [Russian locale text and packet references](issue-01-ruru-locales/evidence.json)
- [Vehicle boarding SQL verification](issue-02-vehicle-boarding/verification.json)
- [Repair SQL verification](issue-03-repair-service/verification.json)
- [Treasure spawn SQL verification](issue-04-quilboar-treasure/verification.json)
- [Remaining loot/XP observations and unresolved rules](research/loot-and-xp.md)
- [Prior art comparison](prior-art.md)

Captured protocol structures have synthetic replacement GUIDs. No raw captures, player names, original GUID identities, authentication data, character saves, database dumps, local client patches or server credentials are included. Frequencies are not presented as Retail loot probabilities. Multi-item codec behavior has synthetic coverage only. Each SQL target was checked on an isolated updated pristine database.

Intermediate artifact names/hashes in evidence files refer to preparation records; SHA256SUMS lists the files actually published in this branch. Cached Linux aarch64 worldserver compilation/linking is distinguished from a fresh toolchain build and from gameplay of the broader local version.
