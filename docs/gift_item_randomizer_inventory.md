# Gift item randomizer inventory

This describes the current implementation, not a proposed design. Each entry
identifies an **original reward and its source**; the same item may be
randomized at one source and unchanged at another. When GIFT ITEMS is STANDARD,
all of these sources retain their original rewards.
In DISABLED mode, the randomized sources listed below display "Gift items are
disabled." and give no item; their scripts continue as though the gift was
handled, so one-time gifts are consumed. Unchanged sources remain available.

Randomized gifts draw from the [overworld item pool](../data/items/randomizable_items.asm),
except that the [gift picker](../engine/events/gift_item_randomizer.asm) rejects
TM Headbutt and TM Rock Smash. The original Headbutt and Rock Smash NPC gifts
also remain unchanged. This was a precaution for field-move availability, not
a finding that either is necessary for progression. Both TMs can still appear
as randomized overworld items.

NPC dialogue may describe the original reward. If the bag is full, trying a
randomized gift again rolls a new item. Sources below link to their scripts;
multiple script branches for the same reward are grouped together.

## Randomized gifts

### Gym and NPC rewards

| Original reward | Source |
|---|---|
| TM Mud-Slap | [Falkner, Violet Gym](../maps/VioletGym.asm) |
| TM Fury Cutter | [Bugsy, Azalea Gym](../maps/AzaleaGym.asm) |
| TM Attract | [Whitney, Goldenrod Gym](../maps/GoldenrodGym.asm) |
| TM Shadow Ball | [Morty, Ecruteak Gym](../maps/EcruteakGym.asm) |
| TM DynamicPunch | [Chuck, Cianwood Gym](../maps/CianwoodGym.asm) |
| TM Iron Tail | [Jasmine, Olivine Gym](../maps/OlivineGym.asm) |
| TM Icy Wind | [Pryce, Mahogany Gym](../maps/MahoganyGym.asm) |
| TM DragonBreath | [Clair, Dragon's Den](../maps/DragonsDenB1F.asm) and [Blackthorn Gym](../maps/BlackthornGym1F.asm) |
| TM Giga Drain | [Erika, Celadon Gym](../maps/CeladonGym.asm) |
| TM Toxic | [Janine, Fuchsia Gym](../maps/FuchsiaGym.asm) |
| Everstone | [Professor Elm](../maps/ElmsLab.asm) after showing him the hatched egg |
| Lure Ball | [Kurt](../maps/KurtsHouse.asm) after Slowpoke Well |
| Mystic Water | [Cherrygrove City](../maps/CherrygroveCity.asm) NPC |
| Berry | [Route 30 Berry House](../maps/Route30BerryHouse.asm) NPC |
| Miracle Seed | [Route 32](../maps/Route32.asm) NPC |
| TM Roar | [Route 32](../maps/Route32.asm) NPC |
| TM Sweet Scent | [Route 34/Ilex Forest gate](../maps/Route34IlexForestGate.asm) NPC |
| Charcoal | [Charcoal Kiln](../maps/CharcoalKiln.asm) apprentice |
| Quick Claw | [National Park](../maps/NationalPark.asm) NPC |
| TM Return or TM Frustration | [Goldenrod department store 5F](../maps/GoldenrodDeptStore5F.asm) Sunday receptionist |
| TM Hidden Power | [Lake of Rage house](../maps/LakeOfRageHiddenPowerHouse.asm) NPC |
| Elixer | [Lake of Rage Magikarp house](../maps/LakeOfRageMagikarpHouse.asm) size reward |
| TM Snore | [Route 39 Farmhouse](../maps/Route39Farmhouse.asm) after healing Miltank |
| King's Rock | [Slowpoke Well B2F](../maps/SlowpokeWellB2F.asm) NPC |
| Blackglasses | [Dark Cave, Blackthorn entrance](../maps/DarkCaveBlackthornEntrance.asm) NPC |
| Metal Coat | [S.S. Aqua captain's cabin](../maps/FastShipCabins_SE_SSE_CaptainsCabin.asm) grandfather; both branches |
| Rare Candy | [Pokemon Fan Club](../maps/PokemonFanClub.asm) chairman |
| Cleanse Tag | [Route 5 house](../maps/Route5CleanseTagHouse.asm) NPC |
| Nugget | [Route 2 house](../maps/Route2NuggetHouse.asm) NPC |
| Upgrade | [Silph Co.](../maps/SilphCo1F.asm) NPC |
| TM Psychic | [Mr. Psychic's house](../maps/MrPsychicsHouse.asm) |
| TM Curse | [Celadon Mansion roof house](../maps/CeladonMansionRoofHouse.asm) NPC at night |
| TM Dream Eater | [Viridian City](../maps/ViridianCity.asm) NPC |
| TM Sandstorm | [Route 27 house](../maps/Route27SandstormHouse.asm) NPC |
| TM Steel Wing | [Route 28 house](../maps/Route28SteelWingHouse.asm) NPC |
| TM Zap Cannon | [Power Plant](../maps/PowerPlant.asm) manager after the Machine Part |
| TM Sunny Day | [Radio Tower 3F](../maps/RadioTower3F.asm) NPC |
| Pink Bow | [Radio Tower 4F](../maps/RadioTower4F.asm) Mary |
| HP Up | [Vermilion City](../maps/VermilionCity.asm) badge-count NPC |
| Everstone, Leaf Stone, Water Stone, Fire Stone, Thunderstone | [Bill's grandfather](../maps/BillsHouse.asm), one reward per Pokemon shown |
| Nugget | [Nugget Bridge, Route 25](../maps/Route25.asm) |
| TM Sludge Bomb | [Route 43 gate](../maps/Route43Gate.asm) officer |

### Quest and weekday rewards

| Original reward | Source |
|---|---|
| TM Nightmare | [Route 31](../maps/Route31.asm) mail delivery; party and mailbox branches |
| HP Up | [Goldenrod/Route 35 gate](../maps/Route35GoldenrodGate.asm), mail delivery reward |
| Pink Bow | [Tuscany, Route 29](../maps/Route29.asm) |
| Poison Barb | [Frieda, Route 32](../maps/Route32.asm) |
| Soft Sand | [Kate, Route 34](../maps/Route34.asm), after the trainer battle |
| Hard Stone | [Arthur, Route 36](../maps/Route36.asm) |
| Magnet | [Sunny, Route 37](../maps/Route37.asm) |
| Sharp Beak | [Monica, Route 40](../maps/Route40.asm) |
| Black Belt | [Wesley, Lake of Rage](../maps/LakeOfRage.asm) |
| Spell Tag | [Santos, Blackthorn City](../maps/BlackthornCity.asm) |

### Trainer phone and rematch gifts

| Original reward | Source |
|---|---|
| HP Up | [Joey, Route 30](../maps/Route30.asm) |
| Berry, Psncureberry, Przcureberry, Bitter Berry | [Wade, Route 31](../maps/Route31.asm) |
| Leaf Stone | [Gina, Route 34](../maps/Route34.asm) |
| Fire Stone | [Alan, Route 36](../maps/Route36.asm) |
| Thunderstone | [Dana, Route 38](../maps/Route38.asm) |
| Nugget | [Beverly, National Park](../maps/NationalPark.asm); [Derek, Route 39](../maps/Route39.asm) |
| Protein | [Huey, Olivine Lighthouse 2F](../maps/OlivineLighthouse2F.asm) |
| Water Stone | [Tully, Route 42](../maps/Route42.asm) |
| Pink Bow | [Tiffany, Route 43](../maps/Route43.asm) |
| Carbos | [Vance, Route 44](../maps/Route44.asm) |
| Ultra Ball, Great Ball, Poke Ball | [Wilton, Route 44](../maps/Route44.asm) |
| PP Up | [Kenji, Route 45](../maps/Route45.asm) |
| Iron | [Parry, Route 45](../maps/Route45.asm) |
| Calcium | [Erin, Route 46](../maps/Route46.asm) |
| Star Piece | [Jose, Route 27](../maps/Route27.asm) |

## Not randomized

These are not all progression requirements. The reasons below distinguish
deliberate protection from sources that simply were not hooked up to this
randomizer.

### Key, story, and utility items

These original gifts use ordinary item commands, not the gift randomizer.
They remain fixed to preserve their story, event, or utility roles.

| Item | Source and reason |
|---|---|
| Town Map | [Cherrygrove guide](../maps/CherrygroveCity.asm): key utility item. |
| Mystery Egg | [Mr. Pokemon](../maps/MrPokemonsHouse.asm): story delivery. |
| S.S. Ticket | [Professor Elm](../maps/ElmsLab.asm): story travel item. |
| Bicycle | [Goldenrod Bike Shop](../maps/GoldenrodBikeShop.asm): key utility item. |
| SquirtBottle | [Route 36](../maps/Route36.asm): Sudowoodo story interaction. |
| SecretPotion | [Cianwood Pharmacy](../maps/CianwoodPharmacy.asm): Jasmine's Ampharos quest. |
| Red Scale | [Lake of Rage](../maps/LakeOfRage.asm): story/Exp. Share exchange. |
| Itemfinder | [Ecruteak house](../maps/EcruteakItemfinderHouse.asm): key utility item. |
| Old Rod, Good Rod, Super Rod | [Route 32 Pokemon Center](../maps/Route32Pokecenter1F.asm), [Olivine](../maps/OlivineGoodRodHouse.asm), [Route 12](../maps/Route12SuperRodHouse.asm): key fishing tools. |
| Card Key, Basement Key | [Goldenrod Underground Warehouse](../maps/GoldenrodUndergroundWarehouse.asm), [Radio Tower 5F](../maps/RadioTower5F.asm): Rocket story keys. |
| Clear Bell, Rainbow Wing, Silver Wing | [Radio Tower 5F](../maps/RadioTower5F.asm), [Tin Tower 1F](../maps/TinTower1F.asm), [Pewter City](../maps/PewterCity.asm): legendary-event items. |
| Lost Item, Pass | [Pokemon Fan Club](../maps/PokemonFanClub.asm), [Copycat](../maps/CopycatsHouse2F.asm): Copycat quest and train access. |
| Blue Card | [Radio Tower 2F](../maps/RadioTower2F.asm): Buena's Password reward system. |
| GS Ball | [Goldenrod Pokemon Center](../maps/GoldenrodPokecenter1F.asm) and [Azalea Town](../maps/AzaleaTown.asm): Celebi event. |
| Exp. Share | [Mr. Pokemon](../maps/MrPokemonsHouse.asm): fixed Red Scale exchange; retained as a utility reward rather than hooked into gift randomization. |

### HMs and field TMs

| Item | Source and reason |
|---|---|
| HM Cut, Fly, Surf, Strength, Flash, Whirlpool | [Ilex Forest](../maps/IlexForest.asm), [Cianwood City](../maps/CianwoodCity.asm), [Dance Theater](../maps/DanceTheater.asm), [Olivine Cafe](../maps/OlivineCafe.asm), [Sprout Tower](../maps/SproutTower3F.asm), [Team Rocket Base](../maps/TeamRocketBaseB2F.asm): HMs were protected from randomization. Waterfall is an overworld item ball, not an NPC gift. |
| TM Headbutt, TM Rock Smash | [Ilex Forest](../maps/IlexForest.asm), [Route 36](../maps/Route36.asm): original NPC gifts kept fixed as a field-move precaution. |

### Other fixed rewards and transactions

| Item(s) | Source and reason |
|---|---|
| Master Ball | [Professor Elm](../maps/ElmsLab.asm): original scripted reward left unchanged; this is not a key item. |
| Potion, five Poke Balls | [Elm's aide](../maps/ElmsLab.asm): early-game scripted supplies left unchanged. |
| Revive | [Goldenrod Pokemon Center](../maps/GoldenrodPokecenter1F.asm): Eon Mail exchange; left fixed rather than changing the transaction and its full-bag handling. |
| Level, Lure, Moon, Friend, Fast, Heavy, Love Balls | [Kurt's crafted balls](../maps/KurtsHouse.asm): returned in quantities based on the submitted Apricorns; crafting is not hooked to gift randomization. His initial Lure Ball gift **is** randomized. |
| Sun Stone, Everstone, Gold Berry, Berry | [Bug-Catching Contest](../engine/events/std_scripts.asm) prizes, including [later collection](../maps/Route36NationalParkGate.asm): prize and retry scripts were left fixed. |
| Master Ball, Exp. Share, PP Up | [Lucky Number Show](../maps/RadioTower1F.asm): fixed lottery prizes. |
| HP Up, Protein, Iron, Carbos, Calcium | [Battle Tower](../engine/events/battle_tower/battle_tower.asm): its own random stat-item reward, given in batches of five, not the gift randomizer. |
| Super Potion, Antidote, Poke Ball, Escape Rope, Great Ball, Leaf Stone, Fire Stone, Thunderstone, Water Stone, Sun Stone, Moon Stone, Repel, Hyper Potion | [Mom's purchases](../data/items/mom_phone.asm): bought with saved money and placed in the PC via a separate system; not gift-randomizer hooks. |
| Mystery Gift items | [Mystery Gift delivery](../engine/events/specials.asm): delivers the stored externally received item rather than replacing it. |
| Ultra Ball, Full Restore, Nugget, Rare Candy, Protein, Iron, Carbos, Calcium, HP Up | [Buena's prize counter](../engine/events/buena.asm): point purchases, not gift-randomizer hooks; see the [prize list](../data/items/buena_prizes.asm). |
| Fresh Water, Soda Pop, Lemonade; Moomoo Milk; RageCandyBar | Department-store vending machines, [Moomoo Farm](../maps/Route39Farmhouse.asm), and [Mahogany Town](../maps/MahoganyTown.asm): purchases, not gifts. |
| TM Thunder, Blizzard, Fire Blast, Double Team, Psychic, Hyper Beam | [Goldenrod](../maps/GoldenrodGameCorner.asm) and [Celadon](../maps/CeladonGameCornerPrizeRoom.asm) Game Corners: coin purchases, not gifts. |
| Leftovers; Dragon Fang | [Celadon Cafe](../maps/CeladonCafe.asm) trash and [Dragon's Den](../maps/DragonsDenB1F.asm) ground item: pickups, not NPC gifts. |

Item balls, hidden items, and fruit trees use their respective overworld or
berry randomizers instead. Pokemon, eggs, decorations, and held items are outside
the gift **item** option.
