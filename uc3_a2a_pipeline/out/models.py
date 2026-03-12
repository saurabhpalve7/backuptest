"""
ASPICE Traceability Header
--------------------------
Software Unit ID: Models
Requirement IDs: [FR-01, FR-05, ER-01, UI-02]
"""
from __future__ import annotations

from enum import Enum
from math import isfinite
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator, model_validator


# REQ_REF: FR-01 | DESC: Supported keypad digits for validated numeric input
DIGIT_CHARACTERS = tuple("0123456789")
# REQ_REF: FR-02 | DESC: Supported arithmetic operators include addition path
# REQ_REF: FR-03 | DESC: Supported arithmetic operators include subtraction path
# REQ_REF: FR-04 | DESC: Supported arithmetic operators include multiplication path
# REQ_REF: FR-05 | DESC: Supported arithmetic operators include division path
SUPPORTED_OPERATORS = ("+", "-", "*", "/")
# REQ_REF: FR-05 | DESC: Deterministic divide-by-zero error code
ERROR_DIVIDE_BY_ZERO = 1001
# REQ_REF: ER-01 | DESC: Deterministic invalid-operator error code for invalid operations
ERROR_INVALID_OPERATOR = 1002
# REQ_REF: ER-01 | DESC: Deterministic generic error code for unknown invalid operations
ERROR_GENERIC_INVALID_OPERATION = 1999
# REQ_REF: FR-01 | DESC: Numeric keypad timing limit in milliseconds
MAX_KEYPRESS_DURATION_MS = 5000
# REQ_REF: FR-01 | DESC: Operand numeric domain from interface specification
OPERAND_MIN = -1_000_000_000.0
# REQ_REF: FR-01 | DESC: Operand numeric domain from interface specification
OPERAND_MAX = 1_000_000_000.0
# REQ_REF: FR-02 | DESC: Result numeric domain lower bound from interface specification
RESULT_MIN = -1_000_000_000_000_000_000.0
# REQ_REF: FR-02 | DESC: Result numeric domain upper bound from interface specification
RESULT_MAX = 1_000_000_000_000_000_000.0
# REQ_REF: UI-02 | DESC: Visual refresh limit in milliseconds
MAX_REFRESH_TIME_MS = 100


class CalculationStatus(str, Enum):
    OK = "OK"
    ERROR = "ERROR"


class SeverityLevel(str, Enum):
    WARNING = "warning"
    ERROR = "error"


class DisplayMode(str, Enum):
    RESULT = "result"
    ERROR = "error"


class NumericKeyPressType(BaseModel):
    """Validated numeric keypad event."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    key_label: str = Field(min_length=1, max_length=1)
    key_code: int = Field(ge=48, le=57)
    press_duration_ms: int = Field(ge=0, le=MAX_KEYPRESS_DURATION_MS)

    @field_validator("key_label")
    @classmethod
    def validate_digit_label(cls, value: str) -> str:
        # REQ_REF: FR-01 | DESC: Accept only digit keys 0..9 with one-character label
        if value not in DIGIT_CHARACTERS:
            raise ValueError("key_label must be a single digit 0..9")
        return value

    @model_validator(mode="after")
    def validate_key_code_matches_label(self) -> "NumericKeyPressType":
        # REQ_REF: FR-01 | DESC: key_code must match digit key_label ASCII value
        if self.key_code != ord(self.key_label):
            raise ValueError("key_code must match key_label ASCII code")
        return self


class OperatorKeyPressType(BaseModel):
    """Validated operator keypad event."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    operator_symbol: str = Field(min_length=1, max_length=1)
    key_code: int = Field(ge=42, le=47)
    press_duration_ms: int = Field(ge=0, le=MAX_KEYPRESS_DURATION_MS)

    @field_validator("operator_symbol")
    @classmethod
    def validate_operator_symbol(cls, value: str) -> str:
        # REQ_REF: FR-05 | DESC: Accept only supported operator symbols
        if value not in SUPPORTED_OPERATORS:
            raise ValueError("operator_symbol must be one of '+', '-', '*', '/'")
        return value

    @model_validator(mode="after")
    def validate_key_code_matches_symbol(self) -> "OperatorKeyPressType":
        # REQ_REF: FR-05 | DESC: key_code must match operator symbol ASCII value
        if self.key_code != ord(self.operator_symbol):
            raise ValueError("key_code must match operator_symbol ASCII code")
        return self


class OperandPairType(BaseModel):
    """Complete expression transferred to ArithmeticEngine."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    operand_a: float = Field(ge=OPERAND_MIN, le=OPERAND_MAX)
    operand_b: float = Field(ge=OPERAND_MIN, le=OPERAND_MAX)
    operator_symbol: str = Field(min_length=1, max_length=1)

    @field_validator("operand_a", "operand_b")
    @classmethod
    def validate_finite_operand(cls, value: float) -> float:
        # REQ_REF: FR-01 | DESC: Operand values must be finite within defined domain
        if not isfinite(value):
            raise ValueError("operand must be finite")
        return value

    @field_validator("operator_symbol")
    @classmethod
    def validate_operand_operator(cls, value: str) -> str:
        # REQ_REF: FR-05 | DESC: Operand pair must contain a supported operator symbol
        if value not in SUPPORTED_OPERATORS:
            raise ValueError("operator_symbol must be one of '+', '-', '*', '/'")
        return value


class CalculationResultType(BaseModel):
    """Result or deterministic arithmetic error."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    result_value: float = Field(ge=RESULT_MIN, le=RESULT_MAX)
    status: CalculationStatus
    error_code: int = Field(ge=0, le=9999)

    @field_validator("result_value")
    @classmethod
    def validate_finite_result(cls, value: float) -> float:
        # REQ_REF: FR-02 | DESC: Calculation result value must be finite within result range
        if not isfinite(value):
            raise ValueError("result_value must be finite")
        return value

    @model_validator(mode="after")
    def validate_status_error_consistency(self) -> "CalculationResultType":
        # REQ_REF: ER-01 | DESC: status and error_code shall remain consistent and deterministic
        if self.status == CalculationStatus.OK and self.error_code != 0:
            raise ValueError("error_code must be 0 when status='OK'")
        if self.status == CalculationStatus.ERROR and self.error_code <= 0:
            raise ValueError("error_code must be > 0 when status='ERROR'")
        return self


class ErrorMessageType(BaseModel):
    """Human-readable error message."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    message_text: str = Field(min_length=1, max_length=128)
    error_code: int = Field(ge=1000, le=9999)
    severity: SeverityLevel


class VisualOutputType(BaseModel):
    """Display payload for UI rendering."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    display_text: str = Field(min_length=1, max_length=128)
    display_mode: DisplayMode
    refresh_time_ms: int = Field(ge=0, le=MAX_REFRESH_TIME_MS)


class OperandBufferType(BaseModel):
    """Buffered expression text under construction."""

    model_config = ConfigDict(extra="forbid")

    operand_a_text: str = Field(default="", max_length=32)
    operand_b_text: str = Field(default="", max_length=32)
    operator_symbol: Literal["", "+", "-", "*", "/"] = ""

    @field_validator("operand_a_text", "operand_b_text")
    @classmethod
    def validate_operand_text(cls, value: str) -> str:
        # REQ_REF: FR-01 | DESC: Operand buffers allow only digits and optional decimal point
        if value.count(".") > 1:
            raise ValueError("operand text may contain at most one decimal point")
        allowed = set(DIGIT_CHARACTERS + (".",))
        if any(character not in allowed for character in value):
            raise ValueError("operand text may contain only digits and optional decimal point")
        return value


class ErrorCatalogEntry(BaseModel):
    """One deterministic error catalog mapping."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    error_code: int = Field(ge=1000, le=9999)
    message_text: str = Field(min_length=1, max_length=128)
    severity: SeverityLevel


class ErrorCatalogType(BaseModel):
    """Collection of deterministic error catalog entries."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    entries: list[ErrorCatalogEntry] = Field(min_length=2, max_length=16)


# REQ_REF: ER-01 | DESC: Deterministic error catalog with known mappings and fail-safe default
DEFAULT_ERROR_CATALOG = ErrorCatalogType(
    entries=[
        ErrorCatalogEntry(
            error_code=ERROR_DIVIDE_BY_ZERO,
            message_text="Division by zero is not allowed.",
            severity=SeverityLevel.ERROR,
        ),
        ErrorCatalogEntry(
            error_code=ERROR_INVALID_OPERATOR,
            message_text="Unsupported operator.",
            severity=SeverityLevel.ERROR,
        ),
        ErrorCatalogEntry(
            error_code=ERROR_GENERIC_INVALID_OPERATION,
            message_text="Invalid operation",
            severity=SeverityLevel.ERROR,
        ),
    ]
)
