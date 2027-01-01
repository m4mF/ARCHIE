-- Something special close to where the tracked job has led V. Read only. The core is only told that there is
-- something, never what or where, because he must not know that either.
-- Two ways: jobs known to hold an iconic item, with the objective at which V has arrived there, and for all
-- other jobs a look at the loot around V once V is at the objective, which also finds what mods have moved.

-- One spot per entry, several objectives of a spot separated by spaces. "@": the way there is an objective as
-- well, so V must be close to its map pin. Without it the objective only comes up on the spot.
local MAIN, SIDE, MINOR = "quests/main_quest/act_01/", "quests/side_quest/", "quests/minor_quest/"
local DLC_MAIN, DLC_MINOR, DLC_GIG = "ep1/quests/main_quest/", "ep1/quests/minor_quest/", "ep1/quests/street_stories/"
local SPOTS = {
  [MAIN .. "q103_warhead"] = {"tunnels/defeat_boss"},
  [MAIN .. "q105_dollhouse"] = {"@03_investigation/chamber_go 04_woodman/find_woodman 04_woodman/office"},
  [MAIN .. "q105_02_jigjig"] = {"jigjig/follow_fingers jigjig/evelyn"},
  [MAIN .. "q105_03_braindance_studio"] = {"braindance/locate_evelyn braindance/escort_judy_01"},
  [MAIN .. "q110_01_voodooboys"] = {"@02_make_contact/06_go_to_butcher_shop 02_make_contact/07_look_for_placide"},
  [MAIN .. "q110_voodoo"] = {"@03_mall_job/05_find_netwatch_agent 03_mall_job/05a_kill_animals_boss"},
  [MAIN .. "q112_02_industrial_park"] = {"04_infiltration/04d2_get_warehouse 04_infiltration/04e_hack"},
  [MAIN .. "q112_03_dashi_parade"] = {"05_parade/05c2_second_sniper", "05_parade/05f_fight_cyberninja"},
  [MAIN .. "q114_01_nomad_initiation"] = {"@party/line"},
  [MAIN .. "q115_afterlife"] = {"02_afterlife/03_go_to_rogue"},
  [MAIN .. "q115_rogues_last_flight"] = {"@04_jungle/01_find_commander"},
  [SIDE .. "sq004_riders_on_the_storm"] = {"@02_infiltration/infiltrate"},
  [SIDE .. "sq011_johnny"] = {"@03_denny/02_find_denny", "04_nancy/03_follow_dumdum 04_nancy/04_talk_to_dumdum_royce"},
  [SIDE .. "sq021_sick_dreams"] = {"@finale/security finale/barn"},
  [SIDE .. "sq026_04_hiromi"] = {"02_penthouse/find_entry 02_penthouse/join_meeting 02_penthouse/office"},
  [SIDE .. "sq031_rogue"] = {"malorian/03_defeat_grayson"},
  [MINOR .. "mq008_party"] = {"mq008_party/02_speak_rep"},
  [MINOR .. "mq025_03_arroyo"] = {"@arroyo/03_arroyo_fight"},
  [MINOR .. "mq032_sacrum"] = {"@mq032_sacrum/02_maelstrom mq032_sacrum/03_monk"},
  [MINOR .. "mq041_corpo"] = {"corpo/04_confront_frank"},
  ["quests/street_stories/watson/kabuki/sts_wat_kab_01"] = {"sts_wat_kab_01/search_for_mike sts_wat_kab_01/rescue_tiny_mike"},
  [DLC_MAIN .. "q303_baron"] = {"03_voodoo_boys/04c_find_baron"},
  [DLC_MAIN .. "q304_stadium"] = {"02_briefing/01b_talk_to_reed_alex 02_briefing/03_leave_the_safehouse"},
  [DLC_MAIN .. "q304_deal"] = {"07a_songbird_escape/03_cross_the_market 07b_reed_escape/04_cross_the_market",
    "07b_reed_escape/04b_defeat_kurt 07b_reed_escape/04bb_defeat_kurt_and_soldiers"},
  [DLC_MAIN .. "q305_bunker"] = {"06_outer_bunker/03b_go_around_gate"},
  [DLC_MINOR .. "mq305_combat_zone_report"] = {"@03_lab_explore/find_the_main_entrance 04_lab_confrontation/kill_dante"},
  [DLC_MINOR .. "mq306_dumpster"] = {"03_ripperdoc/04_combat 04a_aaron_meeting/04b_combat"},
  [DLC_MINOR .. "q304_splinter_stash"] = {"@01_stash/01_find_stash"},
  [DLC_GIG .. "sts_ep1_06"] = {"@sts_ep1_06/get_inside_georgina_room @sts_ep1_06/find_way_inside_booth_6"},
  [DLC_GIG .. "sts_ep1_07"] = {"sts_ep1_07/04a_find_pool sts_ep1_07/04_find_the_bomb"},
  [DLC_GIG .. "sts_ep1_08"] = {"botanic_garden/eliminate_boss"},
  [DLC_GIG .. "sts_ep1_10"] = {"sts_ep1_10/02b_go_to_basement", "sts_ep1_10/14_talk_stella"},
  [DLC_GIG .. "sts_ep1_12"] = {"sts_ep1_12/defeat_droids"},
}
-- Farewells: there is something in these jobs too, but no remark on it belongs there.
local SOLEMN = {sq018_jackie = true, q306_devils_bargain = true}

local EVERY, NEAR = 2, 40
local elapsed, sent, reported = 0, {}, {}
local spotsById = {}
for path, spots in pairs(SPOTS) do spotsById[string.match(path, "[^/]+$")] = {path = path, spots = spots} end

local function try(fn)
  local ok, value = pcall(fn)
  if ok then return value end
  return nil
end

local function once(problem)
  if reported[problem] then return end
  reported[problem] = true
  print("[ARCHIE] " .. problem)
end

-- The tracked entry is an objective, the job stands two levels above it.
local function trackedJob(journal, objective)
  local entry = objective
  for _ = 1, 4 do
    entry = entry and journal:GetParentEntry(entry)
    if not entry then return nil end
    if entry:GetClassName().value == "gameJournalQuest" then return entry:GetId() end
  end
  return nil
end

-- 0 or less: the objective has no pin
local function close(journal, objective)
  local distance = try(function() return journal:GetDistanceToNearestMappin(objective) end)
  return type(distance) == "number" and distance > 0 and distance <= NEAR
end

local function reached(journal, path, objectives)
  for word in string.gmatch(objectives, "%S+") do
    local travel, name = string.match(word, "^(@?)(.+)$")
    local entry = journal:GetEntryByString(path .. "/" .. name, "gameJournalQuestObjective")
    if entry and journal:GetEntryState(entry).value == "Active" and (travel == "" or close(journal, entry)) then
      return true
    end
  end
  return false
end

-- Containers, dropped items and bodies carry the game's own mark for an iconic item. A weapon in somebody's
-- hand carries it too, but is no container.
local function iconicLoot(player)
  local query = Game["TSQ_ALL;"]()
  query.testedSet = (gameTargetingSet or TargetingSet).Complete
  query.maxDistance = NEAR
  local results, parts = {Game.GetTargetingSystem():GetTargetParts(player, query)}, nil
  for i = 1, 3 do
    if type(results[i]) == "table" then parts = results[i] end
  end
  if not parts then return false end
  for _, part in ipairs(parts) do
    local found = try(function()
      local object = (TS_TargetPartInfo or gameTargetingSystemTargetPartInfo).GetComponent(part):GetEntity()
      return object:GetIsIconic() == true and object:IsContainer() == true
    end)
    if found then return true end
  end
  return false
end

local function look(player, send)
  local journal = Game.GetJournalManager()
  local objective = journal:GetTrackedEntry()
  if not objective then return end
  local job = trackedJob(journal, objective)
  if not job or SOLEMN[job] then return end
  local known = spotsById[job]
  if known then
    for number, objectives in ipairs(known.spots) do
      local spot = job .. "#" .. number
      if not sent[spot] and reached(journal, known.path, objectives) then
        sent[spot] = send(spot, "list") or nil
      end
    end
  elseif not sent[job] and close(journal, objective) then
    local ok, found = pcall(iconicLoot, player)
    if not ok then return once("Loot around V not readable: " .. tostring(found)) end
    if found then sent[job] = send(job, "sensor") or nil end
  end
end

-- inWorld: a save is loaded and V is V, not someone else in a flashback. send(spot, source) is true if it worked.
return function(delta, inWorld, player, send)
  if not inWorld then
    elapsed, sent = 0, {}
    return
  end
  elapsed = elapsed + delta
  if elapsed < EVERY then return end
  elapsed = 0
  local ok, problem = pcall(look, player, send)
  if not ok then once("Special finds not readable: " .. tostring(problem)) end
end
