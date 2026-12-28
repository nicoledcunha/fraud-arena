-- One row per payment. Features only use that payment and earlier ones (no peeking at the future).
WITH w AS (
    SELECT stream_id, ts, amount, is_attempt,
        ROW_NUMBER()            OVER by_time  AS n,
        ts - LAG(ts)            OVER by_time  AS gap,
        AVG(amount)             OVER previous AS usual_amount,
        AVG((ts % 1440) / 60.0) OVER previous AS usual_hour,
        COUNT(*)    OVER (PARTITION BY stream_id ORDER BY ts RANGE BETWEEN 60 PRECEDING AND CURRENT ROW)   AS last_hour,
        SUM(amount) OVER (PARTITION BY stream_id ORDER BY ts RANGE BETWEEN 1440 PRECEDING AND CURRENT ROW) AS day_spend,
        ts - MIN(ts) OVER (PARTITION BY stream_id, payee) AS payee_age  -- minutes since first payment to this payee
    FROM stream
    WINDOW by_time  AS (PARTITION BY stream_id ORDER BY ts),
           previous AS (PARTITION BY stream_id ORDER BY ts ROWS BETWEEN 40 PRECEDING AND 1 PRECEDING)
)
SELECT stream_id, is_attempt, n, amount,
       COALESCE(usual_amount, amount),
       MIN(ABS((ts % 1440) / 60.0 - COALESCE(usual_hour, 12)),
           24 - ABS((ts % 1440) / 60.0 - COALESCE(usual_hour, 12))),
       last_hour, day_spend, COALESCE(gap, 1440), payee_age = 0, payee_age
FROM w
ORDER BY stream_id, ts
