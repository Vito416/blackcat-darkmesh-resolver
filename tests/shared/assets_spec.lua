local Assets = require("ao.shared.assets")

describe("Assets.build_image_variants", function()
  local old_getenv = os.getenv
  local mock_env = {}

  setup(function()
    os.getenv = function(key)
      return mock_env[key] or old_getenv(key)
    end
  end)

  teardown(function()
    os.getenv = old_getenv
  end)

  before_each(function()
    mock_env = {}
  end)

  it("should generate variants with default options", function()
    local result = Assets.build_image_variants("image.png")

    assert.is_table(result)
    assert.equals("/assets/image.png", result.src)
    assert.same({ 320, 640, 960, 1280, 1920 }, result.sizes)
    assert.same({ "avif", "webp", "jpg" }, result.formats)
    assert.equals("lazy", result.loading)
    assert.equals("blur", result.placeholder)

    -- Check srcset length (formats * sizes)
    assert.equals(15, #result.variants)

    -- Check srcset structure
    assert.is_table(result.srcset)
    assert.is_string(result.srcset.avif)
    assert.truthy(string.match(result.srcset.avif, "/assets/320w/image.png%.avif 320w"))
  end)

  it("should generate variants with custom sizes and formats", function()
    local result = Assets.build_image_variants("path/to/image.png", {
      sizes = { 100, 200 },
      formats = { "png" }
    })

    assert.same({ 100, 200 }, result.sizes)
    assert.same({ "png" }, result.formats)
    assert.equals(2, #result.variants)

    assert.equals("/assets/100w/image.png.png", result.variants[1].url)
    assert.equals(100, result.variants[1].width)
    assert.equals("png", result.variants[1].format)

    assert.equals("/assets/200w/image.png.png", result.variants[2].url)
    assert.equals(200, result.variants[2].width)
    assert.equals("png", result.variants[2].format)

    assert.truthy(string.match(result.srcset.png, "/assets/100w/image.png%.png 100w"))
    assert.truthy(string.match(result.srcset.png, "/assets/200w/image.png%.png 200w"))
  end)

  it("should use custom base_url from opts", function()
    local result = Assets.build_image_variants("image.png", {
      base_url = "https://cdn.example.com/"
    })

    assert.equals("https://cdn.example.com/image.png", result.src)
    assert.equals("https://cdn.example.com/320w/image.png.avif", result.variants[1].url)
  end)

  it("should use ASSET_BASE_URL environment variable if no base_url in opts", function()
    mock_env["ASSET_BASE_URL"] = "https://env.cdn.example.com"
    local result = Assets.build_image_variants("image.png")

    assert.equals("https://env.cdn.example.com/image.png", result.src)
    assert.equals("https://env.cdn.example.com/320w/image.png.avif", result.variants[1].url)
  end)

  it("should handle empty sizes and formats by falling back to defaults", function()
    local result = Assets.build_image_variants("image.png", {
      sizes = {},
      formats = {}
    })

    assert.same({ 320, 640, 960, 1280, 1920 }, result.sizes)
    assert.same({ "avif", "webp", "jpg" }, result.formats)
  end)

  it("should filter out duplicate formats and lowercase them", function()
    local result = Assets.build_image_variants("image.png", {
      formats = { "PNG", "png", "JpG" }
    })

    assert.same({ "png", "jpg" }, result.formats)
  end)

  it("should filter out invalid sizes and sort them", function()
    local result = Assets.build_image_variants("image.png", {
      sizes = { 500, "invalid", -100, 200, 0, "300" }
    })

    assert.same({ 200, 300, 500 }, result.sizes)
  end)

  it("should handle missing base_url gracefully", function()
    -- Set to empty string
    mock_env["ASSET_BASE_URL"] = ""
    local result = Assets.build_image_variants("image.png", {
      base_url = ""
    })

    assert.equals("image.png", result.src)
    assert.equals("320w/image.png.avif", result.variants[1].url)
  end)

end)
