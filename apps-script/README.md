# Deploying the Discovery Engine as a Google Apps Script web app

Two files, no server, no API keys, no billing:

| File | What it is |
|---|---|
| `Code.gs` | `doGet()` — serves the page at your `/exec` URL |
| `index.html` | the whole chat app (styles, data, routing, answers) |

## Steps (about 3 minutes)

1. Go to **script.google.com** and click **New project**.
2. Rename the project to `Urban Company Discovery Engine`.
3. Open `Code.gs` in the editor and replace its contents with the `Code.gs` from this folder.
4. Click **+** next to *Files* → **HTML** → name it exactly `index` (Apps Script adds `.html`).
   Replace its contents with the `index.html` from this folder.
5. Save (Ctrl+S).
6. **Deploy → New deployment** → gear icon → **Web app**.
   - Description: `v1`
   - **Execute as: Me**
   - **Who has access: Anyone** (or *Anyone with Google account* if you want it gated)
7. Click **Deploy**, authorise when Google asks (it will say the app wants to access your Google
   account — it only needs to run as you; it reads nothing).
8. Copy the **Web app URL** — it ends in `/exec`. That is your shareable link.

## Updating it later

Change the files, then **Deploy → Manage deployments → pencil (edit) → Version: New version → Deploy**.
The `/exec` URL stays the same. (Creating a *new* deployment gives a *new* URL.)

## Notes

- The URL only changes if you create a new deployment; editing a deployment keeps it.
- "Anyone" means no sign-in — good for sharing. "Anyone with Google account" keeps it inside
  your organisation.
- The page is fully self-contained, so it also works unchanged on Netlify, Vercel, GitHub Pages
  or any static host, or by double-clicking the file locally.
- To regenerate `index.html` after the records change: run `python engine/engine.py` then
  `python engine/build_chat.py` in the project folder, then copy the new `chat.html` body across
  (or re-run the splitter script).

## Deploying from GitHub with clasp (optional)

If you keep this repo on GitHub, you can push the files straight into Apps Script instead of
copy-pasting:

```bash
npm install -g @google/clasp   # needs Node.js
clasp login                    # opens Google sign-in in the browser
cd apps-script
clasp create --type webapp --title "Urban Company Discovery Engine" --rootDir .
clasp push
clasp deploy --description "v1"
```

`appsscript.json` in this folder already sets `executeAs: USER_DEPLOYING` and
`access: ANYONE_ANONYMOUS`, so the deployed app is public without extra clicks.
`clasp deployments` lists the `/exec` URL.

Without clasp, use the Apps Script editor (see the steps above) — the repo files are identical.
