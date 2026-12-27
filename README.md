# Relay | Dellivery NDR Rescue

## Live deployment

[![Live Demo](https://img.shields.io/badge/Live_Demo-Open_Relay-success)](https://relay-ndr-rescue.duckdns.org)
[![AWS](https://img.shields.io/badge/AWS-EC2-orange)](https://aws.amazon.com/ec2/)
[![FastAPI](https://img.shields.io/badge/FastAPI-Backend-009688)](https://fastapi.tiangolo.com/)
[![Docker](https://img.shields.io/badge/Docker-Containerized-blue)](https://www.docker.com/)

- [Live application](https://relay-ndr-rescue.duckdns.org)
- [Health endpoint](https://relay-ndr-rescue.duckdns.org/health)
- [OpenAPI specification](https://relay-ndr-rescue.duckdns.org/openapi.json)

## Overview

Relay is a multilingual delivery recovery platform designed to
resolve Non-Delivery Reports (NDRs) through conversational
automation and transport management system integration.

The platform supports delivery rescheduling, address correction,
prepaid payment links, return-to-origin requests, customer
opt-outs and human escalation.

## Try the live demo

1. Open the live application.
2. Select an open shipment or create a new demo.
3. Send "Please deliver tomorrow morning".
4. Review the proposed delivery date.
5. Confirm with "Yes".
6. Observe the updated shipment timeline and dashboard.

The shared public demo uses synthetic data and simulated actions.
Use fictional customer information only.

## Deployment architecture

```mermaid
flowchart TD
    A[Customer or Operations User] --> B[HTTPS]
    B --> C[Caddy Reverse Proxy]
    C --> D[Docker Container on AWS EC2]
    D --> E[FastAPI Application]
    E --> F[Multilingual Intent Engine]
    E --> G[SQLite Persistent Storage]
    E --> H[TMS Sandbox API]
    E --> I[Operations Dashboard]
```

## Public evaluation API

| Method | Endpoint |
|---|---|
| POST | `/api/eval/conversations` |
| POST | `/api/eval/conversations/{id}/messages` |

## Verified deployment results

| Verification | Result |
|---|---|
| Automated unit and API tests | 8/8 passed |
| Offline development sample replay | 300/300 passed |
| Sandbox NDR synchronization | 2,000 shipments |
| Public HTTPS deployment | Passed |
| Public evaluation API availability | Passed |
| Public sandbox booking test | Passed |
| Confirmation before write-back | Passed |
| Duplicate booking prevention | Passed |
| HTTPS redirection | Passed |
| Non-root container execution | Enabled |
| Persistent Docker volume | Configured |

The offline replay uses development examples and does not
represent hidden evaluation performance.

## Infrastructure

- AWS EC2 in Mumbai
- Ubuntu Linux
- Docker Compose
- Caddy reverse proxy
- Let's Encrypt HTTPS
- SQLite persistent storage
- Container CPU and memory limits
- Restricted container capabilities
- Environment-based credential management

---


A sandbox delivery recovery desk with a simulated customer chat. Use fictional details only. The public demo is shared and anyone can read its messages. It has no real courier connection.

## Ubuntu and VS Code

Use Python 3.11 or 3.12. From the extracted rescue folder run

~~~bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
cp -n .env.example .env
python -m unittest -v
python -m uvicorn app:app --host 127.0.0.1 --port 8082 --no-access-log
~~~

If venv is missing install python3-venv with apt. Open http://127.0.0.1:8082 in Chrome. No login for demo. Click New demo, type “day after tomorrow morning” and confirm with “yes” if the day is valid. Try “pay online” in a fresh case. Test an address with “Flat 22, Green Road, near City Mall, 560038”. Demo rejects 999999 and malformed PINs. Click Take over to send as Desk. Set REMINDER_SECONDS=20 locally and restart for a fast idle test. After one interval a reminder appears, then the next interval routes to a human. STOP records one acknowledgement and suppresses future replies on that conversation.

## Evaluation

Extract sample_conversations.jsonl from the original pilot pack into data/ or pass its path to python evaluate.py. The supplied pack stays out of Git. The reference run passed 300/300 for action and selected fields using a fixed Monday, fake successful writes and six-digit PIN simulation. These examples informed development. This is in-sample, excludes greeting quality and real serviceability, and does not predict hidden scores. Eight unit/API tests cover Sunday, opt-out, silence, PIN rejection, takeover, lost responses, pagination and throttling responses.

## Connect a disposable sandbox

The TMS sandbox integration was successfully tested locally and through the deployed AWS application. Create a test tenant once in a private terminal. Do not paste the response into chat or Git.

~~~bash
curl -fsS https://d2fx6o52qv8n2b.cloudfront.net/v1/sandbox/tenants -H 'Content-Type: application/json' -d '{"name":"relay-pilot"}'
python -c 'import secrets; print(secrets.token_urlsafe(32))'
~~~

Put the returned key in TMS_API_KEY and the generated random token in OPS_TOKEN in .env. Run python smoke.py for a read-only check before restarting. Restart to poll every two minutes after each scan. Choose Ops access and enter the token to open the sandbox desk. Customer mode in this view can make sandbox changes. Keep this token private. The chat is a web simulator for the two roles. No phone or WhatsApp messages are sent.

Set ENABLE_EVAL=1 on the grading deployment. The following endpoints use a separate evaluator-supplied key. Verify on a fresh sandbox AWB, inspect GET /v1/shipments/{awb} with the same bearer token and confirm exactly one new entry after retry. The code assumes a top-level events/items/ndrs/data/results list or single AWB object and a boolean serviceable field.

~~~text
POST /api/eval/conversations
{"awb":"TENANT_AWB","tms_api_key":"TENANT_KEY"}
=> {"conversation_id":"...","messages":[{"text":"..."}]}
POST /api/eval/conversations/{id}/messages
{"text":"Pay online"}
=> {"messages":[{"text":"..."}]}
POST /api/eval/conversations/{id}/messages
{"text":"Yes"}
~~~

## Feature status and limits

English, Hindi, Hinglish and Tamil templates, address collection, IST slot checks, prepaid, return, handoff, reminder and timeline implemented. Edit brands.json for assisted actions, language allowlist and warm greeting. The intent engine uses rules and local nearest neighbours. It can miss uncommon phrasing, day names and complex corrections. No hosted LLM, outbound calls or external messaging. No raw message logging to stdout. Local SQLite stores conversation content including addresses in plain text. Restrict file access. Use sandbox data only. Never put a real secret in examples or screenshots.

Contacted counts created chats. Resolved counts confirmed actions including returns. Rescued percentage counts confirmed non-return changes over contacted. Median time runs from chat creation to confirmed change. Set PILOT_COST_INR to total pilot spend for the displayed cohort to show rupees per non-return change. These are operational proxies. Actual RTO and delivered outcomes need later TMS reconciliation.

## Deployment and review

Create .env first, then run docker compose up -d --build and curl -fsS http://127.0.0.1:8082/health on a host with Docker Compose. Use an independent HTTPS hostname with a reverse proxy to 127.0.0.1:8082. Limit public traffic and body sizes, disable request-body logging, restrict docs if needed, and retain the volume. Do not overwrite another service. Docker deployment and public HTTPS hosting were verified on AWS EC2. Test in an incognito browser and keep the service up through 31 January. Never publish the data directory, SQLite files, .env or tenant credentials. Inspect git status and staged changes before pushing a new public repository.

AI usage log — ChatGPT/Codex drafted the implementation, tests and documentation using the supplied brief and sample cases. It ran offline replay, HTTP checks and automated tests. Review the code and record your own changes, deployment checks and AI use before making the authorship declaration.

## Live sandbox validation

The application was tested against the official Dellivery TMS sandbox.

| Test | Result |
|---|---|
| NDR synchronization | 2,000 shipments imported |
| English conversation | Passed |
| Hindi conversation | Passed |
| Hinglish conversation | Passed |
| Tamil conversation | Passed |
| Delivery rescheduling | Passed |
| Address correction | Passed |
| Pincode serviceability | Passed |
| Prepaid payment link generation | Passed |
| Return to origin | Passed |
| STOP opt-out | Passed |
| Human takeover | Passed |
| Refund and discount safeguards | Passed |
| Automated unit tests | 8/8 passed |
| Offline sample replay | 300/300 passed |
| Duplicate confirmation test | Passed |
| Evaluation API integration | Passed locally and on AWS with live sandbox |

The offline replay uses the supplied development examples.
Hidden evaluation performance remains unknown.

## Automated testing

Run the unit tests using

~~~bash
python -m unittest -v
~~~

Run the integration verification with the local server running

~~~bash
python check_eval.py
~~~

The integration script creates an isolated sandbox tenant and
verifies that repeated confirmation produces exactly one booking.

## Technology stack

- Python and FastAPI
- SQLite
- HTTPX
- Local multilingual intent classification
- HTML, CSS and JavaScript
- Docker and Docker Compose

## Future improvements

- Outbound voice escalation
- Durable write reconciliation
- Production-grade authentication
- Delivery outcome analytics
- Expanded multilingual intent classification
