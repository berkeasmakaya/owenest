# Product

<!-- impeccable:product-schema 1 -->

## Platform

web

## Users

Primary: people in Turkey who share a flat and split rent, bills and groceries every month; the owner and their flatmate are the first users. Secondary: friend groups splitting the cost of a one-off event or trip. Mostly a close circle, but sign-up is public. Each person also keeps a private income/expense log.

Typical scene (inferred): on a phone, right after paying at a market or receiving a bill, entering the expense in seconds; later, at a desk or on the sofa, checking who owes whom and paying by bank transfer (EFT/FAST) using a copied IBAN.

## Product Purpose

Replace the shared notebook and the mental arithmetic flatmates do every month. Success: everyone sees, without doing math, exactly who owes whom and how much, and can settle it in a bank app in under a minute.

## Positioning

Built for Turkish shared households: IBAN-first settling (copy IBAN, copy amount, share), Turkish language, TRY by default with one currency per group, and splitting that matches real receipts (line items with different people per item). It also holds the person's private income/expense ledger in the same app.

## Operating Context

- Groups ("nests") are either a home (long-lived, monthly rent and bills) or an event (short-lived, trip or party).
- Money moves outside the app, in banking apps via IBAN; the app records it as a settlement.
- Expenses are entered on mobile most of the time; reviewing and correcting happens on both mobile and desktop.
- Installed to the home screen as a PWA.

## Capabilities and Constraints

- Split methods: equal, exact amounts, percentages, shares (units), itemized (per-line participants). Multiple payers per expense.
- Simplified "who pays whom" transfers; partial payments; no paying more than owed.
- Only the expense creator or the nest owner edits an expense. Members with an open balance cannot leave.
- Activity log of every money change.
- Personal ledger is private, grouped by currency.
- Stack: Vue 3 (plain JavaScript, no TypeScript), Tailwind CSS 4, Vite, PWA; Django REST API. Strict CSP: no third-party scripts, styles or fonts at runtime; fonts must be self-hosted.
- Not decided yet: email (password reset, verification), push notifications, recurring expenses (planned).

## Brand Commitments

- Name: OweNest. UI language: Turkish.
- Mobile and desktop must be distinct, original experiences, not one layout stretched (owner's explicit requirement).
- UI/UX quality is a priority; no visual bugs.

## Evidence on Hand

No real user data, testimonials or metrics exist. Any demo content must be labelled as example data.

## Product Principles

1. Never make people do math: show the answer (who pays whom, how much), not the ingredients.
2. Correct to the cent, visibly: totals, remainders and validation are shown while typing.
3. Settling is the finish line: IBAN, amount and confirmation are one step away from any debt.
4. Trust between friends: who added or changed what is always visible, and edits are permissioned.
5. Fast capture on the phone, calm review on the desktop.

## Accessibility & Inclusion

Target WCAG 2.2 AA (roadmap decision): contrast, keyboard access on desktop, 44px touch targets on mobile, reduced-motion support, correct Turkish casing (İ/ı) in all text transforms.
