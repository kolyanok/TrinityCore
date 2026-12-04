# Pit equipment damage before Repair Yourself

PR: https://github.com/TrinityCore/TrinityCore/pull/32185
Source commit: `0f2a246167c0581799bee8e19687d61a97607e93`. Source SHA256: `17add68514ab1ed90ab6f142fada7c8ec9e46ca39cea0333516d7cbc36535ab3`.

Both factions self-cast292656 Destroy Items(DNT) when Hrun is first credited: after phase/scene updates, before the credit notification and the druid create. The ride escape scene starts7–10seconds later. DB2 defines seven DURABILITY_DAMAGE_PCT effects: chest100%, selected other slots90%. Seventeen observed item transitions across three recordings match the native calculation.

The shared quest callback casts292656 only on the first0-to-positive boss-objective transition for the active, unrewarded faction quest on map2175. The native objective counter supplies attempt persistence; no global flag, timer, direct durability mutation or login/repair-accept cast is introduced. Native durability protection and modifier auras continue to apply through the spell effect.

The exact Retail server dispatcher is not known. The callback is the implementation choice matching the captured event order. A fresh in-game playthrough of this addition has not been observed. Full worldserver link, no-PCH compilation with warnings treated as errors, repository codestyle and35bounded actual-callback/native-storage cases pass. SQL is unchanged. Group dispatch/world movement boundaries in the fixture are modeled.

`python3 verify.py` checks the captured damage arithmetic and selected evidence metadata. `c++ -std=c++20 -Wall -Wextra -Werror test.cpp -o /tmp/pit-durability-fixture && /tmp/pit-durability-fixture` runs the frozen extracted callback fixture. No raw captures, player identifiers, credentials, machine paths or client resources are included.
