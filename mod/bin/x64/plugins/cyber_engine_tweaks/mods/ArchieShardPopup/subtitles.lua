-- What A.R.C.H.I.E. says, shown by the game's own subtitles: same place, look, text size and background, and only
-- if they are switched on in the game's settings. The core writes the words into subtitle.json at the moment
-- their sound is played, see subtitles.py. Nothing is saved.

local FILE, NAME = "subtitle.json", "A.R.C.H.I.E."
local EVERY = 0.05   -- seconds between two looks into the file
local SILENT = 3     -- the core renews a subtitle every second; if it does not, it has ended or crashed
local FIRST_ID = 178000000000000  -- the game knows a line by its number; these are only ours

local controller, way
local elapsed, quiet, content = 0, 0, ""
local current, shown, count = nil, nil, 0
local failed = false
local toldAt

local subtitles = {}

local function lineData(id, text)
  local line = scnDialogLineData.new()
  line.id = id
  line.text = text
  line.type = scnDialogLineType.OwnerlessRegular
  line.speakerName = NAME
  line.isPersistent = false
  line.duration = 5
  -- The game takes lines without a speaker away together with other people's, so V counts as his.
  pcall(function() line.speaker = Game.GetPlayer() end)
  return line
end

-- Second way, if the subtitle display was not caught when it was made (all mods reloaded, changed by a patch)
local function overBlackboard(slot, values, kind)
  local ui = Game.GetAllBlackboardDefs().UIGameData
  Game.GetBlackboardSystem():Get(ui):SetVariant(ui[slot], ToVariant(values, "array:" .. kind), true)
end

local function through(direct, slot, values, kind)
  if controller and IsDefined(controller) then
    local ok, problem = pcall(function() controller[direct](controller, values) end)
    if ok then return "display" end
    print("[ARCHIE] " .. direct .. " failed: " .. tostring(problem))
    controller = nil
  end
  overBlackboard(slot, values, kind)
  return "blackboard"
end

local function hide()
  if not shown then return end
  local id = shown
  shown = nil
  through("HideDialogLine", "HideDialogLine", {id}, "CRUID")
end

local function show(text)
  if not Game.GetPlayer() then return end
  count = count + 1
  local id = CRUID(FIRST_ID + count)
  local used = through("ShowDialogLines", "ShowDialogLine", {lineData(id, text)}, "scnDialogLineData")
  shown = id
  if used ~= way then
    way = used
    print("[ARCHIE] Subtitles go to the game (" .. used .. ")")
  end
end

local function read()
  local file = io.open(FILE, "rb")
  if not file then return nil end
  local text = file:read("*a")
  file:close()
  return text
end

local function look(seconds)
  local new = read()
  if not new or new == content then
    quiet = quiet + seconds
    if quiet > SILENT and shown then current = nil hide() end
    return
  end
  local ok, message = pcall(json.decode, new)
  if not ok or type(message) ~= "table" then return end  -- just being written
  content, quiet = new, 0
  toldAt = type(message.told_at) == "number" and message.told_at or nil
  if message.id == current then return end
  current = message.id
  hide()
  if type(message.text) == "string" and message.text ~= "" then show(message.text) end
end

-- The game itself has to lay the file down: Mod Organizer shows it no files that others add while it runs.
function subtitles.start()
  local file, problem = io.open(FILE, "wb")
  if file then file:close() else print("[ARCHIE] Subtitles not available: " .. tostring(problem)) end
end

-- When the core was last through with the scene after "Automatic Love" (os.time), see voices.lua
function subtitles.told() return toldAt end

-- Can his words be heard right now? Also if the game's subtitles are switched off, see duck.lua
function subtitles.speaking() return shown ~= nil end

function subtitles.attach(display) controller, shown = display, nil end

function subtitles.detach() controller, shown = nil, nil end

function subtitles.update(delta)
  elapsed = elapsed + delta
  if elapsed < EVERY then return end
  local seconds = elapsed
  elapsed = 0
  local ok, problem = pcall(look, seconds)
  if not ok and not failed then
    failed = true
    print("[ARCHIE] Subtitle not shown: " .. tostring(problem))
  end
end

return subtitles
