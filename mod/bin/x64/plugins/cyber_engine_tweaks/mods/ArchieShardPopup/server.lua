-- "Virtual Insanity": the servers next to Judy's workshop. When V comes through there after the talk with Judy, he asks to
-- look at a test recording. The quest graph (archie-quests, side.questphase) brings the journal entry, ArchieServer.reds the
-- choice and the key. Here is what both wait for: where V is, and what goes on around.
-- Once he has asked, the job stays open until V has used the server, however long that takes.
local QUEST = "quests/minor_quest/archie_side_virtual_insanity"
local OBJECTIVE = QUEST .. "/main/obj_server"
local JOB = "quests/main_quest/act_01/q105_dollhouse"
local AFTER_JUDY = JOB .. "/lizzies/leave_lizzies"
local AWAKE = 100
-- In front of the last cabinet in the corner: V's position in m4mF's ManualSave-39.
local SPOT = {x = -1182.9, y = 1572.3, z = 18.9}
local ROOM = 13          -- so near, he begins to ask
local REACH = 1.7        -- so near, V can use the server
local CLOSE, LINGER = 1.1, 4  -- so near for so long, it does not matter where V looks
local GONE, FLOOR = 40, 5     -- further away or on another floor: V has left
local SILENCE = 4        -- so long nobody has spoken
local RAIN = 8           -- so long V has stood in the rain
local EVERY = 0.5

local elapsed, silent, wet, standing = 0, 0, 0, 0
local before, retrack, wentAway = nil, false, false
local told = {}

local function try(fn)
  local ok, value = pcall(fn)
  if ok then return value end
  return nil
end

local function once(message)
  if not told[message] then print("[ARCHIE] " .. message) end
  told[message] = true
end

local function get(name) return Game.GetQuestsSystem():GetFactStr(name) end
local function set(name, value) Game.GetQuestsSystem():SetFactStr(name, value) end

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

-- His entry is tracked by itself, for the route. Afterwards V follows again what V followed before, unless V has
-- chosen something else meanwhile.
local function trackAgain()
  local journal = Game.GetJournalManager()
  local now = journal:GetTrackedEntry()
  if now and journal:GetEntryState(now).value == "Active" then return end
  if before and journal:GetEntryState(before).value == "Active" then return journal:TrackEntry(before) end
  local job = journal:GetEntryByString(JOB, "gameJournalQuest")
  if not job or journal:GetEntryState(job).value ~= "Active" then return end
  for _, phase in ipairs(children(journal, job)) do
    for _, objective in ipairs(children(journal, phase)) do
      return journal:TrackEntry(objective)
    end
  end
end

local function afterJudy()
  local left = state(AFTER_JUDY, "gameJournalQuestObjective")
  return left == "Active" or left == "Succeeded" or state(JOB, "gameJournalQuest") == "Succeeded"
end

-- V walks on without using the server: the job stays open, but the route leads back to what V followed before. Only once,
-- so that V can choose his job at any time later.
local function leaveForNow()
  wentAway = true
  local journal = Game.GetJournalManager()
  local now = journal:GetTrackedEntry()
  local active = before and journal:GetEntryState(before).value == "Active"
  if active and now and now:GetId() == "obj_server" then journal:TrackEntry(before) end
end

-- world: tier, call, fight, talk (0 = nobody speaks), send(step) is true if it worked
local function look(player, world, delta)
  local system = Game.GetScriptableSystemsContainer():Get("ArchieServer")
  if get("archie_awakening") ~= AWAKE or get("archie_left") ~= 1 or get("archie_synced") ~= 1 then
    return system and system:Offer(player, false)
  end
  if not system then return once("ArchieServer.reds is missing") end
  local quest = state(QUEST, "gameJournalQuest")
  if not quest then return once("Virtual Insanity is not in the journal") end
  local used = get("archie_side_used") ~= 0
  local quiet = world.tier <= 2 and not world.call and not world.fight and world.talk == 0
  silent = quiet and silent + delta or 0

  local at = player:GetWorldPosition()
  local away = math.sqrt((at.x - SPOT.x) ^ 2 + (at.y - SPOT.y) ^ 2)
  local above = math.abs(at.z - SPOT.z)
  local open = state(OBJECTIVE, "gameJournalQuestObjective") == "Active"

  standing = away <= CLOSE and standing + delta or 0
  local offered = open and not used and quiet and away <= REACH and above < 1.5
    and (standing >= LINGER or system:LooksAtCabinet(player) == true)
  system:Offer(player, offered)

  if retrack and not open and (used or quest ~= "Active") then
    retrack = false
    trackAgain()
  end
  if open then retrack = true end

  if used then
    if get("archie_side_end") == 0 then
      set("archie_side_end", 1)
      print("[ARCHIE] He looks at the test recording")
      world.send("look")
    end
    if get("archie_side_rain") == 0 and quest == "Succeeded" then
      wet = quiet and world.tier == 1 and system:StandsInTheRain(player) == true and wet + delta or 0
      if wet >= RAIN and world.send("rain") then set("archie_side_rain", 1) end
    end
    return
  end

  if get("archie_side_ask") ~= 0 then
    if open and before and not wentAway and (away > GONE or above > FLOOR) then leaveForNow() end
  elseif get("archie_side_end") == 0 and away <= ROOM and above < 3 and silent >= SILENCE and afterJudy() then
    before = Game.GetJournalManager():GetTrackedEntry()
    if world.send("ask") then set("archie_side_ask", 1) end
  end
end

-- world(): as above, only asked when it is needed
return function(delta, inWorld, player, world)
  if not inWorld then
    elapsed, silent, wet, standing, before, retrack, wentAway = 0, 0, 0, 0, nil, false, false
    return
  end
  elapsed = elapsed + delta
  if elapsed < EVERY then return end
  local passed = elapsed
  elapsed = 0
  local ok, problem = pcall(look, player, world(), passed)
  if not ok then once("Virtual Insanity: " .. tostring(problem)) end
end
