import importlib.util
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('benchmark', Path(__file__).with_name('pi-face-test.py'))
benchmark = importlib.util.module_from_spec(spec)
spec.loader.exec_module(benchmark)


class MetricsTest(unittest.TestCase):
    def test_empty_is_not_a_pass(self):
        self.assertEqual(benchmark.stats([]), {'frames': 0})

    def test_sustained_fps_accounts_for_stalls(self):
        result = benchmark.stats([10] * 9 + [110])
        self.assertEqual(result['fps'], 50)
        self.assertEqual(result['measured_seconds'], .2)
        self.assertEqual(result['p95_frame_ms'], 110)
        self.assertEqual(result['over_50ms'], 1)


if __name__ == '__main__':
    unittest.main()
