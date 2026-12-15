"""Extract the 2024 official award ZIP and use the official archive only for rosters.

Usage: python3 tools/honors/collect-gplt-2024.py /path/to/cache data/honors
Cache: GPLT11a8a1682be32764.zip, extracted/ (use unar), notifications.json
from the public notifications API, and data.common.js, data.student.js and
team.html from the 2024 official ranking archive.
Downloaded JavaScript is parsed as literals, never executed. Unrelated student
fields and other schools' rows are not written to the repository.
"""

import ast
import hashlib
import json
import re
import sys
from datetime import UTC, datetime
from pathlib import Path

from pypdf import PdfReader

AWARD_URL = "https://gpltprod.ptausercontent.com/GPLT11a8a1682be32764.zip"
AWARD_SHA = "e22098a88a41548e7b58acf81265545c241e4de44836bcbad59129d7a717161c"
ARCHIVE_URL = "https://static.pintia.cn/assets/gplt/rank-page-archive-2024/"
SCHOOL = "韶关学院"
TEAM_NAMES = ["韶院攻城狮", "虚拟程序萌战队", "混分大队"]
# Stable collection labels, not team rank or the upstream team's database ID.
TEAM_SOURCE_KEYS = dict(zip(TEAM_NAMES, ["sgu-t1", "sgu-t2", "sgu-t3"], strict=True))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JSConstants(ast.NodeTransformer):
    def visit_Name(self, node):
        constants = {"false": False, "true": True, "null": None}
        if node.id not in constants:
            raise ValueError(f"Unexpected JavaScript identifier: {node.id}")
        return ast.Constant(constants[node.id])


def main(cache, output):
    archive = cache / "GPLT11a8a1682be32764.zip"
    assert sha(archive) == AWARD_SHA, "Official award ZIP checksum mismatch"
    notifications = json.loads((cache / "notifications.json").read_text())["data"]["notifications"]
    announcement, = [n for n in notifications if n.get("href") == AWARD_URL]
    assert announcement["_id"] == "6630ace670f18d0035c8e3f0"
    assert announcement["publishedAt"] == "2024-04-30T00:00:00.000Z"
    assert announcement["contest"]["contestId"] == 9
    common = (cache / "data.common.js").read_text()
    raw, _ = json.JSONDecoder().raw_decode(common.split("const rawData = ", 1)[1])
    provinces, _ = json.JSONDecoder().raw_decode(common.split("const schoolsByProvince = ", 1)[1])
    source = (cache / "data.student.js").read_text().split("const students = ", 1)[1]
    students = ast.literal_eval(JSConstants().visit(ast.parse(source.strip().rstrip(";"), mode="eval")))
    school = raw["score"]["schools"]["sgu"]
    assert school["name"] == SCHOOL
    roster = {}
    for team_id, team in raw["score"]["teams"].items():
        if team.get("schoolShortname") != "sgu" or team["name"] not in TEAM_NAMES:
            continue
        assert team["_sid"] == school["_id"]
        members = [p for p in students if p["originId"] == team_id]
        assert len(members) == 10 and len({p["name"] for p in members}) == 10
        assert all(p["_sid"] == school["_id"] and p["origin"] == team["name"] for p in members)
        roster[team["name"]] = {"id": team_id, "members": [p["name"] for p in members]}
    assert set(roster) == set(TEAM_NAMES)
    manifest = {
        "retrieved_on": datetime.now(UTC).date().isoformat(), "school": SCHOOL,
        "announcement": {
            "page_url": "https://gplt.patest.cn/notification",
            "api_url": "https://gplt.pintia.cn/api/cached/notifications",
            "notification_id": "6630ace670f18d0035c8e3f0",
            "title": "第九届“中国高校计算机大赛-团体程序设计天梯赛”获奖名单",
            "published_at": "2024-04-30T00:00:00.000Z",
            "contest": {
                "_id": "655b27cd7edc350034730b18",
                "contestId": 9,
                "name": "GPLT-全国赛2024",
            },
            "href": AWARD_URL,
        },
        "award_source": {"url": AWARD_URL, "sha256": AWARD_SHA, "bytes": archive.stat().st_size},
        "announcement_date": "2024-04-30",
        "announcement_date_basis": "GPLT官方通知页及其公开API的2024-04-30条目",
        "event_date": "2024-04-20", "event_date_basis": "两份官方获奖PDF第1页首段",
        "roster_sources": [{"url": ARCHIVE_URL + name, "sha256": sha(cache / name)}
                           for name in ["team.html", "data.common.js", "data.student.js"]],
        "roster_boundary": "成绩档案仅用于核对姓名、学校及队伍；奖项仅取正式获奖PDF，不按成绩推奖。",
        "pdfs": [], "school_award_rows": [], "teams": roster,
        "not_found_in_official_lists": ["全国团队奖", "全国高校奖", "广东省高校奖"],
    }
    records = []
    pdfs = sorted((cache / "extracted").rglob("*.pdf"))
    assert len(pdfs) == 2
    for pdf in pdfs:
        provincial = "分省" in pdf.name
        reader = PdfReader(pdf)
        assert len(reader.pages) == (39 if provincial else 112)
        pages = [p.extract_text() for p in reader.pages]
        assert "第九届" in pages[0]
        assert "2024年4月20日" in re.sub(r"\s+", "", pages[0])
        pdf_info = {"filename": pdf.name, "sha256": sha(pdf), "pages": len(pages), "school_rows": 0}
        manifest["pdfs"].append(pdf_info)
        section = region = award = ""
        for page_no, text in enumerate(pages, 1):
            for line in text.splitlines():
                line = line.strip()
                if line in {"分省高校奖", "分省团队奖"}:
                    section = line
                if line in provinces:
                    region = line
                if line in {"一等奖", "二等奖", "三等奖"}:
                    award = line
                individual_heading = re.fullmatch(r"个人([一二三]等奖)（\d+）", re.sub(r"\s+", "", line))
                if individual_heading:
                    section, award = "全国个人奖", individual_heading[1]
                if SCHOOL not in line:
                    continue
                if provincial:
                    assert section == "分省团队奖" and region == "广东省" and award == "三等奖"
                    match = re.fullmatch(r"韶关学院\s*-\s*(.+?)（华山论剑）", line)
                    assert match and match[1] in TEAM_NAMES, (page_no, line)
                    team = match[1]
                    recipients = roster[team]["members"]
                    event_key, category = "gplt-2024-guangdong-team", "广东省团队奖 · 华山论剑"
                    source_key = f"official:{event_key}:{TEAM_SOURCE_KEYS[team]}"
                    roster_note = f"队员按{ARCHIVE_URL}data.student.js及data.common.js的学校/队伍ID核对，10人，不含教练。"
                else:
                    assert section == "全国个人奖" and award == "三等奖"
                    match = re.fullmatch(r"(\S+)，成绩：\s*(\d+)，来自\s*韶关学院\s*-\s*(\S+)", line)
                    assert match and match.groups() == ("康丁魁", "176", "韶院攻城狮"), (page_no, line)
                    name, _score, team = match.groups()
                    assert name in roster[team]["members"]
                    recipients = [name]
                    event_key, category = "gplt-2024-national-individual", "全国个人奖"
                    source_key = f"official:{event_key}:{name}"
                    roster_note = "176分为名单原文佐证，奖项依据个人三等奖章节，不由分数推算。"
                records.append({
                    "source_key": source_key,
                    "event": {"key": event_key, "title": "第九届中国高校计算机大赛-团体程序设计天梯赛",
                              "family": "gplt", "occurred_on": "2024-04-20", "date_precision": "day", "category": category},
                    "award": award, "team": team, "source_url": AWARD_URL,
                    "evidence": f"官方ZIP SHA-256 {AWARD_SHA}；《{pdf.name}》第{page_no}页，{category} {award}，原行：{line}。比赛日由两份PDF第1页核实为2024-04-20。{roster_note}身份及在校时间待核实。",
                    "recipients": recipients,
                })
                pdf_info["school_rows"] += 1
                manifest["school_award_rows"].append({"pdf": pdf.name, "page": page_no,
                                                     "section": section, "region": region if provincial else "全国", "award": award, "line": line})
        assert pdf_info["school_rows"] == (3 if provincial else 1)
    assert len(records) == 4 and len({r["source_key"] for r in records}) == 4
    assert sum(len(r["recipients"]) for r in records) == 31
    assert len({name for r in records for name in r["recipients"]}) == 30
    manifest.update(record_count=4, recipient_positions=31, unique_names=30)
    output.mkdir(parents=True, exist_ok=True)
    for name, value in [("gplt-2024-import.json", {"records": records}), ("gplt-2024-manifest.json", manifest)]:
        (output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    print("2024 GPLT: 1 national individual award + 3 Guangdong team awards; 31 recipient positions, 30 names")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
