import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[2]


def load_script(name, relative_path):
    spec = importlib.util.spec_from_file_location(name, ROOT / relative_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


projection_tool = load_script("projection_envelope_tool", "scripts/projection-envelope-tool.py")
graphql_shim = load_script(
    "darkmesh_graphql_shim", "ops/live-vps/runtime/scripts/darkmesh-graphql-shim.py"
)
resolver_adapter = load_script(
    "darkmesh_resolver_read_adapter",
    "ops/live-vps/runtime/scripts/darkmesh-resolver-read-adapter.py",
)


class ProjectionEnvelopeToolTests(unittest.TestCase):
    def test_extract_payload(self):
        self.assertEqual(projection_tool.extract_payload({"payload": {"ok": True}}), {"ok": True})
        self.assertEqual(projection_tool.extract_payload({"ok": True}), {"ok": True})
        with self.assertRaisesRegex(projection_tool.ProjectionToolError, "payload_not_object"):
            projection_tool.extract_payload("invalid")

    def test_canonicalize_value_sorts_keys(self):
        self.assertEqual(
            list(projection_tool.canonicalize_value({"z": 1, "a": 2}).keys()),
            ["a", "z"],
        )

    def test_parse_rfc3339(self):
        parsed = projection_tool.parse_rfc3339("2026-06-28T12:00:00Z")
        self.assertEqual(parsed.isoformat(), "2026-06-28T12:00:00+00:00")
        with self.assertRaisesRegex(projection_tool.ProjectionToolError, "invalid_rfc3339"):
            projection_tool.parse_rfc3339("invalid")
        with self.assertRaisesRegex(projection_tool.ProjectionToolError, "invalid_rfc3339_no_tz"):
            projection_tool.parse_rfc3339("2026-06-28T12:00:00")


class GraphqlShimTests(unittest.TestCase):
    def test_base64url_helpers(self):
        encoded = graphql_shim.b64url_encode(b"hello world")
        self.assertEqual(encoded, "aGVsbG8gd29ybGQ")
        self.assertEqual(graphql_shim.b64url_decode(encoded), b"hello world")

    def test_cache_path_rejects_traversal(self):
        with self.assertRaisesRegex(ValueError, "invalid_transaction_id"):
            graphql_shim.cache_path_for("../outside")


class ResolverAdapterTests(unittest.TestCase):
    def test_projection_cache_invalidates_on_atomic_file_change(self):
        with tempfile.TemporaryDirectory() as tmp:
            state = Path(tmp) / "state.json"
            envelope = Path(tmp) / "envelope.json"
            state.write_text('{"mode":"active"}', encoding="utf-8")
            envelope.write_text('{"payload":{"entries":[]}}', encoding="utf-8")
            old_state, old_envelope = resolver_adapter.STATE_FILE, resolver_adapter.ENVELOPE_FILE
            try:
                resolver_adapter.STATE_FILE = str(state)
                resolver_adapter.ENVELOPE_FILE = str(envelope)
                resolver_adapter._cached_projection = None
                resolver_adapter._cached_projection_signature = None
                first = resolver_adapter.load_projection()
                second = resolver_adapter.load_projection()
                self.assertIs(first, second)
                replacement = Path(tmp) / "replacement.json"
                replacement.write_text('{"mode":"stale_lkg"}', encoding="utf-8")
                replacement.replace(state)
                third = resolver_adapter.load_projection()
                self.assertIsNot(first, third)
                self.assertEqual(third["mode"], "stale_lkg")
            finally:
                resolver_adapter.STATE_FILE = old_state
                resolver_adapter.ENVELOPE_FILE = old_envelope
                resolver_adapter._cached_projection = None
                resolver_adapter._cached_projection_signature = None


if __name__ == "__main__":
    unittest.main()
