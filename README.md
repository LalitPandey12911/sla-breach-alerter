# SLA Breach Alerter on AWS

A serverless system that checks support tickets every 15 minutes and emails a reminder, escalation or breach alert before an SLA is missed. Built with EventBridge, Lambda, S3, DynamoDB, SES and CloudWatch, and deployed with Terraform.

> **Note:** This is a personal learning project inspired by day-to-day ticket monitoring work. It uses only dummy data and is not connected to any employer or client system.

## The problem

Support teams track tickets that are close to breaching their SLA, tickets that have aged, and tickets that keep getting reassigned. Doing this by hand is slow and easy to miss. This project automates the follow-up.

## Architecture

```
EventBridge (every 15 min)
        |
        v
     Lambda (Python)
        |-- 1. Read tickets.csv ---------> S3
        |-- 2. Apply SLA rules (in code)
        |-- 3. Already sent? ------------> DynamoDB
        |-- 4. Send email ---------------> SES
        |-- 5. Write logs ---------------> CloudWatch Logs
                                                |
                                      Lambda error -> CloudWatch Alarm -> SNS -> email
```

![Architecture](docs/images/architecture.png)

## Alert rules

| Condition | Alert | Sent to |
|---|---|---|
| 75% or more of SLA time used | REMINDER | Assignee |
| 90% or more of SLA time used | ESCALATION | Manager |
| Past the SLA due time | BREACHED | Manager |
| 3 or more reassignments | REASSIGNMENT | Assignee |
| Ticket is resolved or closed | No alert | - |

## How it works

1. EventBridge triggers the Lambda function every 15 minutes.
2. Lambda reads `tickets.csv` from S3 and calculates how much SLA time each ticket has used.
3. For each alert that applies, Lambda writes a key such as `INC1002#REMINDER` to DynamoDB using a conditional write. If the key already exists, the alert is skipped, so nobody gets duplicate emails.
4. If the key is new, Lambda sends the email through SES. If sending fails, the key is deleted so the next run retries.
5. Logs go to CloudWatch. A CloudWatch alarm notifies me through SNS if the function errors.

## Tech stack

AWS Lambda (Python 3.12), EventBridge, S3, DynamoDB (with TTL), SES, CloudWatch, SNS, IAM (least privilege), Terraform, GitHub Actions, pytest.

## Project structure

```
lambda/            Lambda code (handler.py, sla_logic.py)
tests/             Unit tests for the SLA rules
scripts/           Dummy ticket generator
terraform/         Infrastructure as code
.github/workflows/ CI: tests and Terraform checks
```

## Deploy it yourself

Prerequisites: AWS account, AWS CLI, Terraform 1.5+, Python 3.11+, Git.

```bash
# 1. Run the unit tests
pip install pytest boto3
pytest -q

# 2. Create terraform/terraform.tfvars with three emails you can open
#    sender_email   = "you+sender@gmail.com"
#    assignee_email = "you+assignee@gmail.com"
#    manager_email  = "you+manager@gmail.com"

# 3. Deploy
cd terraform
terraform init
terraform apply
```

After applying, click the verification links AWS sends to each address (SES runs in sandbox mode) and confirm the SNS subscription email.

## Test it

```bash
python scripts/generate_tickets.py
aws s3 cp data/tickets.csv s3://<bucket_name>/tickets.csv
aws lambda invoke --function-name sla-alerter-fn out.json
```

Expected first run: `{"sent": 7, "skipped": 0, "failed": 0}`. Run it again and you should get `{"sent": 0, "skipped": 7, "failed": 0}`, which shows the duplicate protection working.

## Screenshots

| Alert emails | Duplicate protection |
|---|---|
| ![Emails](docs/images/emails.png) | ![Skipped](docs/images/skipped.png) |

| DynamoDB alert keys | Failure alarm email |
|---|---|
| ![DynamoDB](docs/images/dynamodb.png) | ![Alarm](docs/images/alarm.png) |

## Security notes

- Lambda's IAM role can only read one S3 object, write and delete items in one DynamoDB table, and send email from verified identities.
- The S3 bucket blocks all public access.
- No credentials are stored in the repo. Terraform state and `.tfvars` files are git-ignored.

## Cost

Everything used here costs very little at this scale. Run `terraform destroy` when you are not using it.

## Possible improvements

- Remote Terraform state in S3 with locking
- Dead-letter queue for failed invocations
- Per-priority SLA rules stored in SSM Parameter Store
- Group-to-email routing table in DynamoDB
- Pull tickets from a real ticketing API, with credentials in Secrets Manager
- `terraform plan` in CI using a GitHub OIDC role instead of stored keys

## Clean up

```bash
cd terraform
terraform destroy
```
