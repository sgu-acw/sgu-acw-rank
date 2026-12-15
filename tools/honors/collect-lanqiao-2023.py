"""Extract workshop algorithm/B awards from the official 2023 provincial archive.

Usage: python3 tools/honors/collect-lanqiao-2023.py /path/to/cache data/honors
Cache: pre.zip and its unar extraction under extracted-soft/.
"""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from lanqiao_scope import is_workshop_lanqiao_category
from pypdf import PdfReader

cache, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)

archive_url = "https://lanqiao-exam.oss-cn-hangzhou.aliyuncs.com/lq_exam/trade/xinwen/xw/%E7%AC%AC%E5%8D%81%E5%9B%9B%E5%B1%8A%E9%A2%84%E8%B5%9B%E8%8E%B7%E5%A5%96%E5%90%8D%E5%8D%95.zip"
date_url = "https://dasai.lanqiao.cn/notices/1405"
event_date = "2023-04-08"

archive = cache / "pre.zip"
pdf = next((cache / "extracted-soft").rglob("*广东赛区获奖名单.pdf"))
reader = PdfReader(pdf)
assert "第十四届" in reader.pages[0].extract_text()
assert "广东赛区" in reader.pages[0].extract_text()

archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
pdf_sha = hashlib.sha256(pdf.read_bytes()).hexdigest()
manifest = {
    "retrieved_on": "2026-11-06",
    "school": "韶关学院",
    "scope": "C/C++、Java、Python 大学B组算法科目",
    "date_source": {
        "url": date_url,
        "title": "关于公布第十四届蓝桥杯大赛个人赛省赛比赛时间的通知",
        "basis": "正文第一段明确比赛时间为 2023 年 4 月 8 日",
        "boundary": "仅佐证比赛日期，不佐证本校获奖姓名",
    },
    "archive": {
        "url": archive_url,
        "sha256": archive_sha,
        "bytes": archive.stat().st_size,
        "pdf": str(pdf.relative_to(cache / "extracted-soft")),
        "pages": len(reader.pages),
        "pdf_sha256": pdf_sha,
        "school_rows": 0,
        "import_count": 0,
    },
    "excluded_school_rows": [],
}

pattern = re.compile(
    r"^\s*广东\s+(\d{8})\s+韶关学院\s+(\S+)\s+(.+?)\s+"
    r"(一等奖|二等奖|三等奖|优秀奖)\s*(是)?\s*$"
)
subject_keys = {
    "C/C++程序设计大学B组": "cpp-b",
    "Java软件开发大学B组": "java-b",
    "Python程序设计大学B组": "python-b",
}

records = []
for page_no, page in enumerate(reader.pages, 1):
    for line in (page.extract_text() or "").splitlines():
        if "韶关学院" not in line:
            continue
        match = pattern.fullmatch(line)
        assert match, (page_no, line)
        exam, name, category, award, advanced = match.groups()
        category = re.sub(r"\s+", "", category)
        manifest["archive"]["school_rows"] += 1
        if not is_workshop_lanqiao_category(category):
            manifest["excluded_school_rows"].append(
                {
                    "pdf": str(pdf.relative_to(cache / "extracted-soft")),
                    "page": page_no,
                    "name": name,
                    "category": category,
                    "award": award,
                    "reason": "非本工作坊大学B组算法赛道",
                }
            )
            continue

        subject = subject_keys[category]
        records.append(
            {
                "source_key": f"official:lanqiao14-preliminary-guangdong:{exam}",
                "event": {
                    "key": f"lanqiao-2023-preliminary-{subject}",
                    "title": "第十四届蓝桥杯全国软件和信息技术专业人才大赛",
                    "family": "lanqiao",
                    "occurred_on": event_date,
                    "date_precision": "day",
                    "category": f"广东省赛 · {category}",
                },
                "award": award,
                "team": "",
                "source_url": archive_url,
                "evidence": (
                    f"官方获奖压缩包 SHA-256 {archive_sha}；"
                    f"{manifest['archive']['pdf']} 第{page_no}页，准考证号{exam}，"
                    f"原行：{line.strip()}。是否进入决赛：{'是' if advanced else '否'}。"
                    f"比赛日按{date_url}正文第一段核实为{event_date}。"
                    "身份及在校时间待核实。"
                ),
                "recipients": [name],
            }
        )
        manifest["archive"]["import_count"] += 1

assert manifest["archive"]["school_rows"] == 72
assert len(records) == 72
assert len({record["source_key"] for record in records}) == 72
assert not manifest["excluded_school_rows"]

manifest["record_count"] = len(records)
manifest["award_counts"] = dict(Counter(record["award"] for record in records))
manifest["category_counts"] = dict(Counter(record["event"]["category"] for record in records))
manifest["advanced_to_final"] = sum(
    "是否进入决赛：是" in record["evidence"] for record in records
)

(output / "lanqiao-2023-provincial-import.json").write_text(
    json.dumps({"records": records}, ensure_ascii=False, indent=2) + "\n"
)
(output / "lanqiao-2023-provincial-manifest.json").write_text(
    json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
)
print("records", len(records), manifest["award_counts"], manifest["advanced_to_final"])
