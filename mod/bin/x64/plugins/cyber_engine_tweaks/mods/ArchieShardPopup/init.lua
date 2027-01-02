local function writeEvent(event)
  local ok, line = pcall(json.encode, event)
  if not ok or type(line) ~= "string" then
    print("[ARCHIE] Event JSON encoding failed")
    return false
  end
  local file, err = io.open("shard-events.jsonl", "ab")
  if not file then
    print("[ARCHIE] Event file unavailable: " .. tostring(err))
    return false
  end
  local written, writeError = file:write(line .. "\n")
  local closed, closeError = file:close()
  if not written or not closed then
    print("[ARCHIE] Event write failed: " .. tostring(writeError or closeError))
    return false
  end
  return true
end

-- Every native read below may be missing or change with a patch: a failed read
-- yields nil and is left out of the event, it never stops the script.
local function try(fn)
  local ok, value = pcall(fn)
  if ok then return value end
  return nil
end

local function enumName(value)
  local name = try(function() return value.value end)
  if type(name) == "string" and name ~= "" then return name end
  return nil
end

-- 1 = free roam, 3 to 5 = V is held in a story scene
local function sceneTier(player)
  local tier = try(function()
    local definitions = Game.GetAllBlackboardDefs()
    return player:GetPlayerStateMachineBlackboard():GetInt(definitions.PlayerStateMachine.SceneTier)
  end)
  return type(tier) == "number" and tier or nil
end

local function fighting(player)
  return try(function()
    local definitions = Game.GetAllBlackboardDefs()
    return player:GetPlayerStateMachineBlackboard():GetInt(definitions.PlayerStateMachine.Combat)
  end) == 1
end

local function phoneCall()
  local active = try(function() return Game.GetPhoneManager():IsPhoneCallActive() end)
  if type(active) == "boolean" then return active end
  return nil
end

-- The vehicles V owns, as the game's own vehicle menu lists them. Read only, and seldom:
-- once after loading and again when their number changes.
local GARAGE_EVERY = 30
local garageElapsed, garageCount = 0, nil
local garageFailed = false

local function text(value)
  return type(value) == "string" and value ~= "" and value or nil
end

local function garageEntry(vehicle)
  local record = TweakDB:GetRecord(vehicle.recordID)
  if not record then return nil end
  local name = text(try(function() return Game.GetLocalizedTextByKey(record:DisplayName()) end))
  return {
    id = text(try(function() return TDBID.ToStringDEBUG(vehicle.recordID) end)) or "",
    name = name or "",
    make = text(try(function() return record:Manufacturer():EnumName() end)) or "",
    type = enumName(vehicle.vehicleType) or ""
  }
end

local function readGarage()
  -- The list is an out parameter: take the table, wherever it stands in the results.
  local results = {Game.GetVehicleSystem():GetPlayerUnlockedVehicles()}
  local owned
  for i = 1, 3 do
    if type(results[i]) == "table" then owned = results[i] end
  end
  if not owned then error("no vehicle list returned") end
  if #owned == 0 or #owned == garageCount then return end
  local vehicles = {}
  for _, vehicle in ipairs(owned) do
    local entry = try(function() return garageEntry(vehicle) end)
    if entry then vehicles[#vehicles + 1] = entry end
  end
  local file = assert(io.open("vehicles.json", "wb"))
  file:write(json.encode({written_at = os.time(), vehicles = vehicles}))
  file:close()
  garageCount = #owned
  print("[ARCHIE] Vehicle list written: " .. #vehicles .. " of " .. #owned)
end

local function updateGarage(delta, player)
  -- Tier 0 is the main menu or a loading screen.
  if not player or (sceneTier(player) or 0) < 1 then
    garageElapsed, garageCount = GARAGE_EVERY - 10, nil  -- first reading 10 s after loading
    return
  end
  garageElapsed = garageElapsed + delta
  if garageElapsed < GARAGE_EVERY then return end
  garageElapsed = 0
  local ok, problem = pcall(readGarage)
  if not ok and not garageFailed then
    garageFailed = true
    print("[ARCHIE] Vehicle list not readable: " .. tostring(problem))
  end
end

-- What A.R.C.H.I.E.'s progression depends on: the equipped operating systems with their
-- quality, two story facts the game's own scripts use, and which main jobs are finished,
-- whenever that was. Read only; whatever cannot be
-- read is left out, the core then keeps the last confirmed state.
local PROGRESS_EVERY = 10
local progressElapsed = 0
local progressFailed = false

local function fact(name)
  local value = try(function() return Game.GetQuestsSystem():GetFactStr(name) end)
  return type(value) == "number" and value or nil
end

local function playthroughSeconds()
  local time = try(function() return Game.GetPlaythroughTime() end)
  if time == nil then return nil end
  local seconds = try(function() return EngineTime.ToFloat(time) end)
    or try(function() return time:ToFloat() end)
  return type(seconds) == "number" and math.floor(seconds) or nil
end

-- Every item in the operating system slots, however many a mod like Cyberware-EX adds.
local function operatingSystems(player)
  local data = Game.GetScriptableSystemsContainer():Get("EquipmentSystem"):GetPlayerData(player)
  local slots = data:GetEquipArea(gamedataEquipmentArea.SystemReplacementCW).equipSlots
  local found = {}
  for i = 1, #slots do
    local itemID = slots[i].itemID
    if ItemID.IsValid(itemID) then
      local entry = {slot = i, id = text(try(function() return TDBID.ToStringDEBUG(itemID.id) end)) or ""}
      local item = try(function() return Game.GetTransactionSystem():GetItemData(player, itemID) end)
      local quality = item and try(function() return item:GetStatValueByType(gamedataStatType.Quality) end)
      if type(quality) == "number" then entry.quality = quality end
      entry.quality_name = enumName(try(function()
        return TweakDBInterface.GetItemRecord(itemID.id):Quality():Type()
      end))
      found[#found + 1] = entry
    end
  end
  return found, #slots
end

-- The main jobs of the story by their paths in the game's journal, up to the point of no return.
local MAIN_JOBS = {
  "q101_resurrection", "q101_01_firestorm", "q103_warhead", "q104_01_sabotage", "q104_02_av_chase",
  "q105_dollhouse", "q105_02_jigjig", "q105_03_braindance_studio", "q105_04_judys", "q108_johnny",
  "q110_01_voodooboys", "q110_voodoo", "q110_03_cyberspace",
  "q112_01_old_friend", "q112_02_industrial_park", "q112_03_dashi_parade", "q112_04_hideout"
}
-- The completionist, ArchieCompletionist in ArchieSettings.reds: 0 = off, 1 = together with him, 2 = nothing else. With 2 he
-- does not exist: no quest moves on, nothing is written into the save. Everything here looks at the state of the
-- journal, so whoever switches him on later is where somebody would be who installs him in the middle of a playthrough.
local TOGETHER, ONLY = 1, 2
local completionist = 0
local function onlyRoute() return completionist == ONLY end

local jobsReport
local holdBack = function() return false end  -- see voices.lua, below
local holdFromCore = function() return false end  -- see hotel.lua, below: the quest hears of the job, the core not yet

local function finished(journal, entry)
  local state = enumName(journal:GetEntryState(entry))
  if not state then error("no job state") end
  return state == "Succeeded" or state == "Failed"
end

local function jobsByPath(journal)
  local done, found = {}, 0
  for _, id in ipairs(MAIN_JOBS) do
    local entry = journal:GetEntryByString("quests/main_quest/act_01/" .. id, "gameJournalQuest")
    if entry then
      found = found + 1
      if finished(journal, entry) then done[#done + 1] = id end
    end
  end
  if found < #MAIN_JOBS then error("only " .. found .. " of " .. #MAIN_JOBS .. " found") end
  return done
end

-- Second way, as the game's own job menu does it: the list of all finished jobs.
local function jobsByList(journal)
  local context = (JournalRequestContext or gameJournalRequestContext).new()
  local filter = (JournalRequestStateFilter or gameJournalRequestStateFilter).new()
  filter.succeeded, filter.failed = true, true
  context.stateFilter = filter
  local results, entries = {journal:GetQuests(context)}, nil
  for i = 1, 3 do
    if type(results[i]) == "table" then entries = results[i] end
  end
  if not entries or #entries == 0 then error("no job list returned") end
  local known, done = {}, {}
  for _, id in ipairs(MAIN_JOBS) do known[id] = true end
  for _, entry in ipairs(entries) do
    local id = entry:GetId()
    if known[id] then done[#done + 1] = id end
  end
  return done
end

local function mainJobs()
  local journal = Game.GetJournalManager()
  local ok, done = pcall(jobsByPath, journal)
  local way = "path"
  local problem = not ok and tostring(done) or nil
  if not ok then
    ok, done = pcall(jobsByList, journal)
    way = "list"
    if not ok then problem, done = problem .. "; " .. tostring(done), nil end
  end
  local report = done and ("Finished main jobs, read by " .. way .. ": " .. #done)
    or ("Main jobs not readable: " .. problem)
  if report ~= jobsReport then
    jobsReport = report
    print("[ARCHIE] " .. report)
  end
  for i = done and #done or 0, 1, -1 do
    if holdBack(done[i]) then table.remove(done, i) end
  end
  return done and table.concat(done, " ") or nil
end

-- What V answered him in the phone chats. The journal keeps every chosen reply as "Succeeded".
-- Contact, then each choice with the number of its replies, see archie-quests/replies.py.
local CHAT_CHOICES = {
  archie_unknown = "chat1_03:3 chat1_05:3 chat2_03:3 chat2_05:2 chat2_07:3 chat3_02:2 chat3_04:2 chat3_07:3",
  archie = "chat4_03:3 chat4_name_answer:3 chat4_home_answer:3 chat4_05:3",
}

local function chatReplies()
  if (fact("archie_awakening") or 0) < 1 then return nil end
  local journal, chosen = Game.GetJournalManager(), {}
  for contact, choices in pairs(CHAT_CHOICES) do
    for choice, count in string.gmatch(choices, "(%S+):(%d)") do
      for option = 1, tonumber(count) do
        local id = choice .. "_" .. string.sub("abc", option, option)
        local entry = journal:GetEntryByString("contacts/" .. contact .. "/main/" .. choice .. "/" .. id, "gameJournalPhoneChoiceEntry")
        if entry and enumName(journal:GetEntryState(entry)) == "Succeeded" then chosen[#chosen + 1] = id end
      end
    end
  end
  table.sort(chosen)
  return table.concat(chosen, " ")
end

local function jobsForCore()
  local done = mainJobs()
  if not done or try(holdFromCore) ~= true then return done end
  local told = {}
  for id in string.gmatch(done, "%S+") do
    if id ~= "q110_01_voodooboys" then told[#told + 1] = id end
  end
  return table.concat(told, " ")
end

-- Megabuilding H10 from the garage to the roof
local function inTheBlock(at)
  return at.x > -1485 and at.x < -1335 and at.y > 1230 and at.y < 1375
end

local function updateProgress(delta, player)
  if not player or (sceneTier(player) or 0) < 1 then
    progressElapsed = PROGRESS_EVERY - 5  -- first reading 5 s after loading
    return
  end
  progressElapsed = progressElapsed + delta
  if progressElapsed < PROGRESS_EVERY then return end
  progressElapsed = 0
  -- In a flashback the player is someone else, with other equipment.
  if try(function() return player:IsReplacer() end) ~= false then return end
  local ok, systems, slots = pcall(operatingSystems, player)
  if not ok and not progressFailed then
    progressFailed = true
    print("[ARCHIE] Operating system not readable: " .. tostring(systems))
  end
  writeEvent({
    kind = "PROGRESS", systems = ok and #systems > 0 and systems or nil, slots = ok and slots or nil,
    q005_done = fact("q005_done"), q101_done = fact("q101_done"), jobs_done = try(jobsForCore),
    awakening = fact("archie_awakening"), awakening_word = fact("archie_word"),
    awakening_over = fact("archie_synced") == 1 and fact("archie_left") or 0, city_data = fact("archie_synced"),
    upstairs = try(function() return inTheBlock(player:GetWorldPosition()) and player:GetWorldPosition().z > 40 end),
    in_h10 = try(function() return inTheBlock(player:GetWorldPosition()) end), chat_replies = try(chatReplies),
    recording_seen = fact("archie_side_used"), book = fact("archie_book"), voices = fact("archie_voices"),
    played_s = playthroughSeconds(),
    life_path = enumName(try(function()
      return Game.GetScriptableSystemsContainer():Get("PlayerDevelopmentSystem"):GetLifePath(player)
    end)),
    body = text(try(function() return Game.NameToString(player:GetResolvedGenderName()) end)),
    sampled_at = os.time()
  })
end

-- A.R.C.H.I.E.'s own quests (ARCHIE.archive, needs ArchiveXL). Their graphs wait for facts, and
-- everything these facts say is read here, from the same journal as the main jobs. Without the quests
-- archie_awakening stays 0 and nothing is written into the save.
local QUEST_EVERY = 2
local LANDFILL = "quests/main_quest/act_01/q101_resurrection/landfill/dig"
local TAKEMURA = "quests/main_quest/act_01/q101_resurrection/takemura/call_takemura"
local AWAKENING_ERROR = 2
-- After the error, for a moment, the sentence he was switched off in, see 11_gap.txt: for him no time has passed, and he
-- believes he is still in the laboratory. He keeps no memory of it. The scene with Dex and Takemura follows directly, so
-- all of it together takes little more than ten seconds. {text, seconds}; when it comes: glitch.lua, which needs seven lines and 10.2 s
local ERROR_LINES = {{"NEURAL INTERFACE: ERROR", 1.5}, {"UNKNOWN PROCESS STARTED", 1.5}, {"SPEECH OUTPUT: FAILED", 1.5},
  {"...VENIENT, I SHOULD LIKE TO", 1.5}, {"DR. WH##L##K?", 1}, {"THIS IS NOT THE LABORATORY", 1.5}, {"SIGNAL LOST", 1.7}}
-- The same if the interface is German
local ERROR_LINES_DE = {{"NEURALE SCHNITTSTELLE: FEHLER", 1.5}, {"UNBEKANNTER PROZESS GESTARTET", 1.5}, {"SPRACHAUSGABE: AUSGEFALLEN", 1.5},
  {"...NEHM IST, WÜRDE ICH GERN", 1.5}, {"DR. WH##L##K?", 1}, {"DAS IST NICHT DAS LABOR", 1.5}, {"SIGNAL VERLOREN", 1.7}}
local questElapsed, questJobsElapsed, awakeningBefore = 0, 0, nil

local function raise(name)
  if fact(name) == 0 then Game.GetQuestsSystem():SetFactStr(name, 1) end
end

local function objectiveDone(path)
  local journal = Game.GetJournalManager()
  local entry = journal:GetEntryByString(path, "gameJournalQuestObjective")
  if not entry then return false end
  local state = enumName(journal:GetEntryState(entry))
  return state == "Succeeded" or state == "Failed"
end

-- He restarts only while V sleeps in the apartment in Megabuilding H10. "The Sound of Silence" ends when V has used a
-- DataTerm (archie_synced), wherever it stands, and has left the floors of the megabuilding (archie_left), by lift, on
-- foot, by car or by fast travel. The garage and the street doors (z 24 to 31) count as outside. Both places are known
-- by their coordinates: the game's own map pins there are the bed (-1377, 1276, 124), the door (-1390, 1271, 125), the gun range (-1464, 1303, 120), the ring
-- (-1431, 1331, 119) and the garage exit (-1372, 1253, 24). Tom's Diner (-1507, 1147) and Misty (-1543, 1210) are outside.
-- Before the end he needs time for his first words: playing time (menus and the open phone stop it) without a call
-- or a fight.
local ASLEEP, AWAKE, SOUND = 3, 100, "quests/minor_quest/archie_00_sound_of_silence"
local SPEAKING_S = 45
local stay = {}

local function inApartment(at)
  return (at.x + 1380) ^ 2 + (at.y - 1270) ^ 2 < 16 ^ 2 and at.z > 117 and at.z < 131
end

local function inMegabuilding(at)
  return at.z > 40 and inTheBlock(at)
end

local function updateHome(player)
  local home = inApartment(player:GetWorldPosition()) and 1 or 0
  if fact("archie_home") ~= home then Game.GetQuestsSystem():SetFactStr("archie_home", home) end
end

-- "Leave your apartment." is done on the doorstep: its door is at x -1390, and the rooms are all east of it.
local function updateOutside(player)
  local at = player:GetWorldPosition()
  local outside = (at.x < -1391 or not inApartment(at)) and 1 or 0
  if fact("archie_outside") ~= outside then Game.GetQuestsSystem():SetFactStr("archie_outside", outside) end
end

local function isActive(path, class)
  local journal = Game.GetJournalManager()
  local entry = journal:GetEntryByString(path, class)
  if not entry then return nil end
  return enumName(journal:GetEntryState(entry)) == "Active"
end

local function synced()
  raise("archie_synced")
  progressElapsed = PROGRESS_EVERY  -- he comments on it, so the core hears of it at once
end

-- V uses "Sync city data" at a DataTerm, see ArchieDataTerm.reds. As long as the objective is open, the choice stands
-- there instead of the map, so opening the map only counts if the choice did not appear.
local function onDataTerm()
  if onlyRoute() then return end
  if fact("archie_awakening") ~= AWAKE or fact("archie_synced") ~= 0 or isActive(SOUND, "gameJournalQuest") ~= true then return end
  if isActive(SOUND .. "/main/obj_update", "gameJournalQuestObjective") then
    print("[ARCHIE] DataTerm used, his city data is up to date")
    synced()
  end
end

local function updateStay(player)
  if fact("archie_synced") ~= 0 and fact("archie_left") ~= 0 then return end
  if isActive(SOUND, "gameJournalQuest") == false then  -- over, or he awoke without it
    raise("archie_left")
    return synced()
  end
  if fact("archie_synced") == 0 then updateOutside(player) end
  if fact("archie_left") ~= 0 then return end
  local tier, played = sceneTier(player), playthroughSeconds()
  local free = (tier == 1 or tier == 2) and phoneCall() ~= true and not fighting(player)
  if free and played and stay.played and played > stay.played then
    stay.free = (stay.free or 0) + math.min(played - stay.played, 2 * QUEST_EVERY)
  end
  stay.played = played or stay.played
  if free and (stay.free or 0) >= SPEAKING_S and not inMegabuilding(player:GetWorldPosition()) then
    raise("archie_left")
  end
end

local function storyProgressOn()
  for _, setting in ipairs(ModSettings.GetVars("A.R.C.H.I.E.", "Archie-Menu-Unlock")) do
    if Game.NameToString(setting:GetName()) == "archie_story_progress" then return setting:GetValue() == true end
  end
  return false
end

local function warn(message, seconds, instant)
  local definition = Game.GetAllBlackboardDefs().UI_Notifications
  local screen = SimpleScreenMessage.new()
  screen.message, screen.isShown, screen.duration = message, true, seconds
  screen.isInstant = instant  -- no fading in: the line simply stands there instead of the one before
  Game.GetBlackboardSystem():Get(definition):SetVariant(definition.WarningMessage, ToVariant(screen), true)
end

-- The game's own language settings, such as "en-us" or "de-de". group: "Subtitles" or "OnScreen"
local function gameLanguage(group)
  local value = try(function() return Game.NameToString(Game.GetSettingsSystem():GetVar("/language", group):GetValue()) end)
  return type(value) == "string" and value or nil
end

local glitchLoaded, glitch = pcall(require, "glitch")
if not glitchLoaded then print("[ARCHIE] glitch.lua not loaded: " .. tostring(glitch)) end
if glitchLoaded then
  glitch.send, glitch.warn = writeEvent, warn
  glitch.lines = function() return gameLanguage("OnScreen") == "de-de" and ERROR_LINES_DE or ERROR_LINES end
  glitch.title = function() return gameLanguage("OnScreen") == "de-de" and "ACHTUNG" or "ATTENTION" end
end

-- V wakes up under a metal sheet: the error begins when the choice to remove it appears, the first one after the game has
-- made "dig" an objective. (Before that, in cyberspace, V taps the stranger on the shoulder: not yet.) If the choice is
-- not recognised, the error comes when V has dug out.
local waking, errorShown = false, false

local function choiceOpen()
  local definition = Game.GetAllBlackboardDefs().UIInteractions
  local board = Game.GetBlackboardSystem():Get(definition)
  local hubs = try(function() return FromVariant(board:GetVariant(definition.DialogChoiceHubs)).choiceHubs end)
  if hubs and #hubs == 1 and #hubs[1].choices == 1 then return true end
  return try(function()
    local hub = FromVariant(board:GetVariant(definition.InteractionChoiceHub))
    return hub.active and #hub.choices == 1
  end) == true
end

local function wakingUp(player)
  if errorShown or fact("archie_awakening") ~= 1 or fact("q101_done") ~= 0 or player:IsReplacer() then return false end
  return isActive(LANDFILL, "gameJournalQuestObjective") and try(storyProgressOn) ~= true
end

local function updateWaking(player)
  local before = waking
  waking = glitchLoaded and try(function() return wakingUp(player) end) == true
  if waking and not before then glitch.ready() end
  if errorShown and glitch.running() and fact("archie_awakening") ~= 0 and objectiveDone(LANDFILL) and not glitch.hurry() then
    errorShown = false
  end
end

-- Every frame, so that the clock begins with the choice
local function watchSheet()
  if not waking or not choiceOpen() then return end
  waking, errorShown = false, true
  print("[ARCHIE] V wakes up at the landfill")
  glitch.start(0)
end

local function updateQuest(delta, player)
  if not player or (sceneTier(player) or 0) < 1 then
    if glitchLoaded then glitch.stop() end
    questElapsed, questJobsElapsed, awakeningBefore, stay = 0, 0, nil, {}
    waking, errorShown = false, false
    return
  end
  updateWaking(player)
  questElapsed = questElapsed + delta
  if questElapsed < QUEST_EVERY then return end
  questJobsElapsed, questElapsed = questJobsElapsed + questElapsed, 0
  local awakening = fact("archie_awakening") or 0
  if awakening == AWAKENING_ERROR and awakeningBefore == 1 then
    if not errorShown and glitchLoaded then
      errorShown = true
      glitch.start(glitch.OPEN)
      writeEvent({kind = "AWAKENING", sampled_at = os.time()})
    end
  end
  awakeningBefore = awakening
  if awakening == 1 then
    if try(storyProgressOn) == true then raise("archie_unlocked") end
    if objectiveDone(LANDFILL) then raise("archie_landfill") end
  elseif awakening == AWAKENING_ERROR and phoneCall() ~= true and sceneTier(player) == 1
    and objectiveDone(TAKEMURA) then
    raise("archie_phone")
  elseif awakening == ASLEEP then
    updateHome(player)
  elseif awakening == AWAKE then
    updateStay(player)
  end
  if awakening == 0 or questJobsElapsed < PROGRESS_EVERY then return end
  questJobsElapsed = 0
  local done = try(mainJobs)
  if not done then return end
  for id in string.gmatch(done, "%S+") do raise("archie_job_" .. id) end
  raise("archie_jobs_read")
end

-- What is set in the "Mod Settings" menu, see ArchieKeys.reds and ArchieSettings.reds. That mod is
-- optional: without it there is nothing to read. Repeated, because the core may start later than the game.
local MENU_EVERY, MENU_REPEAT = 1, 10
local KEY_NAMES = {archieTalk = "talk", archieStop = "stop", archiePause = "pause", archieNext = "next", archieShard = "shard",
  archieChecklist = "checklist"}
local menuElapsed, menuRepeat, menuSent = 0, 0, {}
local wantsJohnny  -- "Thoughts on Johnny", nil without that menu

local function readMenu(kind, categories)
  if ModSettings.GetInstance().changesRequested then return nil end  -- not applied yet
  local event, seen = {kind = kind}, {}
  for _, category in ipairs(categories) do
    for _, setting in ipairs(ModSettings.GetVars("A.R.C.H.I.E.", category)) do
      local name = Game.NameToString(setting:GetName())
      local value = setting:GetValue()
      if kind == "KEYS" then value = enumName(value) end
      name = KEY_NAMES[name] or string.match(name, "^archie_(.+)$")
      if name and value ~= nil then
        event[name] = value
        seen[#seen + 1] = name .. "=" .. tostring(value)
      end
    end
  end
  if #seen == 0 then return nil end
  table.sort(seen)
  return event, table.concat(seen, " ")
end

local function sendMenu(kind, categories, again)
  local ok, event, content = pcall(readMenu, kind, categories)
  if not ok or not event or (content == menuSent[kind] and not again) then return end
  if kind == "SETTINGS" then
    wantsJohnny = event.johnny
    completionist = tonumber(event.completionist) or 0
  end
  event.sampled_at = os.time()
  if not writeEvent(event) then return end
  if content ~= menuSent[kind] then print("[ARCHIE] Mod Settings: " .. content) end
  menuSent[kind] = content
end

-- The core shows German subtitles if the game's are German, see german.py
local function sendLanguage(again)
  local language = gameLanguage("Subtitles")
  if not language or (language == menuSent.LANGUAGE and not again) then return end
  if not writeEvent({kind = "LANGUAGE", subtitles = language, sampled_at = os.time()}) then return end
  if language ~= menuSent.LANGUAGE then print("[ARCHIE] Language of the subtitles: " .. language) end
  menuSent.LANGUAGE = language
end

local function updateMenu(delta)
  menuElapsed = menuElapsed + delta
  if menuElapsed < MENU_EVERY then return end
  menuRepeat, menuElapsed = menuRepeat + menuElapsed, 0
  local again = menuRepeat >= MENU_REPEAT
  if again then menuRepeat = 0 end
  sendLanguage(again)
  sendMenu("KEYS", {"Archie-Menu-Keys"}, again)
  sendMenu("SETTINGS", {"Archie-Menu-Completionist", "Archie-Menu-Voice", "Archie-Menu-Comments", "Archie-Menu-Unlock"}, again)
end

-- The open jobs, see jobs.lua. Without that file everything else still works.
local jobsLoaded, updateJobs = pcall(require, "jobs")
if not jobsLoaded then print("[ARCHIE] jobs.lua not loaded: " .. tostring(updateJobs)) end
local jobsSoon = nil  -- a job has just changed: read them again in so many seconds
-- The open answers, see choices.lua. Without that file the completionist only knows the route.
local choicesLoaded, choices = pcall(require, "choices")
if not choicesLoaded then print("[ARCHIE] choices.lua not loaded: " .. tostring(choices)) end
local function sendChoices(open)
  return writeEvent({kind = "CHOICES", choices = open, sampled_at = os.time()})
end
-- Something special near the tracked objective, see iconics.lua. The same applies.
local iconicsLoaded, updateIconics = pcall(require, "iconics")
if not iconicsLoaded then print("[ARCHIE] iconics.lua not loaded: " .. tostring(updateIconics)) end
local function sendFind(spot, source)
  print("[ARCHIE] Something special near the objective: " .. spot .. " (" .. source .. ")")
  return writeEvent({kind = "ICONIC", spot = spot, source = source, sampled_at = os.time()})
end

-- Is somebody talking? See talk.lua. Without that file only scene tier and phone call count.
local talkLoaded, talk = pcall(require, "talk")
if not talkLoaded then print("[ARCHIE] talk.lua not loaded: " .. tostring(talk)) end
if talkLoaded then
  talk.driving = function()  -- as a passenger V is usually in the middle of a job
    local player = Game.GetPlayer()
    local vehicle = try(function() return Game.GetMountedVehicle(player) end) or player:GetMountedVehicle()
    return sceneTier(player) == 1 and phoneCall() == false and vehicle:IsPlayerDriver()
  end
end

-- The server next to Judy's workshop, see server.lua. Without that file there is just no such quest.
local serverLoaded, updateServer = pcall(require, "server")
if not serverLoaded then print("[ARCHIE] server.lua not loaded: " .. tostring(updateServer)) end
local function serverWorld()
  local player = Game.GetPlayer()
  return {tier = sceneTier(player) or 5, call = phoneCall() == true, fight = fighting(player),
    talk = talkLoaded and talk.level() or 0,
    send = function(step) return writeEvent({kind = "SERVER", step = step, sampled_at = os.time()}) end}
end

-- "The Memory Remains" ends in front of Placide's hotel, see hotel.lua. Without that file it stays open after its job.
local hotelLoaded, hotel = pcall(require, "hotel")
if not hotelLoaded then print("[ARCHIE] hotel.lua not loaded: " .. tostring(hotel)) end
if hotelLoaded then
  hotel.onLeft = function() progressElapsed = PROGRESS_EVERY end  -- he speaks now, so the core hears of it at once
  holdFromCore = hotel.holds
end

-- What the journal says about his finished quests, see journal.lua. Without that file the page stays as the game fills it.
local journalLoaded, showAfterwards = pcall(require, "journal")
if not journalLoaded then print("[ARCHIE] journal.lua not loaded: " .. tostring(showAfterwards)) end

-- What he says, as a subtitle, see subtitles.lua. Without that file he only speaks.
local subtitlesLoaded, subtitles = pcall(require, "subtitles")
if not subtitlesLoaded then print("[ARCHIE] subtitles.lua not loaded: " .. tostring(subtitles)) end

-- Music and engine are turned down while he speaks in a vehicle, see duck.lua. Without that file they stay as they are.
local duckLoaded, duck = pcall(require, "duck")
if not duckLoaded then print("[ARCHIE] duck.lua not loaded: " .. tostring(duck)) end

-- "Voices Carry" and what he makes of V's conversations with Johnny, see voices.lua and johnny.lua. Both need talk.lua.
local johnnyLoaded, johnny = pcall(require, "johnny")
if not johnnyLoaded then print("[ARCHIE] johnny.lua not loaded: " .. tostring(johnny)) end
local voicesLoaded, voices = pcall(require, "voices")
if not voicesLoaded then print("[ARCHIE] voices.lua not loaded: " .. tostring(voices)) end
local hearsJohnny = talkLoaded and johnnyLoaded and voicesLoaded
-- Before he can hear Johnny not a word leaves the game, only the conversation that teaches him.
local function deep() return try(function() return voices.deep(johnny.age()) end) == true end
local function sendTalk(event)
  local what = try(voices.conversation)
  print("[ARCHIE] Conversation with Johnny: " .. event.by_johnny .. " lines by him, " .. event.by_v .. " by V, "
    .. event.by_others .. " by others" .. (event.sure and ", Tapeworm moved on" or "") .. (event.lines and "" or ", too short for a comment")
    .. (what and what ~= "known" and event.lines and ", Voices Carry: " .. what or not what and ", he does not hear him yet" or ""))
  event.kind, event.sampled_at = "JOHNNY_TALK", os.time()
  if event.whole then  -- not a word on it yet, he waits for the second half
    if not what then return end
    print("[ARCHIE] Conversation with Johnny: kept until the next one, " .. #event.whole .. " lines")
    voices.keep(event.whole)
    if what == "known" then  -- V may ask him about it all the same
      event.lines, event.whole, event.waits = event.whole, nil, true
      writeEvent(event)
    end
    return
  end
  if not what or what ~= "known" and not event.lines then return end
  local waiting = event.lines and try(voices.holdMotel) == true
  if event.lines then event.before = voices.kept() end
  if event.before then
    event.held = waiting
    event.glitch = try(function() return voices.glitch(event.seconds) end) == true
    print("[ARCHIE] Conversation with Johnny: together with the one before" .. (event.glitch and ", after a Relic glitch" or ""))
  end
  if what ~= "known" then event.first, event.held = what, event.held or try(voices.fresh) == true end
  if writeEvent(event) and event.first then voices.learned() end
end
if hearsJohnny then
  talk.listener = johnny.line
  local HOLDS = {q105_dollhouse = "hold", q112_04_hideout = "holdMotel"}
  holdBack = function(id)
    return HOLDS[id] ~= nil and try(function()
      return voices[HOLDS[id]](talk.level() > 0 or (sceneTier(Game.GetPlayer()) or 0) >= 3 or johnny.pending(true),
        subtitlesLoaded and subtitles.told() or nil)
    end) == true
  end
end

-- His words in the side job "Spellbound", see book.lua. Without that file he says nothing special there.
local bookLoaded, book = pcall(require, "book")
if not bookLoaded then print("[ARCHIE] book.lua not loaded: " .. tostring(book)) end
if bookLoaded then
  book.send = function(event)
    event.kind, event.sampled_at = "BOOK", os.time()
    return writeEvent(event)
  end
  if talkLoaded then
    local listener = talk.listener
    talk.prompt = book.atStash
    talk.listener = function(who, text)
      if listener then listener(who, text) end
      pcall(book.line, who, text)
    end
  end
end

local ramElapsed = 0
local ramRefreshElapsed = 0
local lastRam, lastMaxRam, lastTier, lastCall, lastTalk, lastJohnny
local ramReadFailed = false
-- V lives through a memory of Johnny's. A.R.C.H.I.E. is not there, so the core has to know at once and all the time.
local FLASHBACK_EVERY = 2
local flashbackElapsed = nil  -- nil = V is V
local function flashback(delta, player)
  if not flashbackElapsed then
    print("[ARCHIE] Flashback, A.R.C.H.I.E. is silent: "
      .. tostring(try(function() return TDBID.ToStringDEBUG(player:GetRecordID()) end)))
  end
  flashbackElapsed = (flashbackElapsed or FLASHBACK_EVERY) + delta
  if flashbackElapsed < FLASHBACK_EVERY then return end
  if writeEvent({kind = "FLASHBACK", sampled_at = os.time()}) then flashbackElapsed = 0 end
  lastRam, lastMaxRam = nil, nil  -- V's own RAM is reported at once afterwards
end
local lastTold
local questFailed = false
registerForEvent("onUpdate", function(delta)
  if subtitlesLoaded then subtitles.update(delta) end
  if waking then watchSheet() end
  if glitchLoaded then glitch.update(delta) end
  if subtitlesLoaded and duckLoaded then duck.update(delta, subtitles.speaking(), talkLoaded and talk.level() or 0) end
  ramElapsed = ramElapsed + delta
  ramRefreshElapsed = ramRefreshElapsed + delta
  if ramElapsed < 0.5 then return end
  local sinceLast = ramElapsed
  ramElapsed = 0
  updateMenu(sinceLast)
  local player = Game.GetPlayer()
  if talkLoaded then
    if player and (sceneTier(player) or 0) >= 1 then talk.update(sinceLast) else talk.reset() end
  end
  if not onlyRoute() then
    updateGarage(sinceLast, player)
    updateProgress(sinceLast, player)
  end
  local asV = player ~= nil and (sceneTier(player) or 0) >= 1
    and try(function() return player:IsReplacer() end) == false
  if jobsSoon then jobsSoon = jobsSoon - sinceLast end
  if jobsLoaded then updateJobs(asV and jobsSoon and jobsSoon <= 0 and 30 or sinceLast, asV) end
  if not asV or jobsSoon and jobsSoon <= 0 then jobsSoon = nil end
  if choicesLoaded and completionist >= TOGETHER and asV then choices.update(sinceLast, sendChoices) end
  if onlyRoute() then asV = false end  -- for everything below V is somebody else
  if iconicsLoaded then updateIconics(sinceLast, asV, player, sendFind) end
  if serverLoaded then updateServer(sinceLast, asV, player, serverWorld) end
  if hotelLoaded then hotel.update(asV, player) end
  if bookLoaded then book.update(sinceLast, asV, talkLoaded and talk.level() or 0) end
  if hearsJohnny then
    voices.wanted = wantsJohnny
    voices.update(sinceLast, asV, player)
    -- In a flashback V is Johnny: that is no conversation between the two.
    if asV then johnny.update(sinceLast, talk.level() > 0 or (sceneTier(player) or 0) >= 3, deep(), sendTalk, voices.half, talk.level() == 0) else johnny.reset() end
  end
  local told = subtitlesLoaded and subtitles.told() or nil
  if told ~= lastTold then lastTold, questJobsElapsed = told, PROGRESS_EVERY end  -- his last word: the quest completes now
  local questOk, questProblem = true, nil
  if not onlyRoute() then questOk, questProblem = pcall(updateQuest, sinceLast, player) end
  if not questOk and not questFailed then
    questFailed = true
    print("[ARCHIE] Quest state not readable: " .. tostring(questProblem))
  end
  if not player then
    lastRam, lastMaxRam, flashbackElapsed = nil, nil, nil
    return
  end
  if try(function() return player:IsJohnnyReplacer() end) == true then
    flashback(sinceLast, player)
    return
  end
  local ok, current, maximum = pcall(function()
    local id = StatsObjectID.new({
      entityHash = player:GetEntityID().hash,
      idType = gameStatIDType.EntityID
    })
    return Game.GetStatPoolsSystem():GetStatPoolValue(id, gamedataStatPoolType.Memory, false),
      Game.GetStatsSystem():GetStatValue(id, gamedataStatType.Memory)
  end)
  if not ok then
    if not ramReadFailed then print("[ARCHIE] Quickhack RAM read failed: " .. tostring(current)) end
    ramReadFailed = true
    return
  end
  ramReadFailed = false
  if type(current) ~= "number" or type(maximum) ~= "number"
    or not (current >= 0 and current < math.huge and maximum >= 1 and maximum < math.huge) then
    -- Somebody else without V's cyberware, whoever it is
    local replacer = try(function() return player:IsReplacer() end)
    if maximum == 0 and replacer == true then flashback(sinceLast, player) end
    if replacer ~= false or flashbackElapsed then return end  -- after a flashback V's own RAM has to come back first
    current, maximum = 0, 0  -- V without a cyberdeck, as at the start of the game: the core still has to know the scene
  end
  if flashbackElapsed then
    flashbackElapsed = nil
    print("[ARCHIE] Flashback over")
  end
  current, maximum = math.floor(current), math.floor(maximum)
  local tier, call, talking = sceneTier(player), phoneCall(), talkLoaded and talk.level() or nil
  -- A pause within such a conversation: he does not begin with something else before it is certainly over
  if talking == 0 and hearsJohnny and try(voices.conversation) and johnny.pending(deep()) then talking = 1 end
  local johnny = talkLoaded and talk.johnny() or nil
  if current == lastRam and maximum == lastMaxRam and tier == lastTier and call == lastCall and talking == lastTalk
    and johnny == lastJohnny and ramRefreshElapsed < 2 then return end
  if writeEvent({kind = "QUICKHACK_RAM", current = current, maximum = maximum,
      scene_tier = tier, phone_call = call, talking = talking, johnny = johnny,
      passing = talkLoaded and talk.passing() or nil, sampled_at = os.time()}) then
    lastRam, lastMaxRam, lastTier, lastCall, lastTalk, lastJohnny = current, maximum, tier, call, talking, johnny
    ramRefreshElapsed = 0
  end
end)

-- Same moment and same condition as the game's own "job completed/failed" popup.
local function onJournalUpdate(_, hash, className, notifyOption)
  if try(function() return Game.NameToString(className) end) ~= "gameJournalQuest"
    and try(function() return className.value end) ~= "gameJournalQuest" then return end
  if enumName(notifyOption) ~= "Notify" then return end
  local journal = Game.GetJournalManager()
  local quest = journal:GetEntry(hash)
  local state = quest and enumName(journal:GetEntryState(quest))
  if state ~= "Active" and state ~= "Succeeded" and state ~= "Failed" then return end
  jobsSoon = 2  -- the list of open jobs is out of date now
  -- His own quests are about himself: they do not belong in his diary, and he speaks of them after everything else.
  local id = try(function() return quest:GetId() end) or ""
  if string.sub(id, 1, 12) == "archie_side_" then return end  -- he has fixed words for it, see server.lua
  local own = string.sub(id, 1, 7) == "archie_"
  local title = try(function() return Game.GetLocalizedText(quest:GetTitle(journal)) end)
  writeEvent({
    kind = own and "OWN_JOB" or "JOB", state = state, title = type(title) == "string" and title or "",
    job_type = enumName(try(function() return quest:GetType() end)),
    sampled_at = os.time()
  })
end

-- Sent to the player for every target the game credits to V, dead or unconscious.
local defeated, defeatedCount = {}, 0
local function onNeutralized(_, evt)
  local id = tostring(evt.targetID.hash)
  if defeated[id] then return end  -- knocked out first and finished off later
  if defeatedCount >= 500 then defeated, defeatedCount = {}, 0 end
  defeated[id], defeatedCount = true, defeatedCount + 1
  local target = try(function() return Game.FindEntityByID(evt.targetID) end)
  local bystander = target ~= nil and (try(function() return target:IsCrowd() end) == true
    or try(function() return target:IsCharacterCivilian() end) == true)
  writeEvent({
    kind = "DEFEATED", how = enumName(evt.type), bystander = bystander, id = id,
    sampled_at = os.time()
  })
end

-- A vehicle blew up. Counted only if the game names V as the cause, as it does for the
-- Self-Destruct quickhack. The people inside are listed so that they are not counted twice.
local wrecked, wreckedCount = {}, 0
local function onVehicleDeath(component, evt)
  local player = Game.GetPlayer()
  if not player or not evt.instigator then return end
  local playerID = tostring(player:GetEntityID().hash)
  if tostring(evt.instigator:GetEntityID().hash) ~= playerID then return end
  local vehicle = component:GetVehicle()
  local vehicleID = vehicle:GetEntityID()
  local id = tostring(vehicleID.hash)
  if wrecked[id] then return end
  if wreckedCount >= 500 then wrecked, wreckedCount = {}, 0 end
  wrecked[id], wreckedCount = true, wreckedCount + 1
  local occupants = try(function()
    local found = {}
    for _, info in ipairs(Game.GetMountingFacility():GetMountingInfoMultipleWithIds(EntityID.new(), vehicleID)) do
      found[#found + 1] = tostring(info.childId.hash)
    end
    return found
  end)
  local own = try(function() return vehicle:IsPlayerVehicle() end) == true
  for _, occupant in ipairs(occupants or {}) do own = own or occupant == playerID end
  writeEvent({
    kind = "WRECKED", id = id, own = own, occupants = occupants and table.concat(occupants, " ") or nil,
    sampled_at = os.time()
  })
end

-- Text V has on screen right now. An encrypted shard shows only garbage, so no text then.
local function shardEvent(kind, title, text, crypted)
  local event = {kind = kind, title = title, sampled_at = os.time()}
  if type(crypted) == "boolean" then event.crypted = crypted end
  if crypted ~= true and type(text) == "string" and text ~= "" then
    event.text = string.sub(text, 1, 12000)
  end
  writeEvent(event)
end

local function localized(key)
  if type(key) ~= "string" or key == "" then return nil end
  local text = try(function() return Game.GetLocalizedText(key) end)
  return type(text) == "string" and text ~= "" and text or key
end

-- The shard list in the journal menu
local function onShardSelected(_, evt)
  local data = evt.data
  if evt.group == true or not data then return end
  shardEvent("SHARD_SELECTED", localized(data.title) or "", localized(data.description), data.isCrypted)
end

local function observe(class, method, fn, before)
  local ok, err = pcall(function()
    (before and ObserveBefore or ObserveAfter)(class, method, function(...)
      local handled, problem = pcall(fn, ...)
      if not handled then print("[ARCHIE] " .. method .. " failed: " .. tostring(problem)) end
    end)
  end)
  if not ok then print("[ARCHIE] Cannot observe " .. class .. "." .. method .. ": " .. tostring(err)) end
end

-- The answer V picks in a conversation, see johnny.lua
local choicesReadable = false
local function onChoice(_, value)
  local attempt = FromVariant(value)
  if attempt.visualizerType.value ~= "Dialog" or attempt.isSuccess == false then return end
  local caption = localized(attempt.choice.caption)
  if not choicesReadable then
    choicesReadable = true
    print("[ARCHIE] V's answers are " .. (caption and caption ~= "" and "" or "not ") .. "readable")
  end
  johnny.choice(caption)
end

registerForEvent("onShutdown", function()
  if duckLoaded then duck.stop() end
  if glitchLoaded then glitch.stop() end
end)

registerForEvent("onInit", function()
  observe("JournalNotificationQueue", "OnJournalUpdate", onJournalUpdate)
  observe("JournalNotificationQueue", "OnNCPDJobDoneEvent", function()
    writeEvent({kind = "NCPD_DONE", sampled_at = os.time()})
  end)
  observe("PlayerPuppet", "OnTargetNeutraliziedEvent", onNeutralized)
  if talkLoaded then
    observe("BaseSubtitlesGameController", "OnShowDialogLine", function(...)
      local before, johnny = talk.level(), talk.johnny()
      talk.onLines(...)
      if talk.level() ~= before or talk.johnny() ~= johnny then ramElapsed = 0.5 end  -- report it with the next frame
    end)
  end
  if hearsJohnny then observe("interactionWidgetGameController", "OnLastAttemptedChoice", onChoice) end
  if glitchLoaded then
    glitch.prepare()
    observe("SubtitlesGameController", "OnInitialize", glitch.attach)
    observe("SubtitlesGameController", "OnUninitialize", glitch.detach, true)
  end
  if subtitlesLoaded then
    subtitles.start()
    observe("SubtitlesGameController", "OnInitialize", subtitles.attach)
    observe("SubtitlesGameController", "OnUninitialize", subtitles.detach, true)
  end
  if journalLoaded then observe("QuestDetailsPanelController", "Setup", showAfterwards) end
  observe("DataTerm", "OnOpenWorldMapAction", onDataTerm)
  observe("DataTerm", "ArchieOnSynced", function()
    print("[ARCHIE] City data synced at a DataTerm")
    synced()
  end)
  observe("VehicleComponent", "OnDeath", onVehicleDeath, true)  -- before the people inside are gone
  observe("ShardsMenuGameController", "OnShardSelectedEvent", onShardSelected)
  if bookLoaded then
    observe("TriggerHackingMinigameEffector", "OnItemCracked", function(...)
      if not onlyRoute() then book.onBreach(...) end
    end)
    observe("ScriptedPuppet", "OnEvaluateMinigame", function(...)
      if not onlyRoute() then book.onResult(...) end
    end)
  end
  ObserveAfter("ShardNotificationController", "ArchieOnShardPopupOpened", function(popup, title)
    if type(title) ~= "string" or title == "" then
      title = "<title unavailable>"
    end
    print("[ARCHIE] SHARD_POPUP title=" .. string.format("%q", title))
    shardEvent("SHARD_POPUP", title, localized(try(function() return popup.data.text end))
      or try(function() return inkTextRef.GetText(popup.longTextRef) end),
      try(function() return popup.data.isCrypted end))
    if bookLoaded and not onlyRoute() then
      local handled, problem = pcall(book.onShard, try(function() return popup.data.itemID end), try(function() return popup.data.isCrypted end))
      if not handled then print("[ARCHIE] Spellbound: " .. tostring(problem)) end
    end
  end)
  ObserveAfter("gameuiPopupsManager", "OnShardRead", function()
    print("[ARCHIE] SHARD_READ_REQUEST")
  end)
  print("[ARCHIE] v0.81a: districts and vehicles on or off in the menu, the error at the landfill waits for the metal sheet, the checklist in the browser, the red picture at the landfill, the error at the landfill in a red Arasaka window, the menu tidied up and in German, the route from the start of a new game, picture, noise and error where V wakes up at the landfill, a key for the last shard, the completionist (route and answers, off by default), German subtitles, last words at the landfill, his words in Spellbound, quieter music and engine while he speaks in a vehicle, silent in flashbacks, leaving the hotel (The Memory Remains), texts for finished quests, no announcements of new jobs, Voices Carry (in Tapeworm), Johnny comes first, Virtual Insanity, city data, subtitles, conversations, special finds, open jobs, quests, menu settings, shard text, RAM, job, defeat and vehicle observers, vehicle list and progression registered")
end)

-- For trying out in the console, changes nothing in the save: GetMod("ArchieShardPopup").landfill()
-- With the name of another effect of the game it shows that one instead.
return {landfill = function(name)
  if not glitchLoaded then return end
  glitch.start(-2, name, true)
  glitch.ready()
end}
