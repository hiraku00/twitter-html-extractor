import os
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

import config
from src.positions import load_positions, save_positions


class TestPositions(unittest.TestCase):
    def test_missing_then_saved_with_zero_and_negative(self):
        positions = {'search_box': {'x': 0, 'y': -5}, 'extension_button': {'x': -100, 'y': 0}}
        with tempfile.TemporaryDirectory() as directory:
            with patch.object(config, 'POSITION_CONFIG_PATH', os.path.join(directory, 'positions.json')):
                self.assertIsNone(load_positions())
                save_positions(positions)
                self.assertEqual(load_positions(), positions)


if __name__ == '__main__':
    unittest.main()
