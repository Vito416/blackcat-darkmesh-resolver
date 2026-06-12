local Validation = require("ao.shared.validation")

describe("Validation.validate_envelope", function()
  it("should fail when cmd is nil", function()
    local ok, err = Validation.validate_envelope(nil)
    assert.is_false(ok)
    assert.are.same({ "missing_envelope" }, err)
  end)

  it("should fail when missing required tags", function()
    local cmd = {}
    local ok, err = Validation.validate_envelope(cmd)
    assert.is_false(ok)
    assert.are.same({ "Action", "Request-Id" }, err)
  end)

  it("should succeed with minimal required tags (capital keys)", function()
    local cmd = {
      Action = "test_action",
      ["Request-Id"] = "test_id",
    }
    local ok, err = Validation.validate_envelope(cmd)
    assert.is_true(ok)
    assert.is_nil(err)

    assert.are.equal("test_action", cmd.action)
    assert.are.equal("test_id", cmd.requestId)
  end)

  it("should succeed with minimal required tags (lower-case aliases)", function()
    local cmd = {
      action = "test_action",
      requestId = "test_id",
    }
    local ok, err = Validation.validate_envelope(cmd)
    assert.is_true(ok)
    assert.is_nil(err)

    assert.are.equal("test_action", cmd.action)
    assert.are.equal("test_id", cmd.requestId)
  end)

  it("should normalize payload field", function()
    local cmd = {
      Action = "test_action",
      ["Request-Id"] = "test_id",
      Payload = { foo = "bar" }
    }
    Validation.validate_envelope(cmd)
    assert.are.same({ foo = "bar" }, cmd.payload)
  end)

  it("should default payload field to empty table", function()
    local cmd = {
      Action = "test_action",
      ["Request-Id"] = "test_id"
    }
    Validation.validate_envelope(cmd)
    assert.are.same({}, cmd.payload)
  end)

  it("should normalize other fields (actor, actorRole, tenant, siteId, gatewayId)", function()
    local cmd = {
      Action = "test",
      ["Request-Id"] = "123",
      Actor = "actor1",
      ["Actor-Role"] = "role1",
      Tenant = "tenant1",
      ["Site-Id"] = "site1",
      ["Gateway-Id"] = "gw1"
    }
    Validation.validate_envelope(cmd)

    assert.are.equal("actor1", cmd.actor)
    assert.are.equal("role1", cmd.actorRole)
    assert.are.equal("tenant1", cmd.tenant)
    assert.are.equal("site1", cmd.siteId)
    assert.are.equal("gw1", cmd.gatewayId)
  end)

  it("should also support alternate aliases for fields", function()
    local cmd = {
      action = "test",
      requestId = "123",
      role = "role2",
      ["Tenant-Id"] = "tenant2",
      SiteId = "site2",
      gateway = "gw2"
    }
    Validation.validate_envelope(cmd)

    assert.are.equal("role2", cmd.actorRole)
    assert.are.equal("tenant2", cmd.tenant)
    assert.are.equal("site2", cmd.siteId)
    assert.are.equal("gw2", cmd.gatewayId)
  end)
end)
