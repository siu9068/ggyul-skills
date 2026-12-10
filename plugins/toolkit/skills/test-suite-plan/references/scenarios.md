# Flows and scenarios

A scenario is one named actor doing one piece of work from start to finish, across however many
endpoints, screens or commands it takes. It is a test of the product, where the other levels are
tests of its parts.

## Finding the flows

Use every source below. Each finds flows the others miss.

1. Entry points in order of use. Start at what a new user does first (sign up, log in, the first
   screen) and follow what each result makes possible next. A resource has a life: created, read,
   changed, finished, removed. Follow it to the end.
2. State fields. Every `state` item is a flow: walk it from the initial state to each end state. Each
   transition the code refuses is a failure step.
3. Roles. For each pair of roles that touch the same data, write the handoff: one creates, the other
   approves, rejects or sees it. For each role, write what it is refused.
4. Things that start by themselves. A job or event that changes what a user sees belongs in the flow
   it interrupts: the hold that expires, the reminder that is sent.
5. Money, quotas and limits. A `rule` with a number that shapes a journey, such as a borrowing limit
   or a free shipping threshold, gets a scenario that reaches it. The exact values on each side of
   the number are unit or integration cases, not more scenarios.
6. Existing material. Read the README, specs, seed data and any E2E tests for journeys the code
   structure does not show.

Stop when every endpoint, screen and command that is not excluded appears in at least one
scenario's `covers`. The gate checks this. An entry point in no scenario is dead, a missed flow, or
truly on its own, in which case it carries `standalone` with the reason. Find out which.

## Writing a scenario

```json
{"id": "SC-03", "title": "회원이 책을 빌리고 연체 후 반납한다", "actor": "member",
 "steps": ["로그인한다", "재고가 있는 책을 빌린다", "반납 기한을 넘긴다", "연체료가 붙은 것을 본다", "반납한다"],
 "covers": ["FL-02", "EP-003", "EP-012", "EP-014", "ST-01", "RU-02"]}
```

- Steps are what the actor does and sees, in domain words. No URLs and no function names. `actor`
  is a role from the inventory, several when the scenario is a handoff, or plainly "user" in a tool
  with no roles.
- Steps describe the journey as it should go. The happy case walks every step, refusals the journey
  itself contains included. Its other cases each break the journey at one step.
- A scenario's `covers` lists everything the journey touches. Each of its cases lists in its own
  `covers` only what that case asserts, which is usually a subset.
- Each scenario gets a happy case and at least one case where it goes wrong partway: a step refused
  for permission, an input rejected, a state that does not allow the step, a second actor getting
  there first. Write those as separate cases on the same scenario, or as separate scenarios when the
  path diverges early.
- Use concrete values: a named member, a real looking title, the actual limit from the code.
- Keep scenarios independent. Each one creates the data it needs and does not rely on another
  having run.

A product with five entry points usually has three to six scenarios. One with a hundred has twenty or
more. If you have far fewer, go back through the six sources.
