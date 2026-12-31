-- 紫毫：雾凇的 force_gc 每次查询都让 Lua 做一步回收（librime-lua#307：
-- 候选背后的 C++ 内存 Lua 看不见，要主动回收）。紫毫纠错每个键要查引擎
-- 25–54 次，回收也做了这么多次，Lua 占了打字时约四分之一的 CPU
-- （2026-11-09 采样）。改为每 16 次查询一步，内存照样稳住。
local calls = 0

local function force_gc()
  calls = calls + 1
  if calls % 16 == 0 then collectgarbage("step") end
end

return force_gc
