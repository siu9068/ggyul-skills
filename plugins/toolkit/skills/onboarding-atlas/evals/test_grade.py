"""Stayhub 채점 회귀 테스트: python3 evals/test_grade.py"""
import json, os
import grade

HERE = os.path.dirname(os.path.abspath(__file__))
routes = json.load(open(os.path.join(HERE, "keys", "stayhub.json")))["endpoints"]
assert len(routes) == 21
items = [dict(zip(("method", "path"), r.split())) for r in routes]


def mismatches(rows):
    # 조사 목록과 다른 섹션에 남은 경로는 API 목록으로 인정하지 않는다.
    data = {"api": {"items": rows}, "coverage": {"found": {"endpoints": routes}}}
    dom = f'<script id="atlas-data" type="application/json">{json.dumps(data)}</script>' + " ".join(routes)
    return grade.endpoint_errors(dom, routes)


assert not mismatches(items)
remove = {"GET /api/listings", "POST /api/listings", "GET /api/listings/:id", "POST /api/reservations"}
errors = mismatches([i for r, i in zip(routes, items) if r not in remove])
assert all(r in str(errors) for r in remove)
assert mismatches(items + [items[0]])
assert mismatches([dict(items[0], method="DELETE")] + items[1:])
assert not grade.endpoint_errors("<p>GET /people</p>", ["GET /people"])
assert grade.endpoint_errors("<p>GET /people/:id</p>", ["GET /people"])


def lengths(dom):
    return sorted(grade.block_lengths(dom))


wall = "가" * 321
folded = f"<details><summary>결과</summary><div>{wall}</div></details>"
assert lengths(f"<p>실행{folded} 끝</p>") == [2, 4]
assert lengths(f"<details><summary>작업</summary><p>{wall}</p></details>") == [2]
assert lengths(f"<details><summary>작업</summary><details open><summary>{wall}</summary></details></details>") == [2]
assert lengths(f'<details open=""><summary>작업</summary>{folded}<p>{wall}</p></details>') == [2, 2, 321]
assert lengths(f"<section hidden><p>{wall}</p></section>") == [321]
assert lengths("<ul><li>상위<ul><li>하위</li></ul></li></ul>") == [2, 2]
assert lengths("<td> A   &amp; <b>B</b> </td>") == [5]
assert "hidden-value" not in grade.text_of('<script type="application/json">"hidden-value"</script>')
print("grade ok")
