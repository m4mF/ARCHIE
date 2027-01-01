-- The text beside a finished quest of his in the journal, in his own voice (AFTERWARDS in archie-quests/texts.py).
-- It lies in the journal as desc_done, and no quest graph ever switches it on: this shows it whenever the game's own page
-- opens a completed quest of ours. So quests that were ticked off silently, or finished with an older version of the mod,
-- have their text as well, and nothing about it is written into the save.
local FOLDER = "quests/minor_quest/"
-- The last objective of each quest, where build.py puts desc_done
local LAST = {archie_00_sound_of_silence = "update", archie_side_virtual_insanity = "server",
  archie_12_memory = "hotel"}

local function field(panel, name)
  local ok, value = pcall(function() return panel[name] end)
  return ok and value or nil
end

return function(panel, quest, journal)
  local id = quest and quest:GetId() or ""
  if not (LAST[id] or id:match("^archie_%d%d_memory$")) then return false end
  if journal:GetEntryState(quest).value ~= "Succeeded" then return false end
  local path = FOLDER .. id .. "/main/obj_" .. (LAST[id] or "job") .. "/desc_done"
  local entry = journal:GetEntryByString(path, "gameJournalQuestDescription")
  if not entry then error("no " .. path .. " in the journal") end
  local key = entry:GetDescription()
  local text = Game.GetLocalizedText(key)
  if type(text) ~= "string" or text == "" or text == key then error("no text for " .. path) end
  local label = field(panel, "questDescription") or field(panel, "m_questDescription")
  if not label then error("the page has no field for the text") end
  inkTextRef.SetText(label, text)
  return true
end
