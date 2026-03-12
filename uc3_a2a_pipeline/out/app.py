"""
ASPICE Traceability Header
--------------------------
Software Unit ID: UserInterface
Requirement IDs: [UI-01, UI-02, FR-01, FR-02, FR-03, FR-04, FR-05, ER-01]
"""
from __future__ import annotations

import streamlit as st

from arithmetic_engine import ArithmeticEngine
from display_unit import DisplayUnit
from error_handler import ErrorHandler
from input_handler import InputHandler
from models import CalculationStatus


def _initialise_state() -> None:
    # REQ_REF: UI-01 | DESC: Initialize keypad-oriented UI state and component instances
    if "input_handler" not in st.session_state:
        st.session_state.input_handler = InputHandler()
    if "arithmetic_engine" not in st.session_state:
        st.session_state.arithmetic_engine = ArithmeticEngine()
    if "error_handler" not in st.session_state:
        st.session_state.error_handler = ErrorHandler()
    if "display_unit" not in st.session_state:
        st.session_state.display_unit = DisplayUnit()
    if "display_text" not in st.session_state:
        st.session_state.display_text = "0"
    if "display_mode" not in st.session_state:
        st.session_state.display_mode = "result"
    if "status_message" not in st.session_state:
        st.session_state.status_message = "Idle"


def _handle_digit(digit: str) -> None:
    # REQ_REF: FR-01 | DESC: Route numeric keypad selections to InputHandler
    try:
        buffer_state = st.session_state.input_handler.process_numeric_keypress(digit, 100)
        if buffer_state.operator_symbol:
            expression = f"{buffer_state.operand_a_text} {buffer_state.operator_symbol} {buffer_state.operand_b_text}".strip()
        else:
            expression = buffer_state.operand_a_text or "0"
        st.session_state.display_text = expression
        st.session_state.display_mode = "result"
        st.session_state.status_message = st.session_state.input_handler.last_status
    except ValueError as exc:
        st.session_state.display_text = str(exc)
        st.session_state.display_mode = "error"
        st.session_state.status_message = st.session_state.input_handler.last_status


def _handle_operator(operator_symbol: str) -> None:
    # REQ_REF: UI-01 | DESC: Route operator keypad selections to InputHandler with validation
    try:
        buffer_state = st.session_state.input_handler.process_operator_keypress(operator_symbol, 100)
        st.session_state.display_text = f"{buffer_state.operand_a_text} {buffer_state.operator_symbol}".strip()
        st.session_state.display_mode = "result"
        st.session_state.status_message = st.session_state.input_handler.last_status
    except ValueError as exc:
        st.session_state.display_text = str(exc)
        st.session_state.display_mode = "error"
        st.session_state.status_message = st.session_state.input_handler.last_status


def _calculate() -> None:
    # REQ_REF: FR-02 | DESC: Dispatch validated OperandPair to ArithmeticEngine and display successful result
    # REQ_REF: FR-03 | DESC: Dispatch validated OperandPair to ArithmeticEngine and display successful result
    # REQ_REF: FR-04 | DESC: Dispatch validated OperandPair to ArithmeticEngine and display successful result
    # REQ_REF: FR-05 | DESC: Dispatch validated OperandPair to ArithmeticEngine and protect divide-by-zero path
    try:
        operand_pair = st.session_state.input_handler.build_operand_pair()
        calculation_result = st.session_state.arithmetic_engine.compute(operand_pair)
        visual_output = st.session_state.display_unit.render_result(calculation_result)

        if calculation_result.status == CalculationStatus.OK and visual_output is not None:
            st.session_state.display_text = visual_output.display_text
            st.session_state.display_mode = visual_output.display_mode.value
            st.session_state.status_message = "Result published"
            return

        error_message = st.session_state.error_handler.build_error_message(calculation_result)
        error_visual = st.session_state.display_unit.render_error(error_message)
        st.session_state.display_text = error_visual.display_text
        st.session_state.display_mode = error_visual.display_mode.value
        st.session_state.status_message = "Error published"
    except ValueError as exc:
        st.session_state.display_text = str(exc)
        st.session_state.display_mode = "error"
        st.session_state.status_message = st.session_state.input_handler.last_status


def _clear() -> None:
    # REQ_REF: UI-01 | DESC: Provide keypad clear/reset behavior for new expression entry
    st.session_state.input_handler.reset()
    st.session_state.display_text = "0"
    st.session_state.display_mode = "result"
    st.session_state.status_message = "Idle"


def main() -> None:
    _initialise_state()

    st.set_page_config(page_title="Basic Calculator Agent", page_icon="🧮", layout="centered")
    st.title("Basic Calculator Agent")
    st.caption("ASPICE SWE.3 modular Streamlit implementation")

    display_container = st.container(border=True)
    with display_container:
        st.subheader("Display")
        if st.session_state.display_mode == "error":
            st.error(st.session_state.display_text)
        else:
            st.success(st.session_state.display_text)
        st.write(f"Status: {st.session_state.status_message}")

    st.subheader("Numeric Keypad")
    digit_rows = [("7", "8", "9"), ("4", "5", "6"), ("1", "2", "3"), ("0",)]
    for row in digit_rows:
        columns = st.columns(len(row))
        for index, digit in enumerate(row):
            if columns[index].button(digit, use_container_width=True, key=f"digit_{digit}"):
                _handle_digit(digit)

    st.subheader("Operator Keypad")
    operator_specs = [
        ("+ Add", "+"),
        ("- Subtract", "-"),
        ("* Multiply", "*"),
        ("/ Divide", "/"),
    ]
    operator_columns = st.columns(len(operator_specs))
    for index, (label, operator_symbol) in enumerate(operator_specs):
        if operator_columns[index].button(label, use_container_width=True, key=f"operator_{operator_symbol}"):
            _handle_operator(operator_symbol)

    action_col_a, action_col_b = st.columns(2)
    if action_col_a.button("= Calculate", use_container_width=True):
        _calculate()
    if action_col_b.button("C Clear", use_container_width=True):
        _clear()


if __name__ == "__main__":
    main()
