"""Guard the distributed UDT ABI and recorded-command interpretation."""
import ctypes
import json
from pathlib import Path
import struct
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'tools'))
import extract_movement as movement


class MovementCommandExportTests(unittest.TestCase):
    def test_packed_release_abi_and_independent_serialized_fixture(self):
        self.assertEqual(ctypes.sizeof(movement.PlayerPrefix), 492)
        self.assertEqual(movement.PlayerPrefix.ammo.offset, 376)
        self.assertEqual(movement.PlayerPrefix.generic1.offset, 440)
        self.assertEqual(movement.PlayerPrefix.forwardmove.offset, 480)
        self.assertEqual(movement.PlayerPrefix.rightmove.offset, 484)
        self.assertEqual(movement.PlayerPrefix.upmove.offset, 488)
        # These offsets are fixed by the 16-ammo distributed DLL ABI, not
        # computed from the ctypes descriptor being tested.
        raw = bytearray(492)
        struct.pack_into('<i', raw, 0, 123456)
        struct.pack_into('<i', raw, 436, 91)   # final ammo slot: not a command
        struct.pack_into('<i', raw, 476, 105)  # fov: not a command
        struct.pack_into('<iii', raw, 480, 127, 129, 128)
        ps = movement.PlayerPrefix.from_buffer_copy(raw)
        exported = json.loads(json.dumps(movement.recorded_game_commands(ps)))
        self.assertEqual(ps.ammo[15], 91)
        self.assertEqual(ps.fov, 105)
        self.assertEqual([exported[name] for name in ('commandTime', 'forwardmove', 'rightmove', 'upmove')],
                         [123456, 127, -127, -128])
        self.assertEqual(exported['game_command_raw_u8'], {'forwardmove': 127, 'rightmove': 129, 'upmove': 128})
        self.assertEqual(exported['game_command_source'], 'recorded_protocol91_playerstate_snapshot')
        for name in ('buttons', 'raw_mouse_delta', 'os_keys'):
            self.assertIsNone(exported[name])

    def test_abi_requires_hash_version_protocol_and_runtime_size_together(self):
        good = [movement.UDT_DLL_SHA256, b'1.3.1', 7, 492]
        movement.validate_command_abi(*good)
        # RTCW's later 684-byte layout still says 1.3.1 and must fail closed.
        for index, wrong in ((0, '0' * 64), (1, b'1.3.2'), (2, 6), (3, 684), (3, 0)):
            with self.subTest(index=index, wrong=wrong):
                values = good.copy()
                values[index] = wrong
                with self.assertRaises(RuntimeError):
                    movement.validate_command_abi(*values)
        with patch.dict(movement.COMMAND_OFFSETS, {'forwardmove': 672}):
            with self.assertRaises(RuntimeError):
                movement.validate_command_abi(*good)

    def test_network_bytes_decode_signed_without_inventing_keys_from_motion(self):
        ps = movement.PlayerPrefix()
        ps.velocity[:] = (600, -200, 300)
        ps.viewangles[:] = (10, 170, 0)
        self.assertEqual(movement.recorded_game_commands(ps)['forwardmove'], 0)
        for raw, expected in ((0, 0), (1, 1), (127, 127), (128, -128), (129, -127), (255, -1)):
            with self.subTest(raw=raw):
                ps.forwardmove = raw
                self.assertEqual(movement.recorded_game_commands(ps)['forwardmove'], expected)
        for invalid in (-2147483648, -1, 256, 2147483647):
            with self.subTest(invalid=invalid):
                ps.forwardmove = invalid
                with self.assertRaises(ValueError):
                    movement.recorded_game_commands(ps)

    def test_existing_exports_are_preserved_before_loading_a_dll(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            original = root / 'owner.dm_91'
            original.write_bytes(b'preserved original')
            output = root / 'snapshots.jsonl'
            output.write_bytes(b'old export')
            with self.assertRaises(FileExistsError):
                movement.extract(original, output, root / 'missing.dll')
            self.assertEqual(output.read_bytes(), b'old export')
            self.assertEqual(original.read_bytes(), b'preserved original')

    def test_unpinned_dll_and_other_protocol_never_reach_parser(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            original = root / 'owner.dm_91'
            original.write_bytes(b'preserved original')
            dll = root / 'not_udt.dll'
            dll.write_bytes(b'unverified')
            with patch.object(movement.c, 'CDLL', side_effect=AssertionError('Must not load')):
                with self.assertRaises(RuntimeError):
                    movement.extract(original, root / 'new.jsonl', dll)
                with self.assertRaises(ValueError):
                    movement.extract(root / 'owner.dm_90', root / 'new.jsonl', dll)
            self.assertFalse((root / 'new.jsonl').exists())
            self.assertFalse((root / 'new.jsonl.tmp').exists())


if __name__ == '__main__':
    unittest.main()
