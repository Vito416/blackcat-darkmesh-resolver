import unittest
import sys
import os
import importlib.util
from datetime import datetime, timezone

script_path = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', 'scripts', 'projection-envelope-tool.py'))
spec = importlib.util.spec_from_file_location("projection_envelope_tool", script_path)
tool = importlib.util.module_from_spec(spec)
sys.modules["projection_envelope_tool"] = tool
spec.loader.exec_module(tool)

class TestProjectionEnvelopeTool(unittest.TestCase):
    def test_parse_rfc3339_valid(self):
        dt = tool.parse_rfc3339("2023-01-01T12:00:00Z")
        self.assertEqual(dt.year, 2023)
        self.assertEqual(dt.month, 1)
        self.assertEqual(dt.day, 1)
        self.assertEqual(dt.hour, 12)
        self.assertEqual(dt.tzinfo, timezone.utc)

        dt2 = tool.parse_rfc3339("2023-01-01T12:00:00+00:00")
        self.assertEqual(dt2, dt)

    def test_parse_rfc3339_error_path(self):
        with self.assertRaises(tool.ProjectionToolError) as ctx:
            tool.parse_rfc3339("invalid-date")
        self.assertIn("invalid_rfc3339_date: invalid-date", str(ctx.exception))

        with self.assertRaises(tool.ProjectionToolError) as ctx:
            tool.parse_rfc3339("2023-01-01T12:00:00")
        self.assertIn("invalid_rfc3339_no_tz:2023-01-01T12:00:00", str(ctx.exception))

if __name__ == '__main__':
    unittest.main()
