-- Query 1: Top 10 counterparty pairs by transaction volume
SELECT 
    sender_id,
    receiver_id,
    SUM(amount_kzt) as total_amount,
    COUNT(*) as transaction_count,
    ROUND(AVG(amount_kzt), 2) as avg_amount
FROM transactions
GROUP BY sender_id, receiver_id
ORDER BY total_amount DESC
LIMIT 10;

-- Query 2: Monthly rolling sum (3-month window) for each sender
SELECT 
    sender_id,
    strftime('%Y-%m', date) as month,
    SUM(amount_kzt) as monthly_amount,
    COUNT(*) as monthly_count,
    SUM(SUM(amount_kzt)) OVER (
        PARTITION BY sender_id 
        ORDER BY strftime('%Y-%m', date)
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ) as rolling_3month_sum,
    ROUND(AVG(SUM(amount_kzt)) OVER (
        PARTITION BY sender_id 
        ORDER BY strftime('%Y-%m', date)
        ROWS BETWEEN 2 PRECEDING AND CURRENT ROW
    ), 2) as rolling_3month_avg
FROM transactions
WHERE sender_id IS NOT NULL
GROUP BY sender_id, strftime('%Y-%m', date)
ORDER BY sender_id, month;

-- Query 3: Counterparties with >70% incoming payments from single source
WITH incoming_stats AS (
    SELECT 
        receiver_id,
        sender_id,
        SUM(amount_kzt) as incoming_amount,
        COUNT(*) as incoming_count,
        SUM(SUM(amount_kzt)) OVER (PARTITION BY receiver_id) as total_incoming
    FROM transactions
    WHERE receiver_id IS NOT NULL
    GROUP BY receiver_id, sender_id
)
SELECT 
    receiver_id as counterparty_id,
    sender_id as main_source_id,
    ROUND(incoming_amount, 2) as amount_from_source,
    ROUND(total_incoming, 2) as total_incoming,
    ROUND(incoming_amount / NULLIF(total_incoming, 0) * 100, 1) as concentration_percentage,
    incoming_count as transactions_from_source
FROM incoming_stats
WHERE (incoming_amount / NULLIF(total_incoming, 0) * 100) > 70
ORDER BY concentration_percentage DESC;