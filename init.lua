---@module 'map-layer-fixes'
local M={}

-- A feature whose native code is missing or differs stays off; the others still apply.
local function apply(name,path)
  local ok,reason=pcall(function() require(path).prepare()() end)
  if not ok then
    log(ERROR,'Map Layer Fixes: '..name..' is off: '..tostring(reason):match('[^\n]*'))
  end
end

function M:enable()
  apply('region fix','code/region-visited')
  apply('moat fix','code/moat-selection')
end

function M:disable()
  error('Restart the game to disable map-layer-fixes')
end

return M
