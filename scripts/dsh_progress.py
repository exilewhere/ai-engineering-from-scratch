#!/usr/bin/env python3
"""progress.py — 课程学习进度检查器

进度记录在仓库根的 DSH-PROGRESS.json（不进 git，不污染课程仓库）。
判定一课"已读"的依据：
  - 你手动标记过:  progress done <课名>
  - outputs/ 里有你新建的文件（排除仓库自带的）
  - code/ 下有 .pyc 之外的新文件（比如你自己的练习脚本）

用法（在课程仓库根目录）:
    progress                      # 显示总览 + 当前阶段明细
    progress 01                   # 只看某阶段（编号前缀或名字片段）
    progress --all                # 列出所有阶段完成度
    progress done <课名或路径>     # 标记完成
    progress undo <课名或路径>     # 取消标记
    progress note <课名> <文字>    # 给某课记一条心得
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from datetime import datetime
from pathlib import Path

STATE_FILE = "DSH-PROGRESS.json"
NAME = "progress"


def find_root(start: Path) -> Path | None:
    for p in [start, *start.parents]:
        if (p / "phases").is_dir() and (p / "README.md").is_file():
            return p
    return None


def list_lessons(root: Path) -> list[Path]:
    out = []
    for d in sorted(root.glob("phases/*/*")):
        if (d / "docs").is_dir() or (d / "code").is_dir():
            out.append(d)
    return out


def load_state(root: Path) -> dict:
    f = root / STATE_FILE
    if f.is_file():
        try:
            return json.loads(f.read_text(encoding="utf-8"))
        except Exception:
            pass
    return {"lessons": {}, "updated": None}


def save_state(root: Path, state: dict) -> None:
    state["updated"] = datetime.now().isoformat(timespec="seconds")
    (root / STATE_FILE).write_text(
        json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def lesson_key(root: Path, p: Path) -> str:
    return p.relative_to(root).as_posix()


def lesson_meta(p: Path) -> dict:
    meta_file = p / "docs" / "zh.meta.json"
    if meta_file.is_file():
        try:
            d = json.loads(meta_file.read_text(encoding="utf-8"))
            return {"title": d.get("title") or p.name, "minutes": d.get("minutes")}
        except Exception:
            pass
    return {"title": p.name, "minutes": None}


def expected_outputs(root: Path, p: Path) -> set[str]:
    """仓库自带的 outputs 文件（用于区分你自己新增的）。"""
    try:
        import subprocess

        r = subprocess.run(
            ["git", "-C", str(root), "ls-files", "--cached", "--", f"{lesson_key(root, p)}/outputs"],
            capture_output=True,
            text=True,
            timeout=10,
        )
        if r.returncode == 0:
            return {Path(x).name for x in r.stdout.splitlines() if x.strip()}
    except Exception:
        pass
    return set()


def _git_tracked(root: Path, path: str) -> set[str] | None:
    """返回 git 跟踪的文件相对路径集合；不是 git 仓库时返回 None。"""
    try:
        import subprocess
        r = subprocess.run(["git", "-C", str(root), "ls-files", "--cached", "--", path],
                           capture_output=True, text=True, timeout=10)
        if r.returncode == 0:
            return {x.strip() for x in r.stdout.splitlines() if x.strip()}
    except Exception:
        pass
    return None


def auto_done_by_work(root: Path, p: Path) -> tuple[bool, str]:
    outdir = p / "outputs"
    # 这份课程是 zip 解压来的（不是 git 克隆），无法区分自带产物。
    # 所以自动检测只在 git 仓库里生效；否则只认手动 progress done。
    tracked = _git_tracked(root, lesson_key(root, p))
    if tracked is not None and not any(
        t.startswith(lesson_key(root, p) + "/outputs/") for t in tracked
    ):
        if outdir.is_dir():
            mine = [f for f in outdir.iterdir() if f.is_file()]
            if mine:
                return True, f"outputs 新增 {len(mine)} 个文件"
    if tracked is None:
        return False, ""
    if outdir.is_dir():
        builtin = expected_outputs(root, p)
        mine = [f.name for f in outdir.iterdir() if f.is_file() and f.name not in builtin]
        if mine:
            return True, f"outputs 新增 {len(mine)} 个文件"
    return False, ""


def resolve(root: Path, key: str) -> Path | None:
    cand = (Path.cwd() / key).resolve()
    if cand.is_dir() and str(cand).startswith(str(root)):
        return cand
    for p in list_lessons(root):
        if p.name == key:
            return p
    hits = [p for p in list_lessons(root) if key in lesson_key(root, p)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        print("匹配到多个：")
        for p in hits[:15]:
            print("  ", lesson_key(root, p))
        print(f"\n用更完整的路径，例如: {NAME} done {lesson_key(root, hits[0])}")
    return None


def bar(done: int, total: int, width: int = 24) -> str:
    if total == 0:
        return "[" + " " * width + "]"
    filled = int(width * done / total)
    return "[" + "█" * filled + "·" * (width - filled) + "]"


def phase_rows(root: Path, state: dict) -> list[dict]:
    rows = []
    for ph in sorted({p.parent for p in list_lessons(root)}):
        lessons = [p for p in list_lessons(root) if p.parent == ph]
        done = 0
        minutes_done = 0
        minutes_total = 0
        for p in lessons:
            k = lesson_key(root, p)
            meta = lesson_meta(p)
            m = meta.get("minutes") or 30
            minutes_total += m
            rec = state["lessons"].get(k, {})
            auto, _why = auto_done_by_work(root, p)
            if rec.get("done") or auto:
                done += 1
                minutes_done += m
        rows.append(
            {
                "phase": ph.name,
                "done": done,
                "total": len(lessons),
                "hours_done": minutes_done / 60,
                "hours_total": minutes_total / 60,
            }
        )
    return rows


def cmd_status(root: Path, state: dict, filt: str | None, show_all: bool) -> None:
    rows = phase_rows(root, state)
    if filt:
        f = filt.lower()
        rows = [r for r in rows if f in r["phase"].lower()]
        if not rows:
            print("没有匹配的阶段。")
            return
    else:
        # 默认：显示"第一个未完成的阶段"及其后两个
        first_open = next((i for i, r in enumerate(rows) if r["done"] < r["total"]), 0)
        if not show_all:
            rows = rows[first_open : first_open + 3]
            print(f"（显示从 {rows[0]['phase']} 开始的前 {len(rows)} 个阶段；用 --all 看全部）\n")

    print(f"{'阶段':<34} {'进度':<28} {'课时':>7}  {'工时':>11}")
    print("-" * 86)
    tot_d = tot_t = 0
    for r in rows:
        tot_d += r["done"]
        tot_t += r["total"]
        print(
            f"{r['phase']:<34} {bar(r['done'], r['total'])} {r['done']:>3}/{r['total']:<3}"
            f" {r['hours_done']:>4.1f}/{r['hours_total']:<5.1f}h"
        )
    if show_all or filt:
        print("-" * 86)
        print(f"{'合计':<34} {'':28} {tot_d:>3}/{tot_t:<3}")


def cmd_phase_detail(root: Path, state: dict, filt: str) -> None:
    key = next((r["phase"] for r in phase_rows(root, state) if filt.lower() in r["phase"].lower()), None)
    if not key:
        print("没有匹配的阶段。")
        return
    lessons = [p for p in list_lessons(root) if p.parent.name == key]
    print(f"\n【{key}】共 {len(lessons)} 课\n")
    for p in lessons:
        k = lesson_key(root, p)
        meta = lesson_meta(p)
        rec = state["lessons"].get(k, {})
        auto, why = auto_done_by_work(root, p)
        if rec.get("done"):
            mark, tag = "✅", "已标记"
        elif auto:
            mark, tag = "🔸", why
        else:
            mark, tag = "⬜", ""
        mins = meta.get("minutes")
        head = meta.get("title") or p.name
        if len(head) > 42:
            head = head[:40] + "…"
        print(f"  {mark} {p.name:<40} {(str(mins) + 'min') if mins else '-':>6}  {tag}")
        if rec.get("note"):
            print(f"        📝 {rec['note']}")


def main() -> int:
    ap = argparse.ArgumentParser(description="课程学习进度检查器")
    ap.add_argument("action", nargs="?", default="status",
                    help="status(默认) | done | undo | note | list | <阶段名片段>")
    ap.add_argument("target", nargs="?", help="课名/路径（done/undo/note）或阶段筛选（status）")
    ap.add_argument("note", nargs="?", help="note 动作的心得文字")
    ap.add_argument("--all", action="store_true", help="显示所有阶段")
    args = ap.parse_args()

    root = find_root(Path.cwd())
    if root is None:
        print("请先 cd 到课程仓库根目录（或运行 course）。")
        return 1
    state = load_state(root)
    ACTIONS = {"status", "done", "undo", "note", "list"}
    # `progress 01` 这类写法：把阶段名当作默认 status 的筛选参数
    if args.action not in ACTIONS:
        args.target = args.action
        args.action = "status"

    if args.action == "status":
        if args.target:
            cmd_phase_detail(root, state, args.target)
        else:
            cmd_status(root, state, None, args.all)
        return 0

    if args.action == "list":
        for p in list_lessons(root):
            auto, why = auto_done_by_work(root, p)
            rec = state["lessons"].get(lesson_key(root, p), {})
            if rec.get("done") or auto:
                print(lesson_key(root, p), "|", "marked" if rec.get("done") else why)
        return 0

    if not args.target:
        print(f"用法: {NAME} {args.action} <课名或路径>")
        return 1
    p = resolve(root, args.target)
    if p is None:
        return 1
    k = lesson_key(root, p)
    rec = state["lessons"].setdefault(k, {})

    if args.action == "done":
        rec["done"] = True
        rec["done_at"] = datetime.now().isoformat(timespec="seconds")
        save_state(root, state)
        print(f"✅ 已标记完成: {k}")
    elif args.action == "undo":
        rec["done"] = False
        rec.pop("done_at", None)
        state["lessons"][k] = rec
        save_state(root, state)
        print(f"↩️  已取消: {k}")
    elif args.action == "note":
        if not args.note and args.note != "":
            print("用法: progress note <课名> <文字>")
            return 1
        rec["note"] = args.note
        save_state(root, state)
        print(f"📝 已记录: {k} -> {args.note}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
