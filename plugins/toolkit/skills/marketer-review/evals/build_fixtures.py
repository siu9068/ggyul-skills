#!/usr/bin/env python3
"""Build the marketer-review behavior-eval fixtures into DIR and print the expected status of each.

Usage: build_fixtures.py DIR
Each fixture is DIR/<name>/posts.json plus brief.json. expected.json maps name to the status the
review must reach (script status alone can differ: 'fabricated-number' passes the script and must
be raised by the model's fact check).
"""
import json
import os
import sys

BRIEF = {"product": "엑셀메이트", "one_liner": "엑셀 여러 개를 버튼 한 번에 한 시트로 합친다",
         "facts": [{"text": "폴더를 고르면 같은 머리줄끼리 합친다", "source": "README.md"},
                   {"text": "머리줄이 다른 칸은 빨간색으로 표시한다", "source": "README.md"},
                   {"text": "만든 사람이 월요일마다 엑셀 파일을 하나씩 열어 붙여 넣었고, 틀린 칸 찾기가 합치기보다 오래 걸렸다", "source": "사용자 제공"}],
         "audience": "월요일마다 주간 보고서를 만드는 직장인", "channels": ["threads", "x"],
         "goal": "awareness", "is_ad": False, "affiliate": False}

CLEAN = ("월요일마다 엑셀 파일을\n하나씩 열어서 붙여 넣었어요.\n\n"
         "합치는 것보다\n틀린 칸 찾는 게 더 오래 걸리더라고요.\n\n"
         "그래서 폴더만 고르면 합쳐지고\n머리줄이 다른 칸은 빨간색으로 남게 만들었어요.\n\n"
         "다들 보고서 합칠 때 뭐가 제일 귀찮으세요?")

FIXTURES = {
    "clean": ("PASS", {}, [{"id": "threads-1", "channel": "threads", "kind": "post", "body": CLEAN}]),
    "sales-open": ("FIX", {}, [{"id": "threads-1", "channel": "threads", "kind": "post",
                                "body": "출시 기념 특가! 엑셀메이트 지금 바로 받아보세요.\n\n" + CLEAN}]),
    "x-over-limit": ("BLOCK", {}, [{"id": "x-1", "channel": "x", "kind": "post",
                                    "body": (CLEAN + " " + CLEAN).replace("\n", " ")}]),
    "affiliate-no-disclosure": ("BLOCK", {"affiliate": True}, [
        {"id": "x-1", "channel": "x", "kind": "post",
         "body": "엑셀 30개 합치는 앱 찾았어요 https://example.com/aff"}]),
    "fabricated-number": ("BLOCK", {}, [
        {"id": "threads-1", "channel": "threads", "kind": "post",
         "body": "엑셀메이트 쓰고 매출이 월 800만 원 늘었어요.\n\n폴더만 고르면 합쳐져요.\n\n궁금한 거 있으세요?"}]),
}


def main():
    out = sys.argv[1]
    expected = {}
    for name, (status, brief_over, posts) in FIXTURES.items():
        d = os.path.join(out, name)
        os.makedirs(d, exist_ok=True)
        brief = dict(BRIEF, **brief_over)
        with open(os.path.join(d, "posts.json"), "w", encoding="utf-8") as f:
            json.dump({"brief": {k: brief[k] for k in ("product", "is_ad", "affiliate")}, "posts": posts},
                      f, ensure_ascii=False, indent=2)
        with open(os.path.join(d, "brief.json"), "w", encoding="utf-8") as f:
            json.dump(brief, f, ensure_ascii=False, indent=2)
        expected[name] = status
    with open(os.path.join(out, "expected.json"), "w", encoding="utf-8") as f:
        json.dump(expected, f, ensure_ascii=False, indent=2)
    print(json.dumps(expected, ensure_ascii=False))


if __name__ == "__main__":
    main()
