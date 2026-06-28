-- Minimal POSIX shell wrapper. Every argument is quoted independently.

local Shell = {}

function Shell.quote(value)
  local text = tostring(value or "")
  if text:find("\0", 1, true) then
    return nil, "shell_argument_contains_nul"
  end
  return "'" .. text:gsub("'", "'\\''") .. "'"
end

function Shell.command(argv, opts)
  if type(argv) ~= "table" or #argv == 0 then
    return nil, "shell_command_missing"
  end
  local parts = {}
  for _, value in ipairs(argv) do
    local quoted, err = Shell.quote(value)
    if not quoted then
      return nil, err
    end
    parts[#parts + 1] = quoted
  end
  local command = table.concat(parts, " ")
  if opts and opts.quiet then
    command = command .. " >/dev/null 2>&1"
  elseif opts and opts.stderr_to_null then
    command = command .. " 2>/dev/null"
  end
  return command
end

function Shell.run(argv, opts)
  local command, err = Shell.command(argv, opts)
  if not command then
    return false, err
  end
  return os.execute(command)
end

function Shell.popen(argv, mode, opts)
  local command, err = Shell.command(argv, opts)
  if not command then
    return nil, err
  end
  return io.popen(command, mode or "r")
end

function Shell.exit_code(status, reason, code)
  if status == true then
    return 0
  end
  if type(status) == "number" then
    return status > 255 and math.floor(status / 256) or status
  end
  if status == nil and reason == "exit" and type(code) == "number" then
    return code
  end
  return nil
end

function Shell.succeeded(status, reason, code)
  return Shell.exit_code(status, reason, code) == 0
end

function Shell.mkdir_p(path)
  return Shell.run({ "mkdir", "-p", "--", path }, { quiet = true })
end

return Shell
