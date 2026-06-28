package.path = table.concat({ "?.lua", "?/init.lua", "ao/?.lua", "ao/?/init.lua", package.path }, ";")

local Shell = require "ao.shared.shell"
local I18n = require "ao.shared.i18n"
local Assets = require "ao.shared.assets"
local Validation = require "ao.shared.validation"

local function same(left, right)
  if type(left) ~= type(right) then
    return false
  end
  if type(left) ~= "table" then
    return left == right
  end
  for key, value in pairs(left) do
    if not same(value, right[key]) then
      return false
    end
  end
  for key in pairs(right) do
    if left[key] == nil then
      return false
    end
  end
  return true
end

assert(Shell.quote("a'b") == "'a'\\''b'")
assert(Shell.command({ "printf", "%s", "$(touch /tmp/never)" }) ==
  "'printf' '%s' '$(touch /tmp/never)'")
assert(Shell.quote("bad\0value") == nil)
assert(Shell.exit_code(256) == 1)
assert(Shell.exit_code(nil, "exit", 7) == 7)

local locale, path = I18n.detect_locale("/sk/catalog", { "en", "sk" }, "en")
assert(locale == "sk" and path == "/catalog")

local variants = Assets.build_image_variants("covers/book.png", {
  sizes = { 640, 320, 640, -1 },
  formats = { "WEBP", "webp" },
  base_url = "https://cdn.example",
})
assert(same(variants.sizes, { 320, 640, 640 }))
assert(same(variants.formats, { "webp" }))
assert(#variants.variants == 3)

local envelope = { Action = "Resolve", ["Request-Id"] = "request-1" }
local valid, errors = Validation.validate_envelope(envelope)
assert(valid == true and errors == nil)
assert(envelope.action == "Resolve" and envelope.requestId == "request-1")

print "shared module tests passed"
