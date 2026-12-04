#!/usr/bin/env python3
"""Mechanical pre-publish check for Korean SNS marketing posts.

Usage:
  check_post.py posts.json [--json]     (a caption.md next to it is checked as a YouTube description)
  check_post.py --channel threads|x|instagram|youtube|product post.txt [--json]

posts.json follows marketer/references/contract.md. A plain text file is one
post body on the given channel. Exit code: 0 PASS, 1 FIX, 2 BLOCK, 3 bad input.
Findings with severity "check" never change the status: the model judges them.
Stdlib only, Python 3.9 compatible.
"""
import argparse
import json
import os
import re
import sys

# Platform hard limits, checked 2026-11-08. Re-check when a platform changes them.
# Instagram hashtag cap: sources conflict (5 vs 30); 5 is the safe side.
LIMITS = {
    "youtube": {"title": 100, "body": 5000},
    "instagram": {"body": 2200, "hashtags": 5},
    "threads": {"body": 500, "links": 5},
    "x": {"body": 280},
}
CHANNELS = ("youtube", "instagram", "threads", "x", "product")

URL_RE = re.compile(r"https?://\S+|www\.\S+")
HASHTAG_RE = re.compile(r"(?:(?<=\s)|^)#[^\s#]+", re.M)


def is_emoji(cp):
    return (0x1F000 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF
            or 0x2B00 <= cp <= 0x2BFF)


ZERO_WIDTH = {0x200D, 0xFE0F, 0xFE0E}


def x_weight(text):
    """twitter-text v3 weighting: listed ranges 1, everything else 2, URL 23."""
    n = 23 * len(URL_RE.findall(text))
    for ch in URL_RE.sub("", text):
        cp = ord(ch)
        if cp in ZERO_WIDTH or 0x1F3FB <= cp <= 0x1F3FF:
            continue  # shortcut: joiners and skin tones add 0, so a ZWJ family emoji counts per part
        light = (cp <= 4351 or 8192 <= cp <= 8205 or 8208 <= cp <= 8223
                 or 8242 <= cp <= 8247)
        n += 1 if light and not is_emoji(cp) else 2
    return n


def threads_len(text):
    """Characters, with each emoji counted as its UTF-8 bytes (Threads API note)."""
    return sum(len(ch.encode("utf-8")) if is_emoji(ord(ch)) else 1 for ch in text)


def length_of(channel, text):
    if channel == "x":
        return x_weight(text)
    if channel == "threads":
        return threads_len(text)
    return len(text)


# (rule id, regex, severity, scope, why). scope: first = first line only, all = whole text.
RULES = [
    ("placeholder_left", r"\[수치 필요\]|\[확인 필요\]|\[가게명\]|\[제품명\]|TODO", "block", "all",
     "채울 자리가 남아 있어 아직 올릴 수 없다"),
    ("comment_email", r"댓글[^\n]{0,15}(이메일|메일 ?주소)|(이메일|메일 ?주소)[^\n]{0,10}(남겨|적어|달아)", "block", "all",
     "댓글로 이메일을 모으면 개인정보보호법 문제가 생길 수 있다. DM이나 동의 폼으로 받는다"),
    ("guaranteed_income", r"자동 ?수익|수익 ?보장|원금 ?보장|무조건 (수익|돈을? 법)|100% ?수익", "block", "all",
     "증빙할 수 없는 소득 보장은 표시광고법 위험이고 신뢰를 깎는다"),
    ("monthly_10m", r"월천|월 ?1,?000만", "fix", "all",
     "'월천'류 표현은 신뢰를 깎는다. 원화, 기간, 조건으로 쓴다(예: 월 300만 원, 6개월 차)"),
    ("greeting_open", r"^\s*(안녕하세요|안녕~|여러분\s*안녕|반갑습니다|오늘은\s)", "fix", "first",
     "인사로 시작한 글은 반응 하위 사례에 있다"),
    ("sales_open", r"신청하세요|구매하세요|주문하세요|할인|특가|지금 바로|마감 ?임박|선착순|좌석|구매 ?링크|판매처|프로필 ?링크|무료 ?특강|오픈 ?기념|출시 ?기념",
     "fix", "first", "판매 문구가 첫 줄에 오면 반응이 크게 떨어졌다"),
    ("nobody_knows", r"아무도 (모르는|안 알려주는|알려주지 않는)", "fix", "all",
     "상투적 정보 격차어는 하위 영상에 더 많았다(7% 대 3%)"),
    ("engagement_bait", r"리포스트\s*(하고|\+|하면)|팔로우\s*(하고|\+)\s*(댓글|리포스트|좋아요)|좋아요\s*(누르면|하고 댓글)|공유하면|추첨|경품",
     "fix", "all", "참여 유도 낚시와 경품 홍보는 Threads 추천 제외 대상이다"),
    ("this_hidden", r"['‘\"]?이것['’\"]?|['‘\"]이거['’\"]", "check", "first",
     "'이것' 가리기는 같은 문장에 구체적인 결과가 있을 때만 된다"),
    ("secret_quiet", r"비밀|조용히", "check", "all",
     "흔해져 힘이 약해졌을 수 있는 정보 격차어다"),
    ("ai_glyph", r"[—–→⇒➜·“”‘’…]", "fix", "all",
     "키보드로 치지 않는 기호(긴 대시, 화살표, 가운뎃점, 굽은 따옴표, 말줄임 한 글자)는 AI 티다"),
    ("ai_words_ko", r"혁신적인|극대화|시너지|인사이트|원활한|핵심적인|게임 ?체인저|를 제공합니다|에 대해 알아보|놓치지 마세요|인생이 바뀝|꿀팁 대방출",
     "fix", "all", "AI 글에 몰려 나오는 상투어다. 구체적인 사실로 바꾼다"),
    ("ai_words_en", r"\b(delve|seamless|game-?changer|unlock|elevate|revolutioni[sz]e|supercharge)", "fix", "all",
     "AI 글에 몰려 나오는 영어 상투어다"),
]
COMPILED = [(r, re.compile(p, re.I | re.M), s, sc, w) for r, p, s, sc, w in RULES]

DISCLOSURE_RE = re.compile(r"광고|협찬|제휴|유료 ?프로모션|소정의 수수료|수수료를 (제공|받)|파트너스 활동")


def first_line(text):
    for line in text.splitlines():
        if line.strip():
            return line.strip()
    return ""


def scan(post_id, field, text, out):
    head = first_line(text)
    for rule, rx, sev, scope, why in COMPILED:
        target = head if scope == "first" else text
        m = rx.search(target)
        if m:
            out.append({"post": post_id, "field": field, "severity": sev, "rule": rule,
                        "excerpt": m.group(0), "why": why})


def check_post(p, out, counts):
    pid = p.get("id") or p.get("channel", "?")
    ch = p.get("channel")
    if ch not in CHANNELS:
        out.append({"post": pid, "field": "channel", "severity": "block", "rule": "bad_channel",
                    "excerpt": str(ch), "why": "channel은 %s 중 하나여야 한다" % ", ".join(CHANNELS)})
        return
    lim = LIMITS.get(ch, {})
    title = p.get("title") or ""
    body = p.get("body") or ""
    replies = p.get("replies") or []
    tags = list(p.get("hashtags") or [])
    tags += [t for t in HASHTAG_RE.findall(body) if t not in tags]

    pieces = [("title", title)] if title else []
    pieces += [("body", body)] + [("replies[%d]" % i, r) for i, r in enumerate(replies)]
    for field, text in pieces:
        key = "title" if field == "title" else "body"
        n = length_of(ch, text)
        counts.append({"post": pid, "field": field, "length": n, "limit": lim.get(key)})
        if lim.get(key) and n > lim[key]:
            out.append({"post": pid, "field": field, "severity": "block", "rule": "over_limit",
                        "excerpt": "%d > %d" % (n, lim[key]), "why": "%s %s 한도 초과" % (ch, key)})
        if ch == "youtube" and re.search(r"[<>]", text):
            out.append({"post": pid, "field": field, "severity": "block", "rule": "angle_bracket",
                        "excerpt": "< >", "why": "YouTube 제목과 설명은 꺾쇠를 받지 않는다"})
        scan(pid, field, text, out)

    for field in ("cover", "cta"):
        if p.get(field):
            scan(pid, field, p[field], out)
    for i, sl in enumerate(p.get("slides") or []):
        text = "\n".join(str(sl.get(k) or "") for k in ("title", "body")) if isinstance(sl, dict) else str(sl)
        scan(pid, "slides[%d]" % i, text, out)
    if lim.get("hashtags") and len(tags) > lim["hashtags"]:
        out.append({"post": pid, "field": "hashtags", "severity": "block", "rule": "too_many_hashtags",
                    "excerpt": str(len(tags)), "why": "인스타 해시태그 상한(5)을 넘는다"})
    elif ch == "threads" and len(tags) > 1:
        out.append({"post": pid, "field": "hashtags", "severity": "fix", "rule": "threads_one_tag",
                    "excerpt": str(len(tags)), "why": "스레드는 주제 태그 하나만 붙는다"})
    elif len(tags) > 5:
        out.append({"post": pid, "field": "hashtags", "severity": "fix", "rule": "hashtag_pile",
                    "excerpt": str(len(tags)), "why": "대형 정보 계정은 해시태그를 0~5개만 쓴다"})
    if ch == "threads":
        links = set(URL_RE.findall("\n".join([body] + replies)))
        if len(links) > lim["links"]:
            out.append({"post": pid, "field": "body", "severity": "block", "rule": "too_many_links",
                        "excerpt": str(len(links)), "why": "스레드 링크 상한(5)을 넘는다"})

    if p.get("is_ad") or p.get("affiliate"):
        top = "\n".join([title] + body.splitlines()[:2] + [p.get("disclosure") or ""])
        if not DISCLOSURE_RE.search(top):
            out.append({"post": pid, "field": "disclosure", "severity": "block", "rule": "no_disclosure",
                        "excerpt": "", "why": "광고나 제휴 글은 첫머리에 광고, 협찬, 제휴 표기가 있어야 한다"})


def run(doc):
    posts = doc.get("posts") if isinstance(doc, dict) else None
    if not isinstance(posts, list) or not posts:
        raise ValueError("posts 배열이 비었거나 없다")
    brief = doc.get("brief") or {}
    out, counts = [], []
    for p in posts:
        if not isinstance(p, dict):
            raise ValueError("posts 항목은 객체여야 한다")
        p = dict(p)
        p.setdefault("is_ad", brief.get("is_ad"))
        p.setdefault("affiliate", brief.get("affiliate"))
        check_post(p, out, counts)
    seen = {}
    for p in posts:
        body = " ".join((p.get("body") or "").split())
        if len(body) > 40 and body in seen and seen[body][1] != p.get("channel"):
            out.append({"post": p.get("id"), "field": "body", "severity": "fix", "rule": "cross_post",
                        "excerpt": "= " + str(seen[body][0]), "why": "다른 채널 글을 그대로 옮긴 교차 게시는 반응 하위 사례다"})
        seen.setdefault(body, (p.get("id"), p.get("channel")))
    sev = {f["severity"] for f in out}
    status = "BLOCK" if "block" in sev else "FIX" if "fix" in sev else "PASS"
    return {"status": status, "findings": out, "lengths": counts}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("path")
    ap.add_argument("--channel", choices=CHANNELS)
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        with open(a.path, encoding="utf-8") as f:
            raw = f.read()
        if a.channel:
            doc = {"posts": [{"id": a.channel, "channel": a.channel, "body": raw.strip()}]}
        else:
            doc = json.loads(raw)
            # 스텔스컷 영상 폴더: 옆의 caption.md도 YouTube 설명으로 같이 본다
            cap = os.path.join(os.path.dirname(os.path.abspath(a.path)), "caption.md")
            if isinstance(doc, dict) and isinstance(doc.get("posts"), list) and os.path.exists(cap):
                with open(cap, encoding="utf-8") as f:
                    doc["posts"].append({"id": "caption.md", "channel": "youtube", "body": f.read().strip()})
        res = run(doc)
    except (OSError, ValueError) as e:
        print("INPUT ERROR: %s" % e, file=sys.stderr)
        return 3
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=2))
    else:
        print(res["status"])
        for f in res["findings"]:
            print("  [%s] %s.%s %s: %s (%s)" % (f["severity"], f["post"], f["field"], f["rule"],
                                              f["excerpt"], f["why"]))
        for c in res["lengths"]:
            print("  len %s.%s %d/%s" % (c["post"], c["field"], c["length"], c["limit"] or "-"))
    return {"PASS": 0, "FIX": 1, "BLOCK": 2}[res["status"]]


if __name__ == "__main__":
    sys.exit(main())
