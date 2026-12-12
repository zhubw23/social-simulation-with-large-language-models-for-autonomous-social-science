"""Check the screening trail and rebuild counts offline. Python 3.9+."""
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "generated"


def check(ok, message):
    if not ok:
        raise ValueError(message)


def rows(name):
    with (ROOT / "data" / (name + ".csv")).open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def unique(entries, key):
    index = {r[key]: r for r in entries}
    check(len(index) == len(entries) and "" not in index, "Missing or duplicate " + key)
    return index


def write(name, header, values):
    OUT.mkdir(exist_ok=True)
    with (OUT / (name + ".csv")).open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f, lineterminator="\n")
        w.writerow(header)
        w.writerows(values)


def run():
    sources = unique(rows("search"), "database")
    lib = unique(rows("library"), "endnote_id")
    batches = defaultdict(list)
    for r in lib.values():
        check(r["database"] in sources, "Unknown database")
        check(r["state"] in {"Retained", "Removed"}, "Unknown EndNote state")
        check(bool(r["screening_row"]) == (r["state"] == "Retained"), "Broken EndNote link")
        k = (r["database"], r["export_batch"], r["export_position"])
        batches[k].append(r["endnote_id"])
    repeated = [sorted(v) for v in batches.values() if len(v) > 1]
    check(repeated == [["7512", "7564"]], "Unexpected file-position multiplicity")
    for name, record in sources.items():
        subset = [r for r in lib.values() if r["database"] == name]
        states = Counter(r["state"] for r in subset)
        actual = (sum(k[0] == name for k in batches), len(subset),
                  states["Removed"], states["Retained"])
        expected = tuple(int(record[k]) for k in
                         ("archived_records", "library_entries", "removed", "retained"))
        check(actual == expected, "Database totals disagree for " + name)

    kept = unique([r for r in lib.values() if r["state"] == "Retained"], "screening_row")
    sheet = unique(rows("model_labels"), "screening_row")
    extra = {i: r for i, r in sheet.items() if r["continuation_of"]}
    check(len(extra) == 5 and all(r["continuation_of"] in kept and not r["endnote_id"]
                                 for r in extra.values()), "Import continuation error")
    model = {i: r for i, r in sheet.items() if not r["continuation_of"]}
    check(set(model) == set(kept), "Model inputs differ from retained library records")
    for i, r in model.items():
        check(r["endnote_id"] == kept[i]["endnote_id"], "Wrong EndNote ID at " + i)
        check(r["gpt"] in {"0", "1", ""} and r["glm"] in {"0", "1"}, "Invalid label at " + i)
        check(r["gpt"] or r["abstract_present"] == "No", "Unexpected empty GPT label at " + i)
    positives = {k: {i for i, r in model.items() if r[k] == "1"} for k in ("glm", "gpt")}
    both = sorted(positives["glm"] & positives["gpt"], key=int)
    human = unique(rows("human_screening"), "screening_row")
    check(set(both) == set(human), "Human screening does not match model intersection")
    retain = set()
    for rank, i in enumerate(both, 1):
        r = human[i]
        a = rank <= len(both) // 2
        check(int(r["intersection_order"]) == rank and r["screener"] == ("A" if a else "B"),
              "Assignment mismatch at " + i)
        check(r["endnote_id"] == model[i]["endnote_id"], "Human review ID mismatch at " + i)
        yes = r["bd" if a else "bf"] == "1"
        check(r["retained_for_retrieval"] == str(int(yes)), "Decision mismatch at " + i)
        if yes:
            retain.add(i)
    check(Counter(human[i]["screener"] for i in retain) == {"A": 90, "B": 115},
          "Human retention counts disagree")

    retrieved = unique(rows("retrieval"), "screening_row")
    check(set(retrieved) == retain, "Retrieval list does not match human screening")
    original = set()
    register = set()
    retained = set()
    reasons = Counter()
    for i, r in retrieved.items():
        check(r["endnote_id"] == model[i]["endnote_id"], "Retrieval ID mismatch at " + i)
        if r["register_row"]:
            register.add(i)
        if r["original_register_retained"] == "1":
            original.add(i)
        reason = r["primary_exclusion_reason"]
        check(r["classified"] == ("0" if reason else "1"), "Reason / inclusion mismatch at " + i)
        if reason:
            reasons[("Shared register" if r["register_row"] else "Separate", reason)] += 1
        else:
            retained.add(i)
    check(len(register) == 190 and len(original) == 134 and original <= register,
          "Original register mismatch")
    check(retained == original | {"2904"} and "2904" not in register, "Pilot study mismatch")
    classified = unique(rows("classification"), "screening_row")
    check(set(classified) == retained, "Classification does not match full-text decisions")
    counts = Counter(r["domain"] for r in classified.values())
    ranked = counts.most_common()
    check(len(ranked) == 16 and ranked[5][1] > ranked[6][1], "Domain count or cut-off tie")
    top = {name for name, n in ranked[:6]}
    mapped = {}
    for i, r in classified.items():
        selected = r["domain"] in top
        check(r["in_table1"] == ("Yes" if selected else "No"), "Domain filter mismatch at " + i)
        check((retrieved[i]["originally_in_table1"] == "1") == (selected and i != "2904"),
              "Historical Table 1 flag mismatch at " + i)
        if selected:
            key = r["citation_key"]
            check(key and key not in mapped, "Missing or repeated citation key at " + i)
            mapped[key] = (r["table1_row"], r["domain"], r["research_direction"])

    table = unique(rows("table1"), "table1_row")
    source = (ROOT / "sources" / "table1.tex").read_text(encoding="utf-8")
    tex_keys = re.findall(r"\\citep\{([^{}]+)\}", source)
    check(len(table) == len(tex_keys) == 36, "Expected 36 rows in Table 1")
    directions = []
    from_table = {}
    for pos, raw in enumerate(tex_keys, 1):
        r = table[str(pos)]
        keys = [k.strip() for k in raw.split(",")]
        check(keys == r["citation_keys"].split(","), "Citation list mismatch at Table 1 row " + str(pos))
        group = (str(pos), r["domain"], r["research_direction"])
        for k in keys:
            check(k not in from_table, "Repeated Table 1 citation " + k)
            from_table[k] = group
        directions.append((*group, len(keys)))
    check(mapped == from_table, "Citation keys or assignments disagree with Table 1")
    check(Counter(row[1] for row in directions) == {d: 6 for d in top}, "Direction count differs")
    check(sum(row[3] for row in directions) == len(mapped), "Figure panels disagree")
    hits = sum(int(s["reported_hits"]) for s in sources.values())
    flow = [
        ("Reported search hits", hits), ("Saved export records", len(batches)),
        ("EndNote entries", len(lib)), ("Removed in EndNote", len(lib)-len(kept)),
        ("Screened", len(model)), ("GLM positive", len(positives["glm"])),
        ("GPT positive", len(positives["gpt"])), ("Both positive", len(both)),
        ("Retained for retrieval", len(retain)), ("Excluded", sum(reasons.values())),
        ("Classified", len(classified)), ("Outside the six largest domains", len(retained)-len(mapped)),
        ("Table 1 and Figure 2", len(mapped))]
    check([v for _, v in flow] == [7772,7771,7772,1276,6496,1020,749,608,205,70,135,22,113],
          "The reconstructed totals differ from the revised review")
    write("flow", ["stage", "count"], flow)
    write("exclusions", ["route", "primary_reason", "count"],
          [(route, reason, n) for (route, reason), n in sorted(reasons.items())])
    write("domains", ["domain", "publications", "in_table1"],
          [(d, n, "Yes" if d in top else "No") for d, n in ranked])
    write("directions", ["table1_row", "domain", "research_direction", "publications"], directions)
    for label, n in flow:
        print(f"{label:<36} {n:>5,}")
    print("Verified 113 unique publication entries, six domains and 36 directions.")


if __name__ == "__main__":
    run()
