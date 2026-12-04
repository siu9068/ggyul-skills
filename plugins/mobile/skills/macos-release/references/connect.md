# Phase 4: connecting the accounts

RELEASE.md's one-time setup, done with the user. Same rules as `mobile:mobile-release-connect`, whose
scripts this phase calls from the sibling skill directory (`<this skill>/../mobile-release-connect/scripts/`,
the same relative path that skill uses to reach mobile-release, so it works installed as a plugin):

- **No secret value reaches the conversation.** Every key file and generated password goes through
  `secret.sh`, which moves it between the file, the login Keychain and GitHub without printing it. A secret
  only the user knows (the GitHub token, an existing match password) they enter with `secret.sh ask NAME` in
  their own terminal. If `secret.sh` hangs, the Keychain is locked: ask the user to unlock it, and never
  inspect the hung process.
- **Outward actions need a yes given after the plan.** Show the plan (every step below that is not done,
  its method, whether it is outward), end the turn, and act on the reply. A go-ahead written into the
  request covers local steps only.
- **Stop points need their own yes when they come up:** the App Store Connect app name (permanent), the
  Developer ID certificate (the Account Holder's), any agreement. Agreements and payments are always the
  user's click.
- **One step, then check** by a listing before the next. A failed create is never retried blindly.

`secret.sh` names its Keychain items `mobile-release/<repo>/<NAME>`. A repo where mobile-release-connect
already ran therefore has `ASC_KEY_ID`, `ASC_ISSUER_ID`, `ASC_KEY_P8_BASE64` and `MATCH_PASSWORD` in the
Keychain and in GitHub: reuse them. One team key serves both pipelines, and both workflows read the same
`MATCH_PASSWORD` secret, so the Mac app uses the iOS app's match repo.

Run from the mac dir. `S=<this skill>/../mobile-release-connect/scripts`.

## Steps

| # | Step | Method | Check |
|---|---|---|---|
| C0 | What exists | `bash $S/secret.sh has ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 MATCH_PASSWORD MATCH_GIT_BASIC_AUTHORIZATION`, `gh auth status`, `git remote get-url origin` (none: ask which repo, run with `GH_REPO=<owner>/<name>`) | the plan's input |
| C1 | Team ID | the user reads it from developer.apple.com > Membership (10 characters) | written to `CONFIG apple_team_id` |
| C2 | App Store Connect API key (Admin) | reuse when C0 says `keychain=yes github=yes`. Otherwise the user creates it in App Store Connect > Users and Access > Integrations > Team Keys and downloads the `.p8`; then `bash $S/secret.sh file <AuthKey.p8> ASC_KEY_P8_BASE64 --keychain --delete`, `bash $S/secret.sh plain ASC_KEY_ID <id> --keychain`, `bash $S/secret.sh plain ASC_ISSUER_ID <id> --keychain` | `secret.sh has` shows all three |
| C3 | App ID for macOS | `bash $S/secret.sh env ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 -- bundle exec ruby $S/asc.rb bundle-ids --platform=MAC_OS <id>` | prints `created` or `exists` |
| C4 | App Store Connect app record, platform macOS | browser only (the user's session via Aside, or the user): Apps > New App, macOS, bundle id `<id>`. Stop point: the name is permanent | `... asc.rb app <id>` prints `app <id> <name>` |
| C5 | match repo and password | the iOS one when it exists (`match_git_url` in mobile-release's Fastfile CONFIG). Otherwise `gh repo create <owner>/<slug>-certificates --private` (outward) and `bash $S/secret.sh gen MATCH_PASSWORD`. The read token is the user's: `bash $S/secret.sh ask MATCH_GIT_BASIC_AUTHORIZATION` in their terminal, value `base64` of `user:token` | `CONFIG match_git_url` filled, `secret.sh has` shows both |
| C6 | Developer ID Application certificate | the Account Holder, on their Mac (RELEASE.md 3-2): Xcode creates it, the `.p12` export and the `fastlane match import --type developer_id --platform macos` run are theirs, since import prompts for paths and the p12 password | the `certs` lane's Developer ID step finds it |
| C7 | Signing assets | `bash $S/secret.sh env MATCH_PASSWORD ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 -- bundle exec fastlane mac certs` (writes to the match repo with the user's local git credentials) | exits 0 |
| C8 | TestFlight internal group | `... asc.rb internal-group <id> <name>` after C4 | prints `created` or `exists` |
| C9 | Remaining GitHub secrets | `bash $S/secret.sh push <NAME>` for each one in the Keychain but not in GitHub | `secret.sh has` shows `github=yes` for all five |

C3 needs the `--platform=MAC_OS` argument: `asc.rb bundle-ids` registers iOS App IDs by default, and an iOS
App ID cannot carry a macOS profile. `exists` only says some App ID has that identifier, not its platform: when
the iOS app already registered the same id, check its platform in the developer portal before C7 (not
measured whether an iOS App ID accepts a macOS profile). C4 cannot be done by API: App Store Connect's API does not create apps.

Fill `CONFIG` by editing its two lines in place (`apple_team_id: "..."`, `match_git_url: "..."`): a Team ID is
ten uppercase letters and digits, the match URL an `https://` git URL. mobile-release-connect's
`fill-config.sh` reads mobile-release's Fastfile, not this one.

Then `bash <this skill>/scripts/verify.sh <ROOT> fastlane`: with `CONFIG` filled, the smoke runs stop at
`Missing environment variables` instead of `still TODO`, the sign that only secrets stand between the lanes
and an upload.

## Report

```
맥 앱 배포 연결: <ROOT>

| Item | Before | Now | How |
|---|---|---|---|
| CONFIG apple_team_id | TODO | ABCDE12345 | you |
| App ID com.acme.desk (MAC_OS) | missing | created | asc.rb |
| Developer ID Application certificate | missing | in match repo | Account Holder, match import |
| ... | | | |

Still yours: <the Account Holder's certificate, agreements, the GitHub token, or none>
Not verified: <steps skipped or not confirmed by a listing>
Next: commit and push, then a macos-v* tag (RELEASE.md 6)
```

A first real upload or `gh workflow run` is outward: only on an explicit yes in this turn.
