import json
import re
from pathlib import Path

ORDERS_PATH = Path(__file__).resolve().parent.parent / "data" / "orders.json"
KB_PATH = ORDERS_PATH.parent / "kb"


def search_kb(query, top_k=3):
    """Find fictional store policies by keyword overlap; no model call needed."""
    if not isinstance(query, str) or not query.strip():
        return {"error": "Provide a search query."}
    if type(top_k) is not int or not 1 <= top_k <= 3:
        return {"error": "top_k must be an integer between 1 and 3."}

    # Ignore common words so 'What is the return policy?' matches useful terms.
    stop_words = {"a", "an", "and", "are", "can", "do", "for", "how", "i",
                  "in", "is", "it", "my", "of", "on", "the", "to", "what", "you"}
    terms = set(re.findall(r"[a-z0-9]+", query.casefold())) - stop_words
    matches = []
    try:
        paths = sorted(KB_PATH.glob("*.md"))
        if not paths:
            return {"error": "Support documents are currently unavailable."}
        for path in paths:
            content = path.read_text(encoding="utf-8")
            words = set(re.findall(r"[a-z0-9]+", content.casefold()))
            score = len(terms & words)
            if score:
                matches.append({"title": content.splitlines()[0].lstrip("# "),
                                "source": path.name, "content": content, "score": score})
    except OSError:
        return {"error": "Support documents are currently unavailable."}

    matches.sort(key=lambda document: document["score"], reverse=True)
    return {"documents": matches[:top_k]}

def lookup_order(order_number=None, email=None, name=None):
    identifiers = {
        "order_number": order_number,
        "email": email,
        "name": name,
    }

    provided = {}
    for field, value in identifiers.items():
        if value is not None:
            if not isinstance(value, str):
                return {"error": f"{field} must be text."}
            if value.strip():
                provided[field] = value.strip().casefold()

    if not provided:
        return {"error": "Provide an order number, email, or customer name."}

    
    try:
        orders = json.loads(ORDERS_PATH.read_text())
    except (OSError, json.JSONDecodeError):
        return {"error": "Order data is currently unavailable."}


    matches = []

    for order in orders:
        if all(
            str(order.get(field, "")).strip().casefold() == value
            for field, value in provided.items()
        ):
            matches.append(order)

    if not matches:
        return {"error": "No orders found matching those details."}

    return {"orders": matches}
