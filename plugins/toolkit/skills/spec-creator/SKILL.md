---
name: spec-creator
description: An interview that closes every gap in an idea, then writes it up as a spec in Korean and splits it into tasks.
disable-model-invocation: true
---

Every heading in the template below is a **slot**. A slot is filled when you could write it without guessing. Interview the user until no slot is left guessed-at, write the spec, then split it into tasks.

Answer in whatever language the user writes in. The spec itself is written in Korean.

## 1. The interview

Before the first round, go and look: the repo, the docs, whatever the user has already written. Anything you can find is a slot you don't get to ask about.

Hold the slots as a checklist, so on every turn you know which are filled, which are open, and which are blocked behind an open one. Ask every open slot you can ask **now** in one round; a question that only makes sense once another slot is settled belongs to a later round. Number them and give your recommended answer to each:

```
❓ **Q1** - **<slot>**: <question, with the real options where there is a choice>

➡️ <your recommendation, and the reason for it>

---

❓ **Q2** - **<slot>**: ...
```

Then stop and wait. Each answer fills slots and unblocks the ones behind them; recompute the open set and ask the next round.

Finding **facts** is your job, never the user's: read the code, read the docs, dispatch a subagent. Ask the user only for **decisions**. A running lookup blocks only the slots downstream of it, so ask the rest of the round now.

Two habits keep the document honest:

- A slot the user genuinely cannot settle yet becomes an entry under `열린 질문`, carrying who can answer it and what it blocks. Filling it with a plausible guess is the failure this skill exists to prevent.
- A slot you filled by inference rather than by an answer gets read back in the next round as a claim to confirm.

Count rounds, not questions: a dozen questions in one round is ordinary, and three or four rounds is a normal session. What matters is the direction of travel, since each round should leave fewer slots open than it found. When two rounds running end with more open than they started with, the subject is too big to spec in one pass. Say that instead of opening another round, name the slice you would spec first, and let the user choose between splitting the subject and carrying on.

The interview is done when every slot is either answered or written down as an open question. Say so, and let the user confirm before you write.

## 2. Writing the spec

Ask where to save it, defaulting to `docs/specs/<slug>.md`. Write it in Korean, using the user's own words for the product's nouns: the terms they used in the interview are the terms the document uses.

<spec-template>

# <이름> 스펙

## 배경
지금 무슨 일이 벌어지고 있고, 왜 지금 하는가.

## 문제
누가, 어떤 상황에서, 무엇 때문에 막히는가. 해결책 말고 문제만.

## 목표
성공했을 때 무엇이 달라지는가. 목표마다 판정 가능한 지표를 붙인다.

## 비목표
이번에 하지 않기로 한 것과, 뺀 이유 한 줄.

## 사용자와 시나리오
사용자 유형별로 지금의 흐름과 바뀐 뒤의 흐름.

## 요구사항
`R1`, `R2` 로 번호를 매긴 목록. 기능 요구사항과 비기능 요구사항(성능, 보안, 접근성, 운영)을 나눠 쓰고, 각 항목은 만든 뒤에 충족 여부를 확인할 수 있게 쓴다. 번호는 아래 작업 표가 되짚는 주소이므로 한번 매기면 바꾸지 않는다.

## 주요 결정과 근거
인터뷰에서 갈렸던 선택지, 무엇을 왜 골랐는지, 그리고 탈락한 쪽.

## 리스크
틀어질 수 있는 지점과, 틀어졌다는 걸 알아차릴 방법.

## 열린 질문
아직 못 정한 것. 항목마다 누가 답해야 하는지와 무엇이 막혀 있는지.

</spec-template>

A section with nothing honest to put in it gets deleted, not padded.

## 3. Splitting into tasks

Now append a `## 작업` section to the same document. Each task is a **tracer bullet**: a slice thin enough to land on its own, thick enough that when it lands something is observably different. A task that only adds a layer nothing uses yet is half a task, so merge it into the task that uses it.

| # | 작업 | 충족 요구사항 | 선행 | 완료 판정 |
| --- | --- | --- | --- | --- |
| T1 | 한 줄로, 무엇을 만드는지 | R1, R3 | 없음 | 만든 뒤 무엇을 확인하면 되는지 |

The columns are what make the split checkable, so hold each to its job:

- **충족 요구사항** is the trace back to the numbered requirements. Walk it both ways before you hand the document over: a requirement no task claims is work you forgot, and a task claiming no requirement is scope nobody agreed to. Say which you found, and fix it rather than quietly adding a requirement to cover the task.
- **선행** names the task that has to land first, and stays empty where nothing genuinely blocks. Ordering you merely prefer is not a blocking edge; inventing one serialises work that could run in parallel.
- **완료 판정** is checkable by someone who was not in the interview.

Then say what can run at once, because the table shows what blocks what and not what is free to happen together. Under the same `## 작업` section:

- **`웨이브`**: group the tasks into waves, where a wave is every task whose blockers all landed in an earlier one. Everything inside a wave can run at the same time.

  ```
  - 1차: T1
  - 2차: T2
  - 3차: T3, T4, T5
  ```

- **`순차인 이유`**: one line per blocking edge on what breaks if the later task starts early (`T2 ← T1: 임계치 값이 저장돼 있어야 초과를 판정할 대상이 생긴다`). This is where an invented dependency gets caught: if you cannot name what breaks, the edge is a preference rather than a blocker, so drop it from `선행` and let the two run together.
- **`동시 작업 시 충돌`**: two tasks in the same wave can still be unsafe together when they change the same module or migration. Name those pairs and say the order does not matter, only the overlap does. Nothing else in the document warns about this, since `선행` is about logical order and this is about shared ground.

A chain of waves that each hold one task means the work is fully serialized. That is sometimes true, and more often a `선행` column built on preference, so walk the `순차인 이유` lines again before handing it over.

If splitting turns up something the spec cannot answer, that is another interview round, not a guess.

Hand the finished document back and stop there. Building the tasks is a separate decision, and the user's.
