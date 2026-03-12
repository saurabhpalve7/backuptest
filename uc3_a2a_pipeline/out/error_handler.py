"""
ASPICE Traceability Header
--------------------------
Software Unit ID: ErrorHandler
Requirement IDs: [ER-01, FR-05]
"""
from __future__ import annotations

from models import (
    CalculationResultType,
    CalculationStatus,
    DEFAULT_ERROR_CATALOG,
    ERROR_GENERIC_INVALID_OPERATION,
    ErrorMessageType,
)


class ErrorHandler:
    """Maps arithmetic errors to deterministic user-facing messages."""

    def build_error_message(self, calculation_result: CalculationResultType) -> ErrorMessageType | None:
        # REQ_REF: ER-01 | DESC: Ignore OK messages and remain idle for non-error results
        if calculation_result.status == CalculationStatus.OK and calculation_result.error_code == 0:
            return None

        # REQ_REF: FR-05 | DESC: Convert arithmetic error result into displayable error message
        for entry in DEFAULT_ERROR_CATALOG.entries:
            if entry.error_code == calculation_result.error_code:
                return ErrorMessageType(
                    message_text=entry.message_text,
                    error_code=entry.error_code,
                    severity=entry.severity,
                )

        # REQ_REF: ER-01 | DESC: Unknown codes map to generic fail-safe invalid operation message
        return ErrorMessageType(
            message_text="Invalid operation",
            error_code=ERROR_GENERIC_INVALID_OPERATION,
            severity="error",
        )
