# onboarding-atlas 검증

스킬 디렉터리에서 실행한다. 실제 브라우저 검증은 `ego-browser skill` 안내대로 전용 작업 공간을 열고 빈 p1을 준비한 뒤 `ATLAS_SPACE`에 그 숫자 ID를 지정한다. `test_build_layout.py`는 이 값이 없으면 브라우저 검사만 생략한다. `grade.py`에는 이 값이 필요하다. 작업이 끝나면 해당 공간을 종료한다.

```bash
for f in evals/test_*.py; do
  python3 -B "$f" || exit 1
done
```

## 현재 샘플 재현

```bash
D="$(mktemp -d)"
python3 evals/fixtures.py "$D"
R="$D/ledger-cli"
python3 scripts/atlas.py survey --repo "$R" --out "$D/inventory.md"
python3 scripts/atlas.py check evals/ledger-cli.md --repo "$R" --out "$D/review.md"
python3 scripts/atlas.py confirm evals/ledger-cli.md --repo "$R" --review evals/ledger-cli.review.md --out "$D/out/onboarding.md"
python3 scripts/atlas.py render "$D/out/onboarding.md" --repo "$R" --out "$D/out/onboarding.html"
python3 evals/browser.py "$D/out/onboarding.md" "$D/out/onboarding.html"
python3 evals/grade.py "$D/out/onboarding.html" evals/keys/ledger-cli.json
```

`ledger-cli.review.md`는 저장된 샘플의 독립 검토 기록이다. 재현 시 같은 소스와 본문에만 유효하다. 새 샘플에서는 `check`로 만든 검토표를 독립 검토자가 직접 작성한다. `test_pipeline.py`의 모의 승인은 거부 동작을 확인하는 단위 테스트에만 쓴다. `legacy/`는 이전 JSON 데이터와 감사 로직의 회귀 테스트 전용이다.

## 새 산출물의 합격 조건

- 코드에서 별도로 센 테이블, API, 화면, 역할, 상태 필드, 공통 처리를 조사표와 대조한다. 빠진 식별자와 설명되지 않은 제외가 없어야 한다.
- 각 섹션의 문장과 조건, 표, 분기, 권한, 퀴즈 및 실행 기록을 원본과 대조한다. 추정이나 실행하지 않은 명령의 성공 보고는 차단한다.
- 미확인 행과 틀린 행을 제외하고 그 값이 원본과 HTML의 내장 데이터에 남지 않는지 확인한다. 연결이 끊기면 확인한 근거로 고친 뒤 재검토한다.
- 검토 누락, 중복, 차단, 근거 파일 변경, 확정본 수정 시 게시를 거부하고 기존 파일을 보존하는지 확인한다.
- 동일 입력과 템플릿으로 재렌더링한 파일이 바이트 단위로 같은지 확인한다.
- 메뉴와 탭마다 연결선, 레이블, 표, 접힌 근거, 퀴즈를 브라우저에서 확인한다. 페이지 전체가 가로로 넘치는지 좁은 화면도 확인한다.
- 문서 길이는 같은 데이터, 같은 토크나이저로 계산한다. 실제 모델 사용량과 정적 파일 토큰 수는 구분한다.


## 화면 대조

`ATLAS_SPACE`를 설정한 뒤 `python3 evals/browser.py 확정본.md 산출물.html`을 실행한다. 숨겨진 JSON은 화면 검증의 정답으로 쓰지 않는다. 탭과 상세창을 열고 API 경로, 화면 경로, 테이블과 열 이름, 타입, PK와 FK를 Markdown과 대조한다. 업무 흐름, 상태도, 시퀀스 단계, 퀴즈는 개수를 대조한다. 연결선 경로가 비었거나 페이지 전체가 가로로 넘치면 실패한다. 도형의 가독성과 의미는 캡처와 원본을 함께 확인한다.

## 블라인드 검토

`python3 evals/blind.py "$D/candidate.md"`로 변경한 초안을 만든다. 원본 프로젝트와 candidate.md만 새 검토자에게 제공한다. 정답, 변경 개수, 생성기와 기존 검토표는 제공하지 않는다. 코드와 모순되는 주장을 행 번호, 원본 근거, 수정값으로 회수한다. 답변을 받은 뒤에만 `blind.py`의 변경 목록과 대조한다. 검출 수, 오탐, 실행 기록이 따로 필요한 주장을 구분한다. 변조본은 확정하거나 게시하지 않는다.
