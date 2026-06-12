import importlib.util
import sys
import base64

def load_shim_module():
    spec = importlib.util.spec_from_file_location(
        "darkmesh_graphql_shim",
        "ops/live-vps/runtime/scripts/darkmesh-graphql-shim.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.modules["darkmesh_graphql_shim"] = module
    spec.loader.exec_module(module)
    return module

shim = load_shim_module()

def test_b64url_encode_with_string():
    # Test passing a string
    result = shim.b64url_encode("hello world")
    # b64encode("hello world") -> aGVsbG8gd29ybGQ=
    # b64url_encode strips padding
    assert result == "aGVsbG8gd29ybGQ"

def test_b64url_encode_with_bytes():
    # Test passing bytes
    result = shim.b64url_encode(b"hello world")
    assert result == "aGVsbG8gd29ybGQ"

def test_b64url_encode_empty():
    # Test empty string and empty bytes
    assert shim.b64url_encode("") == ""
    assert shim.b64url_encode(b"") == ""

def test_b64url_encode_padding_stripped():
    # "a" encodes to "YQ==" -> padding stripped should be "YQ"
    result = shim.b64url_encode("a")
    assert result == "YQ"
    assert "=" not in result

    # "ab" encodes to "YWI=" -> padding stripped should be "YWI"
    result = shim.b64url_encode("ab")
    assert result == "YWI"
    assert "=" not in result

def test_b64url_encode_url_safe():
    # Create bytes that contain + and / when base64 encoded
    # The bytes b'\xfb\xef\xbf' standard base64 encode to '++-/' or similar.
    # Actually, b'\x00\x00\x00' is 'AAAA'
    # b'>\xeb\xbf' base64 is '>++/' -> not quite
    # Using specific byte patterns that cause + and / in standard base64
    # "\xff\xef\xbf" in standard base64 is "/++/".

    data = b'\xff\xef\xbf'
    # Standard base64: /++/
    assert base64.b64encode(data) == b'/++/'

    # URL safe base64 should have - and _ instead of + and /
    result = shim.b64url_encode(data)
    assert result == "_--_"
    assert "+" not in result
    assert "/" not in result

def test_b64url_encode_unicode_string():
    # Test with characters outside ASCII range
    result = shim.b64url_encode("🚀")
    # "🚀" in utf-8 is \xf0\x9f\x9a\x80
    # base64.urlsafe_b64encode(b'\xf0\x9f\x9a\x80') is b'8J+agA=='
    assert result == "8J-agA"
