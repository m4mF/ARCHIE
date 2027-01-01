"""Reads the states of the quests from sav.dat (game 2.5 and 2.51), read-only and without other packages.

Save container: REDmodding's documentation of the save format. The layout of JournalManager was worked out from real saves.
States: REDnode, gameJournalEntryState. Seed of the MurmurHash3: from five hashes printed by Cyber Engine Tweaks.
"""
from collections import Counter
import re
import struct

STATES = {0:"Undefined", 1:"Inactive", 2:"Active", 3:"Succeeded", 4:"Failed"}
MAX_RAW = 512 * 1024 * 1024
# (game version, save version) pairs whose layout was checked against real saves.
SUPPORTED_VERSIONS = {(2500, 277), (2510, 277)}


def unpack(fmt, data, offset):
    if offset < 0 or offset + struct.calcsize(fmt) > len(data):
        raise ValueError("Unexpected end of data.")
    return struct.unpack_from(fmt, data, offset)


def lz4_block(data, expected):
    out = bytearray()
    pos = 0

    def length(n):
        nonlocal pos
        if n == 15:
            while True:
                if pos >= len(data):
                    raise ValueError("Truncated LZ4 length.")
                value = data[pos]
                pos += 1
                n += value
                if n > expected:
                    raise ValueError("LZ4 length exceeds expected size.")
                if value != 255:
                    break
        return n

    while pos < len(data):
        token = data[pos]
        pos += 1
        literal_count = length(token >> 4)
        if pos + literal_count > len(data) or len(out) + literal_count > expected:
            raise ValueError("Invalid LZ4 literal length.")
        out.extend(data[pos:pos+literal_count])
        pos += literal_count
        if pos == len(data):
            break
        offset, = unpack("<H", data, pos)
        pos += 2
        if not 0 < offset <= len(out):
            raise ValueError("Invalid LZ4 match offset.")
        count = length(token & 15) + 4
        if len(out) + count > expected:
            raise ValueError("LZ4 match exceeds expected output size.")
        pattern = out[-offset:]
        out.extend((pattern * ((count + offset - 1) // offset))[:count])
    if len(out) != expected:
        raise ValueError("LZ4 decoded size does not match expected size.")
    return out


def packed(data, pos):
    first, = unpack("<B", data, pos)
    pos += 1
    value = first & 0x3f
    if first & 0x40:
        for shift in (6,13,20,27):
            b, = unpack("<B", data, pos)
            pos += 1
            value |= (b & 0x7f) << shift
            if not b & 0x80:
                break
        else:
            raise ValueError("Packed integer overflow.")
    return (-value if first & 0x80 else value), pos


def read_container(data):
    if data[:4] != b"VASC" or data[25:29] != b"FZLC" or data[-4:] != b"ENOD":
        raise ValueError("Unsupported save container layout.")
    save_version, game_version = unpack("<II", data, 4)
    if (game_version, save_version) not in SUPPORTED_VERSIONS:
        raise ValueError(f"Unverified save schema: game {game_version}, save {save_version}.")
    node_offset, = unpack("<I", data, len(data)-8)
    if data[node_offset:node_offset+4] != b"EDON":
        raise ValueError("Missing node directory.")
    count, pos = packed(data, node_offset+4)
    if not 0 < count <= 100000:
        raise ValueError("Invalid node count.")
    journal = []
    for _ in range(count):
        size, pos = packed(data, pos)
        width = -size if size < 0 else size*2
        if width < 0 or pos+width > len(data)-8:
            raise ValueError("Invalid node name length.")
        name = data[pos:pos+width].decode("utf-8" if size < 0 else "utf-16le")
        pos += width
        next_id, child_id, offset, length = unpack("<iiII", data, pos)
        pos += 16
        if name == "JournalManager":
            journal.append((offset, length))
    if pos != len(data)-8 or len(journal) != 1:
        raise ValueError("Unexpected node directory or JournalManager count.")
    (journal_offset, journal_size), = journal
    chunks_n, = unpack("<I", data, 29)
    if not 0 < chunks_n < 10000:
        raise ValueError("Invalid chunk count.")
    chunks = [unpack("<III", data, 33+12*i) for i in range(chunks_n)]
    logical = chunks[0][0]
    directory_end = 33+12*chunks_n
    if not directory_end <= logical <= node_offset:
        raise ValueError("Invalid first chunk offset.")
    if sum(raw for _,_,raw in chunks) > MAX_RAW:
        raise ValueError("Save exceeds probe memory limit.")
    extracted = bytearray()
    previous_end = logical
    for off, comp, raw in chunks:
        if off != previous_end or comp <= 0 or not 0 < raw <= MAX_RAW or off+comp > node_offset:
            raise ValueError("Unexpected chunk bounds.")
        previous_end = off+comp
        end = logical+raw
        # Decode only chunks overlapping the journal node.
        if logical < journal_offset+journal_size and end > journal_offset:
            block = data[off:off+comp]
            if block[:4] == b"4ZLX":
                if unpack("<I",block,4)[0] != raw:
                    raise ValueError("Compressed chunk header size mismatch.")
                decoded = lz4_block(block[8:],raw)
            elif comp == raw:
                decoded = block
            else:
                raise ValueError("Unknown compression format.")
            extracted.extend(decoded[max(0,journal_offset-logical):min(raw,journal_offset+journal_size-logical)])
        logical=end
    if previous_end != node_offset or len(extracted) != journal_size:
        raise ValueError("Journal node extraction was incomplete.")
    return save_version, game_version, count, chunks_n, bytes(extracted)


def probe_data(data):
    version, game, nodes, chunks, journal = read_container(data)
    node_id, count = unpack("<II", journal, 0)
    if count > 1000000 or 8+count*15 > len(journal):
        raise ValueError("Unrecognized JournalManager record layout.")
    rows = []
    for i in range(count):
        key,state,unknown1,unknown2,unknown3 = unpack("<IIIHB",journal,8+i*15)
        if state not in STATES:
            raise ValueError("Unexpected candidate journal state value.")
        rows.append({"hash":key,"state_code":state,"state":STATES[state]})
    if len({r["hash"] for r in rows}) != count:
        raise ValueError("Unexpected duplicate state hashes.")
    return {"save_version":version,"game_version":game,"container_nodes":nodes,"chunks":chunks,
            "journal_node_bytes":len(journal),"journal_records":count,"unparsed_tail_bytes":len(journal)-8-count*15,
            "candidate_state_counts":dict(Counter(r["state"] for r in rows)),
            "records":rows,"status":"journal layout verified against CET samples and one manually reviewed save"}


def murmur3_path(path):
    """MurmurHash3 x86_32 of the UTF-8 journal path, seed 0x5eedba5e."""
    raw = path.encode("utf-8")
    mask = 0xffffffff
    def rotate(value, n):
        return ((value << n) | (value >> (32-n))) & mask
    h = 0x5eedba5e
    for i in range(0, len(raw)//4*4, 4):
        k, = struct.unpack_from("<I",raw,i)
        k = rotate(k*0xcc9e2d51 & mask,15)*0x1b873593 & mask
        h ^= k
        h = (rotate(h,13)*5+0xe6546b64) & mask
    k = int.from_bytes(raw[len(raw)//4*4:], "little")
    h ^= rotate(k*0xcc9e2d51 & mask,15)*0x1b873593 & mask
    h ^= len(raw)
    h ^= h >> 16
    h = h*0x85ebca6b & mask
    h ^= h >> 13
    h = h*0xc2b2ae35 & mask
    h ^= h >> 16
    return h


def read_for_metadata(path, meta, entries):
    """Reject mismatched or unsupported files; return only mapped quest states."""
    data = path.read_bytes()
    if meta.get("fileSize") != len(data):
        raise ValueError("Binary save size does not match metadata.")
    time, date = unpack("<II",data,13)
    stamp = f"{time>>22}:{(time>>16)&63}:{(time>>10)&63}, {((date>>10)%32)+1}.{((date>>15)%32)+1}.{date>>20}"
    if stamp != re.sub(r"\b0+(?=\d)", "", str(meta.get("timestampString"))):  # the game writes "1.01.2027"
        raise ValueError("Binary save timestamp does not match metadata.")
    result = probe_data(data)
    if result["game_version"] != meta.get("gameVersion") or result["save_version"] != meta.get("saveVersion"):
        raise ValueError("Binary save version does not match metadata.")
    index = {r["hash"]: r["state"] for r in result["records"]}
    paths = {r["path"] for r in entries if r.get("path") and r.get("kind") != "activity"}
    hashes = {}
    for p in paths:
        hashes.setdefault(murmur3_path(p),set()).add(p)
    states = {}
    for h, ps in hashes.items():
        if len(ps) == 1 and h in index:
            states[next(iter(ps))] = index[h]
    return {"available": True, "source": "sav.dat JournalManager",
            "journal_records": result["journal_records"], "mapped_quest_paths": len(states),
            "hash_collisions": sum(len(ps)>1 for ps in hashes.values()),
            "all_journal_state_counts": result["candidate_state_counts"],
            "states_by_path": states, "warnings": [],
            "unparsed_tail_bytes": result["unparsed_tail_bytes"]}
