import io
import sys
import unittest
from contextlib import contextmanager
from pathlib import Path

from pyboy import PyBoy


ROOT = Path(__file__).resolve().parent.parent
ROM = ROOT / "moderncrystal.gbc"
SYMBOLS = ROOT / "moderncrystal.sym"
SCREENSHOT_DIR = ROOT / "test-results" / "screenshots"
TYPE_IDS = tuple(range(10)) + tuple(range(20, 28))
CHART_SIZE = len(TYPE_IDS) ** 2


class Game:
    def __init__(self, render=False):
        self.symbols = {}
        for line in SYMBOLS.read_text().splitlines():
            parts = line.split()
            if len(parts) == 2 and ":" in parts[0]:
                bank, address = parts[0].split(":")
                self.symbols[parts[1]] = (int(bank, 16), int(address, 16))
        self.pyboy = PyBoy(io.BytesIO(ROM.read_bytes()), window="null", cgb=True,
                           sound_emulated=False)
        self.pyboy.set_emulation_speed(0)
        self.render = render
        self.memory = self.pyboy.memory
        self.registers = self.pyboy.register_file

    def close(self):
        self.pyboy.stop(save=False)

    @contextmanager
    def screenshot_on_failure(self, name):
        try:
            yield
        except Exception:
            try:
                SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
                screenshot = SCREENSHOT_DIR / f"{name}.png"
                self.pyboy.screen.image.save(screenshot)
                print(f"Failure screenshot: {screenshot}", file=sys.stderr)
            except Exception as error:
                print(f"Could not save failure screenshot: {error}", file=sys.stderr)
            raise

    def read(self, name, size=1):
        bank, address = self.symbols[name]
        if address >= 0xE000:
            return bytes(self.memory[address:address + size])
        return bytes(self.memory[bank, address:address + size])

    def write(self, name, data):
        bank, address = self.symbols[name]
        if address >= 0xE000:
            self.memory[address:address + len(data)] = list(data)
        else:
            self.memory[bank, address:address + len(data)] = list(data)

    def watch(self, name):
        hit = []
        bank, address = self.symbols[name]
        self.pyboy.hook_register(bank, address, lambda _: hit.append(True), None)
        return hit

    def wait(self, condition, max_frames, description):
        for _ in range(max_frames):
            if condition():
                return
            self.pyboy.tick(1, self.render, False)
        if condition():
            return
        raise AssertionError(f"Timed out waiting for {description}")

    def press(self, button, frames=8):
        self.pyboy.button_press(button)
        self.pyboy.tick(frames, self.render, False)
        self.pyboy.button_release(button)
        self.pyboy.tick(frames, self.render, False)

    def prepare_routine_calls(self):
        self.memory[0xFF50] = 1
        self.memory[0xFFFF] = 0
        self.memory[0xFF0F] = 0
        # Return into an in-memory ROM0 loop so the hook can detect completion.
        self.memory[0, 0x3FF0:0x3FF3] = [0x00, 0x18, 0xFE]
        self.returned = []
        self.pyboy.hook_register(0, 0x3FF0, lambda _: self.returned.append(True), None)

    def call(self, name):
        bank, address = self.symbols[name]
        self.memory[0xFF70] = 1
        self.memory[0x2000] = bank
        self.write("hROMBank", bytes([bank]))
        self.registers.SP = 0xC0E0
        self.memory[0xC0E0:0xC0E2] = [0xF0, 0x3F]
        self.registers.PC = address
        self.returned.clear()
        self.wait(lambda: self.returned, 20, f"{name} to return")


class RoutineTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.addCleanup(self.game.close)
        self.game.prepare_routine_calls()

    def skip_disabled_gift_notice(self):
        game = self.game
        bank = game.read("wScriptBank")[0]
        position = int.from_bytes(game.read("wScriptPos", 2), "little")
        text_bank, text = game.symbols["GiftItemsDisabledText"]
        self.assertEqual(bytes(game.memory[bank, position:position + 5]),
                         bytes([0x4B, text_bank, text & 0xFF, text >> 8, 0x55]))
        game.write("wScriptPos", (position + 5).to_bytes(2, "little"))

    def test_gift_randomizer_uses_safe_pool_and_preserves_standard_item(self):
        game = self.game
        game.write("wGiftItemRandMode", b"\x00")
        game.write("wScriptVar", b"\x99")  # BERRY
        game.call("RandomizeGiftItem")
        self.assertEqual(game.read("wScriptVar"), b"\x99")

        game.write("wGiftItemRandMode", b"\x02")
        game.call("RandomizeGiftItem")
        self.assertEqual(game.read("wScriptVar"), b"\x00")

        bank, start = game.symbols["RandomizableItems"]
        end_bank, end = game.symbols["RandomizeGiftItem"]
        self.assertEqual(bank, end_bank)
        pool = bytes(game.memory[bank, start:end])
        self.assertEqual(len(pool), 176)
        attr_bank, attrs = game.symbols["ItemAttributes"]
        for item in pool:
            with self.subTest(item=item):
                self.assertGreater(item, 0)
                self.assertLess(item, 0xF8)  # HM range
                self.assertNotEqual(game.memory[attr_bank, attrs + (item - 1) * 7 + 5], 2)
        game.write("wGiftItemRandMode", b"\x01")
        results = set()
        for _ in range(100):
            game.write("wScriptVar", b"\x99")
            game.call("RandomizeGiftItem")
            results.add(game.read("wScriptVar")[0])
        self.assertTrue(results <= set(pool))
        self.assertFalse(results & {0xAE, 0xB4})  # HEADBUTT and ROCK SMASH
        self.assertGreater(len(results), 1)

        for field_tm in (0xAE, 0xB4):
            game.memory[bank, start:end] = [field_tm, 0x12] * 88
            for _ in range(20):
                game.call("RandomizeGiftItem")
                self.assertEqual(game.read("wScriptVar"), b"\x12")

    def test_gift_script_gives_selected_item_and_preserves_bag_full_result(self):
        game = self.game
        bank, start = game.symbols["Route30BerryHousePokefanMScript"]
        _, end = game.symbols["Route30BerryHousePokefanMScript.GotBerry"]
        rand_bank, rand_addr = game.symbols["RandomizeGiftItem"]
        pattern = bytes([0x15, 0x99, 0x0E, rand_bank, rand_addr & 0xFF,
                         rand_addr >> 8, 0x08])
        script = bytes(game.memory[bank, start:end])
        offset = script.index(pattern)
        event = int.from_bytes(bytes(game.memory[bank, end - 2:end]), "little")
        event_bank, events = game.symbols["wEventFlags"]
        pool_bank, pool_addr = game.symbols["RandomizableItems"]
        game.memory[pool_bank, pool_addr:pool_addr + 176] = [0x12] * 176
        for mode, full, expected_item, expected_result in (
                (0, False, 0x99, 1), (1, False, 0x12, 1),
                (1, True, 0x12, 0), (2, False, 0x77, 1),
                (2, True, 0x77, 1)):
            with self.subTest(mode=mode, full=full):
                game.write("wGiftItemRandMode", bytes([mode]))
                game.write("wScriptBank", bytes([bank]))
                game.write("wScriptPos", (start + offset).to_bytes(2, "little"))
                game.write("wScriptStackSize", b"\x00")
                contents = bytes([40] + [9, 1] * 40 + [0xFF]) if full else b"\x00\xff"
                game.write("wNumItems", contents)
                game.write("wCurItem", b"\x77")
                game.memory[event_bank, events + event // 8] = 0
                for _ in range(3):
                    game.call("RunScriptCommand")
                if mode == 2:
                    self.skip_disabled_gift_notice()
                game.call("RunScriptCommand")
                self.assertEqual(game.read("wCurItem"), bytes([expected_item]))
                self.assertEqual(game.read("wScriptVar"), bytes([expected_result]))
                if mode == 2:
                    self.assertEqual(game.read("wNumItems", len(contents)), contents)
                elif not full:
                    self.assertEqual(game.read("wNumItems", 4),
                                     bytes([1, expected_item, 1, 0xFF]))
                if mode != 2:
                    # Resume after the normal received-item dialogue subscript.
                    game.call("ExitScriptSubroutine")
                    game.call("RunScriptCommand")  # skip disabled branch
                game.call("RunScriptCommand")  # caller's bag-full check
                if expected_result:
                    game.call("RunScriptCommand")  # setevent
                self.assertEqual(bool(game.memory[event_bank, events + event // 8]
                                      & (1 << (event % 8))), bool(expected_result))

    def test_disabled_phone_gift_clears_pending_flag(self):
        game = self.game
        bank, start = game.symbols["TrainerBugCatcherWade1.Berry"]
        game.write("wGiftItemRandMode", b"\x02")
        game.write("wScriptBank", bytes([bank]))
        game.write("wScriptPos", start.to_bytes(2, "little"))
        game.write("wNumItems", b"\x00\xff")
        game.write("wDailyPhoneItemFlags", b"\x04")
        for _ in range(3):
            game.call("RunScriptCommand")
        self.skip_disabled_gift_notice()
        for _ in range(4):
            game.call("RunScriptCommand")
        self.assertEqual(game.read("wDailyPhoneItemFlags")[0] & 0x04, 0)
        self.assertEqual(game.read("wNumItems", 2), b"\x00\xff")

    def test_clair_gifts_display_the_selected_item(self):
        game = self.game
        pool_bank, pool_addr = game.symbols["RandomizableItems"]
        game.memory[pool_bank, pool_addr:pool_addr + 176] = [0x12] * 176
        rand_bank, rand_addr = game.symbols["RandomizeGiftItem"]
        call = bytes([0x0E, rand_bank, rand_addr & 0xFF, rand_addr >> 8, 0x08])
        for label, end_label, resume_label in (
                ("BlackthornGymClairScript.AlreadyGotBadge",
                 "BlackthornGymClairScript.BagFull", "BlackthornGymClairScript.GotTM24"),
                ("DragonsDenB1F_ClairScene", "DragonsDenB1F_ClairScene.BagFull",
                 "DragonsDenB1F_ClairScene.FinishClair")):
            with self.subTest(script=label):
                bank, start = game.symbols[label]
                _, end = game.symbols[end_label]
                script = bytes(game.memory[bank, start:end])
                offset = script.index(call) - 2
                self.assertEqual(script[offset], 0x15)  # setval
                game.write("wGiftItemRandMode", b"\x01")
                game.write("wScriptBank", bytes([bank]))
                game.write("wScriptPos", (start + offset).to_bytes(2, "little"))
                game.write("wNumItems", b"\x00\xff")
                for _ in range(7):
                    game.call("RunScriptCommand")
                self.assertEqual(game.read("wCurItem"), b"\x12")
                self.assertEqual(game.read("wStringBuffer3", 7),
                                 bytes([0x8F, 0x8E, 0x93, 0x88, 0x8E, 0x8D, 0x50]))
                full_bag = bytes([40] + [9, 1] * 40 + [0xFF])
                game.write("wScriptBank", bytes([bank]))
                game.write("wScriptPos", (start + offset).to_bytes(2, "little"))
                game.write("wNumItems", full_bag)
                game.write("wEventFlags", b"\x00\x00")
                for _ in range(5):
                    game.call("RunScriptCommand")
                self.assertEqual(game.read("wScriptPos", 2), end.to_bytes(2, "little"))
                self.assertEqual(game.read("wEventFlags", 2)[1] & 0x80, 0)
                for contents in (b"\x00\xff", full_bag):
                    game.write("wGiftItemRandMode", b"\x02")
                    game.write("wScriptBank", bytes([bank]))
                    game.write("wScriptPos", (start + offset).to_bytes(2, "little"))
                    game.write("wCurItem", b"\x77")
                    game.write("wNumItems", contents)
                    game.write("wEventFlags", b"\x00\x00")
                    for _ in range(3):
                        game.call("RunScriptCommand")
                    disabled = game.symbols[label.split(".")[0] + ".GiftDisabled"][1]
                    self.assertEqual(game.read("wScriptPos", 2),
                                     disabled.to_bytes(2, "little"))
                    self.skip_disabled_gift_notice()
                    game.call("RunScriptCommand")  # setevent
                    self.assertEqual(game.read("wScriptPos", 2),
                                     (disabled + 8).to_bytes(2, "little"))
                    self.assertEqual(game.read("wCurItem"), b"\x77")
                    self.assertEqual(game.read("wNumItems", len(contents)), contents)
                    self.assertEqual(game.read("wEventFlags", 2)[1] & 0x80, 0x80)
                    if label == "DragonsDenB1F_ClairScene":
                        self.assertEqual(game.memory[bank, disabled + 8], 0x49)  # closetext
                        game.write("wScriptPos", (disabled + 9).to_bytes(2, "little"))
                    game.call("RunScriptCommand")
                    resume = game.symbols[resume_label][1]
                    self.assertEqual(game.read("wScriptPos", 2), resume.to_bytes(2, "little"))

    def test_battle_lookup_uses_all_324_type_chart_entries(self):
        game = self.game
        values = (0, 5, 10, 20)
        chart = bytes(values[(i + (i >= 256)) % len(values)] for i in range(CHART_SIZE))
        game.write("wTypeMatchupTable", chart)

        for row, attack in enumerate(TYPE_IDS):
            for col, defense in enumerate(TYPE_IDS):
                expected = chart[row * len(TYPE_IDS) + col]
                for routine in ("BattleCommand_Stab.RandoApply",
                                "CheckTypeMatchup.RandoCheckApply"):
                    with self.subTest(routine=routine, attack=attack, defense=defense):
                        game.write("wTypeMatchup", b"\x0a")
                        game.write("wTypeModifier", b"\x00")
                        game.write("wAttackMissed", b"\x00")
                        game.write("wCurDamage", b"\x00\x64")
                        if routine.startswith("BattleCommand"):
                            game.registers.B, game.registers.D = attack, defense
                            result = "wTypeModifier"
                        else:
                            game.registers.D, game.registers.B = attack, defense
                            result = "wTypeMatchup"
                        game.call(routine)
                        self.assertEqual(game.read(result)[0], expected)
                        if routine.startswith("BattleCommand"):
                            self.assertEqual(game.read("wAttackMissed")[0], expected == 0)
                            damage = int.from_bytes(game.read("wCurDamage", 2), "big")
                            self.assertEqual(damage, expected * 10 if expected else 100)

    def test_generated_balanced_chart_is_repeatable_and_caps_immunities(self):
        game = self.game
        game.write("wPlayerID", b"\x67\x45")
        game.write("wSecretID", b"\xcd\xab")
        game.write("wRandoFlags", b"\x30")
        game.call("GenerateTypeMatchupTable")
        chart = game.read("wTypeMatchupTable", CHART_SIZE)
        game.call("GenerateTypeMatchupTable")
        self.assertEqual(game.read("wTypeMatchupTable", CHART_SIZE), chart)
        self.assertTrue(set(chart) <= {0, 5, 10, 20})
        self.assertTrue(all(chart[i:i + 18].count(0) <= 2
                            for i in range(0, CHART_SIZE, 18)))
        self.assertNotEqual(chart, bytes([10] * CHART_SIZE))


class SaveLoadTests(unittest.TestCase):
    def test_gift_item_option_save_and_legacy_load(self):
        game = Game()
        self.addCleanup(game.close)
        game.prepare_routine_calls()
        for mode in (0, 1, 2):
            with self.subTest(mode=mode):
                game.write("wGiftItemRandMode", bytes([mode]))
                game.call("SaveTMLearnRandMode")
                game.write("wGiftItemRandMode", bytes([(mode + 1) % 3]))
                game.call("_LoadData")
                self.assertEqual(game.read("wGiftItemRandMode"), bytes([mode]))
        game.registers.A = 1
        game.call("OpenSRAM")
        game.write("sGiftItemRandMode", b"\x03")
        game.call("CloseSRAM")
        game.call("_LoadData")
        self.assertEqual(game.read("wGiftItemRandMode"), b"\x00")
        game.registers.A = 1
        game.call("OpenSRAM")
        game.write("sGiftItemRandSignature", b"\x00\x00\x00\x00")
        game.call("CloseSRAM")
        game.call("_LoadData")
        self.assertEqual(game.read("wGiftItemRandMode"), b"\x00")

    def test_options_and_generated_chart_survive_save_and_load(self):
        game = Game()
        self.addCleanup(game.close)
        game.prepare_routine_calls()
        game.write("wPlayerID", b"\x67\x45")
        game.write("wSecretID", b"\xcd\xab")
        game.write("wRandoFlags", b"\x30")
        game.write("wHMMode", b"\x02")
        game.call("GenerateTypeMatchupTable")
        expected = game.read("wTypeMatchupTable", CHART_SIZE)
        game.call("SaveCrystalData")
        game.call("SavePlayerData")
        game.write("wPlayerID", b"\x00\x00")
        game.write("wSecretID", b"\x00\x00")
        game.write("wRandoFlags", b"\x00")
        game.write("wHMMode", b"\x00")
        game.write("wTypeMatchupTable", bytes([0xCC] * CHART_SIZE))
        game.call("LoadPlayerData")
        game.call("_LoadData")
        self.assertEqual(game.read("wPlayerID", 2), b"\x67\x45")
        self.assertEqual(game.read("wSecretID", 2), b"\xcd\xab")
        self.assertEqual(game.read("wRandoFlags")[0] & 0x30, 0x30)
        self.assertEqual(game.read("wHMMode"), b"\x02")
        self.assertEqual(game.read("wTypeMatchupTable", CHART_SIZE), expected)


class PhoneTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.addCleanup(self.game.close)
        self.game.prepare_routine_calls()

    def test_old_phone_list_is_migrated_and_new_contacts_survive_both_saves(self):
        game = self.game
        original = bytes(range(1, 11))
        game.write("wLuckyNumberShowFlag", b"\x5a")
        for save, load in (("SavePlayerData", "LoadPlayerData"),
                           ("SaveBackupPlayerData", "LoadBackupPlayerData")):
            with self.subTest(load=load):
                game.write("wPhoneListFormat", bytes(4))
                game.write("wPhoneList", original + bytes([0xCC] * 21) + b"PL")
                game.call(save)
                game.call(load)
                self.assertEqual(game.read("wPhoneList", 33), original + bytes(23))
                self.assertEqual(game.read("wLuckyNumberShowFlag"), b"\x5a")
                game.write("wPhoneList", bytes(range(1, 33)) + b"\x00")
                game.call("EnsurePhoneListFormat")
                self.assertEqual(game.read("wPhoneList", 33), bytes(range(1, 33)) + b"\x00")
                game.call(save)
                game.write("wPhoneList", bytes(33))
                game.call(load)
                self.assertEqual(game.read("wPhoneList", 33), bytes(range(1, 33)) + b"\x00")
                self.assertEqual(game.read("wLuckyNumberShowFlag"), b"\x5a")

    def test_add_and_delete_contacts_at_expanded_capacity(self):
        game = self.game
        game.write("wPhoneList", bytes(33))
        contacts = [1, 3, 4, 5, 6, 7] + list(range(11, 25)) + list(range(26, 38))
        for contact in contacts:
            game.registers.C = contact
            game.call("AddPhoneNumber")
            self.assertEqual(game.registers.F & 0x10, 0, contact)
        self.assertEqual(game.read("wPhoneList", 33), bytes(contacts) + b"\x00")
        game.registers.C = 38
        game.call("AddPhoneNumber")
        self.assertNotEqual(game.registers.F & 0x10, 0)
        game.write("wPokegearPhoneScrollPosition", b"\x00")
        game.write("wPokegearPhoneCursorPosition", b"\x02")
        game.call("PokegearPhone_DeletePhoneNumber")
        self.assertEqual(game.read("wPhoneList", 33),
                         bytes(contacts[:2] + contacts[3:]) + b"\x00\x00")

    def test_expanded_caller_list_includes_contacts_after_the_original_ten(self):
        game = self.game
        trainers = [5, 6, 7] + list(range(11, 25)) + list(range(26, 37))
        callers = trainers + [37]
        game.write("wPhoneList", bytes([1, 3, 4] + callers + [0]))
        game.write("wQuietPhoneCall", b"\x5a")
        for option in (0, 2):
            with self.subTest(option=option):
                game.write("wOptions2", bytes([option]))
                game.call("GetAvailableCallers")
                count = game.read("wNumAvailableCallers")[0]
                self.assertEqual(count, len(callers))
                self.assertEqual(game.read("wAvailableCallers", count), bytes(callers))
                self.assertEqual(game.read("wQuietPhoneCall"), b"\x5a")

    def test_caller_selection_is_even_and_rejects_out_of_range_samples(self):
        game = self.game
        _, random_address = game.symbols["Random"]
        _, random_byte_address = game.symbols["hRandomAdd"]
        game.memory[0, random_address:random_address + 6] = [
            0xF0, random_byte_address & 0xFF, 0x3C,
            0xE0, random_byte_address & 0xFF, 0xC9,
        ]
        game.write("wNumAvailableCallers", b"\x00")
        game.call("ChooseRandomCaller")
        self.assertEqual(game.registers.F & 0x10, 0)

        for count in (1, 3, 20, 29, 32):
            with self.subTest(count=count):
                game.write("wNumAvailableCallers", bytes([count]))
                game.write("wAvailableCallers", bytes(range(1, count + 1)))
                frequencies = [0] * count
                limit = 256 - 256 % count
                for sample in range(limit):
                    game.write("hRandomAdd", bytes([(sample - 1) & 0xFF]))
                    game.call("ChooseRandomCaller")
                    self.assertNotEqual(game.registers.F & 0x10, 0)
                    self.assertIn(game.registers.A, range(1, count + 1))
                    frequencies[game.registers.A - 1] += 1
                self.assertEqual(frequencies, [limit // count] * count)

        game.write("wNumAvailableCallers", b"\x14")
        game.write("hRandomAdd", b"\xef")
        random_calls = game.watch("Random")
        game.call("ChooseRandomCaller")
        self.assertEqual(len(random_calls), 17)
        self.assertEqual(game.registers.A, 1)
        game.write("hRandomAdd", b"\xff")
        game.call("ChooseRandomCaller")
        self.assertEqual(game.registers.A, 1)

    def test_quiet_text_is_aborted_only_during_unannounced_calls(self):
        game = self.game
        for state in (0, 2):
            game.write("wQuietPhoneCall", bytes([state]))
            game.write("wScriptBank", b"\x23")
            game.write("wScriptPos", b"\x34\x56")
            game.write("wScriptStackSize", b"\x03")
            game.call("SkipQuietPhoneText")
            self.assertEqual(game.registers.F & 0x10, 0)
            self.assertEqual(game.read("wScriptBank"), b"\x23")
            self.assertEqual(game.read("wScriptPos", 2), b"\x34\x56")
            self.assertEqual(game.read("wScriptStackSize"), b"\x03")
        game.write("wQuietPhoneCall", b"\x01")
        game.call("SkipQuietPhoneText")
        bank, address = game.symbols["Script_QuietPhoneCallEnd"]
        self.assertNotEqual(game.registers.F & 0x10, 0)
        self.assertEqual(game.read("wScriptBank"), bytes([bank]))
        self.assertEqual(game.read("wScriptPos", 2), address.to_bytes(2, "little"))
        self.assertEqual(game.read("wScriptStackSize"), b"\x00")

    def start_quiet_call(self, caller, contact):
        game = self.game
        bank, address = game.symbols[caller]
        game.write("wCallerContact", bytes(9) + bytes([bank]) + address.to_bytes(2, "little"))
        game.write("wCurCaller", bytes([contact]))
        game.write("wQuietPhoneCall", b"\x01")
        game.write("wScriptMode", b"\x01")
        game.write("wScriptStackSize", b"\x00")
        bank, address = game.symbols["Script_QuietPhoneCall"]
        game.write("wScriptBank", bytes([bank]))
        game.write("wScriptPos", address.to_bytes(2, "little"))

    def test_quiet_chatter_finishes_without_ringing(self):
        game = self.game
        self.start_quiet_call("BuenaPhoneCallerScript", 37)
        game.write("wTimeCyclesSinceLastCall", b"\x03")
        ringing = game.watch("RingTwice_StartCall")
        game.call("ScriptEvents")
        self.assertFalse(ringing)
        self.assertEqual(game.read("wQuietPhoneCall"), b"\x00")
        self.assertEqual(game.read("wTimeCyclesSinceLastCall"), b"\x00")
        self.assertEqual(game.read("wReceiveCallDelay_MinsRemaining"), b"\x14")

    def test_gift_calls_ring_and_show_the_message(self):
        for caller, contact, flag, text in (
            ("GinaPhoneCallerScript", 21, 8, "GinaFoundItemText"),
            ("WadePhoneCallerScript", 16, 4, "WadeFoundItemText"),
        ):
            for quiet in (True, False):
                with self.subTest(caller=caller, quiet=quiet):
                    game = Game()
                    self.addCleanup(game.close)
                    game.prepare_routine_calls()
                    self.game = game
                    self.start_quiet_call(caller, contact)
                    if not quiet:
                        game.write("wQuietPhoneCall", b"\x00")
                        bank, address = game.symbols["Script_ReceivePhoneCall"]
                        game.write("wScriptBank", bytes([bank]))
                        game.write("wScriptPos", address.to_bytes(2, "little"))
                    game.write("wDailyRematchFlags", bytes(4))
                    game.write("wDailyPhoneTimeOfDayFlags", bytes(4))
                    game.write("wDailyPhoneItemFlags", bytes(4))
                    bank, address = game.symbols["Script_random.finish"]
                    game.pyboy.hook_register(
                        bank, address, lambda _: setattr(game.registers, "A", 0), None)
                    game.memory[0, 0x3FEF] = 0xC9
                    for name in ("ReanchorMap", "Script_promptbutton",
                                 "Script_waitbutton", "Script_closetext", "HangUp"):
                        bank, address = game.symbols[name]
                        game.pyboy.hook_register(
                            bank, address, lambda _: setattr(game.registers, "PC", 0x3FEF),
                            None)
                    events = []
                    bank, address = game.symbols["RingTwice_StartCall"]
                    game.pyboy.hook_register(
                        bank, address,
                        lambda _: (events.append(("ring",)),
                                   setattr(game.registers, "PC", 0x3FEF)), None)
                    bank, address = game.symbols["MapTextbox"]
                    game.pyboy.hook_register(
                        bank, address,
                        lambda _: (events.append(
                            ("text", game.registers.B, game.registers.HL)),
                            setattr(game.registers, "PC", 0x3FEF)), None)
                    game.call("ScriptEvents")
                    gift_text = ("text", *game.symbols[text])
                    self.assertEqual(events.count(("ring",)), 1)
                    self.assertIn(gift_text, events)
                    self.assertLess(events.index(("ring",)), events.index(gift_text))
                    self.assertNotEqual(game.read("wDailyPhoneItemFlags")[0] & flag, 0)
                    self.assertEqual(game.read("wQuietPhoneCall"), b"\x00")

    def test_rare_wild_report_is_silent_only_during_unannounced_calls(self):
        game = self.game
        game.write("wCurCaller", b"\x1b")  # Chad, Route 38
        game.write("wTimeOfDay", b"\x00")
        game.write("wPokedexSeen", bytes(32))
        _, random_address = game.symbols["Random"]
        game.memory[0, random_address:random_address + 3] = [0x3E, 1, 0xC9]
        game.memory[0, 0x3FEF] = 0xC9
        printed = []
        bank, address = game.symbols["PrintText"]
        game.pyboy.hook_register(
            bank, address,
            lambda _: (printed.append(game.read("wQuietPhoneCall")[0]),
                       setattr(game.registers, "PC", 0x3FEF)), None)
        for state in (0, 1, 2):
            with self.subTest(state=state):
                game.write("wQuietPhoneCall", bytes([state]))
                game.write("wScriptVar", b"\xff")
                game.call("RandomUnseenWildMon")
                self.assertEqual(game.read("wScriptVar"), b"\x00")
        self.assertEqual(printed, [0, 2])

    def test_quiet_rare_wild_call_finishes_without_text_or_ringing(self):
        game = self.game
        self.start_quiet_call("Phone_CheckIfUnseenRare_Male", 27)
        game.write("wTimeOfDay", b"\x00")
        game.write("wPokedexSeen", bytes(32))
        _, random_address = game.symbols["Random"]
        game.memory[0, random_address:random_address + 3] = [0x3E, 1, 0xC9]
        game.memory[0, 0x3FEF] = 0xC9
        printed = []
        bank, address = game.symbols["PrintText"]
        game.pyboy.hook_register(
            bank, address,
            lambda _: (printed.append(True), setattr(game.registers, "PC", 0x3FEF)),
            None)
        ringing = game.watch("RingTwice_StartCall")
        game.call("ScriptEvents")
        self.assertFalse(printed)
        self.assertFalse(ringing)
        self.assertEqual(game.read("wQuietPhoneCall"), b"\x00")

    def test_phone_option_survives_primary_and_backup_options_saves(self):
        game = self.game
        game.write("wOptions2", b"\x01")
        game.call("DebugRoomMenu_PhoneCalls")
        self.assertEqual(game.read("wOptions2"), b"\x03")
        game.call("ValidateSave")
        game.call("ValidateBackupSave")
        game.call("SaveOptions")
        game.call("SaveBackupOptions")
        for load in ("CheckPrimarySaveFile", "CheckBackupSaveFile"):
            with self.subTest(load=load):
                game.write("wOptions2", b"\x00")
                game.call(load)
                self.assertEqual(game.read("wOptions2"), b"\x03")

    def test_quiet_rematch_still_rings(self):
        game = self.game
        self.start_quiet_call("JoeyPhoneCallerScript", 15)
        game.write("wDailyRematchFlags", bytes(4))
        game.write("wDailyPhoneTimeOfDayFlags", bytes(4))
        bank, address = game.symbols["Script_random.finish"]
        game.pyboy.hook_register(bank, address, lambda _: setattr(game.registers, "A", 0), None)
        game.memory[0, 0x3FEF] = 0xC9
        bank, address = game.symbols["ReanchorMap"]
        game.pyboy.hook_register(
            bank, address, lambda _: setattr(game.registers, "PC", 0x3FEF), None)
        ringing = game.watch("RingTwice_StartCall")
        bank, address = game.symbols["ScriptEvents"]
        game.memory[0xFF70] = 1
        game.memory[0x2000] = bank
        game.write("hROMBank", bytes([bank]))
        game.registers.SP = 0xC0E0
        game.memory[0xC0E0:0xC0E2] = [0xF0, 0x3F]
        game.registers.PC = address
        game.wait(lambda: ringing, 100, "rematch call to ring")
        self.assertEqual(game.read("wQuietPhoneCall"), b"\x02")
        self.assertNotEqual(game.read("wDailyRematchFlags")[0] & 0x40, 0)

    def test_quiet_swarm_calls_still_ring(self):
        for caller, contact, flag, mask in (
            ("AnthonyPhoneCallerScript", 19, "wSwarmFlags", 4),
            ("ArniePhoneCallerScript", 23, "wSwarmFlags", 8),
            ("RalphPhoneCallerScript", 17, "wDailyFlags1", 4),
        ):
            with self.subTest(caller=caller):
                game = Game()
                try:
                    game.prepare_routine_calls()
                    self.game = game
                    self.start_quiet_call(caller, contact)
                    # Skip Arnie's rematch roll so the first roll tests his swarm.
                    game.write("wDailyRematchFlags", b"\x00\x20\x00\x00")
                    game.write("wSwarmFlags", b"\x00")
                    game.write("wDailyFlags1", b"\x00")
                    bank, address = game.symbols["Script_random.finish"]
                    game.pyboy.hook_register(
                        bank, address, lambda _: setattr(game.registers, "A", 0), None)
                    game.memory[0, 0x3FEF] = 0xC9
                    bank, address = game.symbols["ReanchorMap"]
                    game.pyboy.hook_register(
                        bank, address, lambda _: setattr(game.registers, "PC", 0x3FEF), None)
                    ringing = game.watch("RingTwice_StartCall")
                    bank, address = game.symbols["ScriptEvents"]
                    game.memory[0xFF70] = 1
                    game.memory[0x2000] = bank
                    game.write("hROMBank", bytes([bank]))
                    game.registers.SP = 0xC0E0
                    game.memory[0xC0E0:0xC0E2] = [0xF0, 0x3F]
                    game.registers.PC = address
                    game.wait(lambda: ringing, 100, f"{caller} swarm to ring")
                    self.assertNotEqual(game.read(flag)[0] & mask, 0)
                finally:
                    game.close()


class GameplayTests(unittest.TestCase):
    def enter_new_game_options(self, game, previous_options):
        title = game.watch("TitleScreenMain")
        menu = game.watch("MainMenuJoypadLoop")
        options = game.watch("_NewGameOptions.joypad_loop")
        game.wait(lambda: title, 5000, "title screen")
        game.press("start")
        game.wait(lambda: menu, 600, "main menu")
        game.pyboy.tick(60, game.render, False)
        game.write("wOptions2", bytes([previous_options]))
        game.press("a")
        game.wait(lambda: options, 1200, "new-game options")
        return menu

    def test_disabled_gift_notice_is_shown_before_progression(self):
        for label in ("Route30BerryHousePokefanMScript",
                      "BlackthornGymClairScript.GiftDisabled",
                      "DragonsDenB1F_ClairScene.GiftDisabled"):
            with self.subTest(script=label):
                game = Game(render=True)
                try:
                    title = game.watch("TitleScreenMain")
                    game.wait(lambda: title, 5000, "title screen")
                    bank, start = game.symbols[label]
                    if label == "Route30BerryHousePokefanMScript":
                        _, end = game.symbols[label + ".GotBerry"]
                        rand_bank, rand_addr = game.symbols["RandomizeGiftItem"]
                        pattern = bytes([0x15, 0x99, 0x0E, rand_bank, rand_addr & 0xFF,
                                         rand_addr >> 8, 0x08])
                        start += bytes(game.memory[bank, start:end]).index(pattern)
                        event = int.from_bytes(bytes(game.memory[bank, end - 2:end]), "little")
                    else:
                        event = 15  # EVENT_GOT_TM24_DRAGONBREATH
                    game.write("wEventFlags", bytes(16))
                    game.write("wNumItems", b"\x00\xff")
                    game.write("wGiftItemRandMode", b"\x02")
                    game.write("wScriptBank", bytes([bank]))
                    game.write("wScriptPos", start.to_bytes(2, "little"))
                    game.write("wScriptStackSize", b"\x00")
                    game.write("wScriptMode", b"\x01")
                    game.write("wQuietPhoneCall", b"\x00")
                    notice = game.watch("Script_promptbutton")
                    code_bank, address = game.symbols["ScriptEvents"]
                    game.memory[0xFF70] = 1
                    game.memory[0x2000] = code_bank
                    game.write("hROMBank", bytes([code_bank]))
                    game.registers.SP = 0xC0E0
                    game.memory[0xC0E0:0xC0E2] = [0xF0, 0x3F]
                    game.memory[0, 0x3FF0:0x3FF2] = [0x18, 0xFE]
                    game.memory[0, 0x3FE8:0x3FEC] = [0xFB, 0xC3, address & 0xFF,
                                                     address >> 8]
                    game.registers.PC = 0x3FE8
                    game.wait(lambda: notice, 1800, "disabled gift message")
                    tilemap = game.read("wTilemap", 20 * 18)
                    self.assertIn(bytes([0x86, 0xA8, 0xA5, 0xB3, 0x7F, 0xA8, 0xB3,
                                         0xA4, 0xAC, 0xB2, 0x7F, 0xA0, 0xB1, 0xA4]),
                                  tilemap)
                    self.assertIn(bytes([0xA3, 0xA8, 0xB2, 0xA0, 0xA1, 0xAB, 0xA4,
                                         0xA3, 0xE8]), tilemap)
                    self.assertEqual(game.read("wEventFlags", 16)[event // 8]
                                     & (1 << (event % 8)), 0)
                    game.press("a")
                    game.wait(lambda: game.read("wEventFlags", 16)[event // 8]
                              & (1 << (event % 8)), 600, "gift event progression")
                    self.assertEqual(game.read("wNumItems", 2), b"\x00\xff")
                finally:
                    game.close()

    def test_new_game_menu_toggles_wild_randomization(self):
        game = Game(render=True)
        self.addCleanup(game.close)
        with game.screenshot_on_failure(self.id()):
            title = game.watch("TitleScreenMain")
            menu = game.watch("MainMenuJoypadLoop")
            options = game.watch("_NewGameOptions.joypad_loop")
            game.wait(lambda: title, 5000, "title screen")
            game.press("start")
            game.wait(lambda: menu, 600, "main menu")
            game.pyboy.tick(60, game.render, False)
            game.press("a")
            game.wait(lambda: options, 1200, "new-game options")
            self.assertEqual(game.read("wRandoFlags")[0] & 1, 0)
            game.press("right")
            game.wait(lambda: game.read("wRandoFlags")[0] & 1, 120,
                      "wild encounter randomization to turn on")
            game.press("right")
            game.wait(lambda: not game.read("wRandoFlags")[0] & 1, 120,
                      "wild encounter randomization to turn off")

    def test_new_game_gift_items_option_and_description(self):
        game = Game(render=True)
        self.addCleanup(game.close)
        with game.screenshot_on_failure(self.id()):
            self.enter_new_game_options(game, 0)
            for _ in range(4):
                game.press("down")
            game.press("right")
            self.assertEqual(game.read("wRandoFlags")[0] & 0x40, 0x40)
            game.press("left")
            self.assertEqual(game.read("wRandoFlags")[0] & 0x40, 0)
            for page in (1, 2):
                game.press("start")
                game.wait(lambda: game.read("wNewGameOptionsPage")[0] == page,
                          120, f"new-game page {page + 1}")
                game.pyboy.tick(30, game.render, False)
            self.assertEqual(game.read("wGiftItemRandMode"), b"\x00")
            game.press("down")
            self.assertEqual(game.read("wJumptableIndex"), b"\x01")
            game.press("right")
            self.assertEqual(game.read("wGiftItemRandMode"), b"\x01")
            game.press("right")
            self.assertEqual(game.read("wGiftItemRandMode"), b"\x02")
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[6 * 20 + 8:6 * 20 + 16],
                             bytes([0x83, 0x88, 0x92, 0x80, 0x81, 0x8B, 0x84, 0x83]))
            game.press("right")
            self.assertEqual(game.read("wGiftItemRandMode"), b"\x00")
            game.press("left")
            self.assertEqual(game.read("wGiftItemRandMode"), b"\x02")
            description = game.watch("ShowNewGameOptionDescription.wait_input")
            game.press("a")
            game.wait(lambda: description, 120, "gift item description")
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[14 * 20 + 1:14 * 20 + 15],
                             bytes([0xAD, 0xAE, 0xAD, 0xE3, 0xB2, 0xB3, 0xAE,
                                    0xB1, 0xB8, 0x7F, 0xA6, 0xA8, 0xA5, 0xB3]))
            self.assertEqual(tilemap[15 * 20 + 1:15 * 20 + 7],
                             bytes([0xA8, 0xB3, 0xA4, 0xAC, 0xB2, 0xE8]))
            game.press("b")
            game.wait(lambda: game.read("wJumptableIndex") == b"\x01", 120,
                      "gift item cursor restored")
            game.press("left")
            self.assertEqual(game.read("wGiftItemRandMode"), b"\x01")

    def test_new_game_phone_option_and_description(self):
        game = Game(render=True)
        self.addCleanup(game.close)
        with game.screenshot_on_failure(self.id()):
            self.enter_new_game_options(game, 3)
            self.assertEqual(game.read("wOptions2"), b"\x01")
            for page in range(1, 4):
                game.press("start")
                game.wait(lambda: game.read("wNewGameOptionsPage")[0] == page,
                          120, f"new-game page {page + 1}")
                game.pyboy.tick(30, game.render, False)
            game.pyboy.button_press("right")
            game.press("start")
            game.pyboy.button_release("right")
            game.wait(lambda: game.read("wNewGameOptionsPage") == b"\x04", 120,
                      "new-game page 5")
            game.pyboy.tick(30, game.render, False)
            self.assertEqual(game.read("wOptions2"), b"\x01")
            vendor = game.read("wModFlags")
            game.press("right")
            self.assertEqual(game.read("wModFlags")[0] ^ vendor[0], 0x20)
            game.press("left")
            self.assertEqual(game.read("wModFlags"), vendor)
            for _ in range(4):
                game.press("down")
            self.assertEqual(game.read("wJumptableIndex"), b"\x04")
            game.press("right")
            self.assertEqual(game.read("wOptions2"), b"\x03")
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[12 * 20 + 8:12 * 20 + 14],
                             bytes([0x84, 0x95, 0x84, 0x8D, 0x93, 0x92]))
            game.press("left")
            self.assertEqual(game.read("wOptions2"), b"\x01")
            game.press("right")
            description = game.watch("ShowNewGameOptionDescription.wait_input")
            game.press("a")
            game.wait(lambda: description, 120, "phone option description")
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[12 * 20 + 1:12 * 20 + 7],
                             bytes([0x84, 0x95, 0x84, 0x8D, 0x93, 0x92]))
            self.assertEqual(tilemap[13 * 20 + 9:13 * 20 + 14],
                             bytes([0xA6, 0xA8, 0xA5, 0xB3, 0xB2]))
            game.press("b")
            game.wait(lambda: game.read("wJumptableIndex") == b"\x04", 120,
                      "phone option cursor restored")
            game.pyboy.tick(30, game.render, False)
            self.assertEqual(game.read("wOptions2"), b"\x03")
            game.press("down")
            self.assertEqual(game.read("wJumptableIndex"), b"\x05")
            game.press("a")
            game.wait(lambda: game.read("wNewGameOptionsPage") == b"\x05", 120,
                      "continue to page 6")
            game.pyboy.tick(30, game.render, False)
            gender = game.watch("InitGender")
            game.press("start")
            game.pyboy.tick(30, game.render, False)
            game.press("start")
            game.wait(lambda: gender, 300, "gender selection")
            self.assertEqual(game.read("wOptions2"), b"\x03")

    def test_cancelling_new_game_restores_phone_option(self):
        for previous in (1, 3):
            with self.subTest(previous=previous):
                game = Game(render=True)
                self.addCleanup(game.close)
                with game.screenshot_on_failure(self.id()):
                    menu = self.enter_new_game_options(game, previous)
                    self.assertEqual(game.read("wOptions2"), b"\x01")
                    for page in range(1, 5):
                        game.press("start")
                        game.wait(lambda: game.read("wNewGameOptionsPage")[0] == page,
                                  120, f"new-game page {page + 1}")
                        game.pyboy.tick(30, game.render, False)
                    for _ in range(4):
                        game.press("down")
                    if previous == 1:
                        game.press("right")
                    self.assertEqual(game.read("wOptions2")[0], previous ^ 2)
                    for page in reversed(range(4)):
                        game.press("b")
                        game.wait(lambda: game.read("wNewGameOptionsPage")[0] == page,
                                  120, f"back to new-game page {page + 1}")
                        game.pyboy.tick(30, game.render, False)
                    menu.clear()
                    game.press("b")
                    game.wait(lambda: menu, 600, "return to main menu")
                    self.assertEqual(game.read("wOptions2"), bytes([previous]))

    def test_regular_options_keep_frame_and_cancel(self):
        game = Game(render=True)
        self.addCleanup(game.close)
        with game.screenshot_on_failure(self.id()):
            title = game.watch("TitleScreenMain")
            menu = game.watch("MainMenuJoypadLoop")
            options = game.watch("_Option.joypad_loop")
            game.wait(lambda: title, 5000, "title screen")
            game.press("start")
            game.wait(lambda: menu, 600, "main menu")
            game.pyboy.tick(60, game.render, False)
            game.press("down")
            game.press("a")
            game.wait(lambda: options, 1200, "options menu")
            game.write("wOptions2", b"\x03")
            for _ in range(6):
                game.press("down")
            self.assertEqual(game.read("wJumptableIndex")[0], 6)
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[14 * 20 + 1], 0xED)
            frame = game.read("wTextboxFrame")
            game.press("right")
            self.assertNotEqual(game.read("wTextboxFrame"), frame)
            game.press("down")
            self.assertEqual(game.read("wJumptableIndex")[0], 7)
            self.assertEqual(game.read("wTilemap", 20 * 18)[16 * 20 + 1], 0xED)
            game.press("a")
            self.assertEqual(game.read("wOptions2"), b"\x03")

    def test_debug_phone_toggle_and_page_navigation(self):
        game = Game(render=True)
        self.addCleanup(game.close)
        with game.screenshot_on_failure(self.id()):
            title = game.watch("TitleScreenMain")
            game.wait(lambda: title, 5000, "title screen")
            game.write("wOptions2", b"\x01")
            game.write("hJoyDown", b"\x0c")
            bank, address = game.symbols["_DebugRoom"]
            game.memory[0x2000] = bank
            game.write("hROMBank", bytes([bank]))
            game.registers.SP = 0xC0E0
            game.memory[0xC0E0:0xC0E2] = [0xF0, 0x3F]
            # The frame boundary may interrupt an ISR; restore interrupts before entry.
            game.memory[0, 0x3FE8:0x3FEC] = [0xFB, 0xC3, address & 0xFF, address >> 8]
            game.registers.PC = 0x3FE8
            debug = game.watch("_DebugRoom.wait")
            game.wait(lambda: debug, 600, "debug menu")
            game.press("left")
            game.wait(lambda: game.read("hDebugRoomMenuPage") == b"\x07", 120,
                      "last debug page")
            game.pyboy.tick(30, game.render, False)
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[1 * 20 + 17:1 * 20 + 20],
                             bytes([0x80, 0x8B, 0x8B]))
            game.press("a")
            game.wait(lambda: game.read("wOptions2") == b"\x03", 120,
                      "debug phone events mode")
            game.pyboy.tick(30, game.render, False)
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[1 * 20 + 16:1 * 20 + 20],
                             bytes([0x84, 0x95, 0x8D, 0x93]))
            game.press("a")
            game.wait(lambda: game.read("wOptions2") == b"\x01", 120,
                      "debug phone all mode")
            game.pyboy.tick(30, game.render, False)
            game.write("wGiftItemRandMode", b"\x00")
            game.press("down")
            game.press("a")
            game.wait(lambda: game.read("wGiftItemRandMode") == b"\x01", 120,
                      "debug gift item randomization")
            game.pyboy.tick(30, game.render, False)
            game.press("a")
            game.wait(lambda: game.read("wGiftItemRandMode") == b"\x02", 120,
                      "debug gift items disabled")
            game.pyboy.tick(30, game.render, False)
            tilemap = game.read("wTilemap", 20 * 18)
            self.assertEqual(tilemap[3 * 20 + 16:3 * 20 + 20],
                             bytes([0x7F, 0x8E, 0x85, 0x85]))
            game.press("a")
            game.wait(lambda: game.read("wGiftItemRandMode") == b"\x00", 120,
                      "debug gift items standard")
            game.pyboy.tick(30, game.render, False)
            game.press("down")
            game.press("a")
            game.wait(lambda: game.read("hDebugRoomMenuPage") == b"\x00", 120,
                      "next debug page wraps to first")


if __name__ == "__main__":
    unittest.main()