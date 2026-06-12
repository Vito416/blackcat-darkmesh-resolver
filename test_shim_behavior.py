import sys
import time
import importlib.util
from pathlib import Path

Path("/tmp/shim-cache").mkdir(exist_ok=True)
Path("/tmp/shim-allowlist.txt").write_text("tx1\ntx2\ntx3")

import os
os.environ["DARKMESH_GRAPHQL_SHIM_CACHE_DIR"] = "/tmp/shim-cache"
os.environ["DARKMESH_GRAPHQL_SHIM_ALLOWLIST_FILE"] = "/tmp/shim-allowlist.txt"
os.environ["DARKMESH_GRAPHQL_SHIM_PROXY_MISSES"] = "1"

spec = importlib.util.spec_from_file_location("shim", "ops/live-vps/runtime/scripts/darkmesh-graphql-shim.py")
shim = importlib.util.module_from_spec(spec)
sys.modules["shim"] = shim
spec.loader.exec_module(shim)

def mock_fetch_tx(txid):
    if txid == "tx2":
        return None
    return {"id": txid, "owner": "test"}

shim.fetch_tx = mock_fetch_tx

class MockRequest:
    def __init__(self, headers, body):
        self.headers = headers
        self.body = body

    def read(self, length):
        return self.body

class MockHandler(shim.GraphQLShimHandler):
    def __init__(self, path, method, headers, body):
        self.path = path
        self.command = method
        self.headers = headers
        self.rfile = MockRequest(headers, body)
        self.wfile_data = b""
        self.status = 0
        self.response_headers = {}

    def send_response(self, code, message=None):
        self.status = code

    def send_header(self, keyword, value):
        self.response_headers[keyword] = value

    def end_headers(self):
        pass

    class wfile:
        def __init__(self, parent):
            self.parent = parent
        def write(self, data):
            self.parent.wfile_data += data

    def setup(self):
        self.wfile = self.wfile(self)

    def finish(self):
        pass

    def log_message(self, format, *args):
        pass

import json
# Simulate a POST
body = json.dumps({"variables": {"ids": ["tx1", "tx2", "tx3", "tx4"]}}).encode("utf-8")
handler = MockHandler("/graphql", "POST", {"Content-Length": str(len(body))}, body)
handler.setup()

# We need to run do_POST but mock json_response and upstream_query
# because upstream_query hits the network
def mock_upstream_query(body, ids_key=None, ids=None):
    return {"data": {"transactions": {"edges": [{"node": {"id": "tx4"}}]}}}

shim.upstream_query = mock_upstream_query

handler.do_POST()

import json
res = json.loads(handler.wfile_data.decode("utf-8"))
print(json.dumps(res, indent=2))
