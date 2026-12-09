# Integrator tracker

A running dataset of **AI integrators**: firms that deploy AI into client firms' specific workflows instead of building foundation models. Forward Deployed Engineer (FDE) hiring is the main marker. The idea comes from the 读博日志 entry dated 2026-12-09 ("追踪 AI integrators").

## Conceptual anchor
Bijnens, Humlum & Vanormelingen, *Integrators: The Firm Boundaries of Capital-Skill Complementarity* (Apr 2026 draft). It was later retitled *Capital-Skill Complementarity Beyond Firm Boundaries* (SSRN 7578698 / CESifo WP 13019, Oct 2026). In the paper, integrators are **machine** integrators: external suppliers that install and integrate machinery. After machinery investment spikes, firms source high-STEM labour from these suppliers rather than hiring it in house, and the effect is stronger at small firms. The AI/FDE firms tracked here are an *analogy* to that concept, not the paper's own object.
- https://static1.squarespace.com/static/5d35e72fcff15f0001b48fc2/t/69f3ca2cf9fc3008cb83cf76/1777584684648/integrators_apr26.pdf
- https://papers.ssrn.com/sol3/papers.cfm?abstract_id=7578698

## Classification (`type` in data/companies.csv)
- `integrator`: the core business is deploying AI or software into *other* firms (services, consultancy, studio). This is the closest analogue to the paper's integrators.
- `vendor_fde`: a product or model company that keeps an FDE team to deploy its *own* product at customers (Palantir model).
- `inhouse_fde`: a non-tech firm using the FDE title for an internal AI team.
- `unclear`: not yet classified.

## Files
- `data/companies.csv`: one row per firm (first_seen = the date this tracker first recorded it).
- `data/postings.csv`: one row per job posting observed, with url and status at check time.
- `snapshots/YYYY-MM-DD.md`: run log for each collection run (queries, new finds, dead links).

Postings disappear quickly. The Heyra Workable posting was already 404 on 2026-12-09, so each run should log status and archive what it can.
