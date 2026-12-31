"""Controlled, menu-grounded natural language order parser with strict Pydantic schema validation.

Safety guarantees:
- Never invents dishes outside the active PostgreSQL menu catalog.
- Rejects sold-out items explicitly.
- Extracts integer quantities (digits or words one..ten) and available modifiers.
- Never modifies prices, discounts, or payment records.
- Always requires explicit customer confirmation before an order is placed.
"""
from __future__ import annotations

import re
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field

from app.models.menu import MenuItem

WORD_NUMBERS: dict[str, int] = {
    "a": 1,
    "an": 1,
    "one": 1,
    "two": 2,
    "three": 3,
    "four": 4,
    "five": 5,
    "six": 6,
    "seven": 7,
    "eight": 8,
    "nine": 9,
    "ten": 10,
}


class AIParsedModifier(BaseModel):
    modifier_id: str
    name: str
    price_delta: str


class AIParsedItem(BaseModel):
    menu_item_id: str
    name: str
    quantity: int = Field(ge=1, le=25)
    unit_price: str
    gst_rate: str
    modifiers: list[AIParsedModifier] = Field(default_factory=list)


class AIRejectedItem(BaseModel):
    requested_text: str
    reason: Literal["sold_out", "not_on_menu", "ambiguous"]
    detail: str


class AIParsedOrderSchema(BaseModel):
    status: Literal["ready_for_confirmation", "needs_clarification", "no_match"]
    requires_customer_confirmation: Literal[True] = True
    items: list[AIParsedItem] = Field(default_factory=list)
    rejected: list[AIRejectedItem] = Field(default_factory=list)
    clarification_questions: list[str] = Field(default_factory=list)
    estimated_subtotal: str = "0.00"
    parser_mode: str = "grounded_menu_parser_v1"


def _extract_quantity_before(text: str, match_start: int) -> int:
    prefix = text[:match_start].strip()
    if not prefix:
        return 1
    tokens = re.findall(r"[a-z0-9]+", prefix.lower())
    if not tokens:
        return 1
    # Check up to 2 tokens immediately before the dish name (skip fillers like "plate", "x")
    for token in reversed(tokens[-2:]):
        if token.isdigit():
            val = int(token)
            return max(1, min(val, 25))
        if token in WORD_NUMBERS:
            return WORD_NUMBERS[token]
    return 1


def parse_natural_language_order(raw_prompt: str, menu_items: list[MenuItem]) -> AIParsedOrderSchema:
    cleaned = re.sub(r"\s+", " ", raw_prompt.strip())
    if not cleaned:
        return AIParsedOrderSchema(
            status="no_match",
            clarification_questions=["Please tell us which dishes and quantities you would like to order."],
        )

    lowered = cleaned.lower()
    matched_items: list[AIParsedItem] = []
    rejected: list[AIRejectedItem] = []
    questions: list[str] = []
    consumed_spans: list[tuple[int, int]] = []

    # Sort longest names first so "Chicken Dum Biryani" matches before "Biryani"
    sorted_menu = sorted(menu_items, key=lambda m: len(m.name), reverse=True)

    for dish in sorted_menu:
        dish_lower = dish.name.lower()
        match = re.search(rf"\b{re.escape(dish_lower)}\b", lowered)
        if not match:
            continue
        span = match.span()
        if any(not (span[1] <= s or span[0] >= e) for s, e in consumed_spans):
            continue
        consumed_spans.append(span)

        qty = _extract_quantity_before(lowered, span[0])

        if dish.is_sold_out:
            rejected.append(
                AIRejectedItem(
                    requested_text=dish.name,
                    reason="sold_out",
                    detail=f"'{dish.name}' is currently sold out and cannot be ordered.",
                )
            )
            questions.append(f"'{dish.name}' is sold out. Would you like to choose another dish?")
            continue

        # Detect any available modifiers mentioned explicitly in the prompt
        matched_mods: list[AIParsedModifier] = []
        for mod in dish.modifiers:
            if not mod.is_available:
                continue
            if re.search(rf"\b{re.escape(mod.name.lower())}\b", lowered):
                matched_mods.append(
                    AIParsedModifier(
                        modifier_id=mod.id,
                        name=mod.name,
                        price_delta=str(mod.price_delta),
                    )
                )

        matched_items.append(
            AIParsedItem(
                menu_item_id=dish.id,
                name=dish.name,
                quantity=qty,
                unit_price=str(dish.price),
                gst_rate=str(dish.gst_rate),
                modifiers=matched_mods,
            )
        )

    # Flag suspicious unrecognized clause segments (split by comma / "and")
    clauses = [c.strip() for c in re.split(r",|\band\b|\bplus\b", lowered) if c.strip()]
    for clause in clauses:
        stripped = re.sub(
            r"\b(i|want|would|like|please|give|me|add|order|with|a|an|one|two|three|four|five|six|seven|eight|nine|ten|\d+|extra|plates?|of)\b",
            "",
            clause,
        ).strip()
        if not stripped:
            continue
        matches_known_dish = any(d.name.lower() in clause for d in menu_items)
        matches_known_mod = any(
            m.name.lower() in clause for d in menu_items for m in d.modifiers
        )
        if not matches_known_dish and not matches_known_mod:
            rejected.append(
                AIRejectedItem(
                    requested_text=clause,
                    reason="not_on_menu",
                    detail=f"'{clause}' is not on the Spice Route Kitchen menu and was not invented.",
                )
            )
            questions.append(f"We could not find '{clause}' on our menu. Could you clarify or pick an available dish?")

    subtotal = Decimal("0.00")
    for item in matched_items:
        mod_sum = sum((Decimal(m.price_delta) for m in item.modifiers), Decimal("0.00"))
        subtotal += (Decimal(item.unit_price) + mod_sum) * Decimal(item.quantity)

    if matched_items and not rejected:
        status_val: Literal["ready_for_confirmation", "needs_clarification", "no_match"] = "ready_for_confirmation"
    elif matched_items and rejected:
        status_val = "needs_clarification"
    else:
        status_val = "no_match"
        if not questions:
            questions.append("No matching dishes were found on our menu. Please rephrase your order.")

    # Validate output strictly against Pydantic schema
    return AIParsedOrderSchema.model_validate(
        {
            "status": status_val,
            "requires_customer_confirmation": True,
            "items": [it.model_dump() for it in matched_items],
            "rejected": [rj.model_dump() for rj in rejected],
            "clarification_questions": questions,
            "estimated_subtotal": f"{subtotal:.2f}",
            "parser_mode": "grounded_menu_parser_v1",
        }
    )
