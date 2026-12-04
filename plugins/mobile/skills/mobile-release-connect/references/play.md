# Track P: Android upload key and Google Play

Gives the release workflow a signed AAB and a way into the internal testing track. Placeholders as in
firebase.md, plus `<P>` (the Firebase project id, reused as the Cloud project for the Play service account).

Done when `state.sh` shows the upload keystore, the four `ANDROID_*` secrets and `PLAY_SERVICE_ACCOUNT_JSON_BASE64`
as DONE, the first release is rolled out to internal testing, and the service account is invited.

Needs a Play Console developer account that has finished identity verification. Without one, this track
stops at P2 and the report lists the sign-up as the user's step (RELEASE.md, 준비물).

## P1. Upload keystore (script)

```bash
bash <skill>/scripts/android-keystore.sh <ROOT> "<App Name>"
```

The second argument is the certificate's owner name (CN). Users never see it; the team or app name is fine,
Korean included.

Generates the password into the login Keychain, creates `<slug>-upload.jks` under `~/.android-keys/` (or
`$MR_KEYS_DIR`; the script prints the path, use that one as `<jks>` below), and sets
`ANDROID_KEYSTORE_BASE64`, `ANDROID_KEYSTORE_PASSWORD`, `ANDROID_KEY_PASSWORD`, `ANDROID_KEY_ALIAS`. It reuses
an existing keystore only if the Keychain password opens it; otherwise it stops, because a keystore whose
password is lost signs nothing. Tell the user where the file is and that it needs a backup.

## P2. Create the app (browser, stop point)

Open `https://play.google.com/console/u/<n>/developers` and choose "Create app". Fill: app name `<App Name>`,
default language (ask, default 한국어 for a Korean team), App, Free (ask if unsure). Then stop: the two
declarations (Developer Program Policies, US export laws) are the user's to check, and creating the app is a
permanent-name click. With the boxes checked by the user and an explicit yes, click "Create app", confirm
the app dashboard in a snapshot, and `state.sh <ROOT> --mark play-app`. The package name is not asked here;
the first upload fixes it to `<android_id>`.

If an app with this package already exists in the account, skip P2 and P3's upload and say so.

## P3. First release, by hand once (local build + browser)

The Publishing API refuses an app that has never had an upload, so this one goes through the console.

```bash
cd <ROOT>/<mobile dir>/<android_dir>
bash <skill>/scripts/secret.sh env ANDROID_KEYSTORE_PASSWORD ANDROID_KEY_PASSWORD -- \
  env ANDROID_KEYSTORE_PATH="<jks>" ANDROID_KEY_ALIAS=upload \
  ./gradlew <bundle task> -PversionCode=$(( $(date +%s) / 60 )) > <ROOT>/<mobile dir>/.mobile-release/connect/first-aab.log 2>&1; echo "rc=$?"
ls -t <android_module>/build/outputs/bundle/<android_prod_variant>/*.aab | head -1   # <aab>
jarsigner -verify <aab>   # must say "jar verified."
```

`<bundle task>` is the prod variant's bundle task in the app module: `:` plus `<android_module>` with each
`/` as `:`, then `:bundle` and `<android_prod_variant>` with its first letter capitalized (module `app`,
variant `prodRelease`: `:app:bundleProdRelease`); when `<android_module>` is `.`, just `:bundle<Variant>`.
RELEASE.md's Google Play step shows the same command with the task filled in. The output path drops
`<android_module>/` when it is `.`, and the file name is whatever the app's Gradle names it, so take the
newest `.aab` there rather than assuming one.

The prod host must be real first (`state.sh` API hosts DONE); a first release against a placeholder is a
build no tester can use.

In the console, under Testing > Internal testing:
1. Testers: create an email list (ask for the Google account emails, at most 100) and save.
2. Create new release. Play App Signing: keep "Google-generated key" (the default); our key stays the upload
   key. Upload `<aab>` (browser.md, uploads). Wait until the bundle shows as processed.
3. Save, then stop: "Start rollout to Internal testing" is a first-release click. Roll out after an explicit
   yes, confirm the release shows as available to internal testers, and `state.sh <ROOT> --mark play-first-rollout`.

If "Create new release" is disabled, the dashboard still has setup tasks (app access, ads, content rating,
target audience, data safety, privacy policy). Those are declarations: list them for the user and wait.
After rollout, `fill-config.sh <ROOT> play_release_status=completed` (it is the default; set `draft` instead if
the user saved the release without rolling it out).

## P4. Service account for uploads (CLI or browser, then a stop point)

A separate account from Firebase's: it needs no Cloud role at all, only Play permissions. It lives in a
Cloud project: the Firebase project `<P>` when track F ran. Without one, ask for an existing Cloud project id,
or create `<slug>-release` (a permanent global id: explicit yes) with `gcloud projects create` or in the
Cloud console.

Creating its key is a stop point, as in firebase.md F5.

**With gcloud:**

```bash
gcloud services enable androidpublisher.googleapis.com --project <P>
SA=gha-play@<P>.iam.gserviceaccount.com
gcloud iam service-accounts describe $SA --project <P> || \
  gcloud iam service-accounts create gha-play --display-name "GitHub Actions Google Play" --project <P>
gcloud iam service-accounts keys create <mobile dir>/.mobile-release/connect/play.json --iam-account $SA
bash <skill>/scripts/secret.sh file <mobile dir>/.mobile-release/connect/play.json PLAY_SERVICE_ACCOUNT_JSON_BASE64 --delete
```

**Without gcloud:** enable the API at `https://console.cloud.google.com/apis/library/androidpublisher.googleapis.com?project=<P>&authuser=<n>`,
then create the account and its JSON key in the Cloud console as firebase.md F5 does, without a role.

Then invite it: Play Console > Users and permissions > Invite new users, email `$SA`, App permissions: add
this app with "Release apps to testing tracks" and "View app information (read-only)". Stop before "Invite
user" (an access grant) and click after an explicit yes, confirm the account in the users list, and
`state.sh <ROOT> --mark play-sa-invited`. The key secret alone does not mean this step is done. Linking a
Cloud project to Play is no longer needed. The first upload in the next few minutes may still say "The caller does not have permission"; that
is propagation, not a mistake.

## P5. Check

`state.sh` shows nothing TODO for Android. The release workflow can now upload; it needs the workflows and
the filled Fastfile on the default branch (SKILL.md phase 5).
