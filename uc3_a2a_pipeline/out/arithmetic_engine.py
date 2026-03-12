"""
ASPICE Traceability Header
--------------------------
Software Unit ID: ArithmeticEngine
Requirement IDs: [FR-02, FR-03, FR-04, FR-05, ER-01]
"""
from __future__ import annotations

from pydantic import ValidationError

from models import (
    CalculationResultType,
    CalculationStatus,
    ERROR_DIVIDE_BY_ZERO,
    ERROR_INVALID_OPERATOR,
    OperandPairType,
)


class ArithmeticEngine:
    """Validates and executes arithmetic operations."""

    def compute(self, operand_pair: OperandPairType) -> CalculationResultType:
        # REQ_REF: FR-05 | DESC: Validate complete expression before deterministic execution
        try:
            validated_pair = OperandPairType.model_validate(operand_pair)
        except ValidationError as exc:
            return CalculationResultType(result_value=0.0, status=CalculationStatus.ERROR, error_code=ERROR_INVALID_OPERATOR)

        if validated_pair.operator_symbol == "+":
            # REQ_REF: FR-02 | DESC: Perform addition between two numeric values
            result_value = validated_pair.operand_a + validated_pair.operand_b
            return CalculationResultType(result_value=result_value, status=CalculationStatus.OK, error_code=0)

        if validated_pair.operator_symbol == "-":
            # REQ_REF: FR-03 | DESC: Perform subtraction between two numeric values
            result_value = validated_pair.operand_a - validated_pair.operand_b
            return CalculationResultType(result_value=result_value, status=CalculationStatus.OK, error_code=0)

        if validated_pair.operator_symbol == "*":
            # REQ_REF: FR-04 | DESC: Perform multiplication between two numeric values
            result_value = validated_pair.operand_a * validated_pair.operand_b
            return CalculationResultType(result_value=result_value, status=CalculationStatus.OK, error_code=0)

        if validated_pair.operator_symbol == "/":
            # REQ_REF: FR-05 | DESC: Prevent division by zero and emit deterministic code 1001
            if validated_pair.operand_b == 0.0:
                return CalculationResultType(
                    result_value=0.0,
                    status=CalculationStatus.ERROR,
                    error_code=ERROR_DIVIDE_BY_ZERO,
                )
            result_value = validated_pair.operand_a / validated_pair.operand_b
            return CalculationResultType(result_value=result_value, status=CalculationStatus.OK, error_code=0)

        # REQ_REF: ER-01 | DESC: Unsupported operator shall emit deterministic invalid operation code
        return CalculationResultType(result_value=0.0, status=CalculationStatus.ERROR, error_code=ERROR_INVALID_OPERATOR)
