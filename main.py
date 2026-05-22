from fastapi import FastAPI, Query, HTTPException
from typing import Optional, List
from datetime import datetime, date
import sqlite3
import os
import pandas as pd

app = FastAPI(title="Counterparty Analysis API", version="1.0.0")

DB_PATH = "counterparty.db"

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

@app.get("/")
async def root():
    return {
        "message": "Counterparty Analysis API",
        "endpoints": [
            "GET /counterparty/{id}",
            "GET /search?q=&date_from=&date_to=&amount_min=&amount_max=&page=&limit=",
            "GET /counterparty/{id}/anomalies",
            "GET /health"
        ]
    }

@app.get("/counterparty/{counterparty_id}")
async def get_counterparty(counterparty_id: str):
    if not os.path.exists(DB_PATH):
        raise HTTPException(status_code=500, detail="Database not found. Run: python scripts/load_data.py")
    
    conn = get_db()
    
    cursor = conn.execute(
        "SELECT COUNT(*) as cnt FROM transactions WHERE sender_id = ? OR receiver_id = ?",
        (counterparty_id, counterparty_id)
    )
    if cursor.fetchone()['cnt'] == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Counterparty not found")
    
    cursor = conn.execute("""
        SELECT 
            COALESCE(SUM(CASE WHEN sender_id = ? THEN amount_kzt ELSE 0 END), 0) as total_sent,
            COALESCE(SUM(CASE WHEN receiver_id = ? THEN amount_kzt ELSE 0 END), 0) as total_received,
            COUNT(*) as tx_count
        FROM transactions WHERE sender_id = ? OR receiver_id = ?
    """, (counterparty_id, counterparty_id, counterparty_id, counterparty_id))
    stats = cursor.fetchone()
    
    cursor = conn.execute("""
        SELECT 
            CASE WHEN sender_id = ? THEN receiver_id ELSE sender_id END as partner_id,
            SUM(amount_kzt) as total_volume,
            COUNT(*) as tx_count
        FROM transactions WHERE sender_id = ? OR receiver_id = ?
        GROUP BY partner_id ORDER BY total_volume DESC LIMIT 3
    """, (counterparty_id, counterparty_id, counterparty_id))
    
    top_partners = []
    for row in cursor.fetchall():
        top_partners.append({
            "id": row['partner_id'],
            "volume": row['total_volume'],
            "count": row['tx_count']
        })
    
    cursor = conn.execute("""
        SELECT 
            strftime('%Y-%m', date) as month,
            COALESCE(SUM(CASE WHEN sender_id = ? THEN amount_kzt ELSE 0 END), 0) as sent,
            COALESCE(SUM(CASE WHEN receiver_id = ? THEN amount_kzt ELSE 0 END), 0) as received
        FROM transactions WHERE sender_id = ? OR receiver_id = ?
        GROUP BY month ORDER BY month
    """, (counterparty_id, counterparty_id, counterparty_id, counterparty_id))
    
    monthly = []
    for row in cursor.fetchall():
        monthly.append({
            "month": row['month'],
            "sent": row['sent'],
            "received": row['received']
        })
    
    conn.close()
    
    return {
        "counterparty_id": counterparty_id,
        "total_volume_sent": stats['total_sent'],
        "total_volume_received": stats['total_received'],
        "transaction_count": stats['tx_count'],
        "top_3_partners": top_partners,
        "monthly_breakdown": monthly
    }

@app.get("/search")
async def search_transactions(
    q: str = Query(..., min_length=1, description="Search query"),
    date_from: Optional[str] = Query(None, description="Start date (YYYY-MM-DD)"),
    date_to: Optional[str] = Query(None, description="End date (YYYY-MM-DD)"),
    amount_min: Optional[float] = Query(None, ge=0, description="Minimum amount"),
    amount_max: Optional[float] = Query(None, ge=0, description="Maximum amount"),
    page: int = Query(1, ge=1, description="Page number"),
    limit: int = Query(20, ge=1, le=100, description="Items per page")
):
    if not os.path.exists(DB_PATH):
        raise HTTPException(status_code=500, detail="Database not found")
    
    conn = get_db()
    
    query = "SELECT id, sender_id, receiver_id, date, amount_kzt, description FROM transactions WHERE 1=1"
    params = []
    
    if q:
        query += " AND description LIKE ?"
        params.append(f"%{q}%")
    
    if date_from:
        query += " AND date >= ?"
        params.append(date_from)
    
    if date_to:
        query += " AND date <= ?"
        params.append(date_to)
    
    if amount_min:
        query += " AND amount_kzt >= ?"
        params.append(amount_min)
    
    if amount_max:
        query += " AND amount_kzt <= ?"
        params.append(amount_max)
    
    cursor = conn.execute(query, params)
    rows = cursor.fetchall()
    
    total = len(rows)
    total_pages = (total + limit - 1) // limit if total > 0 else 0
    offset = (page - 1) * limit
    
    cursor = conn.execute(query + " LIMIT ? OFFSET ?", params + [limit, offset])
    
    results = []
    for row in cursor.fetchall():
        results.append({
            "id": row['id'],
            "sender_id": row['sender_id'],
            "receiver_id": row['receiver_id'],
            "date": row['date'],
            "amount": row['amount_kzt'],
            "description": row['description']
        })
    
    conn.close()
    
    return {
        "total": total,
        "page": page,
        "limit": limit,
        "total_pages": total_pages,
        "results": results
    }

@app.get("/counterparty/{counterparty_id}/anomalies")
async def get_anomalies(counterparty_id: str):
    if not os.path.exists(DB_PATH):
        raise HTTPException(status_code=500, detail="Database not found")
    
    conn = get_db()
    
    cursor = conn.execute(
        "SELECT COUNT(*) as cnt FROM transactions WHERE sender_id = ? OR receiver_id = ?",
        (counterparty_id, counterparty_id)
    )
    if cursor.fetchone()['cnt'] == 0:
        conn.close()
        raise HTTPException(status_code=404, detail="Counterparty not found")
    
    anomalies = []
    
    cursor = conn.execute("""
        SELECT sender_id, SUM(amount_kzt) as amount
        FROM transactions WHERE receiver_id = ?
        GROUP BY sender_id ORDER BY amount DESC LIMIT 1
    """, (counterparty_id,))
    top_source = cursor.fetchone()
    
    if top_source:
        cursor2 = conn.execute("SELECT SUM(amount_kzt) as total FROM transactions WHERE receiver_id = ?", (counterparty_id,))
        total = cursor2.fetchone()['total']
        if total and total > 0:
            percentage = top_source['amount'] / total * 100
            if percentage > 70:
                anomalies.append({
                    "type": "incoming_concentration",
                    "severity": "high" if percentage > 85 else "medium",
                    "description": f"{percentage:.1f}% of incoming payments from single source",
                    "details": {
                        "source_id": top_source['sender_id'],
                        "percentage": round(percentage, 1),
                        "threshold": 70
                    }
                })
    
    cursor = conn.execute("""
        WITH monthly_volume AS (
            SELECT 
                strftime('%Y-%m', date) as month,
                SUM(amount_kzt) as volume
            FROM transactions
            WHERE sender_id = ? OR receiver_id = ?
            GROUP BY month
        )
        SELECT 
            month,
            volume,
            (SELECT AVG(volume) FROM monthly_volume m2 
             WHERE m2.month <= m1.month ORDER BY month DESC LIMIT 3) as avg_3month
        FROM monthly_volume m1
    """, (counterparty_id, counterparty_id))
    
    for row in cursor.fetchall():
        if row['avg_3month'] and row['volume'] > row['avg_3month'] * 3:
            anomalies.append({
                "type": "volume_spike",
                "severity": "high" if row['volume'] > row['avg_3month'] * 5 else "medium",
                "description": f"Volume spike in {row['month']}",
                "details": {
                    "month": row['month'],
                    "volume": row['volume'],
                    "avg_volume": round(row['avg_3month'], 2),
                    "spike_factor": round(row['volume'] / row['avg_3month'], 2)
                }
            })
    
    conn.close()
    
    return {
        "counterparty_id": counterparty_id,
        "anomalies": anomalies
    }

@app.get("/health")
async def health_check():
    if not os.path.exists(DB_PATH):
        return {"status": "unhealthy", "database": "not found"}
    
    conn = get_db()
    try:
        conn.execute("SELECT 1")
        conn.close()
        return {"status": "healthy", "database": "connected"}
    except:
        return {"status": "unhealthy", "database": "error"}
