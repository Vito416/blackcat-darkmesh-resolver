import re
import sys

def main():
    with open('ao/resolver/process.lua', 'r') as f:
        content = f.read()

    start_idx = content.find('function handlers.ApplyPolicyBundle(msg)')
    end_idx = content.find('function handlers.InvalidateResolverCache(msg)')

    if start_idx == -1 or end_idx == -1:
        print("Could not find function bounds")
        return

    original_func = content[start_idx:end_idx]

    helpers = """
local function apply_bundle_mode_and_settings(bundle, msg, fail_open_source, fail_open, mode, cache_hints_update, execution_flow_update, auto_dns_update)
  state.policyMode = mode
  state.failOpen = fail_open
  ensure_cache_hints()
  local next_cache_hints = {
    positiveTtlSec = state.cacheHints.positiveTtlSec,
    negativeTtlSec = state.cacheHints.negativeTtlSec,
    staleWhileRevalidateSec = state.cacheHints.staleWhileRevalidateSec,
    hardMaxStaleSec = state.cacheHints.hardMaxStaleSec,
  }
  if cache_hints_update then
    for key, value in pairs(cache_hints_update) do
      next_cache_hints[key] = value
    end
  end
  if next_cache_hints.hardMaxStaleSec < next_cache_hints.staleWhileRevalidateSec then
    return codec.error("INVALID_INPUT", "invalid_relation:hardMaxStaleSec", { field = "Cache-Hints" })
  end
  state.cacheHints = next_cache_hints
  local next_execution_flow = execution_flow_snapshot()
  if execution_flow_update then
    for key, value in pairs(execution_flow_update) do
      next_execution_flow[key] = value
    end
  end
  if next_execution_flow.maxBackoffMs < next_execution_flow.baseBackoffMs then
    return codec.error("INVALID_INPUT", "invalid_relation:Execution-Flow.maxBackoffMs", { field = "Execution-Flow" })
  end
  state.executionFlow = next_execution_flow
  if auto_dns_update then
    local next_auto_dns = {}
    for key, value in pairs(state.autoDns) do
      next_auto_dns[key] = value
    end
    for key, value in pairs(auto_dns_update) do
      next_auto_dns[key] = value
    end
    state.autoDns = next_auto_dns
  end
  return nil
end

local function apply_bundle_policies(normalized_hosts, normalized_sites, normalized_routes, normalized_dns)
  local candidate_hosts = normalized_hosts or state.hostPolicies
  local candidate_sites = normalized_sites or state.sitePolicies
  local graph_ok, graph_err = validate_policy_graph(candidate_hosts, candidate_sites)
  if not graph_ok then
    return codec.error("INVALID_INPUT", graph_err, { field = "hostPolicies" })
  end

  if normalized_hosts ~= nil then
    state.hostPolicies = normalized_hosts
  end
  if normalized_sites ~= nil then
    state.sitePolicies = normalized_sites
  end
  if normalized_routes ~= nil then
    state.routePolicies = normalized_routes
  end
  if normalized_dns ~= nil then
    state.dnsProofState = normalized_dns
  end
  return nil
end

local function apply_bundle_meta(bundle, msg)
  local snapshot_id = bundle.snapshotId or msg["Snapshot-Id"] or msg.SnapshotId
  local version = bundle.version or msg.Version
  local generated_at = bundle.generatedAt or msg["Generated-At"] or msg.GeneratedAt

  state.bundleMeta = state.bundleMeta or {}
  state.bundleMeta.snapshotId = snapshot_id or state.bundleMeta.snapshotId
  state.bundleMeta.version = version or state.bundleMeta.version
  state.bundleMeta.generatedAt = generated_at or state.bundleMeta.generatedAt
  state.bundleMeta.appliedAt = now_iso()
  local purged_entries = invalidate_cache_all()
  state.cacheMeta.lastInvalidatedAt = state.bundleMeta.appliedAt
  return purged_entries
end
"""

    # We need to construct the new handlers.ApplyPolicyBundle
    new_func = """function handlers.ApplyPolicyBundle(msg)
  local ok_extra, extras = validation.require_no_extras(msg, {
    "Action",
    "Request-Id",
    "Bundle",
    "bundle",
    "Policy-Mode",
    "PolicyMode",
    "Fail-Open",
    "FailOpen",
    "Cache-Hints",
    "CacheHints",
    "Execution-Flow",
    "ExecutionFlow",
    "Auto-Dns",
    "AutoDns",
    "Actor-Role",
    "Schema-Version",
    "Signature",
    "Hmac",
    "hmac",
  })
  if not ok_extra then
    return codec.error("UNSUPPORTED_FIELD", "Unexpected fields", { unexpected = extras })
  end

  local bundle = msg.Bundle or msg.bundle
  if bundle ~= nil and type(bundle) ~= "table" then
    return codec.error("INVALID_INPUT", "Bundle must be an object", { field = "Bundle" })
  end
  bundle = bundle or {}

  local mode_source = bundle.policyMode or bundle.mode or msg["Policy-Mode"] or msg.PolicyMode
  local mode, mode_fallback_reason = normalize_mode(mode_source)
  if mode_fallback_reason and mode_source ~= nil then
    return codec.error("INVALID_INPUT", "Invalid policy mode", { field = "Policy-Mode" })
  end

  local fail_open_source = bundle.failOpen
  if fail_open_source == nil then
    fail_open_source = msg["Fail-Open"] or msg.FailOpen
  end
  local fail_open, fail_open_err = parse_fail_open(fail_open_source, state.failOpen ~= false)
  if fail_open == nil then
    return codec.error("INVALID_INPUT", fail_open_err, { field = "Fail-Open" })
  end

  local cache_hints_source = bundle.cacheHints or msg["Cache-Hints"] or msg.CacheHints
  local cache_hints_update, cache_err = normalize_cache_hints(cache_hints_source)
  if cache_err then
    return codec.error("INVALID_INPUT", cache_err, { field = "Cache-Hints" })
  end

  local execution_flow_source = bundle.executionFlow or bundle["Execution-Flow"] or msg["Execution-Flow"] or msg.ExecutionFlow
  local execution_flow_update, execution_flow_err = normalize_execution_flow(execution_flow_source)
  if execution_flow_err then
    return codec.error("INVALID_INPUT", execution_flow_err, { field = "Execution-Flow" })
  end

  local auto_dns_source = bundle.autoDns or msg["Auto-Dns"] or msg.AutoDns
  local auto_dns_update, auto_dns_err = normalize_auto_dns(auto_dns_source)
  if auto_dns_err then
    return codec.error("INVALID_INPUT", auto_dns_err, { field = "Auto-Dns" })
  end

  local host_input = bundle.hostPolicies or bundle.hosts or msg["Host-Policies"] or msg.HostPolicies
  local site_input = bundle.sitePolicies or bundle.sites or msg["Site-Policies"] or msg.SitePolicies
  local route_input = bundle.routePolicies or bundle.routes or msg["Route-Policies"] or msg.RoutePolicies
  local dns_input = bundle.dnsProofState or bundle.dnsProof or msg["DNS-Proof-State"] or msg.DnsProofState

  local normalized_hosts, hosts_err = normalize_host_policies(host_input)
  if hosts_err then
    return codec.error("INVALID_INPUT", hosts_err, { field = "hostPolicies" })
  end
  local normalized_sites, sites_err = normalize_site_policies(site_input)
  if sites_err then
    return codec.error("INVALID_INPUT", sites_err, { field = "sitePolicies" })
  end
  local normalized_dns, dns_err = normalize_dns_proof_state(dns_input)
  if dns_err then
    return codec.error("INVALID_INPUT", dns_err, { field = "dnsProofState" })
  end
  local normalized_routes, routes_err = normalize_route_policies(route_input)
  if routes_err then
    return codec.error("INVALID_INPUT", routes_err, { field = "routePolicies" })
  end

  if not ALLOW_CENTRALIZED_BUNDLE_WRITES then
    local blocked_fields = {}
    if normalized_hosts ~= nil then
      table.insert(blocked_fields, "hostPolicies")
    end
    if normalized_sites ~= nil then
      table.insert(blocked_fields, "sitePolicies")
    end
    if normalized_routes ~= nil then
      table.insert(blocked_fields, "routePolicies")
    end
    if normalized_dns ~= nil then
      table.insert(blocked_fields, "dnsProofState")
    end

    if #blocked_fields > 0 then
      return codec.error(
        "FORBIDDEN",
        "centralized_bundle_writes_disabled",
        {
          fields = blocked_fields,
          hint = "Use DNS TXT + AR config + proof refresh flow (or set RESOLVER_ALLOW_CENTRALIZED_BUNDLE_WRITES=1).",
        }
      )
    end
  end

  local policy_err = apply_bundle_policies(normalized_hosts, normalized_sites, normalized_routes, normalized_dns)
  if policy_err then
    return policy_err
  end

  local settings_err = apply_bundle_mode_and_settings(bundle, msg, fail_open_source, fail_open, mode, cache_hints_update, execution_flow_update, auto_dns_update)
  if settings_err then
    return settings_err
  end

  local purged_entries = apply_bundle_meta(bundle, msg)

  return codec.ok {
    schemaVersion = "1.0",
    applied = true,
    appliedAt = state.bundleMeta.appliedAt,
    policyMode = state.policyMode,
    failOpen = state.failOpen,
    bundleMeta = state.bundleMeta,
    cacheInvalidation = {
      scope = "all",
      purgedEntries = purged_entries,
      lastInvalidatedAt = state.cacheMeta.lastInvalidatedAt,
    },
    counts = {
      hostPolicies = map_count(state.hostPolicies),
      sitePolicies = map_count(state.sitePolicies),
      routePolicies = map_count(state.routePolicies),
      dnsProofState = map_count(state.dnsProofState),
    },
    cacheHints = {
      positiveTtlSec = state.cacheHints.positiveTtlSec,
      negativeTtlSec = state.cacheHints.negativeTtlSec,
      staleWhileRevalidateSec = state.cacheHints.staleWhileRevalidateSec,
      hardMaxStaleSec = state.cacheHints.hardMaxStaleSec,
    },
    autoDns = {
      enabled = state.autoDns.enabled == true,
      refreshOnStale = state.autoDns.refreshOnStale == true,
      refreshIntervalSec = state.autoDns.refreshIntervalSec,
      staleRefreshMinIntervalSec = state.autoDns.staleRefreshMinIntervalSec,
      maxHostsPerRun = state.autoDns.maxHostsPerRun,
      staleGraceSec = state.autoDns.staleGraceSec,
      requireChallenge = state.autoDns.requireChallenge == true,
      challengeTtlSec = state.autoDns.challengeTtlSec,
      paths = refresh_paths_snapshot(),
      endpoints = refresh_endpoints_snapshot(),
    },
    executionFlow = execution_flow_snapshot(),
  }
end
"""

    with open("diff.txt", "w") as f:
        f.write("<<<<<<< SEARCH\n")
        f.write(original_func)
        f.write("=======\n")
        f.write(helpers + new_func)
        f.write(">>>>>>> REPLACE\n")

main()
