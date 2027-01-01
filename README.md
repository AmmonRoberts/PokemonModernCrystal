# Pokémon Modern Crystal

A quality-of-life focused ROM hack of Pokémon Crystal with built-in randomization options and challenge mode features for increased replayability.

Inspired by [Modern Emerald](https://github.com/resetes12/pokeemerald), this hack aims to enable challenge runs with a nice array of configurable options while keeping the game mostly vanilla.

## Features

### New Game Options Menu
When starting a new game, you can configure options across multiple pages:

**Randomizers**
- **Wild Encounters** - Standard or Randomized
- **Starters** - Standard (Chikorita/Cyndaquil/Totodile) or Randomized
- **Trainer Battles** - Standard or Randomized (preserves levels)
- **Overworld Items** - Standard or Randomized
- **Gift Items** - Standard, Randomized, or Disabled. Randomizes or disables
  eligible NPC gifts, including trainer phone gifts and nonessential TM rewards.
  Randomized gifts use the overworld item pool. Key items, HMs,
  story/field-move items, purchases, and contest prizes remain unchanged.
  NPC dialogue may still name the original item; a full bag causes a reroll
  when the gift is attempted again. The option is also on page 8 of the
  debug menu. Disabled gifts are consumed without giving an item.
- **Berries** - Standard or Randomized
- **Nicknames** - Standard or Randomized
- **Type Matchups** - Standard, Randomized, or Balanced. Charts derive from the
  trainer and secret IDs. Existing randomized charts change after upgrading; editing
  either ID changes the chart after reload.
- **Level-up Moves** - Keep each species' learn levels but roll a new move each
  time a level-up move is generated, including starting moves. Trainer-specified
  moves, special gift moves, and inherited egg moves remain unchanged. Randomized
  starting moves are not guaranteed to include an attacking move.

**Challenge & Convenience Options**
- **TM Mode** - Standard (consumable) or Unlimited use
- **Poison Survival** - Standard (can faint) or Safe (stops at 1 HP with "poison faded" message)
- **RARE CANDY in Shops** - Disabled, or available at free, cheap, or expensive price
- **Experience Multiplier** - Adjust XP gain (0.5×, 1×, 1.5×, 2×)
- **Phone Calls** - Choose ALL calls or EVENTS only; can also be changed on
  page 8 of the debug menu (ALL/EVNT) and saved with the game.
- **Permadeath** - Fainted Pokémon are permanently lost
- **Reset on Party Wipe** - Return to last save when all Pokémon faint

### Quality of Life Improvements
- **Phone options** - Save up to 32 contacts, with eligible callers selected
  evenly. Set PHONE CALLS to EVENTS to silence ordinary contact calls while
  keeping rematch, swarm, gift, and story calls. EVENTS does not change caller
  eligibility or event rolls; sales can still occur without a notification.
- **Always walk at bike speed** - No need to constantly use the bike in towns
- **Shorter Nurse Joy interactions** - Faster Pokémon Center healing
- **Smarter Mom dialogue** - No more phone tutorials if you say you know how to use it
- **Modern shiny odds** - Shiny Pokémon now appear at 1 in 4096 odds (matching Generation VI+) instead of the original 1 in 8192
  - *Note*: Due to Gen II's DV-based gender system, shiny starters have a 50% chance of being female instead of the normal 12.5%
- **Shiny indicator in battle** - A tile in the corner of the screen indicates when you encounter a shiny Pokémon
- **Improved FIGHT menu** - Shows move base power and effectiveness; HIDDEN POWER displays its actual hidden type
- **Expanded STATS screen** - Extra page showing all DVs, Pokérus status, and friendship level
- **HM moves can be overwritten** - No more being locked into HM moves
- **SELECT to reorder party** - Press SELECT in the party menu to quickly move Pokémon
- **Self-trade NPC** - Trade with yourself to evolve trade-evolution Pokémon without a second game
- **Catching tutorial is opt-in** - The "how to catch a Pokémon" tutorial no longer interrupts you; talk to the NPC if you want it
- **All Pokemon have at least one attacking move at level 5** - With standard level-up moves, all starter Pokémon are guaranteed to have at least one attacking move

## Planned Features
The following features are planned for future releases:

- Nuzlocke mode rules enforcement
- Randomized held items
- Randomized cries
- Buy all TMs (possibly expensive)
- No-heal Pokémon Center challenge mode
- Access PC from phone
- Enhanced Pokédex with movesets and learnsets
- Improved MOVE menu


## Building

To set up the repository and build the ROM, see [INSTALL.md](INSTALL.md).

## Automated builds

[GitHub Actions][ci] builds Modern Crystal on Linux when commits are pushed to
any branch and for pull requests. A push to a branch with an open pull request
can trigger both checks. You can also run **Build Modern Crystal** manually
from the Actions tab with **Run workflow** once this workflow is on `master`.
The job builds the ROM, runs headless emulator tests, and checks that the build
did not change tracked files. Select a run and then a job to view its logs.
These checks do not publish a ROM or require repository secrets.

To run the tests locally with Python 3.10 and RGBDS 1.0.1:

```bash
python3 -m pip install -r tests/requirements.txt
make moderncrystal
python3 -m unittest discover -s tests -v
```

Tests use an in-memory ROM and save data; they do not touch your game saves.
They cover selected routines, save/load behavior, and new-game menu input, not
the entire game. Gameplay test failures save screenshots in
`test-results/screenshots/`; GitHub Actions uploads them as an artifact.

## Upstream resources
- [**FAQ**](FAQ.md) (inherited from pokecrystal)
- [**pokecrystal documentation**][docs]
- [**pokecrystal wiki**][wiki] (includes [tutorials][tutorials])
- [**pokecrystal symbols**][symbols]
- [**GB assembly tools**][tools]

The upstream pret community is on [Discord (#pokecrystal)](https://discord.gg/d5dubZ3).

For other pret projects, see [pret.github.io](https://pret.github.io/).

[docs]: https://pret.github.io/pokecrystal/
[wiki]: https://github.com/pret/pokecrystal/wiki
[tutorials]: https://github.com/pret/pokecrystal/wiki/Tutorials
[symbols]: https://github.com/pret/pokecrystal/tree/symbols
[tools]: https://github.com/pret/gb-asm-tools
[ci]: https://github.com/AmmonRoberts/PokemonModernCrystal/actions