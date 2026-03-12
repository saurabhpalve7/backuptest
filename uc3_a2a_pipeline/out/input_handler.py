"""
ASPICE Traceability Header
--------------------------
Software Unit ID: InputHandler
Requirement IDs: [FR-01, FR-05, UI-01]
"""
from __future__ import annotations

from pydantic import ValidationError

from models import NumericKeyPressType, OperandBufferType, OperandPairType, OperatorKeyPressType


class InputHandler:
    """Handles keypad input buffering and expression packaging."""

    def __init__(self) -> None:
        self._buffer = OperandBufferType()
        self._last_status = "Idle"

    @property
    def buffer(self) -> OperandBufferType:
        return self._buffer

    @property
    def last_status(self) -> str:
        return self._last_status

    def reset(self) -> None:
        # REQ_REF: UI-01 | DESC: Reset keypad-backed operand buffer to idle state
        self._buffer = OperandBufferType()
        self._last_status = "Idle"

    def process_numeric_keypress(self, key_label: str, press_duration_ms: int) -> OperandBufferType:
        # REQ_REF: FR-01 | DESC: Validate numeric keypad input and append to active operand buffer
        try:
            key_press = NumericKeyPressType(
                key_label=key_label,
                key_code=ord(key_label),
                press_duration_ms=press_duration_ms,
            )
        except (TypeError, ValidationError, ValueError) as exc:
            self._last_status = f"invalid_input: {exc}"
            raise ValueError("Invalid numeric input") from exc

        if self._buffer.operator_symbol:
            updated_operand_b = f"{self._buffer.operand_b_text}{key_press.key_label}"
            self._buffer = OperandBufferType(
                operand_a_text=self._buffer.operand_a_text,
                operand_b_text=updated_operand_b,
                operator_symbol=self._buffer.operator_symbol,
            )
            self._last_status = "CollectingOperandB"
            return self._buffer

        updated_operand_a = f"{self._buffer.operand_a_text}{key_press.key_label}"
        self._buffer = OperandBufferType(
            operand_a_text=updated_operand_a,
            operand_b_text=self._buffer.operand_b_text,
            operator_symbol=self._buffer.operator_symbol,
        )
        self._last_status = "CollectingOperandA"
        return self._buffer

    def process_operator_keypress(self, operator_symbol: str, press_duration_ms: int) -> OperandBufferType:
        # REQ_REF: UI-01 | DESC: Accept operator input only after first operand contains at least one digit
        if not self._buffer.operand_a_text:
            self._last_status = "invalid_operation: operator before operand_a"
            raise ValueError("Operator entry requires operand_a to contain at least one digit")

        try:
            key_press = OperatorKeyPressType(
                operator_symbol=operator_symbol,
                key_code=ord(operator_symbol),
                press_duration_ms=press_duration_ms,
            )
        except (TypeError, ValidationError, ValueError) as exc:
            self._last_status = f"invalid_operation: {exc}"
            raise ValueError("Invalid operator input") from exc

        self._buffer = OperandBufferType(
            operand_a_text=self._buffer.operand_a_text,
            operand_b_text=self._buffer.operand_b_text,
            operator_symbol=key_press.operator_symbol,
        )
        self._last_status = "OperatorSelected"
        return self._buffer

    def build_operand_pair(self) -> OperandPairType:
        # REQ_REF: FR-05 | DESC: Emit complete OperandPair only when both operands and valid operator exist
        if not self._buffer.operand_a_text or not self._buffer.operand_b_text or not self._buffer.operator_symbol:
            self._last_status = "parse_error: partial expression"
            raise ValueError("Cannot emit partial expression")

        try:
            operand_pair = OperandPairType(
                operand_a=float(self._buffer.operand_a_text),
                operand_b=float(self._buffer.operand_b_text),
                operator_symbol=self._buffer.operator_symbol,
            )
        except (TypeError, ValidationError, ValueError) as exc:
            self._last_status = f"parse_error: {exc}"
            raise ValueError("Failed to build operand pair") from exc

        self._last_status = "ExpressionReady"
        return operand_pair
