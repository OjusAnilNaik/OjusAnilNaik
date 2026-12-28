# Setup guide

## 1. Create the profile repository
1. On GitHub, choose **+ → New repository**.
2. Name it exactly your username (for user `abc`, the repo is `abc`).
3. Set it to **Public**, leave "Add a README" unticked, and create it.

## 2. Edit README.md
Replace every `YOUR_...` placeholder, and check the name, typing lines and icons.

| What | Where |
|---|---|
| Name and tagline | `assets/header.svg` (the two `<text>` lines) |
| Typing lines | `lines=` in README.md (`+` is a space, `;` starts a new line) |
| Skill icons | `i=` in the skillicons.dev link |
| Graph colours | `PALETTE: reference` or `neon` in the workflow |

## 3. Upload the files
Unzip, open a terminal inside the `profile` folder, then run:

    git init -b main
    git add .
    git commit -m "Add profile README"
    git remote add origin https://github.com/YOUR_USERNAME/YOUR_USERNAME.git
    git push -u origin main

Use git rather than drag and drop, which can miss the hidden `.github` folder.
If the push rejects the workflow file, your login token needs the `workflow` scope.

## 4. Allow the workflow to commit
Repo **Settings → Actions → General → Workflow permissions** →
**Read and write permissions** → **Save**.

## 5. Run it
1. Open the **Actions** tab (enable workflows if asked).
2. Choose **Update profile visuals → Run workflow**.
3. Wait for the green tick, then open `github.com/YOUR_USERNAME`.

The graph, cards and snake show as broken images until this first run succeeds.
After that it runs daily. Before editing again, run `git pull`.

## 6. Optional: include private activity
1. **Your Settings → Developer settings → Personal access tokens → Tokens (classic)**.
2. Generate a token with `read:user` (add `repo` for private repo data).
3. In the profile repo: **Settings → Secrets and variables → Actions → New repository secret**,
   named `METRICS_TOKEN`.
4. On your profile, under **Contribution settings**, enable **Private contributions**.

With `repo` scope, private repo totals and language names can show up in public cards.
Never paste the token into a file.

## Troubleshooting
- **A step has a warning or error:** open the run and read that step's log.
- **Push denied (403):** repeat step 4.
- **Old image still showing:** GitHub caches images; wait, then hard refresh.
