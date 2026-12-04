# Waitlist page

The product's waitlist page. Next.js 16 (App Router), Tailwind v4, `motion`, `lucide-react`.
Product and design brief: [DESIGN.md](DESIGN.md).

```bash
npm install
npm run dev -- --port 3210
```

- Copy, numbers, mascots, voices and the (placeholder) brand name: `src/config/site.ts`
- Sections: `src/components/sections/`
- The visitor's assistant (name, mascot, voice) is shared state in `src/components/assistant-provider.tsx`
- Signups: `POST /api/waitlist` appends to `.data/waitlist.jsonl` (gitignored). Dev only: swap for a real store before deploying.
