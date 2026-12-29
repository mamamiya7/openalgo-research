"""Read-only crash checks. Deliberately stricter than routine restart checks."""

from time import monotonic

from utils.strategy_lease import LeaseBlocked

BOOKS = (
    ("/api/v3/orders", "orderBook"),
    ("/api/v3/tradebook", "tradeBook"),
    ("/api/v3/positions", "netPositions"),
    ("/api/v3/gtt/orders", "orderBook"),
)


def orderly_exit(state):
    """An intentional overnight carry may restart through normal reconciliation.

    Do not treat a cancel request as a confirmed cancellation. A hard crash
    never goes through this path and has the stricter settled() requirement.
    """
    if state.get("halt") is not None:
        return False
    for row in state["records"]:
        if row.get("buy", {}).get("terminal") is not True:
            return False
        if "sell" in row and row["sell"].get("terminal") is not True:
            return False
        if row.get("phase") in ("closed", "rejected") and row.get("remaining") == 0:
            continue
        if not (
            row.get("phase") == "protected"
            and row.get("remaining", 0) > 0
            and row.get("active_protection") is True
            and row.get("gtt_id")
            and not row.get("gtt_cancel_confirmed")
            and not row.get("exit_reason")
        ):
            return False
    return True


def settled(state):
    """Never silently adopt carry, reserve, pending or ambiguous order state."""
    if (
        not isinstance(state, dict)
        or state.get("halt", True) is not None
        or not isinstance(state.get("records"), list)
        or not isinstance(state.get("clocks"), dict)
        or type(state.get("cash_paise")) is not int
        or len(state["records"]) > 64
        or len(state["clocks"]) > 64
    ):
        return False
    for row in state["records"]:
        if (
            not isinstance(row, dict)
            or row.get("phase") not in ("closed", "rejected")
            or type(row.get("remaining")) is not int
            or row["remaining"] != 0
            or row.get("reserve_remaining") != 0
            or not isinstance(row.get("buy"), dict)
            or row["buy"].get("terminal") is not True
            or (
                "sell" in row
                and (not isinstance(row["sell"], dict) or row["sell"].get("terminal") is not True)
            )
        ):
            return False
    return True


def _session(key):
    from database import auth_db

    try:
        token, broker, account = auth_db.get_session_identity(key)
        if not token or broker != "fyers":
            raise LeaseBlocked("FYERS login unconfirmed")
        return token, broker, account
    finally:
        auth_db.db_session.remove()


def _verify_books(key, client, stop, read, session):
    def check():
        if stop.is_set():
            raise LeaseBlocked("Stop requested during recovery")

    check()
    identity = session(key)
    for endpoint, field in BOOKS:
        check()
        # Use the same bounded, rate-limited GET transport as entry funds.
        # A normalized empty list can also represent missing raw fields.
        reply = read(
            endpoint,
            identity[0],
            request_control={
                "max_attempts": 1,
                "deadline": monotonic() + 3,
                "check": check,
            },
        )
        receipt = reply.get("_history_receipt", {})
        if (
            receipt.get("outcome") != "success"
            or receipt.get("http_status") != 200
            or reply.get("s") != "ok"
            or reply.get("code") != 200
            or reply.get(field) != []
        ):
            raise LeaseBlocked(f"FYERS {endpoint.rsplit('/', 1)[1]} not confirmed empty ({field})")
    check()
    mode = client.analyzerstatus()
    if (
        mode.get("status") != "success"
        or mode["data"].get("mode") != "live"
        or mode["data"].get("analyze_mode") is not False
        or session(key) != identity
    ):
        raise LeaseBlocked("Session or routing changed during recovery")
    check()
    return True


def confirm_flat(state, key, client, stop):
    if not settled(state):
        raise LeaseBlocked("Prior checkpoint has unresolved exposure or an execution halt")
    from broker.fyers.api.data import get_api_response
    from utils.httpx_client import cleanup_httpx_client

    try:
        return _verify_books(key, client, stop, get_api_response, _session)
    except LeaseBlocked:
        raise
    except Exception as exc:
        raise LeaseBlocked("Broker verification unavailable. Keep execution blocked") from exc
    finally:
        cleanup_httpx_client()
