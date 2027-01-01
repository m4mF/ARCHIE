-- The jobs V has open, for the question "which job should I take next?". Read only.
-- Written to jobs.json next to the event file: what is active, what is over (done or failed).
-- Which of them is advisable is decided by the core, see job_advice.py there.
-- The jobs by their paths in the game's journal. Unknown ones, such as jobs of other mods, are left out.
local JOBS = {
  ["ep1/quests/main_quest"] = "q301_crash q301_finding_myers q301_q302_rescue_myers q302_reed q303_baron q303_hands "
    .. "q303_songbird q304_deal q304_netrunners q304_stadium q305_border_crossing q305_bunker "
    .. "q305_postcontent q305_prison_convoy q305_reed_epilogue q306_devils_bargain q306_postcontent "
    .. "q307_before_tomorrow q307_tomorrow",
  ["ep1/quests/minor_quest"] = "mq304_succession sts_ep1_08_katya_data_shard wst_ep1_11_bill_meeting mq033_ep1 mq300_safehouse "
    .. "mq301_bomb mq303_addict mq305_combat_zone_report mq306_dumpster q304_car_retrieval "
    .. "q304_gear_pickup q304_splinter_stash sts_ep1_08_loot_pickup "
    .. "sts_ep1_08_steven_meeting_night_city sts_ep1_12_pickup wst_ep1_04 wst_ep1_05 wst_ep1_09",
  ["quests/main_quest/act_01"] = "q101_01_firestorm q101_resurrection q103_warhead q104_01_sabotage q104_02_av_chase "
    .. "q105_02_jigjig q105_03_braindance_studio q105_04_judys q105_dollhouse q108_johnny "
    .. "q110_01_voodooboys q110_03_cyberspace q110_voodoo q112_01_old_friend q112_02_industrial_park "
    .. "q112_03_dashi_parade q112_04_hideout",
  ["quests/meta"] = "02_sickness",
  ["quests/side_quest"] = "sq004_riders_on_the_storm sq006_dream_on sq011_concert sq011_johnny sq011_kerry sq012_lost_girl "
    .. "sq017_01_riot_club sq017_02_lounge sq017_kerry sq018_jackie sq021_sick_dreams sq023_bd_passion "
    .. "sq023_hit_order sq023_real_passion sq024_badlands_race sq024_city_race sq024_santo_domingo_race "
    .. "sq024_the_big_race sq025_0_pickup sq025_compensation sq025_delamain sq025b_delamain_insurgence "
    .. "sq025c01_angry sq025c02_sad sq025c03_mean sq025c04_manic sq025c05_scared sq025c06_mean "
    .. "sq025c07_suicidal sq026_01_suicide sq026_02_maiko sq026_03_pizza sq026_04_hiromi "
    .. "sq027_01_basilisk_convoy sq027_02_raffen_shiv_attack sq028_kerry_romance sq029_sobchak_romance "
    .. "sq030_judy_romance sq031_cinema sq031_rogue sq031_smack_my_bitch_up",
  ["quests/main_quest/prologue"] = "q000_corpo q000_nomad q000_street_kid q000_tutorial q001_intro q001_01_victor q001_02_dex "
    .. "q003_maelstrom q003_stout q004_braindance q005_heist",
  ["quests/minor_quest"] = "mq001_scorpion mq002_veterans mq003_orbitals mq005_alley mq006_rollercoaster mq007_smartgun "
    .. "mq008_party mq010_barry mq011_wilson mq012_stud mq013_punks mq014_02_second mq014_03_third "
    .. "mq014_04_fourth mq014_zen mq015_wizardbook mq016_bartmoss mq017_streetkid mq018_writer "
    .. "mq019_paparazzi mq021_guide mq022_ezekiel mq023_bootleg mq024_sandra mq025_02_kabuki "
    .. "mq025_03_arroyo mq025_05_glen mq025_06_pacifica mq025_07_fight_club mq025_psycho_brawl "
    .. "mq026_conspiracy mq027_stunts mq028_stalker mq029_tourist mq030_melisa mq032_sacrum mq033_tarot "
    .. "mq035_ozob mq036_overload mq037_brendan mq037_brendan_dumpster mq037_brendan_hooligan001 "
    .. "mq038_neweridentity mq040_biosculpt mq041_corpo mq042_nomad mq044_jakes_vehicle "
    .. "mq045_victor_debt mq046_cave_vehicle mq047_ad_vehicle mq048_cyberware mq049_edgerunners "
    .. "mq050_ken_block_tribute mq056_race_replay mq057_motorbreath mq058_semimaru_crystalcoat "
    .. "mq059_freedom mq060_nitro mq062_clampdown mws_se5_07 mws_wat_08_trauma_drama ue_metro_start "
    .. "ma_bls_ina_se1_07 ma_bls_ina_se1_08 ma_bls_ina_se1_22 ma_cct_dtn_03 ma_cct_dtn_07 ma_hey_spr_04 "
    .. "ma_hey_spr_06 ma_pac_cvi_08 ma_pac_cvi_15 ma_std_arr_06 ma_std_rcr_11 ma_wat_kab_02 "
    .. "ma_wat_kab_08 ma_wat_lch_06 ma_wat_nid_03 ma_wat_nid_15 ma_wat_nid_22",
  ["ep1/quests/street_stories"] = "sts_ep1_01 sts_ep1_03 sts_ep1_04 sts_ep1_06 sts_ep1_07 sts_ep1_08 sts_ep1_10 sts_ep1_12 "
    .. "sts_ep1_13",
  ["quests/street_stories/badlands/inland_avenue"] = "sts_bls_ina_02 sts_bls_ina_03 sts_bls_ina_04 sts_bls_ina_05 sts_bls_ina_06 sts_bls_ina_07 "
    .. "sts_bls_ina_08 sts_bls_ina_09 sts_bls_ina_11",
  ["quests/street_stories/city_center/corpo_plaza"] = "sts_cct_cpz_01",
  ["quests/street_stories/city_center/downtown"] = "sts_cct_dtn_02 sts_cct_dtn_03 sts_cct_dtn_04 sts_cct_dtn_05",
  ["quests/street_stories/heywood/glen"] = "sts_hey_gle_01 sts_hey_gle_03 sts_hey_gle_04 sts_hey_gle_05 sts_hey_gle_06",
  ["quests/street_stories/heywood/vista_del_rey"] = "sts_hey_rey_01 sts_hey_rey_02 sts_hey_rey_06 sts_hey_rey_08 sts_hey_rey_09",
  ["quests/street_stories/heywood/wellsprings"] = "sts_hey_spr_01 sts_hey_spr_03 sts_hey_spr_06",
  ["quests/street_stories/pacifica/coastview"] = "sts_pac_cvi_02",
  ["quests/street_stories/pacifica/west_wind_estates"] = "sts_pac_wwd_05",
  ["quests/street_stories/santo_domingo/arroyo"] = "sts_std_arr_01 sts_std_arr_03 sts_std_arr_05 sts_std_arr_06 sts_std_arr_10 sts_std_arr_11 "
    .. "sts_std_arr_12",
  ["quests/street_stories/santo_domingo/rancho_coronado"] = "sts_std_rcr_01 sts_std_rcr_02 sts_std_rcr_03 sts_std_rcr_04 sts_std_rcr_05",
  ["quests/street_stories/watson/kabuki"] = "sts_wat_kab_01 sts_wat_kab_02 sts_wat_kab_03 sts_wat_kab_04 sts_wat_kab_05 sts_wat_kab_06 "
    .. "sts_wat_kab_07 sts_wat_kab_08 sts_wat_kab_101 sts_wat_kab_102 sts_wat_kab_107",
  ["quests/street_stories/watson/little_china"] = "sts_wat_lch_01 sts_wat_lch_03 sts_wat_lch_05 sts_wat_lch_06",
  ["quests/street_stories/watson/northside_industrial_district"] = "sts_wat_nid_01 sts_wat_nid_02 sts_wat_nid_03 sts_wat_nid_04 sts_wat_nid_05 sts_wat_nid_06 "
    .. "sts_wat_nid_07 sts_wat_nid_12",
  ["quests/street_stories/wesbrook/charter_hill"] = "sts_wbr_hil_01 sts_wbr_hil_06 sts_wbr_hil_07",
  ["quests/street_stories/wesbrook/japan_town"] = "sts_wbr_jpn_01 sts_wbr_jpn_02 sts_wbr_jpn_03 sts_wbr_jpn_05 sts_wbr_jpn_09 sts_wbr_jpn_12",
}

local EVERY = 30
local elapsed, cleared, failed, report = 0, false, false, nil

local function try(fn)
  local ok, value = pcall(fn)
  if ok then return value end
  return nil
end

local function stateOf(journal, entry)
  return try(function() return journal:GetEntryState(entry).value end)
end

-- The list is an out parameter: take the table, wherever it stands in the results.
local function activeChildren(journal, entry)
  local filter = (JournalRequestStateFilter or gameJournalRequestStateFilter).new()
  filter.active = true
  local results = {journal:GetChildren(entry, filter)}
  for i = 1, 3 do
    if type(results[i]) == "table" then return results[i] end
  end
  return {}
end

-- The first open objective of a job. nil if it cannot be read, the job then counts all the same.
local function objective(journal, quest)
  for _, phase in ipairs(activeChildren(journal, quest)) do
    for _, entry in ipairs(activeChildren(journal, phase)) do
      local text = try(function() return Game.GetLocalizedText(entry:GetDescription()) end)
      if type(text) == "string" and text ~= "" then return text end
    end
  end
  return nil
end

local function write(content)
  content.written_at = os.time()
  local file = assert(io.open("jobs.json", "wb"))
  file:write(json.encode(content))
  file:close()
end

local function read()
  local journal = Game.GetJournalManager()
  local open, over, found = {}, {}, 0
  for folder, ids in pairs(JOBS) do
    for id in string.gmatch(ids, "%S+") do
      local quest = journal:GetEntryByString(folder .. "/" .. id, "gameJournalQuest")
      local state = quest and stateOf(journal, quest)
      if state then found = found + 1 end
      if state == "Active" then
        open[#open + 1] = {
          id = id,
          title = try(function() return Game.GetLocalizedText(quest:GetTitle(journal)) end),
          objective = try(function() return objective(journal, quest) end)
        }
      elseif state == "Succeeded" or state == "Failed" then
        over[#over + 1] = id
      end
    end
  end
  if found == 0 then error("no job found in the journal") end
  write({open = open, over = table.concat(over, " "), known = found})
  local line = "Open jobs: " .. #open .. ", over: " .. #over .. ", known: " .. found
  if line ~= report then
    report = line
    print("[ARCHIE] " .. line)
  end
end

-- inWorld: a save is loaded and V is V, not someone else in a flashback
return function(delta, inWorld)
  if not inWorld then
    elapsed = EVERY - 10  -- first reading 10 s after loading
    if not cleared then cleared = pcall(write, {}) end  -- the next save has other jobs
    return
  end
  elapsed = elapsed + delta
  if elapsed < EVERY then return end
  elapsed, cleared = 0, false
  local ok, problem = pcall(read)
  if not ok and not failed then
    failed = true
    print("[ARCHIE] Open jobs not readable: " .. tostring(problem))
  end
end
