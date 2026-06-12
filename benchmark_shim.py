import sys
import time
import importlib.util
from pathlib import Path
import concurrent.futures

# Setup mock files before importing since shim module uses constants
Path("/tmp/shim-cache").mkdir(exist_ok=True)
Path("/tmp/shim-allowlist.txt").write_text("\n".join(f"tx{i}" for i in range(1, 11)))

# Override environment variables if needed
import os
os.environ["DARKMESH_GRAPHQL_SHIM_CACHE_DIR"] = "/tmp/shim-cache"
os.environ["DARKMESH_GRAPHQL_SHIM_ALLOWLIST_FILE"] = "/tmp/shim-allowlist.txt"

# Import shim
spec = importlib.util.spec_from_file_location("shim", "ops/live-vps/runtime/scripts/darkmesh-graphql-shim.py")
shim = importlib.util.module_from_spec(spec)
sys.modules["shim"] = shim
spec.loader.exec_module(shim)

# Mock fetch_tx to simulate delay (e.g. 100ms)
original_fetch_tx = shim.fetch_tx
def mock_fetch_tx(txid):
    time.sleep(0.1)
    return {"id": txid, "owner": "test"}

shim.fetch_tx = mock_fetch_tx

def test_original():
    requested_ids = [f"tx{i}" for i in range(1, 11)]
    allowlist = shim.load_allowlist()
    skip_tags = skip_signature = skip_anchor = False

    start = time.time()

    local_edges = []
    missing_ids = []
    for txid in requested_ids:
        if txid in allowlist:
            tx = shim.fetch_tx(txid)
            if tx is not None:
                local_edges.append({"node": shim.tx_to_graphql_node(tx, skip_tags=skip_tags, skip_signature=skip_signature, skip_anchor=skip_anchor)})
                continue
        missing_ids.append(txid)

    end = time.time()
    return end - start, local_edges, missing_ids

def test_optimized():
    requested_ids = [f"tx{i}" for i in range(1, 11)]
    allowlist = shim.load_allowlist()
    skip_tags = skip_signature = skip_anchor = False

    start = time.time()

    local_edges = []
    missing_ids = []

    def process_tx(txid):
        if txid in allowlist:
            tx = shim.fetch_tx(txid)
            if tx is not None:
                return {"node": shim.tx_to_graphql_node(tx, skip_tags=skip_tags, skip_signature=skip_signature, skip_anchor=skip_anchor)}
        return None

    with concurrent.futures.ThreadPoolExecutor(max_workers=min(32, len(requested_ids) or 1)) as executor:
        results = list(executor.map(process_tx, requested_ids))

    for txid, edge in zip(requested_ids, results):
        if edge is not None:
            local_edges.append(edge)
        else:
            missing_ids.append(txid)

    end = time.time()
    return end - start, local_edges, missing_ids

time_orig, edges_orig, missing_orig = test_original()
time_opt, edges_opt, missing_opt = test_optimized()

print(f"Sequential took: {time_orig:.2f}s")
print(f"Optimized took: {time_opt:.2f}s")
assert edges_orig == edges_opt
assert missing_orig == missing_opt
