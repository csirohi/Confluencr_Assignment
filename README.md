# Payment Webhook Service

A simple FastAPI service for receiving and processing payment transaction webhooks.

## Tech Stack

- FastAPI - Web framework
- SQLite - Database (aiosqlite for async)
- FastAPI BackgroundTasks - Background processing
- Uvicorn - ASGI server

## Why This Architecture

This implementation prioritizes simplicity while meeting all assignment requirements:

- Single service (no Redis, no Celery workers, no PostgreSQL)
- SQLite provides persistent storage without external dependencies
- FastAPI BackgroundTasks handles async processing without additional infrastructure
- No external services means easier deployment and lower cost

Trade-off: BackgroundTasks runs in-process. If the server crashes during the 30-second processing window, pending tasks are lost. For this assessment, this is acceptable. For production, consider Celery + Redis + PostgreSQL.

## Prerequisites

- Python 3.11 or higher

## Local Setup

```bash
# Clone the repository
cd webhook-service

# Install dependencies
pip install -r requirements.txt

# Run the server
uvicorn main:app --reload
```

Server runs on http://localhost:8000

## Quick Verification (For Testers)

After starting the server, run this command to verify everything works:

```bash
python verify.py
```

This will automatically test all endpoints and show you the results.

Alternatively, you can test manually using these commands:

### Test 1: Check if server is running
Open your browser and go to: http://localhost:8000/

You should see:
```json
{
  "status": "HEALTHY",
  "current_time": "2024-01-15T10:30:00Z"
}
```

### Test 2: Send a test transaction
Open your terminal and run:

```bash
curl -X POST http://localhost:8000/v1/webhooks/transactions \
  -H "Content-Type: application/json" \
  -d '{"transaction_id":"txn_test_001","source_account":"acc_user_001","destination_account":"acc_merchant_001","amount":1000,"currency":"INR"}'
```

You should get a response immediately (within 1 second) saying the transaction is being processed.

### Test 3: Check transaction status
Wait 30 seconds, then run:

```bash
curl http://localhost:8000/v1/transactions/txn_test_001
```

The status should now show "PROCESSED" instead of "PROCESSING".

### What This Proves

1. The server accepts webhooks and responds quickly (under 500ms)
2. Transactions are stored in the database
3. Background processing works (30-second delay)
4. You can query transaction status anytime

## API Endpoints

### 1. Health Check

```bash
GET /
```

Response:
```json
{
  "status": "HEALTHY",
  "current_time": "2024-01-15T10:30:00Z"
}
```

### 2. Receive Transaction Webhook

```bash
POST /v1/webhooks/transactions
Content-Type: application/json
```

Request body:
```json
{
  "transaction_id": "txn_abc123def456",
  "source_account": "acc_user_789",
  "destination_account": "acc_merchant_456",
  "amount": 1500,
  "currency": "INR"
}
```

Response (202 Accepted):
```json
{
  "message": "Webhook received and processing queued",
  "transaction_id": "txn_abc123def456",
  "status": "PROCESSING"
}
```

### 3. Get Transaction Status

```bash
GET /v1/transactions/{transaction_id}
```

Response:
```json
[
  {
    "transaction_id": "txn_abc123def456",
    "source_account": "acc_user_789",
    "destination_account": "acc_merchant_456",
    "amount": 1500,
    "currency": "INR",
    "status": "PROCESSING",
    "created_at": "2024-01-15T10:30:00Z",
    "processed_at": null
  }
]
```

Status changes to "PROCESSED" after 30 seconds.

## Testing Guide

### Test 1: Health Check

```bash
curl http://localhost:8000/
```

Expected: 200 OK with status and timestamp

### Test 2: Send Webhook

```bash
curl -X POST http://localhost:8000/v1/webhooks/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "txn_test_001",
    "source_account": "acc_user_001",
    "destination_account": "acc_merchant_001",
    "amount": 1000,
    "currency": "INR"
  }'
```

Expected: 202 Accepted, response time under 500ms

### Test 3: Check Status (Immediately)

```bash
curl http://localhost:8000/v1/transactions/txn_test_001
```

Expected: Status is "PROCESSING"

### Test 4: Wait and Check Status (After 30 seconds)

```bash
curl http://localhost:8000/v1/transactions/txn_test_001
```

Expected: Status is "PROCESSED", processed_at has timestamp

### Test 5: Test Idempotency

Send the same webhook again:

```bash
curl -X POST http://localhost:8000/v1/webhooks/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "txn_test_001",
    "source_account": "acc_user_001",
    "destination_account": "acc_merchant_001",
    "amount": 1000,
    "currency": "INR"
  }'
```

Expected: 202 Accepted, no error, no duplicate processing

## Deployment

### Render.com (Recommended)

Option 1: Using render.yaml (Blueprint)

1. Push code to GitHub
2. Go to https://dashboard.render.com/blueprints
3. Click "New Blueprint Instance"
4. Connect your GitHub repository
5. Render will auto-detect render.yaml and configure the service
6. Click "Apply"
7. Wait for deployment to complete

Option 2: Manual Setup

1. Push code to GitHub
2. Go to https://dashboard.render.com/
3. Click "New" -> "Web Service"
4. Connect your GitHub repository
5. Configure:
   - Name: webhook-service
   - Runtime: Python 3
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `uvicorn main:app --host 0.0.0.0 --port $PORT`
6. Click "Create Web Service"
7. Wait for deployment (provides public URL)

### Testing Live Deployment

Replace `localhost:8000` with your Render URL:

```bash
# Health check
curl https://your-service-name.onrender.com/

# Send webhook
curl -X POST https://your-service-name.onrender.com/v1/webhooks/transactions \
  -H "Content-Type: application/json" \
  -d '{
    "transaction_id": "txn_live_001",
    "source_account": "acc_user_001",
    "destination_account": "acc_merchant_001",
    "amount": 5000,
    "currency": "INR"
  }'

# Check status
curl https://your-service-name.onrender.com/v1/transactions/txn_live_001
```

## Project Structure

```
webhook-service/
├── main.py              # FastAPI application
├── verify.py            # Automated verification script
├── requirements.txt     # Dependencies
├── render.yaml          # Render deployment config
├── .gitignore          # Git ignore rules
├── README.md           # Documentation
└── transactions.db     # SQLite database (auto-created)
```

## Assignment Requirements Checklist

- POST /v1/webhooks/transactions returns 202 Accepted
- Response time under 500ms
- GET / returns health status with current time
- GET /v1/transactions/{id} returns transaction array
- 30-second background processing delay
- Idempotent (no duplicate processing)
- Persistent storage (SQLite)
- Public GitHub repository
- Public API endpoint deployed on cloud
- README with instructions and technical choices

## Notes

- SQLite database is created automatically on first run
- Database file (`transactions.db`) is gitignored
- On Render free tier, SQLite is ephemeral (resets on redeploy)
- For production with persistent storage, consider PostgreSQL
