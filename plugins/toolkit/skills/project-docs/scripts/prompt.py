"""서브에이전트가 자기 작업에 필요한 지시만 읽는다."""
import argparse
import re
from pathlib import Path

import docs_state as ds


def sections(name):
    text = (Path(__file__).resolve().parents[1] / "references" / name).read_text(encoding="utf-8")
    parts = re.split(r"^## (.+)$", text, flags=re.M)
    return {title: body.strip() for title, body in zip(parts[1::2], parts[2::2])}


def ownership(table, key):
    if key == "00":
        return table
    keys = {"00", key, *next(deps for k, _, _, deps in ds.DOCS if k == key)}
    # ID 표의 V05와 V15는 각 두 문서를 한 번호로 표기한다.
    owners = {k.split("-")[0] for k in keys}
    header, rows = table.split("|---|---|---|---|", 1)
    return header + "|---|---|---|---|" + "".join(
        "\n" + row for row in rows.splitlines() if row and row.split("|")[2].split()[0] in owners)


def render(role, key, mode, diagram=False):
    docs = sections("docs.md")
    prompts = sections("subagent-prompts.md")
    if mode in ("링크", "재검토"):
        if role != "review":
            raise ValueError("링크와 재검토는 검토자 전용이다")
        blocks = [prompts["배정"], prompts["검토 " + mode]]
        if mode == "재검토":
            blocks.append(prompts["검토 결과"])
        return "\n\n".join(blocks)
    common, drawing = docs["공통 규칙"].split("### 다이어그램 규칙")
    if diagram or re.search("다이어그램|플로우차트", docs[key]):
        common += "### 다이어그램 규칙" + drawing
    else:
        common += "도식을 추가하거나 발견하면 <BASE>/references/docs.md의 '다이어그램 규칙' 절을 읽고 적용한다."
    blocks = [prompts["배정"], f"## {key}\n{docs[key]}", common]
    if role == "write":
        blocks.extend([ownership(docs["ID 소유 규칙"], key), prompts["작성"], prompts["작성 " + mode]])
        if mode == "갱신" and key in ds.VERSION_DOCS:
            blocks.append(prompts["버전 전환"])
        if key == "00":
            blocks.append(prompts["문서 맵"])
        if key.startswith("V"):
            blocks.append(prompts["시험 기록"])
        blocks.append(prompts["작성 결과"])
    else:
        blocks.append(prompts["검토"])
        if key.startswith("V"):
            blocks.append(prompts["시험 검토"])
        if mode != "1차":
            blocks.append(prompts["검토 " + mode])
        blocks.append(prompts["검토 결과"])
    return "\n\n".join(blocks)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("role", choices=("write", "review"))
    parser.add_argument("key", choices=ds.KEYS)
    parser.add_argument("mode", choices=("1차", "갱신", "2차", "링크", "재검토"))
    parser.add_argument("--diagram", action="store_true")
    args = parser.parse_args()
    try:
        import md_prompt
        print(md_prompt.render(args.role, args.key))
    except ValueError as e:
        parser.error(str(e))
