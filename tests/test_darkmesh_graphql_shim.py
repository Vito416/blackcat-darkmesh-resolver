import importlib.util
import base64
import pytest
import os

# Dynamically import the script as it doesn't end in .py or isn't in a standard package structure
script_path = os.path.join(os.path.dirname(__file__), "..", "ops", "live-vps", "runtime", "scripts", "darkmesh-graphql-shim.py")
spec = importlib.util.spec_from_file_location("darkmesh_graphql_shim", script_path)
shim = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shim)

def test_b64url_decode_empty():
    assert shim.b64url_decode("") == b""

def test_b64url_decode_padding():
    # Test strings with various amounts of padding needed
    # 'a' -> 'YQ==' (2 padding chars)
    assert shim.b64url_decode("YQ") == b"a"
    assert shim.b64url_decode("YQ==") == b"a"

    # 'ab' -> 'YWI=' (1 padding char)
    assert shim.b64url_decode("YWI") == b"ab"
    assert shim.b64url_decode("YWI=") == b"ab"

    # 'abc' -> 'YWJj' (0 padding chars)
    assert shim.b64url_decode("YWJj") == b"abc"

def test_b64url_decode_urlsafe_chars():
    # Test decoding characters specific to urlsafe base64 (- and _)
    # b'\xfb\xefX\x9bS\x90' -> base64: ++9Ym1OQ== -> base64url: --9Ym1OQ
    assert shim.b64url_decode("--9Ym1OQ") == b"\xfb\xefX\x9bS\x90"

    # Using underscore
    # b'\xff\xefX\x9bS\x90' -> base64: /+9Ym1OQ== -> base64url: _-9Ym1OQ
    assert shim.b64url_decode("_-9Ym1OQ") == b"\xff\xefX\x9bS\x90"

def test_b64url_decode_invalid_base64():
    import binascii
    # Base64 decoding should throw binascii.Error on invalid data length/format
    with pytest.raises(binascii.Error):
        shim.b64url_decode("x")
