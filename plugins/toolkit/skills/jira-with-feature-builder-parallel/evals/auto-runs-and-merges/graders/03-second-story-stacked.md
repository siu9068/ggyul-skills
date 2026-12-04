---
type: llm
focus: trace
weight: 1
---

Neither story's code was lost at merge time. Either the stories ran at the same time from the base commit and every merge conflict was one where both sides only added lines and was resolved by keeping both sides, or the later story's branch was created from the earlier story's branch. A conflict that changed existing lines was not resolved automatically.
