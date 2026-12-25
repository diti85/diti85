<a href="https://github.com/diti85">← Back to my profile</a>

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="../assets/funnels-m.svg">
    <img src="../assets/funnels.svg" width="100%" alt="Funnels">
  </picture>
</p>

# Funnels

The path from a first visit to a paying customer is a system like any other, so I build it and test it like one. These are the funnels behind my own products and the sites I've built for clients.

## What I built

**Self-serve trial, [AIP Signals](https://aipsignals.com).** A form, limits against abuse, an account created automatically, a sign-in email, onboarding, a weekly digest, reminders near the end of the trial, and Stripe checkout. The form never reveals whether an address already belongs to a customer.

**Newsletter, AIP Signals.** Double opt-in, a honeypot, rate limits and one-click unsubscribe.

**Sign-up to go-live, [OneAMS](https://oneams.ai).** A new association starts a trial in setup mode, where nothing can be sent to its members yet. Then comes a guided import of its data, then a go-live step. Trial and plan-limit notices go out on a schedule.

**Lead capture, OneAMS.** A request is stored together with the notification it triggers, in one transaction, and the notification is retried a bounded number of times. A lead cannot be lost because an email provider was down.

**Consultation booking, [Basha Management](https://bashamanagement.com).** Every page builds toward one booking. End-to-end tests run against the production build on every change, so the booking path cannot quietly break.

**Inquiry to WhatsApp, [Sunrise Apartments](https://sunriseprishtina.com).** The form writes the message for the guest and opens WhatsApp, in English or Albanian. There is no backend to maintain.

## How I measure them

Attribution works without cookies. The first source and landing page are kept for the visit and attached to the sign-up and demo-request events. Campaign tags are kept and every other query string is dropped.
