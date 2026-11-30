#!/usr/bin/env python3
"""quiz.py — 课程自带的 quiz.json 交互式答题器

用法（在课程仓库根目录）:
    quiz                                       # 检测当前目录所在课，跑该课测验
    quiz phases/01-math-foundations/01-linear-algebra-intuition
    quiz 01-linear-algebra-intuition           # 只要课名也能找到
    quiz --stage post                          # 只做 post 阶段
    quiz --list                                # 列出所有有 quiz 的课

不带 --yes 时，每题答完立刻显示对错与解析；答完给汇总与建议。
"""

from __future__ import annotations

import argparse
import glob
import json
import os
import sys
from pathlib import Path

CWD = Path.cwd()
LETTERS = "ABCDEFGH"


def find_repo_root(start: Path) -> Path | None:
    for p in [start, *start.parents]:
        if (p / "phases").is_dir() and (p / "README.md").is_file():
            return p
    return None


def all_quiz_lessons(root: Path) -> list[Path]:
    return sorted(root.glob("phases/*/*/quiz.json"))


def locate(target: str | None) -> Path | None:
    """返回 quiz.json 路径。"""
    root = find_repo_root(CWD)
    if target is None:
        # 从 cwd 往上找最近一个含 quiz.json 的目录
        for p in [CWD, *CWD.parents]:
            if (p / "quiz.json").is_file():
                return p / "quiz.json"
        if root:
            print("当前目录不在一节课里。可用候选：")
            for q in all_quiz_lessons(root)[:12]:
                print("  ", q.parent.relative_to(root))
            print("\n用法: quiz phases/01-math-foundations/01-linear-algebra-intuition")
        return None

    cand = (CWD / target).resolve()
    if (cand / "quiz.json").is_file():
        return cand / "quiz.json"
    if cand.is_file() and cand.name == "quiz.json":
        return cand

    if root is None:
        return None

    # 按课名匹配
    for q in all_quiz_lessons(root):
        if q.parent.name == target:
            return q
    # 模糊匹配
    hits = [q for q in all_quiz_lessons(root) if target in str(q.parent)]
    if len(hits) == 1:
        return hits[0]
    if len(hits) > 1:
        print("匹配到多个，请更精确一些：")
        for q in hits[:15]:
            print("  ", q.parent.relative_to(root))
    return None


def lesson_title(quiz_path: Path) -> str:
    lesson_dir = quiz_path.parent
    zh_meta = lesson_dir / "docs" / "zh.meta.json"
    if zh_meta.is_file():
        try:
            data = json.loads(zh_meta.read_text(encoding="utf-8"))
            if data.get("title"):
                return data["title"]
        except Exception:
            pass
    return lesson_dir.name


def load_questions(quiz_path: Path, stage: str) -> list[dict]:
    data = json.loads(quiz_path.read_text(encoding="utf-8"))
    qs = data.get("questions", [])
    if stage != "all":
        qs = [q for q in qs if q.get("stage") == stage]
    return qs


def ask(q: dict, idx: int, total: int) -> bool | None:
    print(f"\n── 第 {idx}/{total} 题（{q.get('stage', '?')}）──")
    print(q.get("question", "").strip())
    opts = q.get("options", [])
    for i, o in enumerate(opts):
        print(f"  {LETTERS[i]}) {o}")

    while True:
        try:
            raw = input("\n你的答案 (A/B/C/D，q 退出): ").strip().upper()
        except (EOFError, KeyboardInterrupt):
            print()
            return None
        if raw in ("Q", "QUIT", "EXIT"):
            return None
        if len(raw) == 1 and raw in LETTERS[: len(opts)]:
            choice = LETTERS.index(raw)
            break
        if raw.isdigit() and 1 <= int(raw) <= len(opts):
            choice = int(raw) - 1
            break
        print("  请输入单个字母，如 A")

    correct = q.get("correct")
    ok = choice == correct
    if ok:
        print("  ✅ 正确")
    else:
        right = LETTERS[correct] if isinstance(correct, int) and 0 <= correct < len(opts) else "?"
        print(f"  ❌ 错了，正确答案是 {right}) {opts[correct] if isinstance(correct, int) else ''}")
    if q.get("explanation"):
        print(f"  解析: {q['explanation']}")
    return ok


def main() -> int:
    ap = argparse.ArgumentParser(description="课程 quiz.json 答题器")
    ap.add_argument("lesson", nargs="?", help="课目录（相对或绝对路径），或课名，如 01-linear-algebra-intuition")
    ap.add_argument("--stage", choices=["all", "pre", "post"], default="all", help="只做某个阶段（默认全部）")
    ap.add_argument("--list", action="store_true", help="列出所有带 quiz 的课")
    args = ap.parse_args()

    root = find_repo_root(CWD)
    if root and args.list:
        qs = all_quiz_lessons(root)
        print(f"共 {len(qs)} 节课带 quiz：\n")
        cur_phase = None
        for q in qs:
            phase = q.parent.parent.name
            if phase != cur_phase:
                cur_phase = phase
                print(f"[{phase}]")
            print("   ", q.parent.name)
        return 0

    quiz_path = locate(args.lesson)
    if quiz_path is None:
        return 1

    questions = load_questions(quiz_path, args.stage)
    if not questions:
        print(f"这节课没有 stage={args.stage} 的题目。")
        return 1

    print("=" * 60)
    print(f"📚 {lesson_title(quiz_path)}")
    print(f"   题目数: {len(questions)}  阶段: {args.stage}")
    print("=" * 60)

    results: list[bool] = []
    for i, q in enumerate(questions, 1):
        r = ask(q, i, len(questions))
        if r is None:
            print("\n已退出。")
            break
        results.append(r)

    if not results:
        return 0

    passed = sum(results)
    pct = passed / len(results) * 100
    print("\n" + "=" * 60)
    print(f"📊 成绩: {passed}/{len(results)}  ({pct:.0f}%)")
    if pct >= 85:
        print("   很好 —— 可以进入下一课。")
    elif pct >= 60:
        print("   及格 —— 建议把错题的解析看一遍，再跑一次。")
    else:
        print("   偏弱 —— 回去重读正文对应小节，尤其是'常见坑'部分。")
    print("=" * 60)
    return 0


if __name__ == "__main__":
    sys.exit(main())
