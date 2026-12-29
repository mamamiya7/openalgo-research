"""Read-only FYERS equity funds for time-sensitive OpenAlgo Python entries.

The dashboard's cached clear balance is deliberately unchanged. Never add
collateral, credit limits or the total available balance to settled cash.
"""
from decimal import Decimal
from time import monotonic


def equity_cash(reply):
    if reply.get("s") != "ok" or reply.get("code") != 200:
        raise ValueError("Unconfirmed funds")
    fields = {}
    required = {"clear balance", "available balance", "fund transfer", "collaterals", "adhoc limit"}
    for item in reply["fund_limit"]:
        name = " ".join(item["title"].lower().split())
        if name not in required:
            continue
        value = Decimal(str(item["equityAmount"]))
        if name in fields or not value.is_finite():
            raise ValueError("Ambiguous equity balance")
        fields[name] = value.quantize(Decimal("0.01"))
    if fields.keys() != required:
        raise ValueError("Incomplete equity ledger")
    # The transfer may already be reflected in the available figure.
    # Use the lower of the cash breakdown and the available cash ceiling.
    cash = fields["clear balance"] + fields["fund transfer"]
    available = fields["available balance"] - max(0, fields["collaterals"]) - max(0, fields["adhoc limit"])
    return {"status": "success", "data": {"availablecash": str(max(0, min(cash, available)))}}


def entry_funds(api_key):
    """Use the existing OpenAlgo account resolver and bounded GET transport."""
    from database import auth_db
    from broker.fyers.api.data import get_api_response

    try:
        auth, broker = auth_db.get_auth_token_broker(api_key)
    finally:
        auth_db.db_session.remove()
    if not auth or broker != "fyers":
        return {"status": "error"}
    result = get_api_response("/api/v3/funds", auth, request_control={
        "max_attempts": 1, "deadline": monotonic() + 2.0})
    receipt = result.get("_history_receipt", {})
    if receipt.get("outcome") != "success":
        return {"status": "error", "code": receipt.get("http_status")}
    return equity_cash(result)
