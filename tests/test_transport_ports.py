"""Exercise the migrated room aliases without a server or minqlx runtime."""
import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch


PLUGINS = Path(__file__).resolve().parents[1] / "server/minqlx-plugins"
sys.path.insert(0, str(PLUGINS))
from psyz_transport_ports import is_training_port


def load_plugin(name, runtime):
    spec = importlib.util.spec_from_file_location("transport_test_" + name, PLUGINS / (name + ".py"))
    module = importlib.util.module_from_spec(spec)
    with patch.dict(sys.modules, {"minqlx": runtime}):
        spec.loader.exec_module(module)
    return module


class TransportPortsTests(unittest.TestCase):
    def test_training_partition_excludes_lab_public_and_unknown_ports(self):
        for port in (0, 27960, 27961, 27962, 28029, 28030, 28031, 28032, 28033, 28103, 65535):
            for value in (port, str(port)):
                with self.subTest(port=value):
                    self.assertEqual(is_training_port(value), port in (27961, 28031, 28032))
        for value in (None, "", "28031x", " 28031"):
            self.assertFalse(is_training_port(value))

    def test_presence_adds_only_in_training_rooms(self):
        commands = []

        class Plugin:
            port = "27961"
            game = types.SimpleNamespace(map="bloodrun")
            def add_hook(self, *args): pass
            def add_command(self, *args): pass
            def get_cvar(self, key): return self.port
            def players(self): return []

        runtime = types.SimpleNamespace(
            Plugin=Plugin, delay=lambda _: lambda function: function,
            console_command=commands.append, set_configstring=lambda *args: None,
            log_exception=lambda: self.fail("Presence raised unexpectedly"))
        presence = load_plugin("psyz_presence", runtime)
        for port in (27960, 27961, 27962, 28030, 28031, 28032, 28033):
            with self.subTest(port=port):
                Plugin.port = str(port)
                commands.clear()
                presence.psyz_presence()
                self.assertEqual(commands, ["addbot Psyz0r 5 free 0 Psyz0r_bot"]
                                 if is_training_port(port) else [])

    def chat_plugin(self, port):
        class Plugin:
            def add_hook(self, *args, **kwargs): pass
            def add_command(self, *args, **kwargs): pass
            def get_cvar(self, key): return self.values.get(key)
            def players(self): return self.people

        runtime = types.SimpleNamespace(
            Plugin=Plugin, RET_STOP_ALL=1, delay=lambda _: lambda function: function,
            log_exception=lambda: self.fail("Chat raised unexpectedly"))
        chat = load_plugin("psyz_chat", runtime)
        plugin = chat.psyz_chat()
        human = types.SimpleNamespace(name="Human", clean_name="Human", steam_id=7656119, score=20)
        kicked = []
        bot = types.SimpleNamespace(name="Psyz0r", clean_name="Psyz0r",
                                    steam_id=0x0140000100000000, score=0, kick=kicked.append)
        plugin.people = [human, bot]
        plugin.values = {"net_port": str(port), "qlx_psyzForfeitEnabled": "1", "bot_minplayers": "0"}
        plugin.game = types.SimpleNamespace(state="in_progress")
        plugin.say = lambda *args, **kwargs: None
        plugin.forfeit_selected = True
        return plugin, kicked

    def test_forfeit_keeps_role_partition_and_once_only_latch(self):
        for port in (27960, 27961, 27962, 28030, 28031, 28032, 28033):
            with self.subTest(port=port):
                plugin, kicked = self.chat_plugin(port)
                with contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(plugin.maybe_forfeit(1000), is_training_port(port))
                    self.assertFalse(plugin.maybe_forfeit(1001))
                self.assertEqual(kicked, ["Psyz0r forfeit"] if is_training_port(port) else [])

    def test_aliases_do_not_bypass_forfeit_opt_in_autofill_or_match_phase(self):
        for port in (28031, 28032):
            for key, value in (("qlx_psyzForfeitEnabled", "0"), ("bot_minplayers", "1"), ("state", "warmup")):
                with self.subTest(port=port, key=key):
                    plugin, kicked = self.chat_plugin(port)
                    if key == "state":
                        plugin.game.state = value
                    else:
                        plugin.values[key] = value
                    self.assertFalse(plugin.maybe_forfeit(1000))
                    self.assertEqual(kicked, [])


if __name__ == "__main__":
    unittest.main()
