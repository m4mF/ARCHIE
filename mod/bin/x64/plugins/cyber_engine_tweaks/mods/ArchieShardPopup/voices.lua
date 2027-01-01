-- "Voices Carry": how he learns to hear Johnny. No job of its own, it happens inside "Tapeworm": after "Automatic Love" the
-- Relic plays up, V sits down and Johnny talks. A.R.C.H.I.E. builds a neural interface from what he recorded meanwhile, and goes
-- through that conversation afterwards. Whoever had it before he was ready gets the same with the next one between the two.
-- The fact archie_voices is 1 from then on.
local TAPEWORM = "quests/side_quest/sq032_tapeworm"
local BEFORE = "quests/main_quest/act_01/q105_dollhouse"
local AWAKE = 100
local FRESH = 900       -- so many seconds after "Automatic Love" it is this very conversation
local SEEN_OPEN = 5     -- right after loading the journal is not to be trusted
local BEGINS = 60      -- so long after "Automatic Love" Johnny has begun to talk, or he does not
local ALONE = 300      -- the quest waits so long for his words at most
local FLARE = 300       -- so long after the Relic played up it still belongs to it
-- In the motel room after "Search and Destroy" they talk, then somebody else has a lot to say to V, and only the talk a few minutes
-- later rounds it off. m4mF: he keeps the first one and speaks once, after the second, about all of it.
local MOTEL = "quests/main_quest/act_01/q112_04_hideout"
local KEPT = 3600       -- so long, without loading times, the first half still belongs to the second
local WAIT = 1200       -- and so long at most the memory of "Search and Destroy" waits for the second, then it comes back as ever
local COUNTED = "archie_job_q112_04_hideout"  -- 1 once that job has counted, see init.lua
local SICKNESS = {"Low", "Medium", "Heavy", "MediumQuest"}
local EVERY = 0.5
local SETTLED = 10      -- so long after loading the journal may still change without anything having happened
local LAST = 300        -- the last of those conversations completes "Tapeworm": so long he can still learn it from that one

local elapsed, sinceDone, sinceFlare, sinceLearned, open, warned = 0, nil, nil, nil, 0, false
local learnedAt = 0
local inGame, story, sinceStory, sinceOver = 0, nil, nil, nil
local motelOpen, sinceMotel = 0, nil
local sinceBoth, bothAt = nil, 0  -- since he has had both halves
local kept, sinceKept, gone = nil, 0, 0  -- what was said in the first half. It outlasts loading, unless that leads to before it

local voices = {wanted = nil}  -- wanted: "Thoughts on Johnny" in the menu, false if switched off

local function get(name) return Game.GetQuestsSystem():GetFactStr(name) end

local function state(path)
  local journal = Game.GetJournalManager()
  local entry = journal:GetEntryByString(path, "gameJournalQuest")
  return entry and journal:GetEntryState(entry).value or nil
end

local function relic(player)
  for _, kind in ipairs(SICKNESS) do
    if StatusEffectSystem.ObjectHasStatusEffect(player, TweakDBID.new("BaseStatusEffect.JohnnySickness" .. kind)) then return true end
  end
  return false
end

-- Which steps of "Tapeworm" are open, as one text. nil: not readable
local function steps()
  local journal = Game.GetJournalManager()
  local quest = journal:GetEntryByString(TAPEWORM, "gameJournalQuest")
  if not quest then return nil end
  local function active(entry)
    local filter = (JournalRequestStateFilter or gameJournalRequestStateFilter).new()
    filter.active = true
    local results = {journal:GetChildren(entry, filter)}
    for i = 1, 3 do
      if type(results[i]) == "table" then return results[i] end
    end
    return {}
  end
  local found = {tostring(journal:GetEntryState(quest).value)}
  for _, phase in ipairs(active(quest)) do
    for _, step in ipairs(active(phase)) do found[#found + 1] = tostring(step:GetId()) end
  end
  table.sort(found)
  return table.concat(found, " ")
end

-- The game leads their conversations as stages of "Tapeworm" (m4mF, 2026-12-27). That it is open says nothing, it stays so
-- in between. But if it moves on while the two are talking, this is one of them.
local function watch(delta)
  inGame, sinceStory = inGame + delta, sinceStory and sinceStory + delta
  local ok, now = pcall(steps)
  if not ok or not now then return end
  if story and now ~= story and inGame > SETTLED then sinceStory = 0 end
  story = now
end

-- His own beginnings and the city data come first
local function ready()
  return get("archie_awakening") == AWAKE and get("archie_left") == 1 and get("archie_synced") == 1
end

local function motel(delta)
  if state(MOTEL) == "Succeeded" then
    sinceMotel = motelOpen >= SEEN_OPEN and 0 or sinceMotel and sinceMotel + delta
    motelOpen, gone = 0, 0
  else
    motelOpen, sinceMotel, sinceBoth, gone = motelOpen + delta, nil, nil, gone + delta
  end
  sinceKept, sinceBoth = sinceKept + delta, sinceBoth and sinceBoth + delta
  if kept and (gone >= SEEN_OPEN or sinceKept > KEPT) then kept = nil end
end

local function look(player, delta)
  watch(delta)
  motel(delta)
  local known, ill = pcall(relic, player)
  sinceFlare = known and ill and 0 or sinceFlare and sinceFlare + delta
  if voices.hears() then
    sinceLearned = sinceLearned and sinceLearned + delta
    return
  end
  local tapeworm = state(TAPEWORM)
  if tapeworm == "Succeeded" or tapeworm == "Failed" then
    sinceOver = sinceOver and sinceOver + delta or sinceStory and sinceStory < SETTLED and 0 or LAST
    if ready() and sinceOver >= LAST then Game.GetQuestsSystem():SetFactStr("archie_voices", 1) end  -- all of that is long over: without a word
    return
  end
  if state(BEFORE) == "Succeeded" then
    sinceDone = open >= SEEN_OPEN and 0 or sinceDone and sinceDone + delta
    open = 0
  else
    open, sinceDone = open + delta, nil
  end
end

function voices.hears() return get("archie_voices") > 0 end

-- Is this the conversation right after "Automatic Love"? The job completes a few seconds after Johnny has begun (log of
-- 2026-12-27). Then a few lines are enough: V can cut him short.
function voices.fresh() return sinceDone ~= nil and sinceDone < FRESH end

-- Is what they have just said only the first half? And how long ago was the job completed? age: see johnny.age()
function voices.half(age) return voices.wanted ~= false and sinceMotel ~= nil and sinceMotel <= age + 5, sinceMotel end

function voices.keep(lines) kept, sinceKept, gone = lines, 0, 0 end

-- The first half, once: the second is here
function voices.kept()
  local lines = kept
  if lines then sinceBoth, bothAt = 0, os.time() end
  kept = nil
  return lines
end

-- "Search and Destroy" also completes "I Want to Break Free" and brings a memory back. He tells it at the end, after both halves,
-- so until then the job does not count yet. Not if it has counted already. busy, told: as in voices.hold()
function voices.holdMotel(busy, told)
  if voices.wanted == false or get(COUNTED) > 0 or not voices.conversation() then return false end
  if kept then return sinceKept < WAIT end
  if sinceBoth then return sinceBoth < ALONE and not (told and told >= bothAt) end
  return sinceMotel ~= nil and (sinceMotel < BEGINS / 4 or busy and sinceMotel < WAIT)
end

-- Did the Relic play up as they began to talk, or shortly before? age: see johnny.age()
function voices.glitch(age) return sinceFlare ~= nil and sinceFlare <= age + 60 end

-- Is it certainly a real conversation, however few words V has for him? age: since when they have been talking, see johnny.age()
function voices.deep(age)
  return voices.fresh() or sinceStory ~= nil and age ~= nil and sinceStory <= age + 5
end

-- What the conversation that has just ended is to him: "relic" (he records it as the Relic plays up), "later" (the same
-- without the Relic), "known" (he hears Johnny already), or nil: not yet
function voices.conversation()
  if voices.hears() then return "known" end
  if not ready() or state(BEFORE) ~= "Succeeded" then return nil end
  return (voices.fresh() or sinceFlare and sinceFlare < FLARE) and "relic" or "later"
end

function voices.learned()
  Game.GetQuestsSystem():SetFactStr("archie_voices", 1)
  sinceLearned, learnedAt = voices.fresh() and 0 or nil, os.time()
end

-- "Automatic Love" also completes "This Must Be the Place", in the middle of Johnny's words. That waits until he has told its
-- memory, at the end of what he says of this conversation. busy: a scene, or somebody speaks. told: see subtitles.told()
function voices.hold(busy, told)
  if voices.hears() then return sinceLearned ~= nil and sinceLearned < ALONE and not (told and told >= learnedAt) end
  return voices.fresh() and ready() and (busy or sinceDone < BEGINS)
end

function voices.update(delta, inWorld, player)
  if not inWorld then
    elapsed, sinceDone, sinceFlare, sinceLearned, open = 0, nil, nil, nil, 0
    inGame, story, sinceStory, sinceOver = 0, nil, nil, nil
    motelOpen, sinceMotel, gone, sinceBoth = 0, nil, 0, nil
    return
  end
  elapsed = elapsed + delta
  if elapsed < EVERY then return end
  local passed = elapsed
  elapsed = 0
  local ok, problem = pcall(look, player, passed)
  if not ok and not warned then
    warned = true
    print("[ARCHIE] Voices Carry: " .. tostring(problem))
  end
end

return voices
