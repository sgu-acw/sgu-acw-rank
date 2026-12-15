"""Extract workshop algorithm awards from the 2021 and 2022 provincial archives.

Usage: python3 tools/honors/collect-lanqiao-2021-2022.py CACHE_2021 CACHE_2022 OUTPUT
Each cache contains pre.rar, extracted-r1/, and extracted-r2/ from unar.
"""

import hashlib
import json
import re
import sys
from collections import Counter
from pathlib import Path

from pypdf import PdfReader

cache_2021, cache_2022, output = map(Path, sys.argv[1:])
output.mkdir(parents=True, exist_ok=True)

configs = {
    2021: {
        "cache": cache_2021,
        "ordinal": "第十二届",
        "archive_url": "https://upload.lanqiao.cn/file/20210608/1623136848170184.rar",
        "rounds": {
            1: {
                "date": "2021-04-18",
                "date_url": "https://dasai.lanqiao.cn/notices/1140",
                "date_title": "关于公布第十二届蓝桥杯大赛个人赛省赛比赛时间的通知",
            },
            2: {
                "date": "2021-05-09",
                "date_url": "https://dasai.lanqiao.cn/notices/1158",
                "date_title": "关于举办第十二届蓝桥杯大赛个人赛第二场省赛的通知",
            },
        },
    },
    2022: {
        "cache": cache_2022,
        "ordinal": "第十三届",
        "archive_url": "https://lanqiao-exam.oss-cn-hangzhou.aliyuncs.com/lq_exam/trade/xinwen/xw/%E7%AC%AC%E5%8D%81%E4%B8%89%E5%B1%8A%E8%93%9D%E6%A1%A5%E6%9D%AF%E5%A4%A7%E8%B5%9B%E7%9C%81%E8%B5%9B%E4%B8%AA%E4%BA%BA%E8%B5%9B%E8%8E%B7%E5%A5%96%E5%90%8D%E5%8D%95.rar",
        "rounds": {
            1: {
                "date": "2022-04-09",
                "date_url": "https://dasai.lanqiao.cn/notices/1245",
                "date_title": "关于公布第十三届蓝桥杯大赛个人赛省赛比赛时间的通知",
            },
            2: {
                "date": None,
                "date_url": None,
                "date_title": None,
                "note": "第二场比赛日未从公开通知确认；该 PDF 未检出本校",
            },
        },
    },
}

pattern = re.compile(
    r"^\s*广东\s+(\d+)\s+韶关学院\s+(\S+)\s+(.+?)\s+"
    r"(一等奖|二等奖|三等奖|优秀奖)\s*(是)?\s*$"
)
subject_keys = {
    "C/C++程序设计大学B组": "cpp-b",
    "Java软件开发大学B组": "java-b",
    "Python程序设计大学B组": "python-b",
}


def pdf_for_round(cache, round_no):
    files = list((cache / f"extracted-r{round_no}").rglob("*软件类-广东赛区*获奖名单.pdf"))
    assert len(files) == 1, (round_no, files)
    return files[0]


for year, config in configs.items():
    archive = config["cache"] / "pre.rar"
    archive_sha = hashlib.sha256(archive.read_bytes()).hexdigest()
    manifest = {
        "retrieved_on": "2026-11-06",
        "school": "韶关学院",
        "scope": (
            "C/C++、Java、Python 大学B组算法科目；2021 年 Python 保留当时官方“大学组”称呼"
        ),
        "date_sources": [
            {
                "round": round_no,
                "url": info["date_url"],
                "title": info["date_title"],
                "occurred_on": info["date"],
                "boundary": "仅佐证比赛日期，不佐证本校获奖姓名",
            }
            for round_no, info in config["rounds"].items()
            if info["date"]
        ],
        "archive": {
            "url": config["archive_url"],
            "sha256": archive_sha,
            "bytes": archive.stat().st_size,
            "files": [],
        },
        "record_count": 0,
        "award_counts": {},
        "category_counts": {},
        "advanced_to_final": 0,
    }
    records = []
    for round_no, round_info in config["rounds"].items():
        pdf = pdf_for_round(config["cache"], round_no)
        reader = PdfReader(pdf)
        header = reader.pages[0].extract_text() or ""
        assert config["ordinal"] in header and "广东赛区" in header
        file_info = {
            "round": round_no,
            "path": str(pdf.relative_to(config["cache"])),
            "pages": len(reader.pages),
            "sha256": hashlib.sha256(pdf.read_bytes()).hexdigest(),
            "school_rows": 0,
            "import_count": 0,
            "note": round_info.get("note", ""),
        }
        manifest["archive"]["files"].append(file_info)
        for page_no, page in enumerate(reader.pages, 1):
            for line in (page.extract_text() or "").splitlines():
                if "韶关学院" not in line:
                    continue
                match = pattern.fullmatch(line)
                assert match, (year, round_no, page_no, line)
                exam, name, category, award, advanced = match.groups()
                category = re.sub(r"\s+", "", category)
                file_info["school_rows"] += 1
                if year == 2021 and category == "Python程序设计大学组":
                    subject = "python"
                else:
                    subject = subject_keys[category]
                assert round_info["date"], (year, round_no)
                records.append(
                    {
                        "source_key": (
                            f"official:lanqiao{year - 2009}-preliminary"
                            f"-round{round_no}:{exam}"
                        ),
                        "event": {
                            "key": f"lanqiao-{year}-preliminary-round{round_no}-{subject}",
                            "title": f"{config['ordinal']}蓝桥杯全国软件和信息技术专业人才大赛",
                            "family": "lanqiao",
                            "occurred_on": round_info["date"],
                            "date_precision": "day",
                            "category": f"广东省赛第{round_no}场 · {category}",
                        },
                        "award": award,
                        "team": "",
                        "source_url": config["archive_url"],
                        "evidence": (
                            f"官方获奖压缩包 SHA-256 {archive_sha}；"
                            f"{file_info['path']} 第{page_no}页，准考证号{exam}，"
                            f"原行：{line.strip()}。是否进入决赛：{'是' if advanced else '否'}。"
                            f"比赛日按{round_info['date_url']}正文核实为{round_info['date']}。"
                            "身份及在校时间待核实。"
                        ),
                        "recipients": [name],
                    }
                )
                file_info["import_count"] += 1

    expected = 50 if year == 2021 else 85
    assert len(records) == expected, (year, len(records))
    assert len({record["source_key"] for record in records}) == expected
    if 2 in config["rounds"]:
        assert manifest["archive"]["files"][1]["school_rows"] == 0

    manifest["record_count"] = len(records)
    manifest["award_counts"] = dict(Counter(record["award"] for record in records))
    manifest["category_counts"] = dict(
        Counter(record["event"]["category"] for record in records)
    )
    manifest["advanced_to_final"] = sum(
        "是否进入决赛：是" in record["evidence"] for record in records
    )
    stem = f"lanqiao-{year}-provincial"
    (output / f"{stem}-import.json").write_text(
        json.dumps({"records": records}, ensure_ascii=False, indent=2) + "\n"
    )
    (output / f"{stem}-manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n"
    )
    print(year, len(records), manifest["award_counts"], manifest["advanced_to_final"])
