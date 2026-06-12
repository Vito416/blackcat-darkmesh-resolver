import sys
import os
from pathlib import Path
import pytest
import importlib
import importlib.util

# Add scripts directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / "scripts"))

# Dynamically load the tool
spec = importlib.util.spec_from_file_location("projection_envelope_tool", str(Path(__file__).parent.parent / "scripts" / "projection-envelope-tool.py"))
projection_tool = importlib.util.module_from_spec(spec)
sys.modules["projection_envelope_tool"] = projection_tool
spec.loader.exec_module(projection_tool)

extract_payload = projection_tool.extract_payload
ProjectionToolError = projection_tool.ProjectionToolError

def test_extract_payload_with_nested_payload():
    """Test extracting a payload nested within a 'payload' key."""
    doc = {"payload": {"data": 123}}
    assert extract_payload(doc) == {"data": 123}

def test_extract_payload_without_nested_payload():
    """Test extracting a payload that is just a dictionary directly."""
    doc = {"data": 123}
    assert extract_payload(doc) == {"data": 123}

def test_extract_payload_with_invalid_nested_payload():
    """Test behavior when the nested 'payload' key exists but isn't a dict.
    It should fall back to returning the whole dictionary."""
    doc = {"payload": "not_a_dict"}
    assert extract_payload(doc) == {"payload": "not_a_dict"}

def test_extract_payload_with_non_dict():
    """Test error when the input is not a dictionary."""
    with pytest.raises(ProjectionToolError) as exc_info:
        extract_payload("not_a_dict")
    assert str(exc_info.value) == "payload_not_object"
