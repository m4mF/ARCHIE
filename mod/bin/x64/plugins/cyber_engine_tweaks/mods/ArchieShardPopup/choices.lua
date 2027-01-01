-- The open answers of a conversation, from top to bottom, for the completionist of the core (completionist.py). Read only.
-- Several people can offer answers at once: the game then lists them one below the other, and so does this.
-- update(delta, send): send(choices) gets a list of {text, locked}, an empty one as soon as the answers are gone.

local AGAIN = 5  -- repeated this often, because the core may start later than the game
local LONGEST, MOST = 300, 12
local last, elapsed, failed, seen = "", 0, false, false

local function try(fn)
  local ok, value = pcall(fn)
  if ok then return value end
  return nil
end

local function locked(choice)
  return try(function()
    local Type, Wrapper = gameinteractionsChoiceType, ChoiceTypeWrapper or gameinteractionsChoiceTypeWrapper
    return Wrapper.IsType(choice.type, Type.Inactive) or Wrapper.IsType(choice.type, Type.CheckFailed)
  end) == true
end

local function read()
  local id = Game.GetAllBlackboardDefs().UIInteractions
  local value = Game.GetBlackboardSystem():Get(id):GetVariant(id.DialogChoiceHubs)
  local found = {}
  local hubs = try(function() return FromVariant(value).choiceHubs end)  -- nothing in it before the first conversation
  for _, hub in ipairs(hubs or {}) do
    for _, choice in ipairs(hub.choices) do
      local text = choice.localizedName
      if type(text) ~= "string" then error("an answer without a text") end
      if #found < MOST then found[#found + 1] = {text = string.sub(text, 1, LONGEST), locked = locked(choice) or nil} end
    end
  end
  return found
end

local choices = {}

function choices.update(delta, send)
  local ok, found = pcall(read)
  if not ok then
    if not failed then print("[ARCHIE] Open answers not readable: " .. tostring(found)) end
    failed, found = true, {}
  end
  local content = ""
  for _, choice in ipairs(found) do content = content .. choice.text .. (choice.locked and "\1" or "\0") end
  elapsed = elapsed + delta
  if content == last and (content == "" or elapsed < AGAIN) then return end
  if #found > 0 and not seen then
    seen = true
    print("[ARCHIE] Open answers are readable")
  end
  if send(found) then last, elapsed = content, 0 end
end

return choices
