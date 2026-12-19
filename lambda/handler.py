import csv
import io
import logging
import os
import time
from datetime import datetime, timezone

import boto3
from botocore.exceptions import ClientError

from sla_logic import evaluate_ticket, parse_ts, percent_elapsed

logger = logging.getLogger()
logger.setLevel(logging.INFO)

s3 = boto3.client('s3')
ses = boto3.client('ses')
table = boto3.resource('dynamodb').Table(os.environ['TABLE'])

BUCKET = os.environ['BUCKET']
KEY = os.environ.get('TICKETS_KEY', 'tickets.csv')
SENDER = os.environ['SENDER']
ASSIGNEE = os.environ['ASSIGNEE']
MANAGER = os.environ['MANAGER']
TTL_SECONDS = 7 * 24 * 3600

RECIPIENT = {
    'REMINDER': ASSIGNEE,
    'REASSIGNMENT': ASSIGNEE,
    'ESCALATION': MANAGER,
    'BREACHED': MANAGER,
}


def claim_alert(alert_id):
    """Write the alert key only if it does not exist yet. True = first time."""
    try:
        table.put_item(
            Item={'alert_id': alert_id, 'expires_at': int(time.time()) + TTL_SECONDS},
            ConditionExpression='attribute_not_exists(alert_id)',
        )
        return True
    except ClientError as err:
        if err.response['Error']['Code'] == 'ConditionalCheckFailedException':
            return False
        raise


def release_alert(alert_id):
    table.delete_item(Key={'alert_id': alert_id})


def build_email(ticket, alert, now):
    tid = ticket['ticket_id']
    created = parse_ts(ticket['created_at'])
    due = parse_ts(ticket['sla_due_at'])
    pct = percent_elapsed(created, due, now)
    subject = f"[{alert}] {tid} ({ticket['priority']}) - SLA {pct:.0f}% used"
    lines = [
        f'Alert type: {alert}',
        f'Ticket: {tid}',
        f"Priority: {ticket['priority']}",
        f"Assignment group: {ticket['assignment_group']}",
        f"Reassignment count: {ticket['reassignment_count']}",
        f'SLA due at: {due.isoformat()}',
        f'SLA used: {pct:.0f}%',
        '',
        'Please take action on this ticket.',
    ]
    return subject, '\n'.join(lines)


def send_email(ticket, alert, now):
    subject, body = build_email(ticket, alert, now)
    ses.send_email(
        Source=SENDER,
        Destination={'ToAddresses': [RECIPIENT[alert]]},
        Message={'Subject': {'Data': subject}, 'Body': {'Text': {'Data': body}}},
    )


def lambda_handler(event, context):
    now = datetime.now(timezone.utc)
    obj = s3.get_object(Bucket=BUCKET, Key=KEY)
    rows = csv.DictReader(io.StringIO(obj['Body'].read().decode('utf-8')))

    sent = skipped = failed = 0
    for ticket in rows:
        for alert in evaluate_ticket(ticket, now):
            alert_id = f"{ticket['ticket_id']}#{alert}"
            if not claim_alert(alert_id):
                skipped += 1
                continue
            try:
                send_email(ticket, alert, now)
                sent += 1
            except ClientError:
                logger.exception('Failed to send %s', alert_id)
                release_alert(alert_id)  # allow a retry on the next run
                failed += 1

    logger.info('Run complete: sent=%d skipped_duplicates=%d failed=%d', sent, skipped, failed)
    if failed:
        raise RuntimeError(f'{failed} alert(s) failed to send')
    return {'sent': sent, 'skipped': skipped, 'failed': failed}