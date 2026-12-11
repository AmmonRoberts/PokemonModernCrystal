# TM Learnset Randomizer

When enabled, each Pokémon's TM and move tutor compatibility is derived from the save's
trainer and secret IDs, except that original Rock Smash learners are always retained. Those
IDs are generated at new game and saved with the game, so compatibility stays the same
across mode toggles and save reloads.

## Settings

| Where | Option | Values |
|-------|--------|--------|
| New-game options, page 2 (RANDOMIZERS 2/6) | TM LEARN | STANDARD / RANDOMIZED |
| Debug room, page 7 | TM LEARN RAND | STD / RAND |

Both controls set `wTMLearnRandMode` (`TM_LEARN_RAND_STANDARD` / `TM_LEARN_RAND_RANDOMIZED`).

## Rules

- **STANDARD (default):** TM and tutor compatibility come from the species base data.
- **RANDOMIZED:** the 66 TMs are split into 6 groups by index (`TM index mod 6`). Each
  species is assigned one group from the key and learns all 11 TMs in that group. Every
  other TM is also learnable with a 1-in-8 chance. Every Pokémon therefore learns at
  least 11 TMs (about 18 on average, plus any retained Rock Smash compatibility).
- The three tutor moves (Flamethrower, Thunderbolt, and Ice Beam) use the same group
  and extra-chance rules, using their indices after the HM entries. There is no
  guaranteed minimum number of tutor moves per Pokémon.
- HMs always use the base data. Headbutt is randomized. Rock Smash retains all
  original learners and may gain randomized learners; these TM rules also affect
  learnable field-move checks.
- TM and tutor move inheritance in breeding uses the same compatibility rules.

## Key

The key is `wPlayerID ^ wSecretID`, two 16-bit values that `_ResetWRAM` generates at new game
(called from `NewGame`). Because the key comes from the save itself, the learnset is fixed for
the life of that save, and existing saves from earlier versions get their own learnset as soon
as the mode is enabled. Upgrading from a version that did not randomize tutors changes tutor
compatibility when RANDOMIZED is on; existing randomized TM compatibility is unchanged.

The debug room's GB ID SET item rewrites the trainer ID, so it changes the learnset after the
next reload.

## Implementation

- `engine/items/tm_learn_rand.asm`: `TMLearnRandCanLearn` (group and extra-TM rule) and
  `TMLearnRandHash`, which mixes the key, species, and salt with 16-bit multiplies.
- `engine/items/tmhm2.asm`: `CanLearnTMHMMove` routes TM and tutor indices to the
  randomizer when the mode is on, retaining original Rock Smash learners. HMs keep
  the base-data path.
- `constants/randomizer_constants.asm`: mode values, `TM_LEARN_RAND_GROUPS` (must divide
  `NUM_TMS`, asserted in the source), and `TM_LEARN_RAND_EXTRA_MASK`.
- Storage: `wTMLearnRandMode` lives in WRAM bank 0 (`ram/wram.asm`). Normal saves and
  `_SaveData` write it to SRAM along with a format signature; `_LoadData` restores it.
  The SRAM fields are appended to the Battle Tower section to preserve existing offsets.
- Old saves without the signature load in STANDARD mode, even if the unused mode byte
  contains 1. Invalid mode values also load as STANDARD. A coincidental match with the
  four-byte signature in an old save is possible, though unlikely.
- The mode and signature are outside the primary and backup checksums and share one copy.
  Backup recovery therefore cannot restore an earlier mode after an interrupted save.
