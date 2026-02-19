from fastapi import FastAPI, BackgroundTasks, HTTPException, status
from pydantic import BaseModel, Field
from typing import Optional
from datetime import datetime
import aiosqlite
import asyncio
import json

app = FastAPI(title="Webhook Service", version="1.0.0")

DB_PATH = "transactions.db"


class WebhookRequest(BaseModel):
    transaction_id: str
    source_account: str
    destination_account: str
    amount: float = Field(gt=0)
    currency: str = "INR"


class HealthResponse(BaseModel):
    status: str
    current_time: str


class TransactionResponse(BaseModel):
    transaction_id: str
    source_account: str
    destination_account: str
    amount: float
    currency: str
    status: str
    created_at: str
    processed_at: Optional[str] = None


async def init_db():
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute('''
            CREATE TABLE IF NOT EXISTS transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                transaction_id TEXT UNIQUE NOT NULL,
                source_account TEXT NOT NULL,
                destination_account TEXT NOT NULL,
                amount REAL NOT NULL,
                currency TEXT DEFAULT 'INR',
                status TEXT DEFAULT 'PROCESSING',
                created_at TEXT NOT NULL,
                processed_at TEXT
            )
        ''')
        await db.commit()


@app.on_event("startup")
async def startup():
    await init_db()


@app.get("/", response_model=HealthResponse)
async def health_check():
    return HealthResponse(
        status="HEALTHY",
        current_time=datetime.utcnow().isoformat() + "Z"
    )


async def process_transaction_task(transaction_id: str):
    await asyncio.sleep(30)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE transactions SET status = 'PROCESSED', processed_at = ? WHERE transaction_id = ?",
            (datetime.utcnow().isoformat() + "Z", transaction_id)
        )
        await db.commit()


@app.post("/v1/webhooks/transactions", status_code=status.HTTP_202_ACCEPTED)
async def receive_webhook(webhook: WebhookRequest, background_tasks: BackgroundTasks):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        
        cursor = await db.execute(
            "SELECT * FROM transactions WHERE transaction_id = ?",
            (webhook.transaction_id,)
        )
        existing = await cursor.fetchone()
        
        if existing:
            return {
                "message": "Webhook received and processing queued",
                "transaction_id": webhook.transaction_id,
                "status": existing["status"]
            }
        
        now = datetime.utcnow().isoformat() + "Z"
        await db.execute(
            """INSERT INTO transactions 
               (transaction_id, source_account, destination_account, amount, currency, status, created_at, processed_at)
               VALUES (?, ?, ?, ?, ?, 'PROCESSING', ?, NULL)""",
            (webhook.transaction_id, webhook.source_account, webhook.destination_account,
             webhook.amount, webhook.currency, now)
        )
        await db.commit()
    
    background_tasks.add_task(process_transaction_task, webhook.transaction_id)
    
    return {
        "message": "Webhook received and processing queued",
        "transaction_id": webhook.transaction_id,
        "status": "PROCESSING"
    }


@app.get("/v1/transactions/{transaction_id}")
async def get_transaction(transaction_id: str):
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        cursor = await db.execute(
            "SELECT * FROM transactions WHERE transaction_id = ?",
            (transaction_id,)
        )
        row = await cursor.fetchone()
        
        if not row:
            raise HTTPException(status_code=404, detail="Transaction not found")
        
        transaction = {
            "transaction_id": row["transaction_id"],
            "source_account": row["source_account"],
            "destination_account": row["destination_account"],
            "amount": row["amount"],
            "currency": row["currency"],
            "status": row["status"],
            "created_at": row["created_at"],
            "processed_at": row["processed_at"]
        }
        
        return [transaction]


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
