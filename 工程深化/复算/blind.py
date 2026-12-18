"""分档盲样计划与复核。有相互隔离的制作、判读和真值资料时才可使用。

仅用于这套研究的测法能力评估。判读结果需在揭盲前由外部见证人封存摘要。
不能验证签名、独立性、实物真值或自动批准工序。
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import secrets
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

from inspection import evidence, filehash, write

HERE = Path(__file__).resolve().parent
TYPES = ("完整", "入口30", "中段30", "出口30")
UNREAD = "未判明"
ALPHA = 0.05
MIN_RATE = 0.90
REF = 0.98
ERR = ALPHA / len(TYPES)
RESULTS = HERE.parent / "独立复核" / "P05-盲测样本量.csv"
BOOK = "管理员/制样底册.csv"
PROTOCOL = "试验约定.json"
CALL = "判读组/盲判.csv"
TRUTH = "核验组/剖验.csv"
LOCK = "判读封存.json"
PLAN = "试验方案.pdf"
COLUMNS = ["盲号", "独立试件号", "判定", "记录人", "复核人", "时间", "证据相对路径"]


def ensure(ok, why):
    if not ok:
        raise ValueError(why)


def probability(n, miss, correct):
    # 一组 n 件中至多 miss 件未命中。小样本精确二项尾概率。
    if miss < 0:
        return 0.0
    if miss >= n:
        return 1.0
    return math.fsum(
        math.comb(n, i) * (1 - correct) ** i * correct ** (n - i)
        for i in range(miss + 1)
    )


def lower(n, miss):
    if miss == n:
        return 0.0
    lo, hi = 0.0, 1.0
    for _ in range(65):
        mid = (lo + hi) / 2
        if probability(n, miss, mid) < ERR:
            lo = mid
        else:
            hi = mid
    return lo


def options():
    plans = []
    for miss in range(6):
        n = next(
            n for n in range(miss + 1, 500) if probability(n, miss, MIN_RATE) <= ERR
        )
        power = probability(n, miss, REF)
        plans.append(
            {
                "n": n,
                "miss": miss,
                "total": len(TYPES) * n,
                "alpha": ERR,
                "min_rate": MIN_RATE,
                "ref_rate": REF,
                "tail": probability(n, miss, MIN_RATE),
                "prev": probability(n - 1, miss, MIN_RATE),
                "lower": lower(n, miss),
                "power": power,
                "family": max(0.0, 1 - len(TYPES) * (1 - power)),
            }
        )
    return plans


def report():
    rows = options()
    with RESULTS.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("P05 样本量试算完成，未填入实测数据。")


def put(p, value):
    with p.open("x", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False, indent=2, allow_nan=False)
        f.write("\n")


def read_obj(p):
    return json.loads(p.read_text(encoding="utf-8"))


def getrows(p, head):
    with p.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f, strict=True)
        ensure(reader.fieldnames == head, p.name + " 列名或列序改变")
        rows = list(reader)
        ensure(
            all(None not in x and None not in x.values() for x in rows),
            p.name + " 列数不齐",
        )
    return rows


def plan(root, protocol, miss):
    ensure(not root.exists() and not root.is_symlink(), "计划目录需选新路径")
    ensure(
        not protocol.is_symlink()
        and protocol.is_file()
        and protocol.read_bytes().startswith(b"%PDF-"),
        "请附已锁定的试验方案 PDF",
    )
    design = options()[miss]
    n = design["n"]
    codes = set()
    rng = secrets.SystemRandom()
    while len(codes) < design["total"]:
        codes.add("B" + secrets.token_hex(6).upper())
    ordered = sorted(codes)
    rng.shuffle(ordered)
    labels = list(TYPES) * n
    rng.shuffle(labels)
    root.mkdir(parents=True)
    (root / PLAN).write_bytes(protocol.read_bytes())
    ids = [{"盲号": k, "预置": t} for k, t in zip(ordered, labels, strict=True)]
    write(root / BOOK, ["盲号", "预置"], ids)
    for path in [CALL, TRUTH]:
        rng.shuffle(ordered)
        write(root / path, COLUMNS, [{"盲号": k} for k in ordered])
        (root / path).parent.joinpath("证据").mkdir()
    put(
        root / PROTOCOL,
        {
            "方案SHA256": filehash(root / PLAN),
            "底册SHA256": filehash(root / BOOK),
            "分组": TYPES,
            "判据": design,
        },
    )
    print("请见证并外存约定摘要", filehash(root / PROTOCOL))
    print("判读组只接收盲判空表与已脱敏的试验方法。制样底册由管理员隔离保管。")


def proof(root):
    p = read_obj(root / PROTOCOL)
    method = p["判据"]
    ensure(method in options() and p["分组"] == list(TYPES), "方案设置已变化")
    ensure(
        filehash(root / PLAN) == p["方案SHA256"]
        and filehash(root / BOOK) == p["底册SHA256"],
        "试验方案或制样底册改变",
    )
    rows = getrows(root / BOOK, ["盲号", "预置"])
    planned = {r["盲号"]: r["预置"] for r in rows}
    ensure(
        len(planned) == len(rows)
        and Counter(planned.values()) == Counter({k: method["n"] for k in TYPES}),
        "原始类别数或盲号异常",
    )
    return planned, method


def load(root, path, planned):
    file = root / path
    rows = getrows(file, COLUMNS)
    ensure(
        Counter(r["盲号"] for r in rows) == Counter(planned.keys()),
        path + " 重复或漏号",
    )
    ensure(
        len({r["独立试件号"].strip() for r in rows}) == len(rows),
        path + " 应一件一个独立判断",
    )
    values = {}
    cache = {}
    for r in rows:
        key = r["盲号"]
        ensure(r["判定"] in (*TYPES, UNREAD), key + " 须明确判定或填未判明")
        why, digest = evidence(
            {**r, "批号": key, "构件号": r["独立试件号"]}, file.parent, cache
        )
        ensure(not why, key + " " + why)
        values[key] = {**r, "摘要": digest}
    return values


def snapshot(root, planned):
    rows = load(root, CALL, planned)
    return {
        "约定SHA256": filehash(root / PROTOCOL),
        "盲判SHA256": filehash(root / CALL),
        "判读资料": {k: t["摘要"] for k, t in sorted(rows.items())},
    }, rows


def freeze(root, plan_hash):
    ensure(filehash(root / PROTOCOL) == plan_hash, "试验约定摘要不符")
    planned, _ = proof(root)
    payload, _ = snapshot(root, planned)
    put(root / LOCK, payload)
    print("揭盲前请见证并外存封存摘要", filehash(root / LOCK))


def score(root, plan_hash, lock_hash):
    ensure(
        filehash(root / PROTOCOL) == plan_hash and filehash(root / LOCK) == lock_hash,
        "外存摘要不符",
    )
    planned, settings = proof(root)
    lock, guess = snapshot(root, planned)
    ensure(read_obj(root / LOCK) == lock, "判读记录或原始证据改变")
    cut = load(root, TRUTH, planned)

    def names(rows):
        return {r[k].strip() for r in rows.values() for k in ("记录人", "复核人")}

    ensure(not (names(guess) & names(cut)), "判读和核验角色重合")
    ensure(
        max(datetime.fromisoformat(x["时间"].strip()) for x in guess.values())
        <= min(datetime.fromisoformat(x["时间"].strip()) for x in cut.values()),
        "剖验时间先于盲判完成",
    )
    matrix = Counter()
    for k, r in cut.items():
        ensure(
            r["独立试件号"].strip() == guess[k]["独立试件号"].strip(),
            k + " 实物号不一致",
        )
        ensure(r["判定"] == planned[k], k + " 真值未确认或偏离计划，保留该件并暂停统计")
        matrix[(r["判定"], guess[k]["判定"])] += 1
    table = []
    n = settings["n"]
    for truth in TYPES:
        errors = n - matrix[(truth, truth)]
        line = {str(typ): matrix[(truth, typ)] for typ in (*TYPES, UNREAD)}
        table.append(
            {
                "真值": truth,
                "预测数": line,
                "总数": n,
                "错误或未判明": errors,
                "单侧置信下限": lower(n, errors),
                "达到计划目标": errors <= settings["miss"],
            }
        )
    return {
        "约定SHA256": plan_hash,
        "封存SHA256": lock_hash,
        "剖验SHA256": filehash(root / TRUTH),
        "剖验证据": {k: t["摘要"] for k, t in sorted(cut.items())},
        "方案": settings,
        "混淆矩阵": table,
        "仅就所列样本统计达标": all(q["达到计划目标"] for q in table),
        "用途": "仅限固定位置和尺寸的盲测。不得推断其他缺陷、全桥质量或用于自动签发。",
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    s = p.add_subparsers(dest="mode", required=True)
    s.add_parser("样本量")
    start = s.add_parser("准备")
    start.add_argument("目录", type=Path)
    start.add_argument("方案", type=Path)
    start.add_argument("--最多误判", type=int, choices=list(range(6)), required=True)
    for name in ["封存", "统计"]:
        sub = s.add_parser(name)
        sub.add_argument("目录", type=Path)
        sub.add_argument("约定摘要")
        if name == "统计":
            sub.add_argument("封存摘要")
            sub.add_argument("新结果", type=Path)
    a = p.parse_args()
    if a.mode == "样本量":
        report()
    elif a.mode == "准备":
        plan(a.目录, a.方案, a.最多误判)
    elif a.mode == "封存":
        freeze(a.目录, a.约定摘要)
    else:
        out = score(a.目录, a.约定摘要, a.封存摘要)
        put(a.新结果, out)
        print(
            "统计完成。每类错误或未判明", *[v["错误或未判明"] for v in out["混淆矩阵"]]
        )
        return 0 if out["仅就所列样本统计达标"] else 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, TypeError, KeyError, ValueError, csv.Error) as exc:
        print("停止。", exc, file=sys.stderr)
        sys.exit(2)
