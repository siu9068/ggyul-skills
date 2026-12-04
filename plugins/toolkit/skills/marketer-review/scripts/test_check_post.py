#!/usr/bin/env python3
"""Self-check for check_post.py. Run: python3 test_check_post.py"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from check_post import run, x_weight  # noqa: E402


def status(**post):
    post.setdefault("id", "t")
    return run({"posts": [post]})


def rules(res):
    return {f["rule"] for f in res["findings"]}


# X weighting: Hangul 2, ASCII 1, URL 23
assert x_weight("abc") == 3
assert x_weight("가나다") == 6
assert x_weight("https://example.com/very/long/path") == 23
assert status(channel="x", body="가" * 140)["status"] == "PASS"
assert "over_limit" in rules(status(channel="x", body="가" * 141))

# Threads 500 and emoji bytes
assert status(channel="threads", body="가" * 500)["status"] == "PASS"
assert "over_limit" in rules(status(channel="threads", body="가" * 497 + "👇"))

clean = "사진 예쁘게 찍을수록\n가게 계정은 더 안 커져요.\n\n사장님들은 뭐부터 올리세요?"
assert status(channel="threads", body=clean)["status"] == "PASS", status(channel="threads", body=clean)

r = status(channel="instagram", body="안녕하세요! 오늘은 AI 활용법을 소개할게요")
assert r["status"] == "FIX" and "greeting_open" in rules(r)

r = status(channel="instagram", body="우리 서비스 무료 특강 신청하세요!\n내용")
assert "sales_open" in rules(r)
# 판매 문구가 첫 줄이 아니면 sales_open은 걸리지 않는다
assert "sales_open" not in rules(status(channel="instagram", body="정부지원금 총정리 2026판\n신청하세요"))

assert status(channel="threads", body="리포스트하고 댓글에 이메일 남기면 전자책 드려요")["status"] == "BLOCK"
assert "engagement_bait" in rules(status(channel="threads", body="리포스트 + 팔로우 하면 드려요"))
assert "guaranteed_income" in rules(status(channel="x", body="자동수익 만드는 법"))
assert "placeholder_left" in rules(status(channel="youtube", title="월매출 [수치 필요] 카페", body="설명"))
assert "angle_bracket" in rules(status(channel="youtube", title="A <B>", body="설명"))
assert "ai_glyph" in rules(status(channel="x", body="결론 — 이렇게 하세요"))

tags = " ".join("#t%d" % i for i in range(6))
assert "too_many_hashtags" in rules(status(channel="instagram", body="본문 " + tags))
assert "threads_one_tag" in rules(status(channel="threads", body="본문 #a #b"))

# 광고 표기
assert "no_disclosure" in rules(status(channel="instagram", body="이 제품 좋아요", is_ad=True))
assert status(channel="instagram", body="#광고 이 제품을 3주 써 봤어요", is_ad=True)["status"] == "PASS"
r = run({"brief": {"affiliate": True}, "posts": [{"id": "a", "channel": "x", "body": "링크 남겨요"}]})
assert "no_disclosure" in rules(r)

# '이것'은 판단 항목이라 상태를 바꾸지 않는다
r = status(channel="youtube", title="눈 뜨면 제일 먼저 '이것'부터 하세요", body="설명")
assert r["status"] == "PASS" and "this_hidden" in rules(r)

# 캐러셀 장도 검사한다
r = status(channel="instagram", body="캡션", slides=[{"title": "1", "body": "지금 바로 놓치지 마세요"}])
assert "ai_words_ko" in rules(r)

# 교차 게시: 다른 채널에 같은 본문
same = "월요일마다 엑셀 파일을 하나씩 열어서 붙여 넣던 분들께 드리는 정리 방법 세 단계입니다"
r = run({"posts": [{"id": "a", "channel": "threads", "body": same}, {"id": "b", "channel": "instagram", "body": same}]})
assert "cross_post" in rules(r)

# CTA도 검사한다
assert "sales_open" in rules(status(channel="youtube", title="제목", body="설명", cta="지금 바로 구매하세요"))

print("ok")
