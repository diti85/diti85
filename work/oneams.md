<a href="https://github.com/diti85">← Back to my profile</a>

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="../assets/oneams-m.svg">
    <img src="../assets/oneams.svg" width="100%" alt="OneAMS">
  </picture>
</p>

# OneAMS

Membership management for volunteer-run associations, with AI assistants that work inside the permissions a board sets. I'm the founder and the engineer. It has been in production since September 2026 at [oneams.ai](https://oneams.ai).

The code is private. This page describes what it does and how it is built.

## The problem

Most associations are run by volunteers juggling spreadsheets, payment apps and group chats. The software built for them is either too expensive or assumes a full-time staff.

## What I built

- A multi-tenant platform for members and households, dues and renewals, chapters with a national roll-up, events with tickets and check-in, email campaigns, and a member portal.
- Invoices posted to a double-entry ledger, so the treasurer's numbers always reconcile.
- AI assistants that answer plain-English questions as fixed reports with cited records, draft campaigns in the organization's own voice, and prepare renewals. All of it goes through an approval inbox, with per-organization autonomy settings and daily budgets.
- A WordPress plugin that connects OneAMS to an association's existing website with single sign-on, embeds and members-only content.

## How it is built

**The assistant cannot act on its own.** Every turn runs inside hard limits on model calls, tool calls and time. Anything with consequences, like sending an email, changing a record or moving money, never runs inside that loop. It becomes a card in the approval inbox, and a person decides.

**No invented values.** A date, an amount or a count in an assistant's action has to trace back to the user's own words or to a record the system returned. If it does not, the action is rejected. The model only ever sees a short, fixed list of fields about a person.

**Money moves once.** Payments run on Stripe Connect. Refunds and chargebacks reconcile toward a target state with row locks and idempotency keys, so two webhooks racing each other cannot move money twice.

**Moving in is part of the product.** An import engine takes spreadsheets and other vendors' exports, suggests the column mapping, lets a person confirm it, stages the data, and produces a trust report before anything goes live.

**Tests run on a real database engine.** More than 4,500 tests run against in-memory Postgres, split across 16 parallel runners, before a change can ship.

## In numbers

| | |
|---|---|
| Commits | 1,600+ |
| Automated tests | 4,500+ |
| Database migrations | 144 |
| Stack | Next.js, TypeScript, Postgres, Drizzle, Claude API, Stripe Connect, a WordPress plugin in PHP |
