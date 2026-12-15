"""Extract the 2023 official award ZIP and use the official archive for rosters.

Usage: python3 tools/honors/collect-gplt-2023.py /path/to/cache data/honors
Cache: GPLT92b1bf3abe65248e.zip, extracted/ (use unar), notifications.json
from the public notifications API, and data.common.js, data.student.js and
team.html from the 2023 official ranking archive.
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

AWARD_URL = "https://gpltprod.ptausercontent.com/GPLT92b1bf3abe65248e.zip"
AWARD_SHA = "22ee542462c54aae3a48a926d47c2bec7c8e7483057ada2a6ce0b80a33ab0aea"
ARCHIVE_URL = "https://static.pintia.cn/assets/gplt/rank-page-archive-2023/"
NOTICE_ID = "6551c32731fa233dc34c4305"
SCHOOL = "韶关学院"
TEAM_NAMES = ["韶关学院1队", "成对"]
TEAM_SOURCE_KEYS = dict(zip(TEAM_NAMES, ["sgu-1", "sgu-2"], strict=True))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


class JSConstants(ast.NodeTransformer):
    def visit_Name(self, node):
        constants = {"false": False, "true": True, "null": None}
        if node.id not in constants:
            raise ValueError(f"Unexpected JavaScript identifier: {node.id}")
        return ast.Constant(constants[node.id])


def compact_names(value):
    return [re.sub(r"\s+", "", name) for name in value.split("、")]


def main(cache, output):
    archive = cache / "GPLT92b1bf3abe65248e.zip"
    assert sha(archive) == AWARD_SHA, "Official award ZIP checksum mismatch"
    notifications = json.loads((cache / "notifications.json").read_text())["data"]["notifications"]
    announcement, = [item for item in notifications if item.get("href") == AWARD_URL]
    assert announcement["_id"] == NOTICE_ID
    assert announcement["publishedAt"] == "2023-05-06T00:00:00.000Z"
    assert announcement["contest"]["contestId"] == 8

    common = (cache / "data.common.js").read_text()
    raw, _ = json.JSONDecoder().raw_decode(common.split("const rawData = ", 1)[1])
    _provinces, _ = json.JSONDecoder().raw_decode(common.split("const schoolsByProvince = ", 1)[1])
    source = (cache / "data.student.js").read_text().split("const students = ", 1)[1]
    students = ast.literal_eval(JSConstants().visit(ast.parse(source.strip().rstrip(";"), mode="eval")))
    school = raw["score"]["schools"]["sgu"]
    assert school["name"] == SCHOOL

    roster = {}
    for team_id, team in raw["score"]["teams"].items():
        if team.get("schoolShortname") != "sgu" or team["name"] not in TEAM_NAMES:
            continue
        assert team["_sid"] == school["_id"]
        members = [person for person in students if person["originId"] == team_id]
        assert len(members) == 10 and len({person["name"] for person in members}) == 10
        assert all(
            person["_sid"] == school["_id"] and person["origin"] == team["name"]
            for person in members
        )
        roster[team["name"]] = {"id": team_id, "members": [person["name"] for person in members]}
    assert set(roster) == set(TEAM_NAMES)

    pdfs = sorted((cache / "extracted").rglob("*.pdf"))
    assert len(pdfs) == 2
    national = next(pdf for pdf in pdfs if "分省" not in pdf.name)
    provincial = next(pdf for pdf in pdfs if "分省" in pdf.name)
    national_reader = PdfReader(national)
    provincial_reader = PdfReader(provincial)
    assert len(national_reader.pages) == 100 and len(provincial_reader.pages) == 35
    national_pages = [page.extract_text() for page in national_reader.pages]
    provincial_pages = [page.extract_text() for page in provincial_reader.pages]
    assert "2023年 4 月 22 日" in national_pages[0]
    assert "2023年 4 月 22 日" in provincial_pages[0]

    team_page = national_pages[51]
    team_line = "韶关学院 - 韶关学院 1 队（华山论剑）"
    assert any(team_line == re.sub(r"^[^\u4e00-\u9fff]+", "", line).strip()
               for line in team_page.splitlines())
    team_members_line = next(
        line for line in team_page.splitlines() if line.startswith("林日清、康丁魁")
    )
    roster["韶关学院1队"]["members"] = compact_names(team_members_line)

    manifest = {
        "retrieved_on": datetime.now(UTC).date().isoformat(), "school": SCHOOL,
        "announcement": {
            "page_url": "https://gplt.patest.cn/notification",
            "api_url": "https://gplt.pintia.cn/api/cached/notifications",
            "notification_id": announcement["_id"], "title": announcement["title"],
            "published_at": announcement["publishedAt"],
            "contest": {
                "_id": announcement["contest"]["_id"],
                "contestId": announcement["contest"]["contestId"],
                "name": announcement["contest"]["name"],
            },
            "href": announcement["href"],
        },
        "award_source": {"url": AWARD_URL, "sha256": AWARD_SHA, "bytes": archive.stat().st_size},
        "event_date": "2023-04-22", "event_date_basis": "两份官方获奖PDF第1页首段",
        "roster_sources": [
            {"url": ARCHIVE_URL + name, "sha256": sha(cache / name)}
            for name in ["team.html", "data.common.js", "data.student.js"]
        ],
        "roster_boundary": "成绩档案仅用于核对姓名、学校及队伍；奖项仅取正式获奖PDF，不按成绩推奖。",
        "pdfs": [], "school_award_rows": [], "teams": roster,
        "not_found_in_official_lists": ["全国高校奖", "广东省高校奖"],
    }
    records = []

    def add_record(
        source_key, event_key, category, award, team, page_no, evidence_detail,
        manifest_section, manifest_line, recipients, pdf_info, pdf_name, date_note="",
        evidence_note="", checksum_label="PDF"
    ):
        records.append({
            "source_key": source_key,
            "event": {
                "key": event_key, "title": "第八届中国高校计算机大赛-团体程序设计天梯赛",
                "family": "gplt", "occurred_on": "2023-04-22", "date_precision": "day",
                "category": category,
            },
            "award": award, "team": team, "source_url": AWARD_URL,
            "evidence": (
                f"官方通知 {NOTICE_ID} 附件《{pdf_name}》第{page_no}页，{evidence_detail}"
                + f"ZIP SHA-256 {AWARD_SHA}；{checksum_label} SHA-256 {pdf_info['sha256']}。"
                + f"{evidence_note}{date_note}身份与在校时间待核实。"
            ),
            "recipients": recipients,
        })
        manifest["school_award_rows"].append({
            "pdf": pdf_name, "page": page_no, "section": manifest_section,
            "region": "广东省" if category.startswith("广东省") else "全国",
            "award": award, "line": manifest_line,
        })

    for pdf, pages in [(national, national_pages), (provincial, provincial_pages)]:
        pdf_info = {
            "filename": pdf.name, "sha256": sha(pdf), "pages": len(pages),
            "school_rows": 0, "used_pages": [],
        }
        manifest["pdfs"].append(pdf_info)
        for page_no, page in enumerate(pages, 1):
            for raw_line in page.splitlines():
                line = raw_line.strip()
                if SCHOOL not in line:
                    continue
                clean = re.sub(r"^[^\u4e00-\u9fff]+", "", line).strip()
                if pdf == national and page_no == 52:
                    assert clean == "韶关学院 - 韶关学院 1 队（华山论剑）"
                    team = "韶关学院1队"
                    add_record(
                        "official:gplt-2023-national-team:sgu-1", "gplt-2023-national-team",
                        "全国团队奖 · 华山论剑", "三等奖", team, page_no,
                        "全国团队三等奖；名单列出10名队员及教练。",
                        "全国团队三等奖", clean, roster[team]["members"], pdf_info, pdf.name,
                        "比赛日由PDF第1页核实为2023-04-22。",
                    )
                elif pdf == national and page_no in {66, 86}:
                    match = re.fullmatch(r"(\S+)，成绩：(\d+)，来自 韶关学院 - 韶关学院 1 队", clean)
                    assert match, (page_no, clean)
                    name, score = match.groups()
                    assert (name, score) in {("林日清", "207"), ("康丁魁", "179")}
                    add_record(
                        f"official:gplt-2023-national-individual:{name}",
                        "gplt-2023-national-individual", "全国个人奖", "三等奖",
                        "韶关学院1队", page_no,
                        f"个人三等奖；{name}，成绩{score}，来自韶关学院-韶关学院1队。",
                        "个人三等奖", clean, [name], pdf_info, pdf.name,
                        evidence_note="奖项依据“个人三等奖”章节，不由分数推算。",
                    )
                elif pdf == provincial:
                    match = re.fullmatch(r"韶关学院 - (.+?)（华山论剑）", clean)
                    assert match, (page_no, clean)
                    team = re.sub(r"\s+", "", match[1])
                    assert team in TEAM_NAMES
                    add_record(
                        f"official:gplt-2023-guangdong-team:{TEAM_SOURCE_KEYS[team]}",
                        "gplt-2023-guangdong-team", "广东省团队奖 · 华山论剑", "三等奖",
                        team, page_no,
                        f"广东省团队三等奖；韶关学院-{team}。"
                        "队员按同届官方回溯榜队伍详情核对，不含教练。",
                        "分省团队奖", clean, roster[team]["members"], pdf_info, pdf.name,
                        checksum_label="分省PDF",
                    )
                else:
                    continue
                pdf_info["school_rows"] += 1
                pdf_info["used_pages"].append(page_no)

    assert len(records) == 5 and len({record["source_key"] for record in records}) == 5
    assert sum(len(record["recipients"]) for record in records) == 32
    assert len({name for record in records for name in record["recipients"]}) == 20
    assert [pdf_info["school_rows"] for pdf_info in manifest["pdfs"]] == [3, 2]
    manifest.update(record_count=5, recipient_positions=32, unique_names=20)
    output.mkdir(parents=True, exist_ok=True)
    for name, value in [
        ("gplt-2023-import.json", {"records": records}),
        ("gplt-2023-manifest.json", manifest),
    ]:
        (output / name).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")
    print("2023 GPLT: 3 national awards + 2 Guangdong team awards; 32 recipient positions, 20 names")


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
