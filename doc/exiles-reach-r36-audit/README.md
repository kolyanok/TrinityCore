# Exile's Reach: Pit and Harpy follow-up

This audit accompanies TrinityCore PRs #32185 and #32194. Exact code commits, candidate hashes and check scopes are recorded in `validation.json`.

## Pit changes

The Horde camp conversation now resolves each actual, unique original spawn in the intended phase instead of assuming the proposed allocation was inserted. A spawn in another phase does not block the intended stage. Ambiguous roles and occupied allocations do not bind an unrelated creature.

A process-local receipt distinguishes pending, playing and finished camp returns. Logout, map exit or death interrupts the presentation and invalidates old callbacks. Login, stage entry and the existing resurrection/zone-update path can reconstruct a pending return near the arrival stage, after teleport acknowledgement and quest completion. Recovery does not teleport the player or grant objective credit. Successful returns do not replay on later logins in the same process. Reward and abandonment retire the receipt.

## Harpy changes

Owned ritual, departure, return and encounter speech explicitly uses native personal delivery. A whisper target alone does not restrict normal SAY delivery; the personal path retains the localized text, emote and sound builder while selecting the owner as recipient.

Failed approach conversation creation or start remains retryable. An interrupted completed rescue can reconstruct its private return presentation from the native objective near Harpy Roost. Completed process-local receipts prevent ordinary later login replays. Offline attempts release the controller; connected presentation retries remain bounded. A stale return from a rapid off-map abandon/reaccept cannot seal the receipt of a new attempt. Mid-combat recovery still restarts the encounter rather than persisting a wave.

The early SQL block that bypassed caster, spawn and callback guards has been removed. The guarded `9999_99_99_40_world.sql` callback migration is authoritative throughout the full update sequence; existing SmartAI actions and template spell lists are preserved by that migration.

## Hrun ability evidence

Seven raw capture hashes and 68 selected packet payloads were checked against the existing index and redecoded with wowquest 0.9.0. Payload hashes, offsets, timing and selected identities match. `hrun-evidence.json` contains packet references and relative timings; raw captures and local filesystem paths are not published.

Retail build 71263 observations establish Spirit Bolt 319294 (five STARTs from five Hrun identities, reported cast time 1500 ms), Drain Spirit 319310 (two START/GO pairs, player aura duration 5000 ms), and Last Sacrifice 322352 (reported cast time 4500 ms). Sacrifice begins 391 ms after one Drain GO and 256 ms after another Bolt START, so the existing lethal transition must supersede regular casts.

Supporting native DB2 metadata comes from runtime build 70961, not an exact 71263 table snapshot. It identifies Drain as a five-second channel with periodic leech, Bolt as a 1500 ms non-channel cast and Sacrifice as a 4500 ms non-channel cast. Selected rows, table hashes and schema information are in `native-metadata.json`.

The observations do not recover a universal initial timer, repeat interval, health threshold or target-selection rule. The implementation therefore uses one successful native Bolt and Drain per engagement, nominal delays of 3 and 9 seconds, current-victim targeting, casting-state checks and a short retry after failed casts. These are explicit implementation policies. Regular events are cancelled and the active cast/channel is interrupted before Sacrifice. Direct Bolt/Drain observations have Alliance quest context; applying the abilities to the shared Hrun entry for Horde is an explicit extrapolation.

## Validation and limits

- Both exact updated PR zone files pass isolated no-PCH syntax checks with their own changed headers over 3183 hash-verified pinned base source/dependency blobs.
- Both exact zone files also compile and link into separate worldserver binaries using the cached integrated builder core. This is additional link coverage, not a fresh standalone build of every file in each PR.
- Pit: 18 actual-body regression cases under ASan/UBSan. Harpy: 11 actual-code cases, 60 checks, native EventMap and three compiled regression mutations. World, spawn, player and delivery boundaries are modeled.
- Native MySQL: full Pit `00 -> 41` across eight fixtures and full Harpy `00 -> 40` across seven fixtures, each sequence applied twice. Fixtures cover alternate and occupied spawn GUIDs, phases, ambiguity, configured casters, existing SmartAI actions, foreign bindings, spawn overrides, linked callbacks and occupied IDs. All disposable schemas were removed; production tables were read only. These use current native schemas and bounded stage data, not pristine TDB.
- Original SQL reproduces the alternate-GUID Pit binding defect and the Harpy configured-caster conversion defect. The original Harpy sequence also changes checksums on reapplication in the default fixture.

No fresh client playthrough was performed. Presentation receipts are not persisted across server restarts: an unrewarded completed quest near the relevant stage may replay its cosmetic return once after a restart. Quest progress and reward state remain native. No runtime server deployment or production SQL change is included in this PR update.
