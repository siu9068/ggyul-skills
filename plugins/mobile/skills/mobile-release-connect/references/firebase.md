# Track F: Firebase App Distribution

Gives the nightly its destination: one Firebase project with an app per platform and channel, tester groups,
and a service account the workflow uses. Placeholders: `<slug>` (the RELEASE.md keystore name, also the
project prefix), `<App Name>`, `<mobile dir>` (SKILL.md phase 0), `<android_dev_id>`, `<android_staging_id>`,
`<ios_dev_id>`, `<ios_staging_id>`, `<group dev>`, `<group staging>` (from the Fastfile `CONFIG`), `<n>` (the
Google account index from browser.md setup).

Done when `state.sh` shows `CONFIG firebase_project_number`, the `android-*` / `ios-*` app ids, and the
`FIREBASE_SERVICE_ACCOUNT_JSON_BASE64` secret (or WIF variables) as DONE, and every app has been "Get
started" in the console (`state.sh` steps `firebase-get-started` and `firebase-groups`).

## F1. Sign in the CLI (user)

```bash
FB="npx -y firebase-tools@15.34.0"
$FB login:list
```

No account listed: the user runs `! npx -y firebase-tools@15.34.0 login` and approves in the browser. That
consent screen grants the CLI access to their Google account, so it is theirs to click. Use the Google
account the user named for Firebase in phase 0.

## F2. Project and apps (CLI)

```bash
P=<slug>-prerelease
$FB projects:list --json        # reuse P if it exists
$FB projects:create $P --display-name "<App Name> (pre-release)"   # only if absent
$FB apps:list --project $P --json
$FB apps:create ANDROID "<App Name> Android dev" --package-name <android_dev_id> --project $P      # each missing app
$FB apps:create ANDROID "<App Name> Android staging" --package-name <android_staging_id> --project $P
$FB apps:create IOS "<App Name> iOS dev" --bundle-id <ios_dev_id> --project $P
$FB apps:create IOS "<App Name> iOS staging" --bundle-id <ios_staging_id> --project $P
$FB apps:list --project $P --json   # take each appId; the project number is its second field
```

Only the platforms the repo has, and the staging apps only when `CONFIG` has `*_staging_id`. A project id is global and permanent, so `projects:create` needs an explicit
yes to that id even after the plan's yes. If `<slug>-prerelease` is taken by someone else, ask for another
(`<slug>-prerelease-<4 letters>`). `projects:create` failing on terms means the
account never accepted the Firebase terms: the user opens console.firebase.google.com once and accepts.

Then `fill-config.sh <ROOT> firebase_project_number=<n> android-dev=<id> ...` with every id.

## F3. "Get started" (browser)

Open `https://console.firebase.google.com/u/<n>/project/<P>/appdistribution`. For each app in the app picker
at the top, if the page offers "Get started", click it and confirm the page now shows Releases. Without this
the first upload fails with 404. No stop point: it only turns the feature on. After the last app,
`state.sh <ROOT> --mark firebase-get-started`.

## F4. Groups and testers (CLI)

```bash
$FB appdistribution:groups:list --project $P
$FB appdistribution:group:create "Developers" <group dev> --project $P   # if missing
$FB appdistribution:group:create "QA" <group staging> --project $P       # only with staging
$FB appdistribution:testers:add <emails> --group-alias <group> --project $P
```

Ask for the tester emails per group. Adding testers sends no mail yet; the invitation goes out with the first
release. With every `CONFIG` group listed by `groups:list`, `state.sh <ROOT> --mark firebase-groups`. Remind the user that every member of the dev group gets a mail every night something changed.

## F5. Service account for CI

The nightly authenticates as a service account with only `roles/firebaseappdistro.admin`.

Creating the key is a stop point (a long-lived credential): show the account and its role, and create the
key after an explicit yes.

**With gcloud** (`gcloud --version`; offer `brew install --cask gcloud-cli` and wait for a yes if missing):

```bash
SA=gha-firebase@$P.iam.gserviceaccount.com
gcloud iam service-accounts describe $SA --project $P || \
  gcloud iam service-accounts create gha-firebase --display-name "GitHub Actions Firebase App Distribution" --project $P
gcloud projects add-iam-policy-binding $P --member serviceAccount:$SA --role roles/firebaseappdistro.admin --condition None
mkdir -p <mobile dir>/.mobile-release/connect
gcloud iam service-accounts keys create <mobile dir>/.mobile-release/connect/fad.json --iam-account $SA
bash <skill>/scripts/secret.sh file <mobile dir>/.mobile-release/connect/fad.json FIREBASE_SERVICE_ACCOUNT_JSON_BASE64 --keychain --delete
```

`--keychain` keeps a copy in the login Keychain for the local `<slug>-fad` command (phase 5); with WIF there is
no key, and that command cannot upload from this Mac.

**Without gcloud** (browser): `https://console.cloud.google.com/iam-admin/serviceaccounts?project=<P>&authuser=<n>`,
create `gha-firebase` with the role Firebase App Distribution Admin, then Keys > Add key > JSON. The JSON
downloads; save and hand it to `secret.sh file ... --keychain --delete` as browser.md shows.

**Key creation refused** (`iam.disableServiceAccountKeyCreation`, common in organizations created since
2024-05-03): use Workload Identity Federation instead, which needs gcloud. Follow the "through a Service
Account" commands in https://github.com/google-github-actions/auth, scoped to this repository, then
`gh variable set GCP_WIF_PROVIDER --body <provider resource name>` and
`gh variable set GCP_SERVICE_ACCOUNT --body $SA`. The workflow switches to WIF by itself when that variable
exists. Tell the user the Play key (track P) will hit the same policy; the release workflow has no WIF path,
so that one needs an organization policy exception for the Play service account.

## F6. Check

`bash <skill>/scripts/state.sh <ROOT>` and `$FB apps:list --project $P` agree; nothing in F is TODO.
