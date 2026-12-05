"""Portable installation guards; native behavior is verified with original EXEs."""
from pathlib import Path
import unittest
from lupa.lua51 import LuaRuntime

ROOT = Path(__file__).resolve().parents[1]

class InstallationTests(unittest.TestCase):
    def check(self, variant, failure=None):
        lua = LuaRuntime(unpack_returned_tuples=True)
        lua.globals().root = ROOT.as_posix()
        lua.globals().variant = variant
        lua.globals().failure = failure
        lua.execute('''
package.path=root..'/?.lua;'..package.path
local region=require('code/region-visited')
local moat=require('code/moat-selection')
local memory,writes,errors={},{},{}
local function put(a,bytes) for i,v in ipairs(bytes) do memory[a+i-1]=v end end
local site=({SHC={address=0x4996ce,regions=0x1df70d8},Extreme={address=0x49983e,regions=0x288a5d8}})[variant]
local entry=({SHC=0x5111d0,Extreme=0x511550})[variant]
put(site.address,region.original(site))
for _,change in ipairs(moat.patches(entry)) do put(change.address,change.expected) end
if failure=='region-bytes' then memory[site.address]=0 end
if failure=='moat-bytes' then memory[entry+0x1fc]=0 end
ERROR=-2
log=function(level,message) assert(level==ERROR); errors[#errors+1]=message end
core={
 AOBScan=function(pattern)
  if pattern:sub(1,2)=='80' then
   if failure=='unknown-region' then error('AOB not found: '..pattern) end
   return site.address
  end
  if failure=='unknown-moat' then error('AOB not found: '..pattern) end
  return entry
 end,
 readBytes=function(a,n) local b={} for i=1,n do b[i]=memory[a+i-1] end return b end,
 allocateCode=function(n) assert(n==14); return 0x3000000 end,
 writeCode=function(a,b) writes[#writes+1]={a,b}; put(a,b) end,
}
require('init'):enable()
local regionOn=failure~='region-bytes' and failure~='unknown-region'
local moatOn=failure~='moat-bytes' and failure~='unknown-moat'
assert(#errors==(failure and 1 or 0),tostring(errors[1]))
if failure then assert(errors[1]:find((regionOn and 'moat' or 'region')..' fix is off',1,true),errors[1]) end
assert(#writes==(regionOn and 2 or 0)+(moatOn and 2 or 0))
assert((memory[site.address]==0xe9)==regionOn)
assert((memory[entry+0x1fc]==0x78)==moatOn)
if regionOn then
 assert(writes[1][1]==0x3000000 and #writes[1][2]==14)
 assert(writes[2][1]==site.address and #writes[2][2]==8)
end
''')

    def test_supported_variants(self):
        for variant in ('SHC', 'Extreme'):
            with self.subTest(variant=variant): self.check(variant)

    def test_a_conflict_turns_off_only_its_feature(self):
        for variant in ('SHC', 'Extreme'):
            for failure in ('region-bytes','moat-bytes','unknown-region','unknown-moat'):
                with self.subTest(variant=variant,failure=failure): self.check(variant,failure)

if __name__ == '__main__': unittest.main()
