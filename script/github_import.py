"""Import epics, sprints and user stories from docs/sprint-plan.md into GitHub.

Creates (idempotently): labels, milestones (sprints), epic issues, story issues
linked as sub-issues of their epic, and a GitHub Project with Sprint, Points,
Priority, Epic and Area fields.

Requires the GitHub CLI (`gh`) authenticated via GH_TOKEN. The project board
step runs only with --project and a token that has the `project` scope.

Usage: python github_import.py OWNER/REPO path/to/sprint-plan.md [--project]
"""
import json
import re
import subprocess
import sys
import time

EPIC_OF = {
    "US-001": "E11", "US-002": "E11", "US-003": "E1", "US-004": "E12", "US-005": "E12", "US-006": "E11",
    "US-010": "E1", "US-011": "E1", "US-012": "E1", "US-013": "E1", "US-014": "E2", "US-015": "E12",
    "US-020": "E2", "US-021": "E2", "US-022": "E2", "US-023": "E2", "US-024": "E5", "US-025": "E1",
    "US-026": "E2", "US-027": "E2",
    "US-030": "E5", "US-031": "E5", "US-032": "E10", "US-033": "E10", "US-034": "E5", "US-035": "E5", "US-036": "E5",
    "US-040": "E10", "US-041": "E3", "US-042": "E3", "US-043": "E3", "US-044": "E3", "US-045": "E3",
    "US-050": "E4", "US-051": "E4", "US-052": "E4", "US-053": "E4", "US-054": "E4", "US-055": "E4", "US-056": "E4",
    "US-060": "E4", "US-061": "E8", "US-062": "E8", "US-063": "E8", "US-064": "E8",
    "US-070": "E7", "US-071": "E7", "US-072": "E8", "US-073": "E7", "US-074": "E8", "US-075": "E7",
    "US-080": "E6", "US-081": "E6", "US-082": "E6", "US-083": "E6", "US-084": "E6", "US-085": "E6",
    "US-090": "E5", "US-091": "E5", "US-092": "E7", "US-093": "E5", "US-094": "E4", "US-095": "E5",
    "US-100": "E9", "US-101": "E9", "US-102": "E9", "US-103": "E9", "US-104": "E9", "US-105": "E9",
    "US-110": "E9", "US-111": "E9", "US-112": "E9", "US-113": "E9", "US-114": "E10", "US-115": "E10",
    "US-120": "E11", "US-121": "E11", "US-122": "E10", "US-123": "E12", "US-124": "E11", "US-125": "E11",
    "US-130": "E12", "US-131": "E12", "US-132": "E7", "US-133": "E7", "US-134": "E5", "US-135": "E12",
    "US-200": "E2", "US-201": "E2", "US-202": "E1", "US-203": "E9", "US-204": "E4",
    "US-205": "E5", "US-206": "E5", "US-207": "E7",
}
AREA_NAMES = {"ML": "ML/Edge", "BE": "Backend", "AND": "Android", "OPS": "DevOps", "QA": "QA/PM", "All": "All"}

WITH_PROJECT = "--project" in sys.argv


def gh(*args, check=True):
    cmd = ["gh", *args]
    res = subprocess.run(cmd, capture_output=True, text=True)
    if check and res.returncode != 0:
        raise RuntimeError(f"{' '.join(cmd)[:200]}\n{res.stderr}")
    return res.stdout


def cells(line):
    return [c.strip() for c in line.strip().strip("|").split("|")]


def parse(path):
    epics, sprints, stories = {}, [], []
    sprint = None
    for line in open(path, encoding="utf-8"):
        m = re.match(r"## Sprint (\d+) – (.+)", line)
        if m:
            sprint = {"num": int(m.group(1)), "title": f"S{m.group(1)} – {m.group(2).strip()}", "goal": ""}
            sprints.append(sprint)
            continue
        if line.startswith("## Backlog"):
            sprint = None
            continue
        if line.startswith("**Goal:**") and sprint:
            sprint["goal"] = line.replace("**Goal:**", "").strip()
        if re.match(r"\| E\d+ \|", line):
            c = cells(line)
            epics[c[0]] = {"name": c[1], "sprints": c[2]}
        if line.startswith("| US-"):
            c = cells(line)
            if len(c) == 6:
                stories.append({"id": c[0], "story": c[1], "ac": c[2], "pts": int(c[3]), "pri": c[4],
                                "area": c[5], "sprint": sprint["title"] if sprint else None})
            elif len(c) == 3:
                stories.append({"id": c[0], "story": c[1], "ac": "", "pts": None, "pri": c[2],
                                "area": "", "sprint": None})
    return epics, sprints, stories


def short_title(text):
    m = re.search(r"I want (?:to )?(.+?)(?: so that|$)", text)
    t = (m.group(1) if m else text).strip().rstrip(".")
    t = re.sub(r"`", "", t)
    if not t.startswith("iOS"):
        t = t[0].upper() + t[1:]
    return t[:90]


def main():
    repo, plan = sys.argv[1], sys.argv[2]
    owner = repo.split("/")[0]
    epics, sprints, stories = parse(plan)
    missing = [s["id"] for s in stories if s["id"] not in EPIC_OF]
    if missing:
        sys.exit(f"Stories without epic mapping: {missing}")
    print(f"Parsed {len(epics)} epics, {len(sprints)} sprints, {len(stories)} stories")

    # Labels
    labels = [("type:epic", "5319e7", "Epic"), ("type:story", "0e8a16", "User story"),
              ("P0", "b60205", "MVP must-have"), ("P1", "d93f0b", "Production must-have"),
              ("P2", "fbca04", "Nice-to-have"), ("backlog", "c5def5", "Post-v1 backlog")]
    labels += [(f"epic:{k}", "d4c5f9", v["name"][:100]) for k, v in epics.items()]
    labels += [(f"area:{v}", "bfdadc", k) for k, v in AREA_NAMES.items()]
    for name, color, desc in labels:
        gh("label", "create", name, "--repo", repo, "--color", color, "--description", desc, "--force")

    # Milestones
    existing_ms = {m["title"]: m["number"] for m in json.loads(
        gh("api", f"repos/{repo}/milestones?state=all&per_page=100") or "[]")}
    for s in sprints:
        if s["title"] not in existing_ms:
            gh("api", "-X", "POST", f"repos/{repo}/milestones", "-f", f"title={s['title']}",
               "-f", f"description=Sprint goal: {s['goal']}")

    # Existing issues (for idempotency)
    existing = {}
    out = gh("issue", "list", "--repo", repo, "--state", "all", "--limit", "500", "--json", "number,title")
    for i in json.loads(out or "[]"):
        existing[i["title"].split(" ")[0].rstrip(":")] = i["number"]

    def create_issue(key, title, body, lbls, milestone=None):
        if key in existing:
            print(f"exists: {key} #{existing[key]}")
            return existing[key]
        args = ["issue", "create", "--repo", repo, "--title", title, "--body", body]
        for lb in lbls:
            args += ["--label", lb]
        if milestone:
            args += ["--milestone", milestone]
        url = gh(*args).strip()
        time.sleep(2)  # stay under GitHub's secondary rate limit for content creation
        num = int(url.rsplit("/", 1)[-1]) if url else 0
        existing[key] = num
        print(f"created: {title} -> {url}")
        return num

    epic_nums = {}
    for k, v in epics.items():
        body = (f"**Epic {k}: {v['name']}**\n\nPlanned sprints: {v['sprints']}\n\n"
                f"User stories are linked as sub-issues. Source: `docs/sprint-plan.md`.")
        epic_nums[k] = create_issue(k, f"{k}: {v['name']}", body, ["type:epic", f"epic:{k}"])

    story_nums = {}
    for s in stories:
        epic = EPIC_OF[s["id"]]
        lbls = ["type:story", s["pri"], f"epic:{epic}"]
        lbls += [f"area:{AREA_NAMES[a]}" for a in re.split(r"[/,]", s["area"]) if a in AREA_NAMES]
        if not s["sprint"]:
            lbls.append("backlog")
        ac = "\n".join(f"- [ ] {x.strip()}" for x in s["ac"].split(";") if x.strip()) or "- [ ] To be defined"
        body = (f"## User story\n{s['story']}\n\n## Acceptance criteria\n{ac}\n\n"
                f"| Field | Value |\n|---|---|\n| Story points | {s['pts'] or 'TBD'} |\n"
                f"| Priority | {s['pri']} |\n| Area | {s['area'] or 'TBD'} |\n"
                f"| Epic | {epic}: {epics[epic]['name']} |\n| Sprint | {s['sprint'] or 'Backlog'} |\n")
        story_nums[s["id"]] = create_issue(s["id"], f"{s['id']}: {short_title(s['story'])}", body, lbls, s["sprint"])


    # Sub-issue links (epic -> story)
    for s in stories:
        parent = epic_nums[EPIC_OF[s["id"]]]
        child_id = json.loads(gh("api", f"repos/{repo}/issues/{story_nums[s['id']]}"))["id"]
        gh("api", "-X", "POST", f"repos/{repo}/issues/{parent}/sub_issues",
           "-F", f"sub_issue_id={child_id}", check=False)

    if not WITH_PROJECT:
        print("Done (project board skipped: run with --project and a token with the project scope).")
        return

    # Project board
    projects = json.loads(gh("project", "list", "--owner", owner, "--format", "json"))["projects"]
    proj = next((p for p in projects if p["title"] == "CCTV Intelligence Roadmap"), None)
    if not proj:
        proj = json.loads(gh("project", "create", "--owner", owner, "--title",
                             "CCTV Intelligence Roadmap", "--format", "json"))
        gh("project", "link", str(proj["number"]), "--owner", owner, "--repo", repo, check=False)
    pnum, pid = str(proj["number"]), proj["id"]

    want_fields = {
        "Sprint": [s["title"].split(" ")[0] for s in sprints] + ["Backlog"],
        "Priority": ["P0", "P1", "P2"],
        "Epic": list(epics.keys()),
        "Area": list(AREA_NAMES.values()),
    }
    fields = json.loads(gh("project", "field-list", pnum, "--owner", owner, "--format", "json"))["fields"]
    names = {f["name"] for f in fields}
    for name, opts in want_fields.items():
        if name not in names:
            gh("project", "field-create", pnum, "--owner", owner, "--name", name,
               "--data-type", "SINGLE_SELECT", "--single-select-options", ",".join(opts))
    if "Points" not in names:
        gh("project", "field-create", pnum, "--owner", owner, "--name", "Points", "--data-type", "NUMBER")
    fields = {f["name"]: f for f in json.loads(
        gh("project", "field-list", pnum, "--owner", owner, "--format", "json"))["fields"]}

    def set_select(item, field, value):
        opt = next((o["id"] for o in fields[field].get("options", []) if o["name"] == value), None)
        if opt:
            gh("project", "item-edit", "--id", item, "--project-id", pid,
               "--field-id", fields[field]["id"], "--single-select-option-id", opt)

    issue_base = f"https://github.com/{repo}/issues/"
    for k in epics:
        item = json.loads(gh("project", "item-add", pnum, "--owner", owner, "--url",
                             issue_base + str(epic_nums[k]), "--format", "json"))["id"]
        set_select(item, "Epic", k)
    for s in stories:
        item = json.loads(gh("project", "item-add", pnum, "--owner", owner, "--url",
                             issue_base + str(story_nums[s["id"]]), "--format", "json"))["id"]
        set_select(item, "Sprint", s["sprint"].split(" ")[0] if s["sprint"] else "Backlog")
        set_select(item, "Priority", s["pri"])
        set_select(item, "Epic", EPIC_OF[s["id"]])
        area = re.split(r"[/,]", s["area"])[0] if s["area"] else ""
        if area in AREA_NAMES:
            set_select(item, "Area", AREA_NAMES[area])
        if s["pts"]:
            gh("project", "item-edit", "--id", item, "--project-id", pid,
               "--field-id", fields["Points"]["id"], "--number", str(s["pts"]))
        print(f"board: {s['id']}")
    print(f"Done. Project: https://github.com/users/{owner}/projects/{pnum}")


if __name__ == "__main__":
    main()
