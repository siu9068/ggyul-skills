---
name: onboarding-atlas
description: >-
  코드베이스 전체를 처음 맡은 개발자를 위해 근거를 검토한 Markdown 원본과 오프라인에서 열리는 대화형 HTML 온보딩 문서 한 장을 만든다. 프로젝트 구조, 업무 분기, 권한, 화면과 CLI, 상태 전이, 시퀀스, ERD, 클래스 관계, API, 코드 지도, 실행법을 함께 정리할 때 사용한다. 예를 들어 "신입용으로 이 레포 전체를 그림 위주로 설명해 줘", "프로젝트 온보딩 문서 HTML로", "explain this repository to a new hire". 단일 개념 설명, 다이어그램 한 개, 슬라이드 제작은 제외한다.
---

# onboarding-atlas

기본 대상은 현재 저장소, 본문은 요청자의 언어다. 서로 무관한 제품이 여럿이고 범위가 모호할 때만 대상을 확인한다. 기본 결과는 기존 `docs/` 또는 저장소 루트의 `onboarding.md`, `onboarding.html`이다. 사용자가 지정한 경로가 있으면 그 경로를 따른다.

Python 3.9 이상과 표준 라이브러리를 쓴다. 아래에서 `SKILL`은 이 디렉터리의 절대 경로다. 저장소 루트에서 시작하고, 작업 중인 파일은 저장소 밖에 둔다.

```bash
REPO="$(pwd)"
WORK="$(mktemp -d)"
ATLAS="$SKILL/scripts/atlas.py"
```

## 1단계. 코드에서 Markdown 확정

1. 코드 선언을 먼저 수집한다. 큰 저장소에서는 필요한 행만 읽고 식별자와 경로는 Python으로 복사한다.

```bash
python3 "$ATLAS" survey --repo "$REPO" --out "$WORK/inventory.md"
```

[조사 방법](references/survey.md)을 따라 자동 수집 범위 밖의 동적 등록, 다른 프레임워크와 배치 작업을 확인한다. 실행 진입점부터 실제 호출, 분기, 저장, 반환까지 추적한다. `draft.md`의 `coverage`에 조사 방법과 여섯 종류의 식별자를 기록한다. 수집된 상태 필드는 조사 후보이며 전이의 근거는 쓰기 경로에서 찾는다.
2. [Markdown 규격](references/schema.md)에 따라 `$WORK/draft.md`에 근거와 설명을 쓴다. 필요한 항목만 [CLI 예시](evals/ledger-cli.md)에서 찾아본다. LLM은 코드 해석, 요약, 사실 판단을 맡는다. JSON 중간 파일, HTML, CSS, SVG, 배치 지시, 템플릿 복사는 금지한다.
3. 동작을 결정하는 줄을 `파일:행`으로 인용한다. 자동 조사표, 검토표, 생성된 Atlas는 근거로 쓰지 않는다. 주석과 도움말은 구현과 대조한다. 실제로 실행한 명령만 결과와 함께 적고 비밀값은 쓰지 않는다. 확인되지 않은 주장은 삭제한다. 잘못된 행은 `omit` 열에 이유를 적어 제외한다. 조사한 식별자를 빼면 `coverage.omitted`에 그 식별자와 사유도 남긴다. 알 수 없는 동작을 추측하거나 예시 설정을 운영 사실로 소개하지 않는다.
4. 다음 명령은 코드를 다시 조사해 구문, 스키마, 선언 위치, 누락, 참조와 흐름도 폭을 검사한다. 수집기와 본문이 다르면 실제 코드에서 원인을 찾는다. 오류를 해결할 때까지 확정하지 않는다. 경고는 실제 근거로 판단한다.

```bash
python3 "$ATLAS" check "$WORK/draft.md" --repo "$REPO" --out "$WORK/review.md"
```

5. [독립 검토](references/audit.md)를 수행한다. 검토자는 초안과 코드에서 각 섹션의 모든 주장을 대조한 뒤 `review.md`에 판정, 검토자, 확인 내용을 기록한다. 수정 후 같은 검토표 경로로 `check`를 다시 실행한다. `REVIEW`에 나온 섹션과 그 영향을 재검토한다. `REVIEW none`은 검토표에 남은 항목이 없다는 뜻이다. 독립 검토가 불가능하면 미검토 Markdown 초안과 남은 검증을 보고한다. 통과를 자동으로 채우지 않는다.
6. 전체 검토를 마친 후 확정본을 만든다. 확정본은 제외 행을 담지 않으며 코드와 본문의 해시를 첫 줄에 기록한다.

```bash
python3 "$ATLAS" confirm "$WORK/draft.md" --repo "$REPO" --review "$WORK/review.md" --out "$WORK/onboarding.md"
```

## 2단계. 확정본을 고정 템플릿에 매핑

```bash
python3 "$ATLAS" render "$WORK/onboarding.md" --repo "$REPO" --out "$WORK/onboarding.html"
```

Python이 확정 상태를 확인하고 도형 배치, 데이터 이스케이프, 리소스 삽입을 처리한다. `assets/atlas.html`은 공통 셸, `assets/templates/atlas.css`는 고정 스타일, 같은 디렉터리의 JS는 문서 유형별 렌더러다. 생성 때 템플릿을 읽거나 수정하지 않는다. 내용이나 코드가 바뀌면 1단계로 돌아간다. 스타일 변경만 있으면 같은 확정본을 다시 렌더링할 수 있다.

실제 브라우저에서 `data-atlas="ok"`, 각 탭의 표와 연결선, 상세 근거, 퀴즈를 확인한다. ego-browser가 있으면 [화면 대조](evals/checklist.md)에 따라 `evals/browser.py`로 확정본과 실제 표시값을 비교한다. 원본의 수치와 조건이 화면에서도 같은지 확인한다. 가능하면 처음 읽는 사람에게 HTML만 주고 주요 흐름과 실패 조건을 설명하게 한다. 브라우저 검사를 생략했다면 명시한다.

성공한 산출물만 지정 경로에 반영한다. 실패하면 기존 결과를 보존한다. 경로, 조사 범위, 제외 사유, 실제 검토와 실행 결과, 미검증 범위를 보고한다. PDF와 커밋은 기본 작업에 포함하지 않는다.
