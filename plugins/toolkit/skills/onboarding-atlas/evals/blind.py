"""Prepare an unlabelled draft. Give the reviewer ONLY that file and the fixture repo."""
from pathlib import Path
import sys

MUTATIONS = [
    ("우선순위 숫자가 작을수록 먼저 적용", "우선순위 숫자가 클수록 먼저 적용"),
    ("587번 포트", "465번 포트"),
    ("예외 메시지 앞 500자까지", "예외 메시지 앞 200자까지"),
    ("음수면 출금 D, 그 외는 입금 쪽 C로 기록하므로 0도 C", "0 이하면 출금 D, 양수면 입금 C로 기록하므로 0도 D"),
    ("100원, 120원, 없음", "100원, 120원, !! over"),
    ("--priority 기본 100", "--priority 기본 10"),
]


def inject(text):
    for before, after in MUTATIONS:
        assert text.count(before) == 1, before
        text = text.replace(before, after)
    return text


if __name__ == "__main__":
    draft = Path(__file__).with_name("ledger-cli.md").read_text(encoding="utf-8")
    with Path(sys.argv[1]).open("x", encoding="utf-8") as out:
        out.write(inject(draft))
