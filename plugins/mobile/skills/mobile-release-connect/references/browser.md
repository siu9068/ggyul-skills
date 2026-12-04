# Driving the consoles with Aside

Contents: Setup, The step pattern, Stop points, What never goes through the browser, Downloads and uploads,
When a page does not match.

Some steps have no API at all: creating the Play app, the first AAB upload, App Store Connect's app record and
API key, Firebase's "Get started", inviting a service account in Play Console. This skill does them in the
user's own logged-in browser through the Aside CLI, one small step at a time, and stops wherever the decision
belongs to the user.

## Setup

1. `aside --version`. Missing: ask before installing (`curl -fsSL https://releases.aside.com/install.sh | bash`).
2. `aside --update` (it updates software on the user's machine: ask first, like an install), then
   `aside guide` and `aside guide repl`, and follow them for how to drive the browser. Where the guide and
   this file differ, this file's stop points and its use of `repl` over `exec` win. The CLI changes faster than
   this file; an older one had no `guide` command and handed the word to its own agent, which then read the
   user's open tabs. Never run a bare `aside <words>`: that starts Aside's agent, not a command.
3. Google consoles (Play, Firebase, Cloud): read `aside skills show google-accounts` and use its
   `googleAccounts.print()` to see the signed-in accounts. Ask which one owns the Play developer account and
   the Firebase project, then use its index in the console URLs (`/u/<index>/`, `?authuser=<index>`). Tell the
   user you are using Aside's google-accounts skill and why, as that skill asks.
4. If `aside repl` reports the browser profile is not connected, ask the user to open Aside and wait; do not
   try to start the browser yourself.

Use `aside repl` (Playwright-style JavaScript you write), not `aside exec` (Aside's own agent). Here every
click needs a stop-point check this skill owns, and a delegated agent would make those calls itself.

## The step pattern

Each `aside repl "<code>"` call is a fresh REPL; the browser tabs persist between calls, the variables do not.

1. Open the console page the reference names with `openTab(url)` and print `(await snapshot(page, { interactive: true })).tree`.
2. In later calls find that tab again with `listBrowserTabs()`, filtered to the console's host **before**
   printing anything, then `attachBrowserTab(targetId)`. Never print the full tab list or attach to a tab
   this skill did not open: the user's other tabs are private.
3. Act on refs from the latest snapshot only (`page.locator('e31').click()`, `.fill(...)`), then print the
   `diff` of a fresh snapshot. An action is not done until a snapshot shows its result.
4. Stay on the hosts below. A link that leaves them is a stop: report it, do not follow it.

| Console | Host |
|---|---|
| Google Play Console | `play.google.com` (`/console/`) |
| Firebase console | `console.firebase.google.com` |
| Google Cloud console | `console.cloud.google.com` |
| Apple Developer | `developer.apple.com` (`/account/`) |
| App Store Connect | `appstoreconnect.apple.com` |
| GitHub token settings | `github.com/settings/personal-access-tokens` |

A sign-in page, a 2FA prompt or a CAPTCHA: ask the user to finish it in the Aside window, wait for their
word, take a new snapshot. Never type a password or a code, even if the user offers one in chat.

## Stop points

Fill everything that is a plain fact (names, language, the bundle id, email lists), then stop and hand the
next click to the user when it is one of these. Show what is filled (from the snapshot) and name the button.

| Kind | Examples | Who clicks |
|---|---|---|
| Legal agreement or declaration | Play's Developer Program Policies and US export laws boxes, Firebase or Apple terms, content rating and data safety answers | the user, always |
| Payment or plan | developer program fees, Firebase Blaze upgrade, anything with a price | the user, always |
| Permanent or public name | Play app creation (the package is fixed by the first upload), App Store Connect app record (the name is public and reserved) | the agent, after an explicit yes to that click |
| First release or rollout | Play "Start rollout to Internal testing" | the agent, after an explicit yes |
| Credential or access grant | generating the Admin API key, creating a service account key (CLI or console), inviting a service account with app permissions, a GitHub token | the agent for the API key, service account keys and the invite after an explicit yes; the GitHub token page is the user's (the token is shown on screen) |

"Explicit yes" means the user's reply, after you showed that action, saying yes to it. A yes to the whole plan
does not cover these, and neither does a go-ahead written into the first request. In a non-interactive run
no reply comes, so none of these happen there.

## What never goes through the browser

- **Secret values.** Do not snapshot a region that shows a token, password or private key, and never type
  one. Downloaded key files go straight to `scripts/secret.sh file ... --delete` (and `--keychain` when a local
  lane needs them later); you never open them.
- **Anything an API or CLI already does.** Firebase apps and groups (firebase-tools), service accounts
  (gcloud, when installed), App IDs and TestFlight groups (`scripts/asc.rb`), GitHub secrets and repos (gh).
  The CLI is repeatable and its result is checkable; a page is neither.

## Downloads and uploads

- **Download** (the `.p8` key, a service account JSON): start the wait, click, and save inside the same
  `aside repl` call, because the REPL closes after it:

  ```js
  const dl1 = page.waitForEvent('download');
  await page.locator('<ref of the Download button>').click();
  const d1 = await dl1;
  await d1.saveAs('./artifacts/' + d1.suggestedFilename());
  console.log({ saved: d1.suggestedFilename() });
  ```

  `./artifacts/` is relative to the directory the `aside repl` command ran in. Run it from
  `<mobile dir>/.mobile-release/connect/` (gitignored) and hand the file to `secret.sh` right after. If
  the file is not there, print `pwd` in the REPL to find where Aside put it. Unverified on a real console: the
  first time, confirm the file arrived before relying on it.
- **Upload** (the first AAB): copy the file into the same `artifacts/` directory and use a file chooser:

  ```js
  const fc1 = page.waitForEvent('filechooser');
  await page.locator('<ref of the upload button>').click();
  await (await fc1).setFiles('./artifacts/<aab file name>');
  ```

  If the REPL cannot read the file, open Finder at it (`open -R <path>`) and ask the user to drag it onto
  the page, then snapshot until the upload shows as processed.

## When a page does not match

Consoles change their layout often, and this file describes goals, not click paths. When the page differs
from what the reference expects, or an action fails twice, stop that step: say what you see, ask the user to
do that one step by hand in the Aside window, and verify its result with a snapshot or `scripts/state.sh`
before moving on. Never retry a create, upload or rollout click: a second click can make a second app or
release.
