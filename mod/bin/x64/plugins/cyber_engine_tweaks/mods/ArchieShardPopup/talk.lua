-- Is somebody talking right now? Many conversations of the game are no story scene for it, so that scene tier and
-- phone call do not tell. Here the spoken lines themselves count, as the game hands them to its subtitles, whether
-- these are switched on or not, and the list of answers V can choose from. Read only.
-- level(): 0 = no, 1 = somebody nearby speaks, 2 = V is part of the conversation, or Johnny speaks
-- johnny(): the type of Johnny's line while he speaks, else nil. A.R.C.H.I.E. never talks into his words.
-- passing(): "Johnny" or "V" while one of them drops a passing remark at the wheel ("not so fast"). That is no conversation
-- (m4mF, 2026-12-27): level() stays 0. Known by its shape, not by its words: a repeated line proves nothing, since after
-- loading a save the lines of a job are repeated too.
-- driving(): given by init.lua, true while V is at the wheel, in no scene and not on the phone
-- prompt(): given by init.lua, true while an open choice only waits for V's hand, not for an answer, see book.lua
-- listener(who, text): gets every line of a conversation, see johnny.lua

-- Not: passers-by (OverHead), radio, television
local SPOKEN = {Regular = true, Holocall = true, OwnerlessRegular = true, AlwaysCinematicNoSpeaker = true}
-- Johnny counts with every other type as well, only not when he comes from a radio or a screen.
local ON_AIR = {Radio = true, GlobalTV = true, GlobalTVAlwaysVisible = true}
-- In the talks inside V's head the lines come without a readable type, V's own answers too (log of 2026-12-27)
local UNTYPED = {[""] = true, None = true}
-- As he is called in the languages of the game
local JOHNNY = {"johnny", "silverhand", "Джонни", "Джонні", "ジョニー", "强尼", "強尼", "조니", "جوني", "จอห์นนี่"}
local PAUSE = 2         -- between two lines the conversation goes on
local JOHNNY_PAUSE = 4  -- he likes to add something
local LINE, LONGEST = 4, 20
local PASSING, ALONE = 5, 15  -- one line no longer than this, and nobody in a conversation for so long before it
local CHOOSING = 120    -- V may think about an answer for this long

local level, left, choosing = 0, 0, 0
local johnnyLeft, johnnyType = 0, nil
local passingLeft, passingText, passingWho, passingType = 0, nil, nil, nil
local quiet = 0  -- since the last line that counts
local failed, seen, leftOut = false, false, {}

local function try(fn)
  local ok, value = pcall(fn)
  if ok then return value end
  return nil
end

local function answersOpen()
  local ok, open = pcall(function()
    local id = Game.GetAllBlackboardDefs().UIInteractions
    return #FromVariant(Game.GetBlackboardSystem():Get(id):GetVariant(id.DialogChoiceHubs)).choiceHubs > 0
  end)
  return ok and open
end

local function byV(line)
  return try(function() return line.speaker:IsPlayer() end) == true or try(function() return line.speakerName end) == "V"
end

local function byJohnny(line)
  local name = try(function() return line.speakerName end)
  local record = try(function() return TDBID.ToStringDEBUG(line.speaker:GetRecordID()) end)
  for _, text in ipairs({type(name) == "string" and name or "", type(record) == "string" and record or ""}) do
    text = text:lower()
    for _, called in ipairs(JOHNNY) do
      if text:find(called, 1, true) then return true end
    end
  end
  return false
end

local talk = {}

-- A single short line at the wheel. With the second one, an answer or a choice it is a conversation after all.
local function inPassing(who, kind, text, seconds)
  if type(text) ~= "string" or text == "" then return false end
  if passingLeft > 0 then return who == passingWho and text == passingText end  -- on a second display
  if not who or level > 0 or quiet < ALONE or type(seconds) ~= "number" or not (seconds > 0 and seconds <= PASSING)
    or not (talk.driving and try(talk.driving) == true) or answersOpen() then return false end
  passingLeft, passingText, passingWho, passingType = seconds + JOHNNY_PAUSE, text, who, who == "Johnny" and kind or nil
  return true
end

local function noPassing() passingLeft, passingText, passingWho, passingType = 0, nil, nil, nil end

-- BaseSubtitlesGameController.OnShowDialogLine
function talk.onLines(_, value)
  local lines = type(value) == "table" and value or try(function() return FromVariant(value) end)
  if type(lines) ~= "table" then
    if not failed then print("[ARCHIE] Spoken lines not readable") end
    failed = true
    return
  end
  for _, line in ipairs(lines) do
    -- His own subtitles (subtitles.lua) are no conversation, or he would silence himself.
    local own = try(function() return line.speakerName end) == "A.R.C.H.I.E."
    local kind = try(function() return line.type.value end) or ""
    local johnny = not own and not ON_AIR[kind] and byJohnny(line)
    local v = not own and byV(line)
    if v and not SPOKEN[kind] and not UNTYPED[kind] and not leftOut[kind] then
      leftOut[kind] = true
      print("[ARCHIE] A line by V does not count as conversation, type " .. kind)
    end
    if not own and (SPOKEN[kind] or johnny or v and UNTYPED[kind]) then
      local seconds = try(function() return line.duration end)
      local text = try(function() return line.text end)
      if talk.listener then talk.listener(johnny and "Johnny" or v and "V" or "Other", text) end
      if not inPassing(johnny and "Johnny" or v and "V" or nil, kind, text, seconds) then
        if type(seconds) ~= "number" or not (seconds > 0) then seconds = LINE end
        seconds = math.min(seconds, LONGEST)
        if johnny then johnnyType = kind elseif v and passingType then johnnyType = passingType end
        noPassing()
        if johnny or (v and johnnyType) then johnnyLeft = math.max(johnnyLeft, seconds + JOHNNY_PAUSE) end
        left = math.max(left, seconds + PAUSE, johnnyLeft)
        level = math.max(level, (v or johnny) and 2 or 1)
        choosing, quiet = 0, 0
      end
      if not seen then
        seen = true
        print("[ARCHIE] Spoken lines are readable")
      end
    end
  end
end

function talk.update(delta)
  if passingLeft > 0 then
    if answersOpen() then  -- V may answer: it was no passing remark
      level, left, johnnyType = 2, PAUSE, passingType
      noPassing()
    else
      passingLeft = passingLeft - delta
      if passingLeft <= 0 then noPassing() end
    end
  end
  quiet = level == 0 and quiet + delta or 0
  if level == 0 then return end
  left, johnnyLeft = left - delta, johnnyLeft - delta
  if choosing < CHOOSING and answersOpen() and not (talk.prompt and try(talk.prompt) == true) then
    choosing = choosing + delta
    level, left = 2, math.max(left, PAUSE)
    if johnnyType then johnnyLeft = math.max(johnnyLeft, PAUSE) end
  elseif left <= 0 then
    level, left, choosing = 0, 0, 0
  end
  if johnnyLeft <= 0 then johnnyLeft, johnnyType = 0, nil end
end

function talk.reset()
  level, left, choosing, johnnyLeft, johnnyType, quiet = 0, 0, 0, 0, nil, 0
  noPassing()
end

function talk.level() return level end

function talk.johnny() return johnnyType end

function talk.passing() return passingWho end

return talk
