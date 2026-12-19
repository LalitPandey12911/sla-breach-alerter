from datetime import datetime

REMINDER_PCT = 75
ESCALATION_PCT = 90
REASSIGN_LIMIT = 3


def parse_ts(value):
    return datetime.fromisoformat(value.replace('Z', '+00:00'))


def percent_elapsed(created, due, now):
    total = (due - created).total_seconds()
    if total <= 0:
        return 100.0
    return (now - created).total_seconds() * 100 / total


def evaluate_ticket(ticket, now):
    """Return a list of alert types that apply to this ticket right now."""
    if ticket['status'].strip().lower() in ('resolved', 'closed'):
        return []
    created = parse_ts(ticket['created_at'])
    due = parse_ts(ticket['sla_due_at'])
    pct = percent_elapsed(created, due, now)

    alerts = []
    if now >= due:
        alerts.append('BREACHED')
    elif pct >= ESCALATION_PCT:
        alerts.append('ESCALATION')
    elif pct >= REMINDER_PCT:
        alerts.append('REMINDER')
    if int(ticket['reassignment_count']) >= REASSIGN_LIMIT:
        alerts.append('REASSIGNMENT')
    return alerts