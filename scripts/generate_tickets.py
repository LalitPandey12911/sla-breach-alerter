import csv
from datetime import datetime, timedelta, timezone

now = datetime.now(timezone.utc)

# (priority, sla_hours, percent_of_sla_used, reassignment_count, status, group)
scenarios = [
    ('P1', 4, 30, 0, 'Open', 'Cloud-Ops'),
    ('P1', 4, 80, 1, 'Open', 'Cloud-Ops'),
    ('P1', 4, 95, 2, 'Open', 'Network'),
    ('P2', 8, 110, 1, 'Open', 'Service-Desk'),
    ('P3', 24, 50, 4, 'Open', 'Network'),
    ('P3', 24, 78, 0, 'Open', 'Cloud-Ops'),
    ('P2', 8, 92, 3, 'Open', 'Service-Desk'),
    ('P4', 72, 20, 0, 'Open', 'Cloud-Ops'),
    ('P2', 8, 95, 0, 'Resolved', 'Cloud-Ops'),
]

fields = ['ticket_id', 'priority', 'created_at', 'sla_due_at',
          'assignment_group', 'reassignment_count', 'status']

with open('data/tickets.csv', 'w', newline='') as f:
    writer = csv.DictWriter(f, fieldnames=fields)
    writer.writeheader()
    for i, (prio, hours, pct, reassign, status, group) in enumerate(scenarios, 1):
        created = now - timedelta(hours=hours * pct / 100)
        due = created + timedelta(hours=hours)
        writer.writerow({
            'ticket_id': f'INC{1000 + i}',
            'priority': prio,
            'created_at': created.isoformat(),
            'sla_due_at': due.isoformat(),
            'assignment_group': group,
            'reassignment_count': reassign,
            'status': status,
        })

print('Wrote data/tickets.csv')