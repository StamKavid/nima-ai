# Backend-first delivery and later relationship exploration

Owner direction, 2026-11-29: focus current work on functionality and the data and
analytics backend. Expect substantial UI/UX redesign later. The offline evidence
view is a validation surface; its visual design is not the final product design.
Retain readable Greek text, accessibility, evidence navigation and truthful trust
states as requirements across any redesign.

## Later graph experience

The owner linked [Graphify](https://github.com/Graphify-Labs/graphify) as inspiration
for exploring connections. Its README, inspected 2026-11-29 at blob
`f4aa8f04c298d5c155c6dcb3ac34e926cc96bc4b`, describes codebase knowledge graphs,
neighbourhood queries, paths and community views. This is a reference for interaction,
not an evaluated company-data extraction system or an adopted dependency. Only
the README was assessed; its implementation, performance and security were not.

A future Nima relationship view should let a user select a company/reported party,
expand a bounded neighbourhood, filter by source, period and relationship type,
inspect supported paths and open the original evidence behind each edge. Start
with available buyer → publication → reported supplier relationships and exact
cross-source references. Add officers or ownership only when acquired sources and
reviewed identity policy support them.

Reported identifier groupings, reviewed identities, explicit source citations and
analytical hypotheses need distinct labels and visual treatment. Co-participation
does not establish ownership; a path or cluster does not establish a cartel.
Show capture scope, observation/source times, unresolved links and evidence limits.
An edge detail must expose its type, source version, raw digest/pointer and review
state; no browser-generated relationship becomes an authoritative fact.

## Delivery boundary

Keep PostgreSQL and the evidence archive authoritative. Graph presentation consumes
bounded, rebuildable projections and the shared semantic definitions. A visual
graph does not itself require a graph database, vector store, model or external
Graphify service. The existing graph export is not a delivered interactive view.

Revisit this experience after the current real-data/backend checkpoint. First
freeze one useful relationship question, supported edge types and a bounded query
contract; then evaluate rendering/query candidates using measured node/edge
counts, latency, provenance fidelity and an actual user task. No UI framework,
graph store, extraction library, model provider or shipping date is selected here.
Broader corporate graph/AI expansion remains in the roadmap's post-v1.0 scope.
