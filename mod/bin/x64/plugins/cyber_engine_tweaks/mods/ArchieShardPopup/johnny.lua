-- The real conversations between V and Johnny, for A.R.C.H.I.E.'s thoughts on them. Told apart from Johnny's passing remarks by
-- the spoken lines themselves, not by a list of jobs: both must have said enough, and hardly anybody else a word. So
-- nothing in here knows what is still to come. Read only, nothing is kept once the conversation is over.
local PAUSE = 12            -- without a word for so long, it is over
local BY_JOHNNY, BY_V = 6, 4  -- so many lines at least
local GRAVE_JOHNNY, GRAVE_V = 3, 1  -- and so many when they speak of Mikoshi, or the story of the two moves on
local MIKOSHI = {"mikoshi", "Микоши", "микоши", "Мікоші", "мікоші", "ミコシ", "神輿", "神舆", "미코시", "ميكوشي", "มิโคชิ"}
local OTHERS = 2            -- so many lines of others in a row, and it was another conversation
local WHOLE = 14000        -- the same for a first half
local LONGEST = 9000        -- bytes, the end of the conversation counts most

local BREAK, BREAK_WITHIN = 4, 60  -- the second of two talks may follow the first at once: silence between them, and how soon after the job

local lines, quiet, age, still = {}, 0, 0, 0

local johnny = {}

local function count(part)
  local n = {Johnny = 0, V = 0, Other = 0}
  for _, line in ipairs(part) do n[line.who] = n[line.who] + 1 end
  return n
end

local function ofMikoshi(part)
  for _, line in ipairs(part) do
    for _, word in ipairs(MIKOSHI) do
      if line.text:lower():find(word, 1, true) then return true end
    end
  end
  return false
end

-- The stretch in which the two are among themselves, with most of Johnny's words. It begins at most one line before him.
local function stretch(lines)
  local parts, part, others = {}, {}, 0
  for _, line in ipairs(lines) do
    others = line.who == "Other" and others + 1 or 0
    part[#part + 1] = line
    if others >= OTHERS then
      parts[#parts + 1], part, others = part, {}, 0
    end
  end
  parts[#parts + 1] = part
  local best, most = {}, 0
  for _, candidate in ipairs(parts) do
    local n = count(candidate).Johnny
    if n > most then best, most = candidate, n end
  end
  while best[1] and best[1].who ~= "Johnny" and not (best[1].who == "V" and best[2] and best[2].who == "Johnny") do
    table.remove(best, 1)
  end
  while best[#best] and best[#best].who == "Other" do table.remove(best) end
  return best
end

-- who: "Johnny", "V" or "Other". The same line may be handed to more than one display.
function johnny.line(who, text)
  text = type(text) == "string" and text or ""
  for i = #lines, math.max(1, #lines - 3), -1 do
    if text ~= "" and lines[i].text == text and lines[i].who == who then return end
  end
  local last = lines[#lines]
  if who == "V" and last and last.chosen then  -- V says aloud what V has just chosen
    if text ~= "" then last.text, last.chosen = text, nil end
    quiet = 0
    return
  end
  if #lines >= 800 then table.remove(lines, 1) end
  lines[#lines + 1], quiet = {who = who, text = text, at = age, still = still}, 0
  still = 0
end

-- grave: this is certainly one of the real ones, however short V keeps it, see voices.deep()
local function enough(part, grave)
  local n = count(part)
  return n.Johnny >= BY_JOHNNY and n.V >= BY_V or n.Johnny >= GRAVE_JOHNNY and n.V >= GRAVE_V and (grave or ofMikoshi(part)), n
end

-- The answer V picked from the list. It stands for V's words if the game does not hand these over.
function johnny.choice(text)
  if #lines == 0 or type(text) ~= "string" or text == "" then return end
  johnny.line("V", text)
  if lines[#lines].text == text then lines[#lines].chosen = true end
end

-- Is there a real conversation that may not be over yet?
function johnny.pending(grave) return #lines > 0 and enough(stretch(lines), grave) == true end

function johnny.reset() lines, quiet, age, still = {}, 0, 0, 0 end

-- Seconds since the first line of what is being said
function johnny.age() return age end

-- What was said, as text. The end of it counts most, if it is too long
local function said(part, longest)
  local text, size = {}, 0
  for i = #part, 1, -1 do
    size = size + #part[i].text + 10
    if size > longest then break end
    if part[i].text ~= "" then table.insert(text, 1, part[i].who .. ": " .. part[i].text) end
  end
  return #text > 0 and text or nil
end

-- Where the second talk begins if it followed the first without a real pause, or nil (m4mF's log of 2026-12-27: 11 s, all of it
-- inside scenes). The job was completed at jobAt; the longest silence soon after it is the border.
local function second(jobAt, grave)
  local border, longest
  for i, line in ipairs(lines) do
    if line.at > jobAt and (not border or line.still >= BREAK and line.still > longest and line.at <= jobAt + BREAK_WITHIN) then
      border, longest = i, line.still
    end
  end
  if not border then return nil end
  local rest = {}
  for i = border, #lines do rest[#rest + 1] = lines[i] end
  return enough(stretch(rest), grave) and border or nil
end

-- silent: nobody is speaking at this moment, scene or not.
-- talking: somebody speaks, V thinks about an answer, or the scene is still going on (Johnny can be silent for long in there). send(event) gets the finished conversation.
-- half(age), if given: is it only the first half, see voices.half()? Then event.whole has everything from Johnny's first words on, also
-- what others said to V afterwards. If the second talk is in there as well, both are sent, one after the other.
function johnny.update(delta, talking, grave, send, half, silent)
  if #lines == 0 then return end
  still = silent and still + delta or 0
  quiet, age = talking and 0 or quiet + delta, age + delta
  if quiet < PAUSE then return end
  local isHalf, since = false, nil
  if half then isHalf, since = half(age) end
  local border = isHalf and since and second(age - since, grave)
  local later, began = {}, border and lines[border].at
  while border and #lines >= border do table.insert(later, 1, table.remove(lines)) end
  local part, whole = stretch(lines), nil
  if isHalf and part[1] then
    whole = {}
    for _, line in ipairs(lines) do
      if #whole > 0 or line == part[1] then whole[#whole + 1] = line end
    end
  end
  local lasted = age
  johnny.reset()
  johnny.report(part, whole, lasted, grave, send)
  if border then johnny.report(stretch(later), nil, lasted - began, grave, send) end
end

function johnny.report(part, whole, lasted, grave, send)
  local real, n = enough(part, grave)
  if n.Johnny == 0 then return end
  local event = {by_johnny = n.Johnny, by_v = n.V, by_others = n.Other, sure = grave == true or nil, seconds = math.floor(lasted)}
  if real then event.lines = said(part, LONGEST) end
  if whole then event.whole = said(whole, WHOLE) end
  send(event)
end

return johnny
