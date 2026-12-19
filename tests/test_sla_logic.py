import pathlib
import sys
from datetime import datetime, timedelta, timezone

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'lambda'))
from sla_logic import evaluate_ticket  # noqa: E402

NOW = datetime(2026, 1, 1, 12, 0, tzinfo=timezone.utc)


def make(pct, hours=10, reassign=0, status='Open'):
    created = NOW - timedelta(hours=hours * pct / 100)
    due = created + timedelta(hours=hours)
    return {
        'created_at': created.isoformat(),
        'sla_due_at': due.isoformat(),
        'reassignment_count': reassign,
        'status': status,
    }


def test_no_alert_below_75():
    assert evaluate_ticket(make(50), NOW) == []


def test_reminder_at_75():
    assert evaluate_ticket(make(75), NOW) == ['REMINDER']


def test_escalation_at_90():
    assert evaluate_ticket(make(90), NOW) == ['ESCALATION']


def test_breached_at_100():
    assert evaluate_ticket(make(100), NOW) == ['BREACHED']


def test_resolved_ticket_ignored():
    assert evaluate_ticket(make(95, status='Resolved'), NOW) == []


def test_reassignment_alert_at_3():
    assert evaluate_ticket(make(10, reassign=3), NOW) == ['REASSIGNMENT']


def test_no_reassignment_alert_at_2():
    assert evaluate_ticket(make(10, reassign=2), NOW) == []


def test_breach_and_reassignment_together():
    assert evaluate_ticket(make(120, reassign=4), NOW) == ['BREACHED', 'REASSIGNMENT']