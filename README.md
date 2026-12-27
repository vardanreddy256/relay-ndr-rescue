# Relay | Dellivery NDR Rescue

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

The documented host did not respond from the build workspace. Verify response fields on your machine. Create a test tenant once in a private terminal. Do not paste the response into chat or Git.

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

Create .env first, then run docker compose up -d --build and curl -fsS http://127.0.0.1:8082/health on a host with Docker Compose. Use an independent HTTPS hostname with a reverse proxy to 127.0.0.1:8082. Limit public traffic and body sizes, disable request-body logging, restrict docs if needed, and retain the volume. Do not overwrite another service. Docker and live hosting remain unverified. Test in an incognito browser and keep the service up through 31 January. Never publish the data directory, SQLite files, .env or tenant credentials. Inspect git status and staged changes before pushing a new public repository.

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
| Evaluation API integration | Passed locally with live sandbox |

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
