"""The page: English, or German if the game's subtitles are German. Names of jobs stay English."""

import html
import json
from pathlib import Path

from ncc.categories import DISTRICTS, FIXERS, GROUPS, STATUSES, group_counts
from ncc.entries import STARTS
from ncc.saves import LIFE_PATHS

HERE = Path(__file__).resolve().parent
GERMAN = {
    "Main Jobs": "Hauptaufträge", "Side Jobs": "Nebenaufträge", "Gigs": "Gigs", "Fixer Rewards": "Fixer-Belohnungen",
    "Cyberpsycho Sightings": "Cyberpsychos", "Vehicles": "Fahrzeuge", "Courier Jobs": "Kurieraufträge",
    "Other Map Activities": "Weitere Orte",
    "Prologue": "Prolog", "Main storyline": "Haupthandlung", "Epilogues": "Epiloge", "Story journal groups": "Handlungsstränge",
    "Side quests": "Nebenaufträge", "Minor quests": "Kleinere Aufträge", "Fixer reward quests": "Belohnungen der Fixer",
    "Named sightings": "Sichtungen", "Vehicle entries": "Fahrzeuge", "Courier missions": "Kurieraufträge",
    "Courier side quests": "Weitere Kurieraufträge", "Illegal Entries": "Unbefugtes Betreten", "World Encounters": "Begegnungen",
    "Base game": "Hauptspiel", "Tutorial": "Tutorial", "Unassigned fixer": "Ohne Fixer",
    "Completed": "Erledigt", "Active": "Aktiv", "Failed": "Fehlgeschlagen", "Inactive": "Inaktiv", "Not in the journal": "Nicht im Journal",
    "Unclear": "Unklar", "Entries": "Einträge", "completed": "erledigt", "matching entries": "passende Einträge",
    "All": "Alle", "Categories": "Kategorien", "Search": "Suche", "Search jobs and activities": "Aufträge und Orte suchen", "Status": "Status", "Fixer": "Fixer",
    "District": "Bezirk", "Origin": "Herkunft", "All statuses": "Jeder Status", "All fixers": "Alle Fixer",
    "All districts": "Alle Bezirke", "All origins": "Beides", "Reset filters": "Filter zurücksetzen", "Expand all": "Alle aufklappen",
    "Collapse all": "Alle zuklappen", "Job / activity": "Auftrag / Ort", "Hint": "Hinweis", "Total": "Gesamt", "Level": "Level",
    "Street Cred": "Street Cred", "Checklist, read from your newest save": "Checkliste, gelesen aus deinem neuesten Spielstand",
    "Up to date": "Aktuell", "Waiting for a readable save": "Wartet auf einen lesbaren Spielstand",
    "A.R.C.H.I.E. is not running, this is the last state": "A.R.C.H.I.E. läuft nicht, das ist der letzte Stand",
    "There are saves, but the newest one cannot be read. The reason is in the log of A.R.C.H.I.E.":
        "Spielstände sind da, aber der neueste lässt sich nicht lesen. Der Grund steht im Protokoll von A.R.C.H.I.E.",
    "Waiting for your first save in this game version (2.5 or 2.51).": "Wartet auf deinen ersten Spielstand aus Spielversion 2.5 oder 2.51.",
    "Contains spoilers. Save the game and the list follows after a few seconds. The totals count what the list knows, some jobs exclude each other.":
        "Enthält Spoiler. Nach dem Speichern im Spiel zieht die Liste in wenigen Sekunden nach. Die Zahlen zählen, was die Liste kennt, "
        "manche Aufträge schließen sich gegenseitig aus.",
    "Do it now": "Jetzt erledigen", "Lost for good": "Endgültig verloren", "Worth checking": "Bitte prüfen",
    "Your save calls this job failed.": "In deinem Spielstand ist dieser Auftrag fehlgeschlagen.",
    "This job can no longer be done, because {by} is over.": "Dieser Auftrag geht nicht mehr, weil {by} abgeschlossen ist.",
    "This job can no longer be done, because {by} has begun.": "Dieser Auftrag geht nicht mehr, weil {by} begonnen hat.",
    "{by} has begun. If you go on with it, this job is lost.": "{by} läuft. Spielst du dort weiter, ist dieser Auftrag verloren.",
    "{by} has begun. If you go on with it, this job may be lost.": "{by} läuft. Spielst du dort weiter, ist dieser Auftrag vielleicht verloren.",
    "If you cannot leave any more, last save before it:": "Falls du nicht mehr wegkommst, letzter Spielstand davor:",
    "{by} has begun. That may already close this job, the guides disagree.": "{by} hat begonnen. Das versperrt diesen Auftrag vielleicht schon, die Guides sind sich nicht einig.",
    "It should have turned up by now, but it can still be on its way.": "Der Auftrag hätte längst auftauchen müssen, kann aber noch kommen.",
    "Last save before it:": "Letzter Spielstand davor:", "And from before {by} began:": "Und aus der Zeit vor dem Beginn von {by}:",
    "level": "Level", "overwritten since, copy:": "inzwischen überschrieben, Kopie:",
    "There is no save from before it any more.": "Einen Spielstand von davor gibt es nicht mehr.",
    "To use a copy: put its whole folder into {folder} and load it in the game. The copy has the date shown here.":
        "So nutzt du eine Kopie: Lege ihren ganzen Ordner nach {folder} und lade sie im Spiel. Sie trägt das hier genannte Datum.",
    "Whether you have missed something could not be checked this time.": "Ob du etwas verpasst hast, ließ sich diesmal nicht prüfen.",
}
LABELS = {"completed": "Completed", "active": "Active", "failed": "Failed", "inactive": "Inactive", "open": "Not in the journal", "unclear": "Unclear"}
MARKS = {"completed": "✓", "active": "●", "failed": "×", "inactive": "–", "open": "", "unclear": "?"}
COUNTED = {"Illegal Entry": "Illegal Entries", "World encounter markers": "World Encounters"}  # they have no names of their own
MAIN_ORDER = ["Prologue", "Main storyline", "Epilogues", "Phantom Liberty", "Story journal groups"]
assert set(LABELS) == set(MARKS) == set(STATUSES)


def esc(value):
    return html.escape(str(value))


def words(german):
    return (lambda text: GERMAN.get(text, text)) if german else (lambda text: text)


def _wordmark():
    """The name as a drawing: m4mF's lettering, "complete." below."""
    return (HERE / "wordmark.svg").read_text(encoding="utf-8").strip()


def _head(german, title):
    style = (HERE / "style.css").read_text(encoding="utf-8")
    return (f'<!doctype html><html lang="{"de" if german else "en"}"><head><meta charset="utf-8">'
            f'<meta name="viewport" content="width=device-width, initial-scale=1"><title>{esc(title)}</title><style>{style}</style></head><body><main>')


def waiting_page(german, unreadable=False):
    w = words(german)
    return (_head(german, "NCC") + f'<header><h1>{_wordmark()}</h1><p>'
            + esc(w("There are saves, but the newest one cannot be read. The reason is in the log of A.R.C.H.I.E.") if unreadable else
                  w("Waiting for your first save in this game version (2.5 or 2.51).")) + '</p></header></main><script>'
            "setInterval(async () => { try { if ((await (await fetch('/status.json', {cache: 'no-store'})).json()).revision) location.reload(); }"
            " catch (e) {} }, 2000);</script></body></html>")


def _hint(row, hints, german):
    """Only for jobs V is on right now: earlier it would be a spoiler, later it is of no use."""
    hint = hints.get(row["id"])
    if row["status"] != "active" or not hint or hint["name"] != row["name"] or hint["origin"] != row["origin"]:
        return ""
    return (f'<aside class="completion-hint"><strong>{words(german)("Hint")}</strong><p>{esc(hint["text"] if german else hint["text_en"])}</p></aside>')


def _entry(row, group, subgroup, hints, german):
    w = words(german)
    title, state, origin = row["name"], row["status"], w(row["origin"])
    where = " / ".join(x for x in (row["district"], row["subdistrict"]) if x)
    if group == "gigs":  # the fixer says it all
        where, title = "", title.removeprefix("Gig: ")
    elif group == "rewards":
        where = row["fixer"]
    subtitle = " · ".join(x for x in (w("Tutorial") if row["id"] == "q000_tutorial" else "", where, origin) if x)
    search = " ".join((title, row["id"], origin, w(GROUPS[group]), w(subgroup), row["district"], row["subdistrict"], row["fixer"])).casefold()
    data = (f'data-status="{state}" data-origin="{esc(row["origin"])}" data-district="{esc(row["district"])}" '
            f'data-fixer="{esc(row["fixer"])}" data-search="{esc(search)}"')
    if group == "map":
        return f'<span class="counter-record" {data} hidden></span>'
    shown = w("Do it now" if row.get("now") else LABELS[state])
    return (f'<tr class="quest {state}{" now" if row.get("now") else ""}" {data}><td><div class="quest-name"><span aria-hidden="true" class="check {state}">{MARKS[state]}</span>'
            f'<div><strong>{esc(title)}</strong><small>{esc(subtitle)}</small>{_hint(row, hints, german)}</div></div></td>'
            f'<td class="state"><span>{esc(shown)}</span></td></tr>')


def _section(group, rows, hints, german):
    w = words(german)
    name = (lambda row: row["fixer"] or "Unassigned fixer") if group == "gigs" else (lambda row: row["display_subgroup"])
    order = {"gigs": FIXERS, "main": MAIN_ORDER}.get(group, [])
    blocks = []
    for sub in sorted(dict.fromkeys(name(r) for r in rows), key=lambda s: order.index(s) if s in order else len(order)):
        records = sorted((r for r in rows if name(r) == sub),
                         key=lambda r: ({"completed": 0, "active": 1}.get(r["status"], 2), r["name"].casefold(), r["id"]))
        done = sum(r["status"] == "completed" for r in records)
        body = "".join(_entry(r, group, sub, hints, german) for r in records)
        count = f'<b class="ratio">{done} / {len(records)}</b> {w("completed")}'
        if group == "map":
            blocks.append(f'<div class="subgroup aggregate"><strong>{esc(w(COUNTED.get(sub, sub)))}</strong><span>{count}</span>{body}</div>')
        else:
            blocks.append(f'<details class="subgroup" data-key="{esc(group + "/" + sub)}"><summary>{esc(w(sub))} <small class="visible-count">{count}</small></summary>'
                          f'<div class="table-wrap"><table><thead><tr><th>{w("Job / activity")}</th><th>{w("Status")}</th></tr></thead><tbody>{body}</tbody></table></div></details>')
    return f'<section data-group="{group}"><h2>{esc(w(GROUPS[group]))} <small class="group-count">{len(rows)}</small></h2>{"".join(blocks)}</section>'


def _scanners(rows, w):
    """Only counted, per district, at the edge of the page."""
    lines = []
    for district in DISTRICTS.values():
        records = [r for r in rows if r["district"] == district]
        done = sum(r["status"] == "completed" for r in records)
        lines.append(f'<li{" class=full" if done == len(records) else ""}><span>{esc(district)}</span><b>{done} / {len(records)}</b></li>')
    done = sum(r["status"] == "completed" for r in rows)
    return (f'<aside class="box" aria-label="NCPD Scanner"><h2>NCPD Scanner</h2><ul>{"".join(lines)}</ul>'
            f'<p><span>{w("Total")}</span><b>{done} / {len(rows)}</b></p></aside>')


def _warnings(missed, folder, german):
    """What V has locked themselves out of, and which save to load. missed: from Checklist._missed()"""
    w = words(german)
    if missed is None:
        return f'<p class="unchecked">{w("Whether you have missed something could not be checked this time.")}</p>'

    def save(copy):
        where = "" if copy["there"] else f' <small>{w("overwritten since, copy:")} <code>{esc(copy["path"])}</code></small>'
        return f'<b>{esc(copy["time"])}</b> · {w("level")} {copy["level"]} · {esc(copy["name"])}{where}'

    def item(problem):
        by = esc(problem["by_name"])
        going_on = "{by} has begun. If you go on with it, this job is lost." if problem["sure"] else "{by} has begun. If you go on with it, this job may be lost."
        why = {"failed": w("Your save calls this job failed."),
               "soon": f'{w(going_on)} {esc(problem.get("de" if german else "en", ""))}',
               "locked": w("This job can no longer be done, because {by} is over." if problem.get("when") == "done" else
                           "This job can no longer be done, because {by} has begun.") if problem["sure"] else
               w("{by} has begun. That may already close this job, the guides disagree."),
               "missing": f'{w("It should have turned up by now, but it can still be on its way.")} {esc(problem.get("de" if german else "en", ""))}',
               }[problem["kind"]].replace("{by}", by)
        load = f'{w("If you cannot leave any more, last save before it:" if problem["kind"] == "soon" else "Last save before it:")} {save(problem["clean"])}' if problem["clean"] else w("There is no save from before it any more.")
        if problem["earlier"]:
            load += f'<br>{w("And from before {by} began:").replace("{by}", by)} {save(problem["earlier"])}'
        return f'<li><strong>{esc(problem["name"])}</strong><p>{why}</p><p class="load">{load}</p></li>'
    out = ""
    for look, title, wanted in (("soon", "Do it now", lambda p: p["kind"] == "soon"), ("lost", "Lost for good", lambda p: p["kind"] != "soon" and p["sure"]),
                                ("maybe", "Worth checking", lambda p: p["kind"] != "soon" and not p["sure"])):
        found = [p for p in missed if wanted(p)]
        if found:
            out += f'<section class="missed {look}"><h2>{w(title)} <small>{len(found)}</small></h2><ul>{"".join(map(item, found))}</ul></section>'
    if any(copy and not copy["there"] for p in missed for copy in (p["clean"], p["earlier"])):
        how = w("To use a copy: put its whole folder into {folder} and load it in the game. The copy has the date shown here.")
        out += f'<p class="unchecked">{how.replace("{folder}", f"<code>{esc(folder)}</code>")}</p>'
    return out


def render(meta, rows, hints, revision, german=False, missed=(), folder=""):
    w = words(german)
    # The list says the same as the boxes: what can no longer be done counts as failed, also if the save does not call it that.
    kinds = {p["job"]: p["kind"] for p in missed or () if p["sure"]}
    rows = [{**r, "status": "failed"} if kinds.get(r["id"]) == "locked" else {**r, "now": True} if kinds.get(r["id"]) == "soon" else r for r in rows]
    scanners = [r for r in rows if r["display_group"] == "ncpd"]
    listed = [r for r in rows if r["display_group"] != "ncpd"]
    counts = group_counts(listed)
    menu = "".join(f'<li><button class="card" type="button" data-group="{group}" aria-pressed="{str(not group).lower()}"><span>{esc(title)}</span>'
                   f'<b>{done} / {total}</b></button></li>' for group, title, done, total in (
                       ("", w("All"), sum(r["status"] == "completed" for r in listed), len(listed)),
                       *((group, w(GROUPS[group]), found.get("completed", 0), found["entries"]) for group, found in counts.items())))
    sections = "".join(_section(group, [r for r in listed if r["display_group"] == group], hints, german) for group in counts)

    def select(name, title, everything, values):
        options = "".join(f'<option value="{esc(value)}">{esc(shown)}</option>' for value, shown in values)
        return f'<label>{w(title)}<select id="{name}"><option value="">{w(everything)}</option>{options}</select></label>'
    present = {r["status"] for r in listed}
    filters = (f'<label>{w("Search")}<input id="search" type="search" placeholder="{w("Search jobs and activities")}"></label>'
               + select("status", "Status", "All statuses", ((s, w(LABELS[s])) for s in STATUSES if s in present))
               + select("fixer", "Fixer", "All fixers", ((f, f) for f in FIXERS))
               + select("district", "District", "All districts", ((d, d) for d in sorted({r["district"] for r in listed} - {""})))
               + select("origin", "Origin", "All origins", ((o, w(o)) for o in ("Base game", "Phantom Liberty"))))
    stats = "".join(f'<div><small>{w(title)}</small><strong>{number}</strong></div>' for title, number in (
        *((LABELS[s], sum(r["status"] == s for r in rows)) for s in ("completed", "active", "failed")), ("Entries", len(rows))))
    life_path = LIFE_PATHS.get(meta.get("lifePath"), meta.get("lifePath"))
    life_path = {"StreetKid": "Streetkid"}.get(life_path, life_path) if life_path in STARTS.values() else ""
    line = "".join(f"<span>{part}</span>" for part in (
        f'{w("Level")} <strong>{int(meta.get("level") or 0)}</strong>', f'{w("Street Cred")} <strong>{int(meta.get("streetCred") or 0)}</strong>',
        f'{esc(meta.get("name") or "")} · {esc(meta.get("timestampString") or "")}'))
    data = {"revision": revision, "entries": w("matching entries"), "ready": w("Up to date"), "waiting": w("Waiting for a readable save"),
            "gone": w("A.R.C.H.I.E. is not running, this is the last state")}
    script = (HERE / "page.js").read_text(encoding="utf-8")
    return f"""{_head(german, "NCC – Night City Completionist")}
<header><h1>{_wordmark()}</h1>
<div class="save-line">{f"<b>{esc(life_path)}</b>" if life_path else ""}{line}<span id="live-status" aria-live="polite"></span></div></header>
{_warnings(missed, folder, german)}<div class="stats">{stats}</div>
<div class="layout"><div class="side">
<nav class="box menu" aria-label="{w("Categories")}"><h2>{w("Categories")}</h2><ul>{menu}</ul></nav>
{_scanners(scanners, w)}</div><div class="list">
<div class="filters"><input type="hidden" id="category" value="">{filters}</div>
<div class="actions"><button type="button" class="action" id="reset">{w("Reset filters")}</button><button type="button" class="action" id="expand">{w("Expand all")}</button><button type="button" class="action" id="collapse">{w("Collapse all")}</button><span id="visible" aria-live="polite"></span></div>
{sections}
</div></div>
<footer><p>{w("Contains spoilers. Save the game and the list follows after a few seconds. The totals count what the list knows, some jobs exclude each other.")}</p><p>{w("Checklist, read from your newest save")}</p></footer>
<script id="words" type="application/json">{json.dumps(data, ensure_ascii=False).replace("<", chr(92) + "u003c")}</script>
<script>{script}</script></main></body></html>"""
