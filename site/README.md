# Bumblebee waitlist site

The public waitlist page. Design brief and references: [DESIGN.md](DESIGN.md).

```bash
npm install
npm run dev
```

## Where things live
- `src/config/site.ts`: names, mascots, links and every number on the page (each traced to `docs/analysis/`).
- `src/components/assistant-context.tsx`: the visitor's assistant name, mascot and wake mode, shared by every section and saved in `localStorage`.
- `src/components/mascot.tsx`: the four original mascots and the suit-up animation (pill → head).
- `src/components/sections/`: one file per section, in page order in `src/app/page.tsx`.
- `src/components/reactbits/`: components copied from the reactbits.dev registry.
- `src/app/api/waitlist/`: signup endpoint and a private CSV export.

## Environment (production)
| Variable | What it does |
|---|---|
| `REDIS_URL` | Where signups are stored. Without it, local dev writes `.data/db.json`; on Vercel signups are refused so none are lost. |
| `ADMIN_KEY` | Unlocks `/api/waitlist/export?key=…` (CSV) and deleting a signup. |
| `RESEND_API_KEY`, `NOTIFY_EMAIL` | Optional: an email for each new signup. |
