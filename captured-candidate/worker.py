from db import connect


def process_next_report():
    # The row is the durable queue item. The result commits with its status.
    with connect() as db:
        job = db.execute(
            "SELECT id, tenant, month FROM reports WHERE status = 'pending' "
            "ORDER BY id LIMIT 1 FOR UPDATE SKIP LOCKED"
        ).fetchone()
        if job is None:
            return False
        total = db.execute(
            "SELECT COALESCE(SUM(amount_cents), 0) AS cents FROM invoices "
            "WHERE tenant = %s AND month = %s",
            (job["tenant"], job["month"]),
        ).fetchone()
        db.execute(
            "UPDATE reports SET status = 'complete', "
            "result = jsonb_build_object('total_cents', %s::bigint) WHERE id = %s",
            (total["cents"], job["id"]),
        )
    return True


if __name__ == "__main__":
    while process_next_report():
        pass
