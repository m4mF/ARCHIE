-- The side job "Spellbound": A.R.C.H.I.E. feels related to the old book (idea by m4mF, 2026-12-28). No quest of his own, only a
-- few words at the right moments. The core says them (book_scene.py), here is when, and what V got out of the breach:
--   found   V has recognised the tablet in the stash and Johnny has said his piece
--   locked  the encrypted shard is on the screen
--   breach  V begins to crack it, result: which of the four goals were reached
--   over    the job is complete
-- Everything is remembered in the save by facts, so that an earlier save tells it again.
local JOB = "quests/minor_quest/mq015_wizardbook"
local ITEM = "Items.mq015_wizardbook_encrypted"
-- Goals of the breach, from top to bottom, as the game's own ScriptedPuppet.OnEvaluateMinigame tells them apart
local GOALS = {
  "MinigameAction.NetworkDataMineLootAllAdvanced", "MinigameAction.NetworkDataMineLootAllMaster",
  "MinigameAction.NetworkLootMQ015", "MinigameAction.NetworkLootMQ015Recipe",
}
local IN_PROGRESS, FAILED = 1, 3  -- HackingMinigameState
-- The make of the tablet, which V names in the stash, in the languages of the game
local MAKE = {"zeta", "зета", "Зета", "ЗЕТА", "ゼータ", "ゼタ", "泽塔", "澤塔", "제타", "زيتا", "ซีตา", "เซตา"}
local AWAKE = 100
local EVERY = 0.5
local JOHNNY_WAITS = 60   -- so long after V's words Johnny's are still about the tablet
local RECENT = 600        -- so long the talk in the stash belongs to the shard V takes there

local book = {send = function() return false end}
local clock, elapsed = 0, 0
local open = false              -- the job was active in this session, and nothing has ended it since
local named, johnny = nil, nil  -- when V named the tablet, when Johnny spoke last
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

local function awake()
  return get("archie_awakening") == AWAKE and get("archie_left") == 1 and get("archie_synced") == 1
end

local function state()
  local journal = Game.GetJournalManager()
  local entry = journal:GetEntryByString(JOB, "gameJournalQuest")
  return entry and journal:GetEntryState(entry).value or nil
end

local function same(id, name)
  return try(function() return id == TweakDBID.new(name) end) == true
    or try(function() return TDBID.ToStringDEBUG(id) end) == name
end

local function isBook(itemID) return itemID ~= nil and same(try(function() return itemID.id end), ITEM) end

-- Each step once in a save
local function step(name, fact, more)
  if not awake() or fact and get(fact) ~= 0 then return end
  local event = more or {}
  event.step = name
  if not book.send(event) then return end
  if fact then set(fact, 1) end
  print("[ARCHIE] Spellbound: " .. name .. (event.goals and " " .. event.goals or ""))
end

local function raise(value)
  if get("archie_book") < value then set("archie_book", value) end
end

local function found(byJohnny)
  if get("archie_book") == 0 then raise(1) end
  step("found", "archie_book_found", {johnny = byJohnny})
  named = nil
end

-- Every line of a conversation, see talk.lua
function book.line(who, text)
  if not open or type(text) ~= "string" then return end
  if who == "Johnny" then johnny = clock end
  if who ~= "V" and who ~= "Johnny" then return end
  for _, make in ipairs(MAKE) do
    if text:lower():find(make, 1, true) then named = clock return end
  end
end

-- Has Johnny spoken since V named the tablet?
local function answered() return named and johnny and johnny >= named and johnny - named <= JOHNNY_WAITS end

-- The choice that stands on the screen in the stash waits for V's hand, not for an answer: nobody is talking any more
-- (m4mF's log of 2026-12-28: it stayed open for two minutes after Johnny's last word).
function book.atStash() return open and answered() == true and get("archie_book_found") == 0 end

function book.onShard(itemID, crypted)
  if crypted ~= true or not isBook(itemID) then return end
  if get("archie_book_found") == 0 and open then  -- the words in the stash were not understood, or V was quicker
    found(johnny ~= nil and clock - johnny <= RECENT)
  end
  raise(1)
  step("locked", "archie_book_locked")
end

-- TriggerHackingMinigameEffector.OnItemCracked: every change of the breach. It ends without a goal only here.
function book.onBreach(effector, value)
  local item = try(function() return effector.item end) or try(function() return effector.m_item end)
  if not isBook(item) then return end
  if value == IN_PROGRESS then
    raise(1)
    step("breach")
  elseif value == FAILED then
    step("result", "archie_book_failed", {goals = ""})
  end
end

-- ScriptedPuppet.OnEvaluateMinigame: at least one goal was reached
function book.onResult(_, event)
  if not isBook(try(function() return event.item end)) then return end
  local id = Game.GetAllBlackboardDefs().HackingMinigame
  local board = try(function() return event.minigameBB end) or Game.GetBlackboardSystem():Get(id)
  local reached = {}
  for _, program in ipairs(FromVariant(board:GetVariant(id.ActivePrograms))) do
    for number, name in ipairs(GOALS) do
      if same(program, name) then reached[number] = true end
    end
  end
  local goals = ""
  for number = 1, #GOALS do goals = goals .. (reached[number] and number or "") end
  if goals == "" then once("Spellbound: the goals of the breach are not known") return end
  raise(2)
  step("result", "archie_book_result", {goals = goals})
end

local function look(level)
  local now = state()
  if now == "Active" then
    open = true
  elseif open and now == "Succeeded" then
    open = false
    step("over", "archie_book_over", {cracked = get("archie_book") == 2})
  elseif now then
    open = false
  end
  if book.atStash() and level == 0 then found(true) end
end

-- level: as talk.level()
function book.update(delta, inWorld, level)
  if not inWorld then
    clock, elapsed, open, named, johnny = 0, 0, false, nil, nil
    return
  end
  clock, elapsed = clock + delta, elapsed + delta
  if elapsed < EVERY then return end
  elapsed = 0
  local ok, problem = pcall(look, level)
  if not ok then once("Spellbound: " .. tostring(problem)) end
end

return book
