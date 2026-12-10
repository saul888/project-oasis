# Project OASIS — engineering plan
Status: 2026-12-10. Hyperfy 0.16.0 fork; no deployed world verified.
## Goal
A browser-first, globally accessible, persistent 3D universe with multiplayer and autonomous AI residents. No local installation or mandatory VR hardware. Start with a controlled preview, then expand based on evidence.
## Release gates
1. Cloud development: reproducible build using the lockfile and supported Node version; private preview; no paid service without approval.
2. Genesis prototype: two independent browsers join and see movement; reconnect works; phone touch controls and accessibility tested; measure loading time and bandwidth.
3. Persistence: choose a durable database and asset store; verify save/restart/restore of world state, including file-backed app storage; do not treat ephemeral hosting as durable.
4. Security: unique server-only secrets; authentication and server-side authorization for HTTP uploads, WebSocket mutations and privileged commands; input/file validation, size/rate limits, resource quotas, audit logs, abuse/moderation and privacy review; no public beta until negative tests pass.
5. AI residents: one bounded task agent with permission checks, budgets, timeouts, validated actions, memory isolation and emergency disable switch. No untrusted arbitrary code generation/execution.
6. Public beta: load testing, observability, backup/restore, cost ceilings, rollback, accessibility, moderation and licensing review. Define success metrics before scaling.
## Initial risk register
| Risk | Severity | Evidence / mitigation | State |
|---|---|---|---|
| Default JWT secret and blank admin code | Critical | .env.example and src/server/index.js; require random nonblank secrets | Open |
| Unauthenticated asset upload | High | src/server/index.js POST /api/upload; enforce authorization and server-side upload limits | Open |
| WebSocket authorization | High | src/core/systems/ServerNetwork.js onEntityModified and other handlers need ownership/field validation and negative tests | Open |
| Public status endpoint exposes user identifiers/positions | High | src/server/index.js /status; minimize disclosure | Open |
| Loss of local data | High | DB_URI=local, ASSETS=local, Storage JSON; Render free disk is ephemeral | Open |
| Alpha API changes and dependency vulnerabilities | High | Pin lockfile, test changes in separate branch, review advisories | Open |
| Cost overrun | High | Free-only experiments first; usage alerts, quotas, manual paid approval | Open |
| Low-end phone performance / bandwidth | High | Device tests, asset budgets, graphics quality controls, progressive loading | Open |
| GPL-3.0 and asset rights | High | Keep notices, review distributed derivatives, track all asset licenses; legal review before commercialization | Open |
| Harassment, unsafe content and privacy | High | Community rules, reporting, moderation, data minimization before public beta | Open |
| AI hallucinations and unsafe actions | High | Bounded tools, policy checks, test replay, per-user rate and cost limits | Open |
| Single-instance scalability | Medium | Benchmark one world first, then isolate worlds and assess shared state | Open |
## Decisions
- Hyperfy is provisional, not assumed to be the final engine.
- Browser-first, optional VR; rendering initially occurs on client devices.
- Free hosting is for disposable experiments only. Render free services sleep and lose filesystem changes on restart.
- Never commit real credentials, API keys, or customer data. Do not use existing production resources.
- Public availability is a separate milestone from successful deployment. No claim of novelty or production readiness without evidence.
## Sources
- Repository: README.md, package.json, .env.example, src/server/index.js, src/core/systems/ServerNetwork.js, LICENSE.
- https://render.com/docs/free
- https://render.com/docs/websocket
- https://render.com/docs/disks
