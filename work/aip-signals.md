<a href="https://github.com/diti85">← Back to my profile</a>

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="../assets/aip-signals-m.svg">
    <img src="../assets/aip-signals.svg" width="100%" alt="AIP Signals">
  </picture>
</p>

# AIP Signals

A buying-signal engine that maps more than 127,000 U.S. associations and notices when one is ready to change how it works. I designed and built it. It is live at [aipsignals.com](https://aipsignals.com).

The code is private. This page describes what it does and how it is built.

## The problem

Sales tools can tell you which software a company runs. They can't tell you that a cultural association still collects dues by cheque, or that its board just changed.

## What I built

- A universe of associations loaded from the IRS Business Master File, about 1.9 million rows, with websites filled in from the organizations' own Form 990 filings.
- A polite crawler that respects robots.txt and reads how each organization actually operates: published dues, payment methods, sign-up forms, officers, chapters, and whether it uses any membership platform at all.
- A diff on every re-crawl, so a leadership handover or a platform switch arrives as a dated trigger. Every fact keeps its evidence snippet and source URL.
- A fit score from 0 to 100 with a written reason for every point, served through a FastAPI and React dashboard with subscriber tiers.

## How it is built

**A fact needs a quote.** When the AI reader takes a fact from a page, the fact is kept only if its supporting quote appears word for word on that page and passes a code check for its type. Names and contact details are removed before anything is sent to a model.

**Changes come from the text, not from the model.** The diff runs on the page text. A page that has not changed is never read again, so a model answering differently the second time cannot create a false "something changed" event.

**A second opinion, measured.** A separate check reviews each claim before it is shown. I chose its configuration by testing six setups against 320 facts I labelled by hand. A fact it rejects is hidden, not deleted.

**Two databases, one publish.** The crawl and the reader run on a machine of my own, and the site reads from managed Postgres. One transaction a day moves the results across, and a test enforces that every table has exactly one owner.

**A faster crawl with the same results.** Profiling showed pattern matching was about 80% of crawl CPU. A cheap literal check now skips patterns that cannot match, and the crawl runs as three processes split by host.

**Access is decided in one place.** Every read goes through one viewer object that decides which fields a subscriber's tier may see, with daily metering against bulk extraction.

## In numbers

| | |
|---|---|
| IRS records screened | 1.9M |
| Associations mapped | 127,000+ |
| Commits | 1,200+ |
| Automated tests | 4,000+ |
| Stack | Python, FastAPI, SQLAlchemy, Postgres, Playwright, React, Stripe |
