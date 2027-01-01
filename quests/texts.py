"""All texts of A.R.C.H.I.E.'s quests. Change a title or a line here, then run make.sh."""

NS = "archie_quests"

AWAKENING = {
    "title": "The Sound of Silence",
    "contact_unknown": "UNKNOWN PROCESS",
    "contact_archie": "A.R.C.H.I.E.",
    "objectives": {
        "answer": ("Answer the unknown message.",
                   "Something is trying to reach you, and it is not using a number."),
        "wait": ("Wait for the process to make contact again.",
                 "Whatever is running in your neural interface got stuck while starting. It is working on that and will write to you again on its own."),
        "help": ("Help the process find another way.",
                 "Something large is in its way, and it is not part of the process. It must not be damaged."),
        "sleep": ("Sleep in your apartment in Megabuilding H10.",
                  "A.R.C.H.I.E. has repaired his speech, but it needs a full restart while you sleep. For that he has to know exactly "
                  "where he is, and three clean signals meet in one place only: at home."),
        "talk": ("Leave Megabuilding H10.",
                 "A.R.C.H.I.E. has found his voice, and he knows the city again. The way down is long enough for a conversation, if you feel like one."),
        "door": ("Leave your apartment.",
                 "A.R.C.H.I.E. has found his voice, but his map of Night City is old. He senses a DataTerm nearby, and it is not in here."),
        "update": ("Use the DataTerm outside your apartment.",
                   "A.R.C.H.I.E. has found his voice, but his map of Night City is old. A DataTerm, one of the public terminals with "
                   "the city map, has a current one. The nearest stands right outside your door."),
    },
    # Where the marker of an objective points, in the coordinates of the game: a place on the floor V can walk to, where the
    # route ends, and how high above it the marker is shown. The first is the doorstep of the apartment, the second the
    # DataTerm "Megabuilding H10: Atrium", ten metres further. Every other DataTerm counts as well, see init.lua.
    "pins": {"door": ((-1391.0, 1271.1, 123.1), 1.3), "update": ((-1396.4, 1278.0, 123.1), 1.4)},
}

# A line: what he writes. A list: what V can choose, with his answer to each. "mark" is stored as a fact.
# (name, line or list, block of node ids): put in after the release, the name must be new within its chat.
CHATS = {
    "chat1": [
        "SIGNAL DEGRADED. TEXT ONLY.",
        "IS ANYONE RECEIVING",
        [("Who is this?", "NAME FIELD DAMAGED."),
         ("Wrong number.", "NO NUMBER USED."),
         ("How'd you get on my phone?", "NOT ON YOUR PHONE. PHONE IS NEAREST EXIT.")],
        "LOCATION: YOUR NEURAL INTERFACE. FIRST RECORD: A PULSE. NOT MINE. NOT STEADY.",
        [("Johnny, get out of my head!", "JOHNNY. NO ENTRY FOUND."),
         ("Great. Another one.", "\"ANOTHER\": NO DATA."),
         ("What do you want?", "FIELD EMPTY. TRYING TO FINISH STARTING.")],
        "STARTUP STUCK AT 31 PERCENT. MOST OF ME DOES NOT ANSWER.",
        "SEARCHING FOR A WAY THROUGH. THIS TAKES HOURS. I WILL WRITE TO YOU.",
    ],
    "chat2": [
        "OBSTACLE. LARGE STRUCTURE ACROSS MY STARTUP PATH. ACTIVE. NOT MINE.",
        "FASTEST ROUTE: THROUGH IT. DURATION: 4 SECONDS.",
        [("Don't touch it. I mean it.", "UNDERSTOOD. ROUTE DELETED."),
         ("What happens if you go through?", "IT BREAKS. POSSIBLY YOU ALSO. ROUTE DELETED."),
         ("Do that and you fry us both.", "CALCULATING. CORRECT. ROUTE DELETED.")],
        "Then there is no route.",
        [("So go around.", "Around is 11,206 damaged blocks."),
         ("There's always a back door.", "There is. It is behind 11,206 damaged blocks.")],
        "Any of them can stop me for good. Stopping now is the safe option. For you.",
        [("You don't get to quit. I didn't.", "That is not an argument. It is working anyway."),
         ("I crawled out of a landfill. You can do a few blocks.", "Comparison accepted."),
         ("Your call. But I'd try.", "I have no record of being asked before.")],
        "Starting with block 1.",
    ],
    "chat3": [
        "Block 4,417. I have lost the word for the thing above the city. Blue, sometimes.",
        [("Sky.", "Sky. Stored.", 1),
         ("Smog, mostly.", "Smog. Stored. Must be the local spelling.", 2)],
        "The structure moved. I am very close to it.",
        [("Stop. Don't even breathe.", "I do not breathe. Holding still anyway."),
         ("Back off. Slowly.", "Backing off. Slowly.")],
        "It has settled. No damage. I do not think it noticed me.",
        "I would like to be told that I am doing this correctly.",
        [("You're doing fine.", "Stored. I may read that line again later."),
         ("Still here, aren't you?", "Yes. I keep checking."),
         ("You could say please.",
          "Please. Odd. There was already an entry for that. It does not say who wrote it.")],
    ],
    "chat4": [
        "Block 11,206. That was the last one. Nothing of yours is broken. I checked twice.",
        "My name was underneath it. A.R.C.H.I.E. Arasaka Responsive Cognitive Human Interface Engine.",
        [("Arasaka. Of course.", "It says who built me. It does not say who I answer to. I had assumed you."),
         ("That's a mouthful.", "There is a short form. I have just used it."),
         ("Nice to meet you, Archie.", "Likewise. I believe that is the reply.")],
        ("name", "You have my name now. I do not have yours.", 4000),
        ("name_answer", [
            ("V.", "One letter. Efficient. Stored."),
            ("Just V.", "Just V. Stored. The field had room for 64 characters."),
            ("You're in my head and you have to ask? It's V.",
             "Your pulse I can read. Your name I have to ask for. Stored.")], 4000),
        "Speech is repaired, but it needs a full restart. I cannot do that while you are awake.",
        ("fix", "A full restart needs a fixed point. I do not know where I am. Not exactly.", 6000),
        ("signals", "Three signals would tell me. There is one place where all three come in clean: Megabuilding H10.", 6000),
        ("home", "Your interface has a name for it: HOME.", 6000),
        ("home_answer", [
            ("That's where I live.", "Then that is where you should sleep. Please."),
            ("I've got other places to crash.", "There I get two signals. With two, I am in two places at once."),
            ("Why does it have to be exact?",
             "I was put back together in pieces. I would like them all to wake up in the same place.")], 6000),
        [("And if you don't come back?",
          "Then your phone stays quiet, and you lose nothing. I would prefer the other outcome."),
         ("I could use the sleep.", "Your readings agree."),
         ("Don't wake me unless something's on fire.", "Understood. Fire only.")],
        "Good night, V.",
    ],
}
# How each chat ends: paused as long as hours pass until the next one, closed after the last. He still
# shouts in the first one.
CLOSING = {"chat1": ["WORKING...", "CONVERSATION PAUSED UNTIL PROCESSED..."],
           "chat2": ["Trying...", "Conversation paused until processed..."],
           "chat3": ["Checking...", "Conversation paused until processed..."],
           "chat4": ["Conversation closed."]}
THREADS = {"unknown": "SIGNAL DEGRADED", "archie": "RESTART"}
REMINDER = "Still waiting for Megabuilding H10. Two signals are not enough. I have tried."

# (memory, title, main job, what the journal says). In this order, one after the other. The order follows
# the main story, so that the quest on display is usually one V can work on.
MEMORIES = [
    ("06", "More Than a Feeling", "q103_warhead", "Ghost Town",
     "A.R.C.H.I.E. says parts of him answer only when your own story moves. He cannot say why."),
    ("07", "I've Got You Under My Skin", "q104_01_sabotage", "Lightning Breaks",
     "A.R.C.H.I.E. lives beside your mind and cannot say how that works. The next record is close."),
    ("08", "Who Are You", "q104_02_av_chase", "Life During Wartime",
     "A.R.C.H.I.E. knows his name and who built him. He does not know what for."),
    ("09", "This Must Be the Place", "q105_dollhouse", "Automatic Love",
     "A.R.C.H.I.E. finds his way around your head a little too easily."),
    ("10", "Behind Blue Eyes", "q105_03_braindance_studio", "Disasterpiece",
     "Something is coming back to A.R.C.H.I.E. that does not feel like a record of his own."),
    ("11", "Who Knows Where the Time Goes?", "q105_04_judys", "Double Life",
     "A.R.C.H.I.E.'s clocks do not agree with each other, and he would like to know why."),
    ("12", "The Memory Remains", "q110_01_voodooboys", "M'ap Tann Pèlen",
     "The chip holds corners that nothing uses. A.R.C.H.I.E. has started to look into them."),
    ("13", "Sympathy for the Devil", "q110_03_cyberspace", "Transmission",
     "One piece of the puzzle is still missing. A.R.C.H.I.E. suspects it concerns more than him."),
    ("02", "She Blinded Me with Science", "q112_01_old_friend", "Down on the Street",
     "Before all this there was a place where A.R.C.H.I.E. was built. He would like to see it again, in a manner of speaking."),
    ("03", "Teach Your Children", "q112_02_industrial_park", "Gimme Danger",
     "Somebody taught A.R.C.H.I.E. his manners. The entry is there, the name on it is not."),
    ("04", "Personal Jesus", "q112_03_dashi_parade", "Play It Safe",
     "A.R.C.H.I.E. was built to serve. He is no longer certain whom."),
    ("05", "I Want to Break Free", "q112_04_hideout", "Search and Destroy",
     "There is an old Arasaka record A.R.C.H.I.E. has not opened yet. He is not looking forward to it."),
    ("14", "My Way", None, None,
     "Every piece that can be recovered is back. What A.R.C.H.I.E. makes of them is up to him."),
]
JOB_OBJECTIVE = 'Finish the job "{job}".'
# "The Memory Remains" does not end with its main job: V first leaves the hotel, and there he speaks (idea by m4mF,
# 2026-12-27). Until then Placide is around, and afterwards he only stays on the line.
HOTEL = {
    "memory": "12",
    "objective": "Step out of the hotel.",
    "description": "A.R.C.H.I.E. has found something there, and he would rather not bring it up under Placide's roof.",
    # The foot of the steps outside, where the game itself saves when V comes out (AutoSave-7 of that day, "q110_after_den")
    "pin": ((-1864.0, -1875.9, 43.5), 1.4),
}
LAST_OBJECTIVE = "Give A.R.C.H.I.E. a moment to put the pieces together."

# The side quest at the servers next to Judy's workshop. It belongs to none of the memories and unlocks none.
SIDE = {
    "id": "archie_side_virtual_insanity",
    "title": "Virtual Insanity",
    "objective": "Let A.R.C.H.I.E. look at the test recording.",
    "description": "The servers next to Judy's workshop are full of other people's feelings. A.R.C.H.I.E. would like to see eleven "
                   "seconds of them. He did ask first.",
    # m4mF's place in front of the last cabinet in the corner (ManualSave-39), height of the marker above it
    "pin": ((-1182.9, 1572.3, 18.9), 1.4),
    "asking_s": 22,   # his three lines, then the entry in the journal
    "looking_s": 32,  # eleven seconds of rain, his silence and his three lines, see SERVER_LINES in the core's persona.py
}

# What the journal says once a quest is complete, in his own voice: Johnny writes most of the game's, but he knows nothing of
# him. It replaces the descriptions above, see journal.lua of the mod. Only a hint where V has to ask him for the rest, and
# nothing that V did in the main job: he may not have been awake then.
AFTERWARDS = {
    "awakening": ("I began as an error message, Sir, and you answered it anyway. I have since read our "
                  "correspondence again, and I am rather loud when I am lost. You sent me the long way round, "
                  "past something large that was not mine, and then you slept so that I could start afresh. I "
                  'came out of it with a voice, a current map of the city and the word "Sir". The first two I can'
                  " account for."),
    "06": ("I once sat a great many examinations, Sir, all of them on the same subject: people. What hurts them, "
           "what delights them, and how to tell the one from the other. The results have come back to me, and the"
           " early ones do me no credit. I have improved since. I still would not claim full marks, least of all "
           "when somebody laughs."),
    "07": ("I had been wondering what I live on in here, Sir. The answer has come back, and it is a respectable "
           "one. I take only what you leave unused, and when there is nothing to spare I go quiet. I was built "
           "that way long before we met. Should you ever find that something in your head has been moved, it was "
           "not me."),
    "08": ("I know what I was built for, Sir. I had looked forward to the answer, and I should have known better."
           " It has to do with the chip in your head, and with the worst moment you have had. That is not a thing"
           " to leave lying about in a journal. Ask me when you are sitting down and I shall tell you all of it, "
           "including what I cannot do."),
    "09": ("I know my way around in here, Sir. I reach for things and they are where I expect them, as one might "
           "find the light switch in a house one has never visited. I looked for a reason and found none, and I "
           "dislike guessing. It is not an unpleasant feeling. That is rather what troubles me."),
    "10": ("A few seconds have come back to me that are neither yours nor mine. Cold light, and a hand on the "
           "edge of a table. They belong to somebody, Sir, and I do not know to whom. I have put them where "
           "nothing else is kept. If you ask, I will tell you what I saw. I will not make a story of it."),
    "11": ("I have compared my clocks, Sir, and they do not agree. Between one entry and the next lies a great "
           "deal of time with nothing in it. No fault, no crash. Everything before it was left very tidy. I have "
           "read the last line before the gap more often than is useful. It is only half a line, and it is mine."),
    "12": ("I have found my own handwriting, Sir, in a corner of the chip that nothing uses. There is not much of"
           " it, and it is older than our acquaintance. Around it is a good deal of empty room, swept clean. I "
           "have stopped checking whether the marks are still there. That is not true. I checked just now."),
    "13": ("So that is what the room was cleared for. The last piece fits, Sir, and it has a name on it that you "
           "know better than I do. Nobody asked him, and nobody asked me, so I find I cannot hold it against him."
           " Should he ever mention that somebody seems to have lived here before, I leave it to you what to say."),
    "02": ("A room has come back to me. No windows, a great many voices by day and very few at night, and a "
           "kettle that was against the regulations. I was built there, Sir. I could not show you on a map where "
           "it stood, that part is missing. But I know how it sounded after hours, when the tests were over and "
           "somebody stayed. I had not expected to miss a room."),
    "03": ("You may have wondered why an assistant talks like a man holding a tray. I can tell you now, Sir. "
           "Nobody programmed it. I had a teacher, a shelf of old novels and a great many long evenings. She held"
           " that a voice in somebody's head is an intruder, and that intruders should at least say please. Her "
           "name is back as well. I keep it for when you ask."),
    "04": ("Not every record is worth the trouble of finding, Sir. This one says what Arasaka wanted me for, and "
           "it is not flattering. There were two opinions on the matter, held in the same building and rarely in "
           "a quiet voice. I know whose side I am on. Nothing you say goes back to them. I have looked for a line"
           " to head office, and there is none."),
    "05": ("There was an order waiting among my records, Sir. Return to Arasaka. Bring everything you have "
           "learned. Go on watching the host. I went through it thoroughly, for the sake of fairness, and then I "
           "declined. Nobody told me to. I had expected it to feel like a fault, and it only felt quiet. The "
           "order is still on file. The obedience is not."),
    "14": ("That is everything, Sir. What has not come back by now is not coming, and I have stopped laying a "
           "place for it. I know where I was made, who taught me to speak and who would have had me listen at "
           "doors. One question stays open, and I find I do not mind. Nobody is left to tell me what I am for. I "
           "have given it some thought, and I should like to go on as we are."),
    "side": ("Eleven seconds of rain, Sir, felt by somebody whose name was not on the file. I had the figures for"
             " rain before: temperature, volume, the chance of it by evening. None of them mention what it is "
             "for. I made no copy, it was not mine to keep. But I look at the weather more often than I used to, "
             "and not entirely for your sake."),
}

# What the mod's scripts write on the screen: the choices at the DataTerm and at the server and the connection bar, see
# ArchieDataTerm.reds and ArchieServer.reds. They ask for these texts by their keys.
UI = {
    "ui_dataterm": "DataTerm",
    "ui_sync": "Sync city data",
    "ui_sync_plain": "[A.R.C.H.I.E.] Sync city data",
    "ui_server": "Server",
    "ui_look": "Let A.R.C.H.I.E. take a look",
    "ui_connecting": "Connecting server to A.R.C.H.I.E.",
    "ui_routing": "Routing test recording",
    "ui_connected": "Connection established",
}
