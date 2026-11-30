import re
from difflib import SequenceMatcher
from .quantity_parser import WORDS, UNIT_LOOKUP, parse_quantity

CORRECTION_RE = re.compile(r"\b(?:nahi|nahin|matlab|actually|no)\b|नहीं|नहि", re.I)

def _quantity_matches(transcript: str):
    number = (
        r"(?<![A-Za-z0-9_])(?:"
        + "|".join(re.escape(w) for w in sorted(WORDS, key=len, reverse=True))
        + r"|\d+(?:[.,]\d+)?)(?![A-Za-z0-9_])"
    )
    unit = "|".join(re.escape(x) for x in sorted(UNIT_LOOKUP, key=len, reverse=True))
    pattern = re.compile(number + r"(?:\s+(?:" + unit + r"))?", re.I)
    return list(pattern.finditer(transcript))

def _aliases(product):
    values = [product.name]
    raw = product.aliases or ""
    values.extend(x.strip() for x in re.split(r"[,;|]", raw) if x.strip())
    return [x.lower() for x in values if x]

def _normalise(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^\w\s]", " ", value, flags=re.UNICODE)       
    return re.sub(r"\s+", " ", value).strip()


def _match_product(text, products):
    """Exact unique match first; otherwise return ranked, non-binding suggestions."""
    query = _normalise(text)
    if not query:
        return None, False, []

    exact_matches = []
    for product in products:
        for alias in _aliases(product):
            alias_norm = _normalise(alias)
            if alias_norm and re.search(r"(?<!\w)" + re.escape(alias_norm) + r"(?!\w)", query):
                exact_matches.append((len(alias_norm), product))

    if exact_matches:
        exact_matches.sort(key=lambda x: x[0], reverse=True)
        best_len = exact_matches[0][0]
        best_products = {m[1].id: m[1] for m in exact_matches if m[0] == best_len}
        if len(best_products) == 1:
            return next(iter(best_products.values())), False, []
        candidates = sorted(best_products.values(), key=lambda p: p.name.lower())
        return None, True, candidates[:3]

    # Fuzzy suggestions are never auto-selected. The shopkeeper must choose.
    query_tokens = set(query.split())
    scored = []
    for product in products:
        best_score = 0.0
        for alias in _aliases(product):
            alias_norm = _normalise(alias)
            if not alias_norm:
                continue
            alias_tokens = set(alias_norm.split())
            overlap = len(query_tokens & alias_tokens) / max(1, len(query_tokens | alias_tokens))
            ratio = SequenceMatcher(None, query, alias_norm).ratio()
            score = max(ratio, overlap)
            if query in alias_norm or alias_norm in query:
                score = max(score, 0.72)
            best_score = max(best_score, score)
        if best_score >= 0.34:
            scored.append((best_score, product))

    scored.sort(key=lambda pair: (-pair[0], pair[1].name.lower()))
    candidates, seen = [], set()
    for _, product in scored:
        if product.id not in seen:
            candidates.append(product)
            seen.add(product.id)
        if len(candidates) == 3:
            break
    return None, bool(candidates), candidates

def interpret_transcript(transcript: str, products, action: str = "stock_out"):
    if action not in {"stock_out", "stock_in", "unmet_demand"}:
        raise ValueError("Unsupported action. Use stock_out, stock_in, or unmet_demand.")

    matches = _quantity_matches(transcript)
    if not matches:
        return [], False

    candidates = []
    for index, match in enumerate(matches):
        end = matches[index + 1].start() if index + 1 < len(matches) else len(transcript)
        chunk = transcript[match.start():end].strip(" ,.")
        parsed = parse_quantity(chunk)
        if not parsed:
            continue

        product_phrase = chunk[len(parsed.source_text):].strip(" ,.")
        product, ambiguous, suggestions = _match_product(product_phrase, products)

        if ambiguous:
            item = {
                "product_id": None, "product_name": None,
                "quantity": parsed.normalized_value, "unit": parsed.normalized_unit,
                "action": action, "status": "needs_verification",
                "source_text": chunk,
                "message": "More than one product may match. Choose the exact product.",
                "candidate_products": [{"id": p.id, "name": p.name, "unit": p.unit} for p in suggestions]
            }
        elif product is None:
            item = {
                "product_id": None, "product_name": None,
                "quantity": parsed.normalized_value, "unit": parsed.normalized_unit,
                "action": action, "status": "needs_verification",
                "source_text": chunk,
                "message": "Product not found confidently. Choose a suggestion or select a product manually.",
                "candidate_products": [{"id": p.id, "name": p.name, "unit": p.unit} for p in suggestions]
            }
        else:
            item = {
                "product_id": product.id, "product_name": product.name,
                "quantity": parsed.normalized_value, "unit": parsed.normalized_unit,
                "action": action, "status": "ready",
                "source_text": chunk,
                "message": "Product and quantity matched. Review before confirming.",
                "candidate_products": []
            }

        # Store the text between this quantity and the next one. A correction
        # marker here links the next quantity to the previous mention.
        gap = transcript[match.end():matches[index + 1].start()] if index + 1 < len(matches) else ""
        candidates.append({"item": item, "correction_before_next": bool(CORRECTION_RE.search(gap))})

    # A correction replaces the immediately preceding mention only when both
    # mentions resolve to the same known product. Otherwise keep both and let
    # the shopkeeper verify rather than silently discard a possible item.
    filtered = []
    for candidate in candidates:
        item = candidate["item"]
        if filtered:
            previous = filtered[-1]
            same_known_product = (
                previous["product_id"] is not None
                and previous["product_id"] == item["product_id"]
            )
            if previous.pop("_correction_before_next", False) and same_known_product:
                filtered[-1] = item
                filtered[-1]["message"] = "Correction detected. Use this latest quantity; review before confirming."
                continue
            previous.pop("_correction_before_next", None)

        item["_correction_before_next"] = candidate["correction_before_next"]
        filtered.append(item)

    if filtered:
        filtered[-1].pop("_correction_before_next", None)

    ready = bool(filtered) and all(x["status"] == "ready" for x in filtered)
    return filtered, ready
