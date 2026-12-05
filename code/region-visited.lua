-- Region IDs belong to the native connectivity layer and are unsigned shorts.
-- The original outer scan reads only a byte, revisiting regions 256, 512, etc.
local M={}
M.pattern='80 3C 45 ? ? ? ? 00 0F 85 ? ? ? ? F7 04 85 ? ? ? ? B1 14 50 4A'

local function word(bytes,value)
  value=value%4294967296
  for _=1,4 do bytes[#bytes+1]=value%256; value=math.floor(value/256) end
end

-- The region label array is the compare's displacement operand.
function M.site(address)
  local b=core.readBytes(address+3,4)
  return {address=address,regions=b[1]+b[2]*256+b[3]*65536+b[4]*16777216}
end

function M.original(site)
  local bytes={0x80,0x3c,0x45}; word(bytes,site.regions); bytes[#bytes+1]=0
  return bytes
end

-- Only the operand width changes. The original conditional branch consumes
-- these flags; the flood fill, queue, iteration order and refresh policy stay native.
function M.patch(site,target)
  local body={0x66,0x83,0x3c,0x45}; word(body,site.regions); body[#body+1]=0
  body[#body+1]=0xe9; word(body,site.address+8-target-14)
  local jump={0xe9}; word(jump,target-site.address-5)
  for _=1,3 do jump[#jump+1]=0x90 end
  return jump,body
end

function M.prepare()
  local site=M.site(core.AOBScan(M.pattern))
  require('code/patch-bytes').verify(site.address,M.original(site))
  local target=core.allocateCode(14)
  local jump,body=M.patch(site,target)
  return function()
    core.writeCode(target,body)
    core.writeCode(site.address,jump)
  end
end
return M
