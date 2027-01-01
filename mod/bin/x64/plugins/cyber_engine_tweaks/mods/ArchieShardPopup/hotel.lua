-- "The Memory Remains": after "M'ap Tann Pèlen" V steps out of Placide's hotel, there the quest completes and he speaks (idea by
-- m4mF, 2026-12-27). The quest graph (archie-quests, memories.questphase) brings the objective with marker and route and
-- waits for the fact archie_hotel_left. Here is when V is outside, and that the route leads on to the main job afterwards.
local QUEST = "quests/minor_quest/archie_12_memory"
local OBJECTIVE = QUEST .. "/main/obj_hotel"
local MAIN = "quests/main_quest/act_01/"
local BEFORE = MAIN .. "q110_01_voodooboys"
local NEXT = MAIN .. "q110_voodoo"
local EXIT = NEXT .. "/03_mall_job/01_exit_the_hotel"  -- the game's own objective for the same way
local AWAKE = 100
local SPOT = {x = -1864.0, y = -1875.9, z = 43.5}  -- as in texts.py
local THERE, FLOOR = 6, 3
local FAR = 120  -- V left some other way
local TRIES = 60 -- the next step of the main job may take a moment, two tries a second

local hotel = {onLeft = function() end}
local working, before, retrack, tries, told = false, nil, false, 0, {}

local function once(message)
  if not told[message] then print("[ARCHIE] " .. message) end
  told[message] = true
end

local function fact(name) return Game.GetQuestsSystem():GetFactStr(name) end

local function state(path, class)
  local journal = Game.GetJournalManager()
  local entry = journal:GetEntryByString(path, class)
  return entry and journal:GetEntryState(entry).value or nil
end

local function children(journal, entry)
  local filter = (JournalRequestStateFilter or gameJournalRequestStateFilter).new()
  filter.active = true
  local results = {journal:GetChildren(entry, filter)}
  for i = 1, 3 do
    if type(results[i]) == "table" then return results[i] end
  end
  return {}
end

-- Is something open being followed? If not, what V followed before, or else the main job. True once that is settled.
local function trackAgain(journal)
  local now = journal:GetTrackedEntry()
  if now and journal:GetEntryState(now).value == "Active" then return true end
  if before and journal:GetEntryState(before).value == "Active" then
    journal:TrackEntry(before)
    return true
  end
  local job = journal:GetEntryByString(NEXT, "gameJournalQuest")
  if not job or journal:GetEntryState(job).value ~= "Active" then return false end
  for _, phase in ipairs(children(journal, job)) do
    for _, objective in ipairs(children(journal, phase)) do
      journal:TrackEntry(objective)
      return true
    end
  end
  return false
end

local function outside(player)
  if state(EXIT, "gameJournalQuestObjective") == "Succeeded" then return true end
  local at = player:GetWorldPosition()
  local away = math.sqrt((at.x - SPOT.x) ^ 2 + (at.y - SPOT.y) ^ 2)
  return away <= THERE and math.abs(at.z - SPOT.z) <= FLOOR or away > FAR
end

local function look(player)
  working = false
  if fact("archie_awakening") ~= AWAKE then return end
  local quest = state(QUEST, "gameJournalQuest")
  if not quest or not state(OBJECTIVE, "gameJournalQuestObjective") then return end  -- no quests installed, or older ones
  if fact("archie_hotel_left") == 0 then
    local job = state(BEFORE, "gameJournalQuest")
    -- complete already: an older version of the mod, or he slept until long after that job
    if quest == "Succeeded" or (job == "Succeeded" or job == "Failed") and outside(player) then
      Game.GetQuestsSystem():SetFactStr("archie_hotel_left", 1)
      if quest ~= "Succeeded" then print("[ARCHIE] V is out of the hotel") end
      hotel.onLeft()
    end
  end
  local journal = Game.GetJournalManager()
  if state(OBJECTIVE, "gameJournalQuestObjective") == "Active" then
    retrack, tries = true, 0
  elseif retrack then
    tries = tries + 1
    if trackAgain(journal) or tries >= TRIES then retrack = false end
  else
    before = journal:GetTrackedEntry()
  end
  working = true
end

-- Twice a second
function hotel.update(inWorld, player)
  if not inWorld then
    working, before, retrack, tries = false, nil, false, 0
    return
  end
  local ok, problem = pcall(look, player)
  if not ok then once("The Memory Remains: " .. tostring(problem)) end
end

-- The core does not hear yet that the job is finished, or he would speak while V is still inside. If anything above fails,
-- nothing is held back.
function hotel.holds() return working and fact("archie_hotel_left") == 0 end

return hotel
