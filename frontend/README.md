# QuoteLens web app

React (Vite) front end for QuoteLens, built from the 11-screen prototype: landing, sign-in,
dashboard, new comparison, processing, review, comparison results, quote details, my
comparisons, my quotes, and settings.

## Run it

```bash
cd frontend
npm install
npm run dev      # http://localhost:5173
npm test         # demo-mode rules, checked against the same cases as api/tests
npm run build    # writes dist/, which .github/workflows/main_quotelensapp.yml deploys
```

## Two modes, one interface

Every page talks to `src/api/`, which has the same calls as the API in `api/function_app.py`.

- **Sign-in.** With `VITE_API_BASE` and the `VITE_FIREBASE_*` values, the sign-in page offers email
  and password through Firebase. `src/api/demo.js` and `comparison.js` still port the API rules and
  are covered by `npm test`, but the page no longer offers a demo account.
- **Live.** Set `VITE_API_BASE` (the Function App address ending in `/api`) when you build or run
  the dev server. Requests go to the real endpoints with `credentials: 'include'`.
  For a local Functions host started with `ALLOW_DEV_USER=true`, also set `VITE_DEV_USER`; the
  sign-in page then offers "Use the local API", which sends that name as `x-user-id`:

  ```bash
  VITE_API_BASE=http://localhost:7071/api VITE_DEV_USER=dev1 npm run dev
  ```

  The local host needs `"Host": { "CORS": "http://localhost:5173", "CORSCredentials": true }` in
  `local.settings.json`.

Real sign-in waits on Entra External ID (#7). Until then, the sign-in and create-account
buttons are disabled with a note.
