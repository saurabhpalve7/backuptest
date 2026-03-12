"""
ASPICE Traceability Header
--------------------------
Software Unit ID: DisplayUnit
Requirement IDs: [UI-02, FR-02, FR-03, FR-04, FR-05, ER-01]
"""
from __future__ import annotations

from models import (
    CalculationResultType,
    CalculationStatus,
    DisplayMode,
    ErrorMessageType,
    VisualOutputType,
)


class DisplayUnit:
    """Converts results and errors into renderable visual output."""

    def __init__(self) -> None:
        self._last_valid_result_text = "0"

    def render_result(self, calculation_result: CalculationResultType) -> VisualOutputType | None:
        # REQ_REF: UI-02 | DESC: Render numeric result only when calculation status is OK
        if calculation_result.status != CalculationStatus.OK:
            return None

        display_text = self._format_number(calculation_result.result_value)
        self._last_valid_result_text = display_text
        return VisualOutputType(
            display_text=display_text,
            display_mode=DisplayMode.RESULT,
            refresh_time_ms=50,
        )

    def render_error(self, error_message: ErrorMessageType | None) -> VisualOutputType:
        # REQ_REF: ER-01 | DESC: Present error-oriented visual output and suppress numeric rendering
        if error_message is None:
            return VisualOutputType(
                display_text=self._last_valid_result_text,
                display_mode=DisplayMode.RESULT,
                refresh_time_ms=50,
            )

        return VisualOutputType(
            display_text=error_message.message_text,
            display_mode=DisplayMode.ERROR,
            refresh_time_ms=50,
        )

    @staticmethod
    def _format_number(value: float) -> str:
        # REQ_REF: UI-02 | DESC: Format numeric result for user-visible display text
        if float(value).is_integer():
            return str(int(value))
        return f"{value:.12g}"
