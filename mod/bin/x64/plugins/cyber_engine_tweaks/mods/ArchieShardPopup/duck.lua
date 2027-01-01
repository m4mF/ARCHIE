-- While A.R.C.H.I.E. speaks and V sits in a vehicle, the game turns its own sound down as it does for a conversation
-- in the car. His voice comes from outside the game, so it does not notice him by itself. These are the values the
-- game's own sound mix listens to while somebody speaks. No volume setting is touched and nothing is saved.
-- As soon as somebody in the game speaks, the values are the game's again.

local ACTIVE = "vo_dialog_active"                   -- 1 while a conversation is going on
local LOUDNESS = "rms_loudness_VO_Dialog_Important" -- how loud its voices are, in dB; the game measures it itself
local FLOOR, BASE, SPEECH = -96, -48, -20
local DOWN, UP = 0.25, 0.7   -- seconds to become quieter and to come back
local BETWEEN = 1.5          -- it stays quiet between two sentences
local AGAIN = 0.5            -- seconds between two looks for the vehicle, and until the values are repeated
local NEARBY = 20            -- longest wait for people who merely talk nearby

local depth, since, look, repeated, waited = 0, BETWEEN, 0, 0, 0
local inside, told, failed = false, false, false

local duck = {}

local function set(value)
  local ok, problem = pcall(function()
    local audio = Game.GetAudioSystem()
    audio:GlobalParameter(ACTIVE, value)
    audio:GlobalParameter(LOUDNESS, value > 0 and BASE + (SPEECH - BASE) * value or FLOOR)
  end)
  if not ok and not failed then
    failed = true
    print("[ARCHIE] The game's sound cannot be turned down: " .. tostring(problem))
  end
end

local function mounted()
  local ok, vehicle = pcall(function() return Game.GetMountedVehicle(Game.GetPlayer()) end)
  if not ok then ok, vehicle = pcall(function() return Game.GetPlayer():GetMountedVehicle() end) end
  return ok and vehicle ~= nil
end

-- Every frame. speaking: his words can be heard right now; level: talk.level(), somebody in the game speaks
function duck.update(delta, speaking, level)
  since = speaking and 0 or since + delta
  local wanted = since < BETWEEN
  if not wanted and depth == 0 then
    look = 0
    return
  end
  look = look - delta
  if look <= 0 then look, inside = AGAIN, mounted() end
  wanted = wanted and inside
  if depth > 0 and level > 0 then
    waited = waited + delta
    if level > 1 or waited < NEARBY then return end
  elseif level == 0 then
    waited = 0
  end
  if level > 0 then wanted = false end
  local before = depth
  depth = wanted and math.min(1, depth + delta / DOWN) or math.max(0, depth - delta / UP)
  repeated = repeated + delta
  if depth == before and (depth == 0 or repeated < AGAIN) then return end
  repeated = 0
  set(depth)
  if depth == 1 and not told and not failed then
    told = true
    print("[ARCHIE] Music and engine are turned down while he speaks in a vehicle")
  end
end

-- The mods are loaded again or the game ends
function duck.stop()
  if depth > 0 then set(0) end
  depth, since = 0, BETWEEN
end

return duck
