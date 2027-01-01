"""Builds A.R.C.H.I.E.'s quests from texts.py: journal, texts and two quest graphs as CR2W-JSON for WolvenKit.

awakening.questphase  "The Sound of Silence": error at the landfill, four phone chats, sleep, then he may speak
memories.questphase   the other 13 memories, one quest each, one after the other
side.questphase       "Virtual Insanity", the server next to Judy's workshop

Facts, kept by the game in the save:
  archie_awakening    1 waiting, 2 error at the landfill, 3 the chats have begun, 100 awake
  archie_word         1 sky, 2 smog
Set by the mod's init.lua, which reads them from the game's journal:
  archie_landfill, archie_phone      V dug himself out / Takemura's call is over
  archie_home                        1 while V is in the apartment in Megabuilding H10, else 0
  archie_outside                     1 while V, after the awakening, is anywhere but in that apartment, else 0
  archie_left                        V has left the megabuilding after the awakening, or he awoke without the quest
  archie_synced                      V has used a DataTerm for his city data, or he awoke without the quest
  archie_side_ask                    he has begun to ask for a look at the server; the graph sets it back if V walks out
  archie_side_end                    V has used the server or left Lizzie's; set back likewise
  archie_side_used                   V has used the server, see ArchieServer.reds
  archie_hotel_left                  V has left Placide's hotel after "M'ap Tann Pèlen", or its quest is long complete, see hotel.lua
  archie_unlocked                    "Story Progress" is switched on
  archie_jobs_read, archie_job_<id>  the main jobs have been read / this one is finished
"""
import json, shutil, sys
from pathlib import Path

sys.dont_write_bytecode = True
from texts import *
from texts_de import AFTERWARDS_DE, DE

OUT = Path(sys.argv[1])
QUESTS, CONTACTS = "quests/minor_quest", "contacts"
SOUND, UNKNOWN, ARCHIE = "archie_00_sound_of_silence", "archie_unknown", "archie"
AWAKE = 100
PINS = {**AWAKENING["pins"], "server": SIDE["pin"], "hotel": HOTEL["pin"]}
STRINGS = {}  # key -> text, filled while the journal is built


class Handles:
    def __init__(self): self.n = 0
    def new(self, data):
        self.n += 1
        return {"HandleId": str(self.n - 1), "Data": data}
    @staticmethod
    def ref(handle): return {"HandleRefId": handle["HandleId"]}


def cname(v): return {"$type": "CName", "$storage": "string", "$value": v}
def tdb(v=None): return {"$type": "TweakDBID", "$storage": "string" if v else "uint64", "$value": v or "0"}
def noderef(v=None): return {"$type": "NodeRef", "$storage": "string" if v else "uint64", "$value": v or "0"}
def place(key): return f"#archie_{key}"  # the node in the world that marks the place of a pin
def loc(k): return {"unk1": "0", "value": f"{NS}_{k}"}
def res(path, flags="Soft"):
    return {"DepotPath": {"$type": "ResourcePath", "$storage": "string", "$value": path}, "Flags": flags}


def in_order(root):
    """WolvenKit reads front to back: a handle is written in full where it first appears, later only as a reference."""
    data, names = {}, {}
    def collect(o):
        if isinstance(o, dict):
            if "Data" in o and "HandleId" in o: data[o["HandleId"]] = o["Data"]
            for v in o.values(): collect(v)
        elif isinstance(o, list):
            for v in o: collect(v)
    def emit(o):
        if isinstance(o, list): return [emit(v) for v in o]
        if not isinstance(o, dict): return o
        old = o.get("HandleId", o.get("HandleRefId"))
        if old is None: return {k: emit(v) for k, v in o.items()}
        if old in names: return {"HandleRefId": names[old]}
        names[old] = str(len(names))
        return {"HandleId": names[old], "Data": emit(data[old])}
    collect(root)
    return emit(root)


def write(rel, root):
    root = in_order(root)
    path = OUT / "mod" / NS / (rel + ".json")
    path.parent.mkdir(parents=True, exist_ok=True)
    header = {"WolvenKitVersion": "8.17.4", "WKitJsonVersion": "0.0.9", "GameVersion": 2310,
              "ExportedDateTime": "1970-01-01T00:00:00Z", "DataType": "CR2W", "ArchiveFileName": ""}
    path.write_text(json.dumps({"Header": header, "Data": {
        "Version": 195, "BuildVersion": 0, "RootChunk": root, "EmbeddedFiles": []}}, indent=1), encoding="utf-8")


def text(key, value):
    assert STRINGS.setdefault(key, value) == value, key
    return loc(key)


def quest_id(memory): return f"archie_{memory}_memory"


# So long the phone shows that he is typing before a line appears. The same for all lines, so that they can never
# overtake each other.
TYPING_S = 2
SPEAKING_S = 45  # for his first words, before the objective after them appears


def steps(chat):
    """(id, line, block) for every step of a chat, block: see Graph.later(). A line with a name of its own was put in later: the numbers of the
    others stay as they are, because saves know them."""
    n = 0
    for step in CHATS[chat]:
        if isinstance(step, tuple):
            yield f"{chat}_{step[0]}", step[1], step[2]
        else:
            n += 1
            yield f"{chat}_{n:02}", step, None


def option_id(id_, choice): return f"{id_}_{'abc'[choice]}"


def journal():
    h = Handles()
    def entry(kind, id_, children=None, **more):
        d = {"$type": kind, "id": id_, "journalEntryOverrideDataList": [], **more}
        if children is not None: d["entries"] = children
        return h.new(d)
    def pin(key):
        """It needs a node in the world, see places(). ArchiveXL would take a mere position as well, but for a pin
        without a reference the game never asks (log of v29: neither marker nor route)."""
        nobody = {"dynamicEntityUniqueName": cname("None"), "names": [], "reference": noderef(place(key)),
                  "sceneActorContextName": cname("None"), "slotName": cname("None"), "type": "EntityRef"}
        return entry("gameJournalQuestMapPin", "pin", [], enableGPS=1, slotName=cname("None"), uiAnimation=tdb(),
                     offset={"$type": "Vector3", "X": 0, "Y": 0, "Z": PINS[key][1]},
                     reference={"$type": "gameEntityReference", **nobody},
                     mappinData={"$type": "gamemappinsMappinData", "active": 0, "debugCaption": "",
                                 "localizedCaption": {"unk1": "0", "value": ""},
                                 "mappinType": tdb("Mappins.QuestStaticMappinDefinition"), "scriptData": None,
                                 "variant": "DefaultQuestVariant", "visibleThroughWalls": 1})
    def objective(quest, key, title, description):
        pins = [pin(key)] if quest in (SOUND, SIDE["id"], quest_id(HOTEL["memory"])) and key in PINS else []
        return entry("gameJournalQuestObjective", f"obj_{key}", [
            entry("gameJournalQuestDescription", f"desc_{key}", description=text(f"{quest}_{key}_desc", description)), *pins],
            counter=0, description=text(f"{quest}_{key}", title), districtID="", itemID=tdb(),
            locationPrefabRef=noderef(), optional=0)
    def quest(id_, title, objectives, afterwards):
        """The graphs never touch desc_done: journal.lua shows its text when the quest is complete, in every save."""
        steps_ = [objective(id_, *o) for o in objectives]
        steps_[-1]["Data"]["entries"].append(entry("gameJournalQuestDescription", "desc_done",
                                                   description=text(f"{id_}_done", afterwards)))
        return entry("gameJournalQuest", id_, [entry("gameJournalQuestPhase", "main", steps_, locationPrefabRef=noderef())],
            districtID="", recommendedLevelID=tdb(), title=text(f"{id_}_title", title), type="MinorQuest")
    def message(id_, line, delay=TYPING_S):
        return entry("gameJournalPhoneMessage", id_, attachment=None, delay=delay, imageId=tdb(),
                     isQuestImportant=1, sender="NPC", text=text(id_, line))
    def chat(name):
        for id_, line, _ in steps(name):
            if isinstance(line, str):
                yield message(id_, line)
                continue
            yield entry("gameJournalPhoneChoiceGroup", id_, [
                entry("gameJournalPhoneChoiceEntry", option_id(id_, c), isQuestImportant=1, questCondition=None,
                      text=text(option_id(id_, c), choice[0])) for c, choice in enumerate(line)])
            for c, choice in enumerate(line):
                yield message(option_id(id_, c) + "_reply", choice[1])
        *working, closing = CLOSING[name]
        for line in working:
            yield message(f"{name}_working", line)
        yield message(f"{name}_closed", closing)
    def contact(id_, name, thread, messages):
        return entry("gameJournalContact", id_, [entry("gameJournalPhoneConversation", "main", messages,
                     title=text(f"{id_}_thread", thread))], avatarID=tdb("PhoneAvatars.Avatar_Unknown"),
                     isCallableDefault=0, name=text(f"{id_}_name", name), type="Texter", useFlatMessageLayout=1)
    quests = [quest(SOUND, AWAKENING["title"], [(k, *v) for k, v in AWAKENING["objectives"].items()],
                    AFTERWARDS["awakening"])]
    for memory, title, job, name, description in MEMORIES:
        after = [("hotel", HOTEL["objective"], HOTEL["description"])] if memory == HOTEL["memory"] else []
        quests.append(quest(quest_id(memory), title, [
            ("job", JOB_OBJECTIVE.format(job=name) if job else LAST_OBJECTIVE, description), *after],
            AFTERWARDS[memory]))
    quests.append(quest(SIDE["id"], SIDE["title"], [("server", SIDE["objective"], SIDE["description"])], AFTERWARDS["side"]))
    root = entry("gameJournalRootFolderEntry", "", [
        entry("gameJournalPrimaryFolderEntry", "quests", [entry("gameJournalFolderEntry", "minor_quest", quests)]),
        entry("gameJournalPrimaryFolderEntry", "contacts", [
            contact(UNKNOWN, AWAKENING["contact_unknown"], THREADS["unknown"],
                    [*chat("chat1"), *chat("chat2"), *chat("chat3")]),
            contact(ARCHIE, AWAKENING["contact_archie"], THREADS["archie"],
                    [*chat("chat4"), message("reminder", REMINDER, 3)])])],
        descriptor=res("base\\journal\\descriptor.journaldesc"))
    write("journal.journal", {"$type": "gameJournalResource", "cookingPlatform": "PLATFORM_PC", "entry": root})


def places():
    """The places of the pins as marker nodes in a small sector that is always loaded."""
    everywhere = 99999
    def vector4(p, w=0): return {"$type": "Vector4", **dict(zip("XYZ", p)), "W": w}
    def vector3(p): return {"$type": "Vector3", **dict(zip("XYZ", p))}
    refs, nodes, setup, h = [], [], [], Handles()
    for i, (key, (at, _)) in enumerate(PINS.items()):
        refs.append(noderef(f"$/mod/{NS}/{place(key)}"))
        nodes.append(h.new({"$type": "worldStaticMarkerNode", "debugName": cname("{" + place(key)[1:] + "}"), "isHostOnly": 0,
                            "isVisibleInGame": 1, "proxyScale": None, "sourcePrefabHash": "0", "tag": "None", "tagExt": "None"}))
        setup.append({"Id": "0", "NodeIndex": i, "Position": vector4(at),
                      "Orientation": {"$type": "Quaternion", "i": 0, "j": 0, "k": 0, "r": 1},
                      "Scale": vector3((1, 1, 1)), "Pivot": vector3(at),
                      "Bounds": {"$type": "Box", "Max": vector4(at), "Min": vector4(at)},
                      "QuestPrefabRefHash": refs[-1], "UkHash1": noderef(),
                      "CookedPrefabData": {"DepotPath": {"$type": "ResourcePath", "$storage": "uint64", "$value": "0"}, "Flags": "Default"},
                      "MaxStreamingDistance": 360, "UkFloat1": 320, "Uk10": 1024, "Uk11": 512, "Uk12": 0, "Uk13": "0", "Uk14": "0"})
    write("places.streamingsector", {
        "$type": "worldStreamingSector", "category": "AlwaysLoaded", "cookingPlatform": "PLATFORM_None",
        "externInplaceResource": {"DepotPath": {"$type": "ResourcePath", "$storage": "uint64", "$value": "0"}, "Flags": "Soft"},
        "level": 1, "localInplaceResource": [], "nodeData": {
            "BufferId": "0", "Flags": 0,  # WolvenKit needs the type before the data
            "Type": "WolvenKit.RED4.Archive.Buffer.worldNodeDataBuffer, WolvenKit.RED4, Version=8.17.4.0, Culture=neutral, PublicKeyToken=null",
            "Data": setup},
        "nodeRefs": refs, "nodes": nodes, "persistentNodeIndex": 0, "persistentNodes": [], "variantIndices": [0],
        "variantNodes": [], "version": 62})
    index = {"$type": "worldStreamingBlockIndex", "oup": "Base", "rldGridCell": 0}
    write("places.streamingblock", {"$type": "worldStreamingBlock", "cookingPlatform": "PLATFORM_PC", "index": index, "descriptors": [{
        "$type": "worldStreamingSectorDescriptor", "blockIndex": index, "category": "AlwaysLoaded",
        "data": res(f"mod\\{NS}\\places.streamingsector"), "level": 1, "numNodeRanges": 1, "questPrefabNodeRef": noderef(),
        "streamingBox": {"$type": "Box", "Max": vector4([everywhere] * 3, 3.40282347e+38), "Min": vector4([-everywhere] * 3, -3.40282347e+38)},
        "variants": []}]})


def german(value):
    """The same text in German. Song titles and names stay as they are."""
    after = {AFTERWARDS[key]: line for key, line in AFTERWARDS_DE.items()}
    jobs = {JOB_OBJECTIVE.format(job=name): DE[JOB_OBJECTIVE].format(job=name) for _, _, job, name, _ in MEMORIES if job}
    same = {AWAKENING["title"], AWAKENING["contact_archie"], SIDE["title"], *(title for _, title, *_ in MEMORIES)}
    found = DE.get(value) or after.get(value) or jobs.get(value) or (value if value in same else None)
    assert found, f"texts_de.py has nothing for: {value}"
    return found


def onscreens():
    for key, value in UI.items():
        text(key, value)
    for language, words in (("en", lambda value: value), ("de", german)):
        write(f"onscreens_{language}.json", {"$type": "JsonResource", "cookingPlatform": "PLATFORM_PC", "root": {"HandleId": "0", "Data": {
            "$type": "localizationPersistenceOnScreenEntries", "entries": [{
                "$type": "localizationPersistenceOnScreenEntry", "femaleVariant": words(value), "maleVariant": "",
                "primaryKey": "0", "secondaryKey": f"{NS}_{key}"} for key, value in STRINGS.items()]}}})


class Graph:
    """Every method adds one node and returns its id. chain() connects nodes in a row."""
    MESSAGE, OBJECTIVE = "gameJournalPhoneMessage", "gameJournalQuestObjective"

    def __init__(self):
        self.h, self.nodes, self.next_id, self.later_ids = Handles(), {}, 0, {}
        self.start = self._node("questInputNodeDefinition", [], ["Out"], socketName=cname("In1"))
        self.end = self._node("questOutputNodeDefinition", ["In"], [], socketName=cname("Out1"), type="Terminating")

    def _node(self, kind, inputs, outputs, **more):
        """A save remembers the ids of the nodes it waits at. So the ids of released nodes never change:
        what is put in between later gets its id from later(), new parts go to the end."""
        id_, sockets = self.next_id, {}
        self.next_id += 1
        for name, type_ in [("CutDestination", "CutDestination")] + [(i, "Input") for i in inputs] + [(o, "Output") for o in outputs]:
            sockets[name] = self.h.new({"$type": "questSocketDefinition", "connections": [], "name": cname(name), "type": type_})
        self.nodes[id_] = (self.h.new({"$type": kind, "id": id_, "sockets": list(sockets.values()), **more}), sockets)
        return id_

    def later(self, block, add, *args):
        """add(*args), but with an id beyond the released ones. Every mod version that puts nodes in between
        takes a block of its own: 1000 is v13, 2000 is v15, 3000 is v16, 4000 is v17, 5000 is v19, 6000 is v20,
        7000 is v28,
        8000 is v29, 9000 is v30, 10000 is v44."""
        self.next_id, released = self.later_ids.get(block, block), self.next_id
        node = add(*args)
        self.next_id, self.later_ids[block] = released, self.next_id
        return node

    def _path(self, kind, real):
        return self.h.new({"$type": "gameJournalPath", "className": cname(kind), "editorPath": "",
                           "fileEntryIndex": 1 if real.startswith("contacts") else 2, "realPath": real})

    def entry(self, kind, real):
        return self._node("questJournalNodeDefinition", ["Active", "Inactive"], ["Out"], type=self.h.new({
            "$type": "questJournalEntry_NodeType", "path": self._path(kind, real), "sendNotification": 1}))

    def quest_entry(self, kind, real, notify=1, track=0):
        return self._node("questJournalNodeDefinition", ["Active", "Inactive", "Succeeded", "Failed"], ["Out"], type=self.h.new({
            "$type": "questJournalQuestEntry_NodeType", "optional": 0, "path": self._path(kind, real),
            "sendNotification": notify, "trackQuest": track, "version": "Initial"}))

    def map_pin(self, real):
        return self._node("questMappinManagerNodeDefinition", ["Active", "Inactive"], ["Out"], disablePreviousMappins=0,
                          path=self._path("gameJournalQuestMapPin", real))

    def _condition(self, group, kind, **more):
        return self.h.new({"$type": group, "type": self.h.new({"$type": kind, **more})})

    def _pause(self, *condition, **more):
        return self._node("questPauseConditionNodeDefinition", ["In"], ["Out"], condition=self._condition(*condition, **more))

    def seconds(self, s):
        return self._pause("questTimeCondition", "questRealtimeDelay_ConditionType", hours=0, minutes=0, seconds=s, miliseconds=0)

    def moment(self):
        """A timer of next to no time. While the phone is open, not even that passes."""
        return self._pause("questTimeCondition", "questRealtimeDelay_ConditionType", hours=0, minutes=0, seconds=0, miliseconds=1)

    def game_hours(self, hours):
        return self._pause("questTimeCondition", "questGameTimeDelay_ConditionType", days=0, hours=hours, minutes=0, seconds=0)

    def slept(self): return self._pause("questUICondition", "questTimeSkipped_ConditionType", mode="PostSkip")

    def wait_fact(self, name, value=1):
        return self._pause("questFactsDBCondition", "questVarComparison_ConditionType",
                           comparisonType="GreaterOrEqual", factName=name, value=value)

    def if_fact(self, name, value=1):
        """Sockets True and False"""
        return self._node("questConditionNodeDefinition", ["In"], ["True", "False"], condition=self._condition(
            "questFactsDBCondition", "questVarComparison_ConditionType",
            comparisonType="GreaterOrEqual", factName=name, value=value))

    def set_fact(self, name, value):
        return self._node("questFactsDBManagerNodeDefinition", ["In"], ["Out"], type=self.h.new({
            "$type": "questSetVar_NodeType", "factName": name, "setExactValue": 1, "value": value}))

    def journal_state(self, kind, real, state):
        return self._pause("questJournalCondition", "questJournalEntryState_ConditionType", inverted=0,
                           path=self._path(kind, real), state=state)

    def chosen(self, real): return self.journal_state("gameJournalPhoneChoiceEntry", real, "Succeeded")

    def arrived(self, real): return self.journal_state(self.MESSAGE, real, "Active")

    def first_of(self, count):
        return self._node("questLogicalXorNodeDefinition", [f"In{i + 1}" for i in range(count)], ["Out1"],
                          inputSocketCount=count, outputSocketCount=1)

    def link(self, a, b, out=None, into=None):
        outs, ins = self.nodes[a][1], self.nodes[b][1]
        out = out or ("Out" if "Out" in outs else "Out1")
        into = into or ("In" if "In" in ins else "Active")
        s, d = outs[out], ins[into]
        c = self.h.new({"$type": "graphGraphConnectionDefinition", "source": self.h.ref(s), "destination": self.h.ref(d)})
        s["Data"]["connections"].append(c)
        d["Data"]["connections"].append(self.h.ref(c))

    def chain(self, first, *rest):
        """A step is a node, or (node, input socket). Returns the last node."""
        for step in rest:
            node, into = step if isinstance(step, tuple) else (step, None)
            self.link(first, node, into=into)
            first = node
        return first

    def write(self, rel):
        graph = self.h.new({"$type": "questGraphDefinition", "nodes": [n for n, _ in self.nodes.values()]})
        write(rel, {"$type": "questQuestPhaseResource", "cookingPlatform": "PLATFORM_PC", "graph": graph,
                    "inplacePhases": [], "phasePrefabs": []})

    # --- a little higher up ---
    def show(self, quest, key):
        path = f"{QUESTS}/{quest}/main/obj_{key}"
        objective = self.quest_entry(self.OBJECTIVE, path)
        return objective, self.entry("gameJournalQuestDescription", f"{path}/desc_{key}")

    def done(self, quest, key, notify=1):
        return self.quest_entry(self.OBJECTIVE, f"{QUESTS}/{quest}/main/obj_{key}", notify), "Succeeded"

    def quest_done(self, quest, notify=1):
        return self.quest_entry("gameJournalQuest", f"{QUESTS}/{quest}", notify), "Succeeded"

    def put_in(self, at, base, id_, line, block):
        """A step that came after v16."""
        def add(method, *args): return self.later(block, method, *args)
        if isinstance(line, str):
            return self.chain(at, add(self.entry, self.MESSAGE, f"{base}/{id_}"), add(self.arrived, f"{base}/{id_}"))
        group = self.chain(at, add(self.entry, "gameJournalPhoneChoiceGroup", f"{base}/{id_}"))
        at = add(self.first_of, len(line))
        for c in range(len(line)):
            reply = f"{base}/{option_id(id_, c)}_reply"
            last = self.chain(group, add(self.chosen, f"{base}/{id_}/{option_id(id_, c)}"),
                              add(self.entry, self.MESSAGE, reply), add(self.arrived, reply))
            self.link(last, at, into=f"In{c + 1}")
        return at

    def chat(self, at, contact, name):
        """The whole chat after node "at". Returns its last node. A message node goes on at once, while the
        phone still shows him typing. So every step waits until the message before it has arrived, and then follows
        directly. No timers in here: time stands still while the phone is open (seen in the game with v15)."""
        base = f"{CONTACTS}/{contact}/main"
        def after(at, old, node):
            """node follows at. The timer "old" stood between them up to v15: now only a save that waits there passes it."""
            self.link(old, node)
            return self.chain(at, node)
        def arrived(id_): return self.later(3000, self.arrived, f"{base}/{id_}")
        for n, (id_, line, block) in enumerate(steps(name)):
            if block:
                at = self.put_in(at, base, id_, line, block)
                continue
            if isinstance(line, str):
                old = self.moment() if n else None
                message = self.entry(self.MESSAGE, f"{base}/{id_}")
                at = self.chain(after(at, old, message) if old else self.chain(at, message), arrived(id_))
                continue
            group = after(at, self.later(1000, self.moment), self.entry("gameJournalPhoneChoiceGroup", f"{base}/{id_}"))
            at = self.first_of(len(line))
            for c, choice in enumerate(line):
                option = option_id(id_, c)
                last = self.chain(group, self.chosen(f"{base}/{id_}/{option}"))
                if len(choice) > 2:
                    last = self.chain(last, self.set_fact("archie_word", choice[2]))
                last = self.chain(last, self.entry(self.MESSAGE, f"{base}/{option}_reply"), arrived(f"{option}_reply"))
                self.link(last, at, into=f"In{c + 1}")
        old = self.later(1000, self.moment)
        for _ in CLOSING[name][:-1]:
            working = self.later(2000, self.entry, self.MESSAGE, f"{base}/{name}_working")
            at = self.chain(after(at, old, working), arrived(f"{name}_working"))
            old = self.later(2000, self.moment)
        at = after(at, old, self.later(1000, self.entry, self.MESSAGE, f"{base}/{name}_closed"))
        return self.chain(at, arrived(f"{name}_closed"), self.later(1000, self.moment))


def awakening():
    g = Graph()
    awake = g.set_fact("archie_awakening", AWAKE)  # without the quest
    legacy = g.first_of(2)
    past = g.chain(g.start, g.if_fact("q101_done"))
    g.link(past, legacy, "True", "In1")            # V is past the Relic reboot: he is awake there as before
    waiting = g.set_fact("archie_awakening", 1)
    g.link(past, waiting, "False")
    unlocked = g.chain(waiting, g.wait_fact("archie_landfill"), g.if_fact("archie_unlocked"))
    g.link(unlocked, legacy, "True", "In2")
    g.chain(legacy, awake, g.end)

    error = g.set_fact("archie_awakening", 2)
    g.link(unlocked, error, "False")
    at = g.chain(error, g.wait_fact("archie_phone"), g.seconds(20), g.set_fact("archie_awakening", 3), *g.show(SOUND, "answer"))
    at = g.chat(at, UNKNOWN, "chat1")
    at = g.chain(at, g.done(SOUND, "answer"), *g.show(SOUND, "wait"), g.game_hours(2), g.wait_fact("q101_done"),
                 g.seconds(20), g.done(SOUND, "wait"), *g.show(SOUND, "help"))
    at = g.chat(at, UNKNOWN, "chat2")
    at = g.chat(g.chain(at, g.game_hours(3)), UNKNOWN, "chat3")
    at = g.chat(g.chain(at, g.game_hours(3)), ARCHIE, "chat4")
    asleep = g.chain(at, g.done(SOUND, "help"), *g.show(SOUND, "sleep"))
    slept, awakened = g.slept(), g.set_fact("archie_awakening", AWAKE)
    at_home = g.chain(asleep, slept, g.later(6000, g.if_fact, "archie_home"))
    g.link(at_home, awakened, "True")
    elsewhere = g.later(6000, g.seconds, 5)  # by then this time skip is over, and the next one counts
    g.link(at_home, elsewhere, "False")
    g.chain(elsewhere, slept)
    awakened = g.chain(awakened, g.seconds(5), g.done(SOUND, "sleep"))
    over = g.quest_done(SOUND)
    talk = [g.later(5000, g.quest_entry, *step) for step in (
        (g.OBJECTIVE, f"{QUESTS}/{SOUND}/main/obj_talk", 1, 1),
        ("gameJournalQuestDescription", f"{QUESTS}/{SOUND}/main/obj_talk/desc_talk"))]
    left = g.chain(talk[0], talk[1], g.later(5000, g.wait_fact, "archie_left"), g.later(5000, g.done, SOUND, "talk"))
    # First the DataTerm, then out of the megabuilding. A save of v27 or v28 waits at one of the two and may have been
    # through the other or not: whatever is missing comes next.
    synced = g.chain(left, g.later(8000, g.if_fact, "archie_synced"))
    g.link(synced, over[0], "True", over[1])
    path = f"{QUESTS}/{SOUND}/main/obj_update"
    update = g.later(7000, g.quest_entry, g.OBJECTIVE, path, 1, 1)  # tracked: only then the game draws the route
    spoken = g.chain(awakened, g.later(7000, g.seconds, SPEAKING_S), g.later(9000, g.if_fact, "archie_outside"))
    g.link(spoken, update, "True")
    door = f"{QUESTS}/{SOUND}/main/obj_door"
    inside = g.later(9000, g.quest_entry, g.OBJECTIVE, door, 1, 1)
    g.link(spoken, inside, "False")
    g.chain(inside, g.later(9000, g.entry, "gameJournalQuestDescription", f"{door}/desc_door"),
            g.later(9000, g.map_pin, f"{door}/pin"), g.later(9000, g.wait_fact, "archie_outside"),
            (g.later(9000, g.map_pin, f"{door}/pin"), "Inactive"), g.later(9000, g.done, SOUND, "door"), update)
    g.link(synced, update, "False")
    used = g.chain(update, g.later(7000, g.entry, "gameJournalQuestDescription", f"{path}/desc_update"),
                   g.later(7000, g.map_pin, f"{path}/pin"), g.later(7000, g.wait_fact, "archie_synced"),
                   (g.later(7000, g.map_pin, f"{path}/pin"), "Inactive"), g.later(7000, g.done, SOUND, "update"),
                   g.later(8000, g.if_fact, "archie_left"))
    g.link(used, over[0], "True", over[1])
    g.link(used, talk[0], "False", "Active")
    late = g.chain(asleep, g.game_hours(24), g.seconds(5), g.if_fact("archie_awakening", AWAKE))
    g.link(late, g.entry(g.MESSAGE, f"{CONTACTS}/{ARCHIE}/main/reminder"), "False")
    g.write("awakening.questphase")


def outside(g, quest, finished, over):
    """Out of the hotel before the quest is over. Who is outside already skips it."""
    path = f"{QUESTS}/{quest}/main/obj_hotel"
    there = g.chain(finished, g.later(10000, g.if_fact, "archie_hotel_left"))
    g.link(there, over[0], "True", over[1])
    leave = g.later(10000, g.quest_entry, g.OBJECTIVE, path, 1, 1)
    g.link(there, leave, "False", "Active")
    g.chain(leave, g.later(10000, g.entry, "gameJournalQuestDescription", f"{path}/desc_hotel"),
            g.later(10000, g.map_pin, f"{path}/pin"), g.later(10000, g.wait_fact, "archie_hotel_left"),
            (g.later(10000, g.map_pin, f"{path}/pin"), "Inactive"), g.later(10000, g.done, quest, "hotel"), over)


def memories():
    """Two things run side by side. Each quest watches its own main job and completes as soon as that is
    finished, whether or not its turn has come. The chain shows one open quest at a time and passes over
    those that are complete. What was finished before he woke is ticked off without a notification."""
    g = Graph()
    ready = g.chain(g.start, g.wait_fact("archie_awakening", AWAKE), g.wait_fact("q101_done"), g.wait_fact("archie_jobs_read"))
    ready = g.chain(ready, g.later(5000, g.wait_fact, "archie_left"), g.later(7000, g.wait_fact, "archie_synced"))
    chain = g.chain(ready, g.seconds(30))  # until the journal has settled
    for memory, _, job, *_ in MEMORIES:
        quest = quest_id(memory)
        if not job:  # the last one: all others are complete now
            break
        fact = f"archie_job_{job}"
        before = g.chain(ready, g.if_fact(fact))
        silent, _ = g.done(quest, "job", 0)
        g.link(before, silent, "True", "Succeeded")
        g.chain(silent, g.quest_done(quest, 0))
        watch = g.wait_fact(fact)
        g.link(before, watch, "False")
        finished, over = g.chain(watch, g.seconds(2), g.done(quest, "job")), g.quest_done(quest)
        if memory == HOTEL["memory"]:
            outside(g, quest, finished, over)
        else:
            g.chain(finished, over)

        turn, on = g.chain(chain, g.if_fact(fact)), g.first_of(2)
        g.link(turn, on, "True", "In1")
        objective, description = g.show(quest, "job")
        g.link(turn, objective, "False", "Active")
        shown, settled = g.chain(objective, description, g.wait_fact(fact)), g.seconds(10)
        if memory == HOTEL["memory"]:  # the next quest waits until V is outside as well
            shown = g.chain(shown, g.later(10000, g.wait_fact, "archie_hotel_left"))
        g.link(g.chain(shown, settled), on, into="In2")
        chain = on
    g.chain(chain, *g.show(quest, "job"), g.game_hours(1), g.done(quest, "job"), g.quest_done(quest))
    g.write("memories.questphase")


def side():
    """He asks, V lets him look. Up to mod v41 walking out withdrew the entry; since v42 server.lua ends the wait only once V
    has used the server. The way back stays: saves know these nodes, and one of them may still wait in the old state.
    One wait for both ends: a second one would still be armed in the next round."""
    g = Graph()
    path = f"{QUESTS}/{SIDE['id']}/main/obj_server"
    ask = g.chain(g.start, g.wait_fact("archie_side_ask"))
    gone = g.chain(ask, g.seconds(SIDE["asking_s"]), g.if_fact("archie_side_end"))
    again = g.set_fact("archie_side_ask", 0)
    g.link(gone, again, "True")
    objective = g.quest_entry(g.OBJECTIVE, path, 1, 1)
    g.link(gone, objective, "False", "Active")
    ended = g.chain(objective, g.entry("gameJournalQuestDescription", f"{path}/desc_server"), g.map_pin(f"{path}/pin"),
                    g.wait_fact("archie_side_end"), (g.map_pin(f"{path}/pin"), "Inactive"), g.if_fact("archie_side_used"))
    done, into = g.done(SIDE["id"], "server")
    g.link(ended, done, "True", into)
    g.chain(done, g.seconds(SIDE["looking_s"]), g.quest_done(SIDE["id"]), g.end)
    withdrawn = g.quest_entry(g.OBJECTIVE, path, 0)
    g.link(ended, withdrawn, "False", "Inactive")
    g.chain(withdrawn, (g.quest_entry("gameJournalQuest", f"{QUESTS}/{SIDE['id']}", 0), "Inactive"), again,
            g.set_fact("archie_side_end", 0), ask)
    g.write("side.questphase")


if OUT.exists(): shutil.rmtree(OUT)
journal(); places(); onscreens(); awakening(); memories(); side()
