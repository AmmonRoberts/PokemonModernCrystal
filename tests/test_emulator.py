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
        self.registers.SP = 0xCFF0
        self.memory[0xCFF0:0xCFF2] = [0xF0, 0x3F]
        self.registers.PC = address
        self.returned.clear()
        self.wait(lambda: self.returned, 20, f"{name} to return")


class RoutineTests(unittest.TestCase):
    def setUp(self):
        self.game = Game()
        self.addCleanup(self.game.close)
        self.game.prepare_routine_calls()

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


class GameplayTests(unittest.TestCase):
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


if __name__ == "__main__":
    unittest.main()