import sys
import importlib.util
from unittest.mock import patch

spec = importlib.util.spec_from_file_location("projection_tool", "scripts/projection-envelope-tool.py")
projection_tool = importlib.util.module_from_spec(spec)
sys.modules["projection_tool"] = projection_tool
spec.loader.exec_module(projection_tool)

canonicalize_value = projection_tool.canonicalize_value

def test_canonicalize_value_dict():
    input_dict = {"b": 2, "a": 1}
    # For basic dict, normalize_scalar_for_key isn't called on the dict itself,
    # but it is called on the leaf nodes. We patch it to just return the value to isolate testing dict sorting.
    with patch.object(projection_tool, 'normalize_scalar_for_key', side_effect=lambda k, v: v):
        assert list(canonicalize_value(input_dict).keys()) == ["a", "b"]
        assert canonicalize_value(input_dict) == {"a": 1, "b": 2}

def test_canonicalize_value_list():
    input_list = [{"b": 2, "a": 1}, 3]
    with patch.object(projection_tool, 'normalize_scalar_for_key', side_effect=lambda k, v: v):
        result = canonicalize_value(input_list)
        assert list(result[0].keys()) == ["a", "b"]
        assert result == [{"a": 1, "b": 2}, 3]

def test_canonicalize_value_scalars_calls_normalize():
    with patch.object(projection_tool, 'normalize_scalar_for_key', return_value="mocked_val") as mock_norm:
        assert canonicalize_value("test_val", "parent") == "mocked_val"
        mock_norm.assert_called_once_with("parent", "test_val")

def test_canonicalize_value_nested_calls_normalize():
    input_data = {
        "nested_dict": {
            "scalar_a": 1,
        },
        "nested_list": ["val_1", 2]
    }

    def side_effect(k, v):
        return f"mock_{v}" if isinstance(v, str) else v

    with patch.object(projection_tool, 'normalize_scalar_for_key', side_effect=side_effect) as mock_norm:
        result = canonicalize_value(input_data)

        expected = {
            "nested_dict": {
                "scalar_a": 1,
            },
            "nested_list": ["mock_val_1", 2]
        }
        assert result == expected

        # Verify it was called for each leaf
        import unittest.mock
        mock_norm.assert_has_calls([
            unittest.mock.call("scalar_a", 1),
            unittest.mock.call("nested_list", "val_1"),
            unittest.mock.call("nested_list", 2)
        ], any_order=True)
