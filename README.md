# Appointment Reminder Runner

Appointment reminders need to respect changes, consent and local quiet hours. This runner records the status of each reminder and holds uncertain delivery for review.

## Quick start

Use Python 3.14. Create a virtual environment and run the synthetic demonstration.

```
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements-dev.txt
python -m demo
```

On macOS or Linux use `source .venv/bin/activate` to activate the environment.

## Example

The fixed clock produces one accepted reminder, two suppressions, one rejection and one uncertain delivery. One appointment waits for quiet hours to end. A repeat dispatch makes no new attempts.

## Tests

```
python -m pytest -q
python -m ruff check .
```

## Limits

Mail is captured locally. Sent means the simulator accepted the message. Inbox delivery would require independent evidence.

With Docker Desktop running, `python -m run_n8n` invokes the n8n selection and mail capture workflow.
