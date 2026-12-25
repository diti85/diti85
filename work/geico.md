<a href="https://github.com/diti85">← Back to my profile</a>

<p>
  <picture>
    <source media="(max-width: 600px)" srcset="../assets/geico-m.svg">
    <img src="../assets/geico.svg" width="100%" alt="Data at GEICO">
  </picture>
</p>

# Data at GEICO

I'm a Software Engineer II on GEICO's Enterprise Data team, where I work on the backend systems that move and manage the company's data. This is GEICO's code, so none of it is here. [endritbasha.com](https://endritbasha.com) has working models of each system.

## Ingestion

Thirty-three enterprise systems publish data around the clock, each at its own pace. Analytics teams needed all of it, in two different stores, quickly and without gaps.

I architected an ingestion service that streams it from Service Bus topics into Cosmos DB and Snowflake, adapting to load as it goes. Batches grow under heavy load and shrink when traffic is light, and when a destination slows down the service eases off until it recovers. It reliably handles more than thirty million messages a day.

## Observability

When something failed upstream, the damage showed up downstream as stale Power BI reports, and tracing it back to the cause took time.

I built a data observability platform whose health engine walks data lineage: it finds where a failure started and flags every report it affects, so teams resolve incidents faster.

## Retention

New York's financial regulator requires data to be deleted once its retention period ends. At GEICO's scale, that has to happen automatically, reliably and on schedule.

I led a fault-tolerant retention platform that gives every record a policy and deletes it through orchestrated workflows when its window closes. It cut audit risk by 75%.

## Also

- A legacy translation system tied the team to a $150K vendor contract. I replaced it with a custom Go service.
- As a peer mentor I helped onboard new engineers, with a satisfaction rate above 90%.
