# Track A: Apple Developer, App Store Connect and match

Gives the iOS lanes a team, signing assets in the match repo, the App IDs, an app record for TestFlight, and
an internal group. Placeholders as in firebase.md.

Done when `state.sh` shows `apple_team_id`, `match_git_url`, the private match repo, the five iOS secrets and
the four Keychain items as DONE, `asc.rb app <ios_id>` finds the record, and `ios certs` has run.

Needs an active Apple Developer Program membership, and the user's Apple account must be Account Holder or
Admin (only they can create the API key and distribution certificates). Without the membership this track
stops at A1 and the report lists the enrollment as the user's step.

## A1. Team ID (browser, read only)

Open `https://developer.apple.com/account` and read the Team ID (10 characters) from Membership details.
Several teams: ask which one. Then `fill-config.sh <ROOT> apple_team_id=<id>`.

## A2. App Store Connect API key (browser, stop point, download)

`https://appstoreconnect.apple.com/access/integrations/api`, the Team Keys tab.
- "Request Access" instead of keys: the Account Holder must accept the API terms. A legal agreement: the
  user's click.
- Otherwise "Generate API Key" (or "+"): name `GitHub Actions <App Name>`, access Admin. Admin is what lets
  match create the distribution certificate and profiles. Stop: generating an Admin key is an access grant.
  Click Generate after an explicit yes.
- The new row shows the Key ID; the Issuer ID is above the table. Download the key: it can be downloaded only
  once, so do it in the same `aside repl` call (browser.md), from `<mobile dir>/.mobile-release/connect/`:

```bash
S=<skill>/scripts/secret.sh
bash $S file <mobile dir>/.mobile-release/connect/artifacts/AuthKey_<KEYID>.p8 ASC_KEY_P8_BASE64 --keychain --delete
bash $S plain ASC_KEY_ID <KEYID> --keychain
bash $S plain ASC_ISSUER_ID <ISSUER> --keychain
```

The Keychain copies are what `ios certs` and `ios sync_devices` read later on this Mac.

## A3. App IDs (API)

```bash
cd <ROOT>/<mobile dir>
bash <skill>/scripts/secret.sh env ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 -- \
  bundle exec ruby <skill>/scripts/asc.rb bundle-ids <ios_id> <ios_dev_id> <ios_staging_id>   # no <ios_staging_id> without staging
```

Registers the ones that do not exist; prints `exists` for the rest.

## A4. App record (browser, stop point)

`https://appstoreconnect.apple.com/apps`, "+" > New App. Fill: platform iOS, name (ask; it is the public App
Store name and must be unique on the store, default `<App Name>`), primary language (ask), bundle id
`<ios_id>` from the list (A3 put it there), SKU `<slug>` (internal only), user access Full. Stop: the name is
reserved for this account once created. Click Create after an explicit yes. Then confirm with
`asc.rb app <ios_id>` (same env wrapper as A3) and `state.sh <ROOT> --mark asc-app-record`.

"The name is already being used": ask for another name; never retry with a guess.

## A5. match repo and its password (CLI)

**An existing match repo** (`CONFIG match_git_url` already set, or the user names one): use it, create
nothing, and never generate a password for it. Its assets are encrypted with the password it already has, so
the user enters that one in their own terminal: `bash <skill>/scripts/secret.sh ask MATCH_PASSWORD`.

**A new one:** `<owner>` is the owner of this app's repo (`gh repo view --json owner --jq .owner.login`).

```bash
gh repo view <owner>/<slug>-certs --json visibility --jq .visibility   # "Could not resolve" = absent; any other error: stop
gh repo create <owner>/<slug>-certs --private --description "fastlane match signing assets for <App Name> (encrypted)"
gh repo view <owner>/<slug>-certs --json visibility --jq .visibility   # must print PRIVATE before going on
bash <skill>/scripts/fill-config.sh <ROOT> match_git_url=https://github.com/<owner>/<slug>-certs.git
bash <skill>/scripts/secret.sh gen MATCH_PASSWORD
```

Run them one at a time and stop at the first that fails: a `CONFIG` pointing at a repo that was never
created fails every iOS build later. `MATCH_PASSWORD` decrypts every certificate in that repo. It lives only
in the Keychain and GitHub: tell the user to copy it into their password manager from Keychain Access (item
`mobile-release/<owner>/<app repo>/MATCH_PASSWORD`).

## A6. CI read access to the match repo (user, browser prefilled)

CI clones the match repo with `MATCH_GIT_BASIC_AUTHORIZATION`, a base64 of `user:token` for a token that can
only read that one repo. The token is shown once on screen, so it is the user's to copy, and the agent must
not snapshot that page after Generate.

1. Open `https://github.com/settings/personal-access-tokens/new` and prefill: name `match read <slug>`,
   expiration (ask; at most a year), resource owner: the match repo's owner, repository access "Only select
   repositories" with the match repo, Repository permissions > Contents: Read-only. Stop and let the user
   click Generate. If the owner is an organization, the token may wait for an admin's approval before it works.
2. The user runs this in their own terminal, not through Claude, so the token never enters the conversation.
   `read -rs` keeps it out of the shell history too:

   ```bash
   read -rs -p 'token: ' T; printf '%s' "<your GitHub username>:$T" | base64 | gh secret set MATCH_GIT_BASIC_AUTHORIZATION -R <app repo>; unset T
   ```

   `<app repo>` is this repository (`owner/name`), where the workflows run, not the match repo.

3. Wait for their word, then `state.sh` must show the secret. Note the expiry date in the report: CI starts
   failing at match on that day until the token is renewed the same way.

## A7. Signing assets (fastlane, outward)

Needs A1, A2, A3 and A5. `ios certs` creates the Apple Distribution certificate and three profiles on the
Apple account and pushes them, encrypted, to the match repo, using this Mac's git credentials (run
`gh auth setup-git` first if `git ls-remote <match url>` asks for a password).

```bash
cd <ROOT>/<mobile dir>
bash <skill>/scripts/secret.sh env MATCH_PASSWORD ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 -- \
  bundle exec fastlane ios certs > .mobile-release/connect/certs.log 2>&1; echo "rc=$?"
```

rc 0 and the match repo now has commits (`gh api repos/<owner>/<slug>-certs/commits --jq length`):
`state.sh <ROOT> --mark ios-certs`.

Run after an explicit yes (it creates a certificate on the team, and a team can hold only a few). "You
already have a current Apple Distribution certificate" or the certificate limit: stop and ask whether an
existing certificate may be revoked or imported; never `match nuke`.

## A8. TestFlight internal group (API)

```bash
bash <skill>/scripts/secret.sh env ASC_KEY_ID ASC_ISSUER_ID ASC_KEY_P8_BASE64 -- \
  bundle exec ruby <skill>/scripts/asc.rb internal-group <ios_id> "Internal"
```

The group gets every build automatically; `state.sh <ROOT> --mark testflight-group` once `asc.rb` printed
created or exists. Its members must be App Store Connect users: ask who, and have the user invite them in
Users and Access (an access grant to the whole account, so theirs to send).

## A9. App icon (local)

If the user gives a PNG: check it with `sips -g pixelWidth -g pixelHeight -g hasAlpha <png>` (1024 by 1024,
`hasAlpha: no`), copy it as `AppIcon.png` into the app's AppIcon set, and set `"filename": "AppIcon.png"` on
the 1024 image entry of that set's `Contents.json`. The AppIcon set is the `*.appiconset` folder under
`<mobile dir>/<ios_dir>` outside `Pods`, `build`, `.build` and `DerivedData`; with several, the one the app
target's `ASSETCATALOG_COMPILER_APPICON_NAME` names. No AppIcon set at all: report it, since adding an asset
catalog to the target is a project edit this skill does not make. No PNG: leave it in the report as a
TestFlight blocker. Designing an icon is not this skill's job.
