import sys
import re
import ast
from pathlib import Path
from PyQt6 import uic
from PyQt6.QtWidgets import QApplication, QMainWindow, QMessageBox
from PyQt6.QtCore import Qt

BASE_DIR = Path(__file__).resolve().parent
UI_PATH = BASE_DIR / "calc.ui"
form_class = uic.loadUiType(str(UI_PATH))[0]


class SafeEvaluator(ast.NodeVisitor):
    """Restrict evaluation to arithmetic expressions."""

    ALLOWED_NODES = (
        ast.Expression,
        ast.BinOp,
        ast.UnaryOp,
        ast.Num,
        ast.Load,
        ast.Add,
        ast.Sub,
        ast.Mult,
        ast.Div,
        ast.Pow,
        ast.USub,
        ast.UAdd,
        ast.Mod,
        ast.FloorDiv,
    )

    def visit(self, node):
        if not isinstance(node, self.ALLOWED_NODES):
            raise ValueError(f"Unsupported expression: {type(node).__name__}")
        return super().visit(node)


def safe_eval(expr: str) -> float:
    tree = ast.parse(expr, mode="eval")
    SafeEvaluator().visit(tree)
    return eval(compile(tree, filename="", mode="eval"), {"__builtins__": {}}, {})


class Calculator(QMainWindow, form_class):
    def __init__(self):
        super().__init__()
        self.setupUi(self)
        self.expression = ""

        # 포커스를 메인 창이 받도록 해 키 입력을 직접 처리
        self.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.centralwidget.setFocusPolicy(Qt.FocusPolicy.StrongFocus)
        self.lineDisplay.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.setFocus()

        self._connect_number_buttons()
        self._connect_operator_buttons()
        self.btnClear.clicked.connect(self.clear)
        self.btnBackspace.clicked.connect(self.backspace)
        self.btnEquals.clicked.connect(self.calculate)
        self.btnSign.clicked.connect(self.toggle_sign)
        self.btnDot.clicked.connect(lambda: self.append_value("."))
        self.btnOpenParen.clicked.connect(lambda: self.append_value("("))
        self.btnCloseParen.clicked.connect(lambda: self.append_value(")"))
        self._update_display()

    def _connect_number_buttons(self):
        for digit, button in [
            ("0", self.btn0),
            ("1", self.btn1),
            ("2", self.btn2),
            ("3", self.btn3),
            ("4", self.btn4),
            ("5", self.btn5),
            ("6", self.btn6),
            ("7", self.btn7),
            ("8", self.btn8),
            ("9", self.btn9),
        ]:
            button.clicked.connect(lambda _, d=digit: self.append_value(d))

    def _connect_operator_buttons(self):
        operators = [
            ("+", self.btnPlus),
            ("-", self.btnMinus),
            ("×", self.btnMultiply),
            ("÷", self.btnDivide),
        ]
        for op, button in operators:
            button.clicked.connect(lambda _, o=op: self.append_value(o))

    def append_value(self, value: str):
        if self.expression == "0" and value.isdigit():
            self.expression = value
        else:
            self.expression += value
        self._update_display()

    def clear(self):
        self.expression = ""
        self._update_display()

    def backspace(self):
        self.expression = self.expression[:-1]
        self._update_display()

    def toggle_sign(self):
        if not self.expression:
            self.expression = "-"
            self._update_display()
            return

        match = re.search(r"(-?\d+\.?\d*|-?\.\d+)$", self.expression)
        if not match:
            self.expression += "-"
            self._update_display()
            return

        number = match.group(0)
        start, end = match.span()
        new_number = number[1:] if number.startswith("-") else f"-{number}"
        self.expression = self.expression[:start] + new_number + self.expression[end:]
        self._update_display()

    def calculate(self):
        if not self.expression:
            return

        normalized = (
            self.expression.replace("×", "*").replace("÷", "/").replace("^", "**")
        )

        try:
            result = safe_eval(normalized)
        except Exception as exc:  # noqa: BLE001
            QMessageBox.warning(self, "Error", f"잘못된 수식입니다.\n{exc}")
            return

        self.expression = str(result)
        self._update_display()

    def _update_display(self):
        self.lineDisplay.setText(self.expression if self.expression else "0")

    def keyPressEvent(self, event):
        key = event.key()
        text = event.text()

        if key in (Qt.Key.Key_Enter, Qt.Key.Key_Return):
            self.calculate()
        elif key == Qt.Key.Key_Equal or text == "=":
            # 키패드의 = 키를 계산 실행에 매핑
            self.calculate()
        elif key in (Qt.Key.Key_Backspace, Qt.Key.Key_Delete):
            self.backspace()
        elif key == Qt.Key.Key_Escape:
            self.clear()
        elif text in "0123456789.+-*/()":
            self.append_value(text)
        else:
            super().keyPressEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = Calculator()
    window.show()
    sys.exit(app.exec())
