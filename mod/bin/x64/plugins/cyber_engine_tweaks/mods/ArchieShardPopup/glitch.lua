-- V wakes up at the landfill: the red picture, the noise and the error in a red window, as m4mF has chosen them
-- (preview 9): short disturbances, the window opens, the long one with the error, it closes, short ones again.
-- The clock counts from the moment the choice to remove the metal sheet appears. The picture is the game's own overlay
-- for a V low on health, the look of wounded Johnny on his way to the van (chosen by m4mF), or its hacking disturbance
-- if V really is that low. The noise comes from the core, see landfill.py: it tells in glitch.json when its first burst will be heard, and the clock is set by that. The window is
-- ArchieWindow.reds; without it the lines come as the game's own warning message.
local RED, HACKING = "fx_health_low", "hacking_glitch_heavy"
local HEALTHY = 50  -- percent, if the game does not tell from where on it shows the overlay itself: that one is not ours to end
-- {from, to, strength 0 to 1}, in seconds. The short ones are in landfill.py too, with their noise.
local PARTS = {{1, 1.12, 0.8}, {1.4, 1.46, 0.8}, {1.72, 2.02, 0.9}, {2.3, 2.36, 0.8},
  {2.66, 13.2, 1}, {13.5, 13.62, 0.9}, {13.8, 13.92, 0.9}, {14.25, 14.31, 0.8}}
-- The window opens and is shut again, the lines come in between
local OPEN, TEXT, LAST_LINE, SHUT = 2.66, 3, 11.5, 13.2
-- Measured in the game: the bar grows, the window slides out of it, slides back, the bar shrinks
local GROW, SLIDE, BACK, SHRINK = 0.17, 0.2, 0.3, 0.25
-- When the core is told, and the burst it answers for: early enough for its silence before that and the way there and
-- back, see LEAD_S in landfill.py. The second call comes while the last line stands still, so a small jump is not seen.
local CALLS = {{0.2, "begin", 1}, {11.5, "end", 13.5}}
local PATIENCE = 0.8  -- so long the picture waits for the answer, once
local FILE = "glitch.json"

local glitch = {send = function() end, warn = function() end, lines = function() return {} end, title = function() return "ATTENTION" end}
local clock, part, line, call, effect, main, only, stopAt, waited, deaf, awaited, trial
local number = os.time()
local display, window, unplaced

local function healthy(player)
  local ok, health = pcall(function()
    return Game.GetStatPoolsSystem():GetStatPoolValue(player:GetEntityID(), gamedataStatPoolType.Health, true)
  end)
  local known, low = pcall(function() return TweakDB:GetFlat("player.hitVFX.lowHealthThreshold") end)
  if not known or type(low) ~= "number" or low <= 0 then low = HEALTHY end
  return not ok or type(health) ~= "number" or health >= low
end

local function off()
  if not effect then return end
  local name = effect
  effect = nil
  pcall(function()
    local player = Game.GetPlayer()
    if player then GameObjectEffectHelper.StopEffectEvent(player, CName.new(name)) end
  end)
end

local failed = false
local function on(strength)
  local ok, problem = pcall(function()
    local player = Game.GetPlayer()
    if not player then return end
    local settings = worldEffectBlackboard.new()
    settings:SetValue(CName.new("health_state"), 1 - strength)  -- 0 is the worst
    effect = only or main
    GameObjectEffectHelper.StartEffectEvent(player, CName.new(effect), false, settings)
  end)
  if ok then return end
  effect = nil
  if not failed then print("[ARCHIE] Picture disturbance not shown: " .. tostring(problem)) end
  failed = true
end

local function tell(what)
  number = number + 1
  return glitch.send({kind = "LANDFILL", part = what, id = number, trial = trial, sampled_at = os.time()}) and number or nil
end

-- The game itself has to lay the file down: Mod Organizer shows it no files that others add while it runs.
function glitch.prepare()
  local file, problem = io.open(FILE, "wb")
  if file then file:close() else print("[ARCHIE] No noise at the landfill: " .. tostring(problem)) end
end

-- V will soon wake up: the core makes ready
function glitch.ready() tell("ready") end

function glitch.running() return clock ~= nil end

-- The subtitle display, it knows the way to the picture the window belongs into
function glitch.attach(controller) display, window = controller, nil end

function glitch.detach() display, window = nil, nil end

local function shut()
  local old = window
  window = nil
  if old then pcall(function() old:Close() end) end
end

-- Made as soon as the clock begins, so that the lettering is loaded in time
local function make()
  shut()
  unplaced = 0
  local ok, problem = pcall(function()
    if not display or not IsDefined(display) then error("no subtitle display") end
    local lines = {}
    for index, entry in ipairs(glitch.lines()) do lines[index] = entry[1] end
    window = display:ArchieOpenWindow(glitch.title(), lines)
    if not window then error("not made") end
  end)
  if not ok then
    window = nil
    print("[ARCHIE] Error window not available, the plain message comes instead: " .. tostring(problem))
  end
end

function glitch.stop()
  if clock then tell("stop") end
  clock, awaited = nil, nil
  off()
  shut()
end

-- from: 0, or OPEN for the window and the long disturbance alone. name: another effect, from the console
function glitch.start(from, name, try)
  glitch.stop()
  local player = Game.GetPlayer()
  if not player then return end
  clock, part, line, call, waited, deaf, awaited, only, trial = from or 0, 0, 0, 0, 0, false, nil, name, try or nil
  stopAt = clock > 0 and SHUT or PARTS[#PARTS][2]
  if clock > 0 then
    call = #CALLS
    while PARTS[part + 1] and PARTS[part + 1][1] < clock do part = part + 1 end
  end
  main = healthy(player) and RED or HACKING
  make()
end
glitch.OPEN = OPEN

-- V has already dug out: only the last line is left. false if the text had not begun, then nothing has been shown
function glitch.hurry()
  if not clock or stopAt == SHUT then return true end
  if clock < TEXT then glitch.stop() return false end
  if clock < LAST_LINE then clock = LAST_LINE end
  return true
end

local function answer()
  local file = io.open(FILE, "rb")
  if not file then return nil end
  local text = file:read("*a")
  file:close()
  local ok, message = pcall(json.decode, text)
  if ok and type(message) == "table" and message.id == awaited and type(message["in"]) == "number" then return message["in"] end
end

local function limit(value) return math.max(0, math.min(1, value)) end

local function show(count)
  if not window or clock >= SHUT then return shut() end
  local bar = limit(math.min((clock - OPEN) / GROW, (SHUT - clock) / SHRINK))
  local slid = limit(math.min((clock - OPEN - GROW) / SLIDE, (SHUT - SHRINK - clock) / BACK))
  local ok, placed = pcall(function() return window:Show(display:ArchieScreen(), bar, slid, count, math.max(0, clock)) end)
  if ok and placed then
    if unplaced then pcall(function() print("[ARCHIE] Error window: " .. window:Report()) end) end
    unplaced = nil
  elseif not ok or clock >= OPEN then
    unplaced = (unplaced or 0) + 1
    if ok and unplaced < 10 then return end  -- the game needs a few pictures to know where it is
    print("[ARCHIE] Error window not shown, the plain message comes instead: " .. tostring(ok and "no place" or placed))
    shut()
  end
end

local function step(delta)
  clock = clock + delta
  local coming = CALLS[call + 1]
  if coming and clock >= coming[1] then
    call = call + 1
    if not deaf then awaited = tell(coming[2]) end
  end
  if awaited then
    local burst = CALLS[call][3]
    local seconds = answer()
    if seconds then
      awaited = nil
      clock = math.max(burst - seconds, clock - 0.5)
    elseif clock >= burst then  -- wait with the picture
      clock, waited = burst - 0.001, waited + delta
      if waited > PATIENCE then
        awaited, deaf = nil, true
        tell("stop")
        print("[ARCHIE] No noise at the landfill, the core does not answer")
      end
    end
  end
  local now = PARTS[part]
  if effect and now and clock >= now[2] then off() end
  if PARTS[part + 1] and clock >= PARTS[part + 1][1] and clock < stopAt then
    off()
    part = part + 1
    on(PARTS[part][3])
  end
  local lines, at, shown = glitch.lines(), TEXT, 0
  for index, entry in ipairs(lines) do
    if clock >= at then shown = index end
    at = at + entry[2]
  end
  show(shown)
  if not window and shown > line and clock < SHUT then
    line = shown
    local ok, problem = pcall(glitch.warn, lines[shown][1], lines[shown][2], shown > 1)
    if not ok then print("[ARCHIE] Error message not shown: " .. tostring(problem)) end
  end
  if clock >= stopAt then
    clock, awaited = nil, nil
    off()
    shut()
  end
end

-- Every frame
function glitch.update(delta)
  if not clock then return end
  local ok, problem = pcall(step, delta)
  if not ok then
    glitch.stop()
    print("[ARCHIE] Landfill: " .. tostring(problem))
  end
end

return glitch
