-- 紫毫：双拼的部件拆字辅码筛选（Hare, 2026-10-25；2026-11-21 整句与分层优化）
--
-- 拼写后按「辅」（引导符 `）再打部件的双拼，例如 ceui`yj、bjriqk`ba。
-- 候选里有字的部件以这串开头的才留下，保留整句并按层级排序：
--   1. 首字命中：全长整句／全长词 → 前缀多字词 → 单字（search_single_char 开启时单字优先）
--   2. 其他位置字命中（兜底，例如 ceui`yj 命中「测试」的「试」）：全长优先，其余随后
-- 各组内保持原顺序。部件读法查 radical_pinyin 方案
-- （lua_filter@*hare_aux@radical_pinyin 的命名空间）。紫毫自己上屏，
-- 不需要选词时保留引导符这类处理。

local M = {}

function M.init(env)
    local key = env.engine.schema.config:get_string('key_binder/search') or '`'
    env.lead = key:gsub('(%W)', '%%%1')
    local ok, memory = pcall(Memory, env.engine, Schema(env.name_space))
    env.memory = ok and memory or nil
    env.cached_code = nil
    env.cached_chars = nil
end

-- 部件读法以 code 开头的字（按 code 缓存）
local function characters(env, code)
    if env.cached_code == code and env.cached_chars then
        return env.cached_chars
    end
    local found = {}
    if env.memory and env.memory:dict_lookup(code, true, 2000) then
        for entry in env.memory:iter_dict() do found[entry.text] = true end
    end
    env.cached_code = code
    env.cached_chars = found
    return found
end

function M.func(input, env)
    local raw = env.engine.context.input
    local prefix, code = raw:match('^(.-)' .. env.lead .. '([a-z;]+)$')
    if not env.memory or not code or #prefix == 0 then
        for cand in input:iter() do yield(cand) end
        return
    end
    local chars = characters(env, code)
    local singles_first = env.engine.context:get_option('search_single_char')
    local reading_len = #prefix
    local first_full, first_words, first_chars = {}, {}, {}
    local later_full, later_rest = {}, {}
    local scanned = 0
    local max_scan = 2000
    for cand in input:iter() do
        scanned = scanned + 1
        if scanned > max_scan then break end
        local text = cand.text
        local position = 0
        local matched = nil
        for _, point in utf8.codes(text) do
            position = position + 1
            if chars[utf8.char(point)] then
                matched = position
                break
            end
        end
        if matched then
            local len = utf8.len(text) or 0
            local covers_all = (cand._end or 0) >= reading_len
            if matched == 1 then
                if covers_all then
                    table.insert(first_full, cand)
                elseif len >= 2 then
                    table.insert(first_words, cand)
                else
                    table.insert(first_chars, cand)
                end
            else
                if covers_all then
                    table.insert(later_full, cand)
                else
                    table.insert(later_rest, cand)
                end
            end
        end
    end
    if singles_first then
        for _, cand in ipairs(first_chars) do yield(cand) end
        for _, cand in ipairs(first_full) do yield(cand) end
        for _, cand in ipairs(first_words) do yield(cand) end
    else
        for _, cand in ipairs(first_full) do yield(cand) end
        for _, cand in ipairs(first_words) do yield(cand) end
        for _, cand in ipairs(first_chars) do yield(cand) end
    end
    for _, cand in ipairs(later_full) do yield(cand) end
    for _, cand in ipairs(later_rest) do yield(cand) end
end

function M.fini(env)
    env.memory = nil
    env.cached_code = nil
    env.cached_chars = nil
    collectgarbage('collect')
end

return M
