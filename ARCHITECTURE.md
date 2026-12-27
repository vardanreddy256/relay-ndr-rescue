# Relay architecture

~~~mermaid
flowchart TD
 T[Sandbox NDR feed] --> P[Paginated poller]
 P --> S[SQLite case history]
 U[Web chat or evaluation API] --> A[FastAPI per-case lock]
 A --> R[Rules and local intent classifier]
 R --> C[Validation and confirmation]
 C --> W[Rate-limited TMS client]
 W --> T
 A --> S
 S --> D[Desk and timeline]
 D --> A
 H[Reminder worker] --> S
~~~

One process owns sliding 60-second request windows per key and conversation locks. SQLite cases have an opaque id, scope and JSON body containing shipment reference, language, state, draft, pending change and timed events. One open conversation per NDR per scope. Demo, private desk and evaluator use different scopes. Demo writes are simulated. Evaluator credentials live in process memory. Reload a conversation with the key after restart. Run one tenant per database and one worker. Do not rotate the configured tenant on an existing DB.

A confirmation is accepted only after proposing an action. Transport retries reuse a key derived from tenant, path and NDR. This assumes at most one successful operation of each kind per NDR. After exhausted retries the desk should reconcile the shipment before trying again. Failed opt-out writes leave local suppression active. A crash between remote commit and SQLite save can leave stale state. Production needs durable outbox, reconciliation worker, cross-NDR opt-out registry, tenant isolation, access auditing and retention limits.

The classifier compares character trigrams against hand-authored examples, with explicit high-priority rules for consent and safety. No customer data goes to an LLM. The design sacrifices broad paraphrase coverage to keep decisions inspectable. A five-second UI refresh trades latency for a simple deployment. At 2,000 events the 40 feed pages alone need more than one quota window. Prioritize customer writes over background polling before scale-up.
