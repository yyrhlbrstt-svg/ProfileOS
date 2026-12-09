"""The getting-to-know-you questionnaire, one step at a time.

Eight short steps, each saved as it is left — a shop called away halfway
finds its answers when it comes back. At the end the answers set what they
can in the program, and the summary (answers and next steps) is shown, saved
to Documents and ready to send.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Qt, QUrl
from PySide6.QtGui import QDesktopServices, QGuiApplication
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDoubleSpinBox,
    QFrame,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from .. import shop_profile as sp
from ..core.logging_setup import get_logger
from .theme import METRICS

_log = get_logger("ui.shop_profile")


def _said(exc: BaseException, otherwise: str = "") -> str:
    """A storage failure's own Hebrew sentence; anything else in calm words."""
    from ..core.storage import StorageError

    if isinstance(exc, StorageError):
        return str(exc)
    return otherwise


class ShopProfileDialog(QDialog):
    """The questionnaire. ``answers`` holds what is on screen now."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("שאלון היכרות")
        self.setMinimumSize(760, 640)
        self.inputs: dict[str, Any] = {}
        self.summary_path = None
        self.problem_text = ""
        # A damaged answers file is said, and nothing is written over it.
        try:
            self.answers = sp.load_answers()
            self.can_save = True
        except Exception as exc:  # noqa: BLE001 - shown, and saving refused
            self.answers = {}
            self.can_save = False
            self.problem_text = ("התשובות הקודמות לא נקראו. " + _said(exc)
                                 + " אפשר לעבור על השאלון, אבל התשובות לא יישמרו עד שהקובץ "
                                 "ישוחזר מגיבוי (מסך ״מערכת״ ← גיבוי ושחזור).")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(*(METRICS.space(6),) * 4)
        outer.setSpacing(METRICS.space(3))

        self.step_label = QLabel("")
        self.step_label.setObjectName("PageSubtitle")
        self.title = QLabel("")
        self.title.setObjectName("WelcomeTitle")
        self.why = QLabel("")
        self.why.setObjectName("WelcomeLead")
        self.why.setWordWrap(True)
        outer.addWidget(self.step_label)
        outer.addWidget(self.title)
        outer.addWidget(self.why)

        self.pages = QStackedWidget()
        for section in sp.SECTIONS:
            self.pages.addWidget(self._section_page(section))
        self.pages.addWidget(self._summary_page())
        outer.addWidget(self.pages, 1)

        self.problem = QLabel(self.problem_text)
        self.problem.setObjectName("FieldError")
        self.problem.setWordWrap(True)
        outer.addWidget(self.problem)

        buttons = QHBoxLayout()
        self.next_button = QPushButton("הבא")
        self.next_button.setObjectName("Primary")
        # Enter in a field does not jump a step: only a click moves on.
        self.next_button.setAutoDefault(False)
        self.next_button.clicked.connect(self.next_step)
        self.back_button = QPushButton("הקודם")
        self.back_button.setAutoDefault(False)
        self.back_button.clicked.connect(self.previous_step)
        self.later_button = QPushButton("שמור והמשך אחר כך")
        self.later_button.setToolTip("התשובות יישמרו, והשאלון ייפתח מאותו מקום."
                                     if self.can_save else "")
        self.later_button.setAutoDefault(False)
        self.later_button.clicked.connect(self.save_and_close)
        buttons.addWidget(self.next_button)
        buttons.addWidget(self.back_button)
        buttons.addStretch(1)
        buttons.addWidget(self.later_button)
        outer.addLayout(buttons)
        self._show(sp.saved_step() if self.can_save else 0)

    # -- building --------------------------------------------------------- #
    def _section_page(self, section: sp.Section) -> QWidget:
        body = QFrame()
        body.setObjectName("Card")
        grid = QGridLayout(body)
        grid.setContentsMargins(*(METRICS.space(5),) * 4)
        grid.setHorizontalSpacing(METRICS.space(4))
        grid.setVerticalSpacing(METRICS.space(3))
        grid.setColumnStretch(1, 1)
        for row, question in enumerate(section.questions):
            caption = QLabel(question.label)
            caption.setObjectName("FieldLabel")
            caption.setWordWrap(True)
            # One label width on every step, so the fields do not jump.
            caption.setFixedWidth(METRICS.space(48))
            # Leading: the right-hand edge in Hebrew, next to its field.
            caption.setAlignment(Qt.AlignmentFlag.AlignTop | Qt.AlignmentFlag.AlignLeading)
            field = self._field(question)
            holder = QVBoxLayout()
            holder.setSpacing(METRICS.space(1))
            if isinstance(field, (QDoubleSpinBox, QComboBox)):
                # A short field sits at the start of its row, beside its label.
                # Absolute right: a number field is itself left-to-right.
                holder.addWidget(field, 0, Qt.AlignmentFlag.AlignRight
                                 | Qt.AlignmentFlag.AlignAbsolute)
            else:
                holder.addWidget(field)
            if question.hint:
                hint = QLabel(question.hint)
                hint.setObjectName("Hint")
                hint.setWordWrap(True)
                holder.addWidget(hint)
            grid.addWidget(caption, row, 0)
            grid.addLayout(holder, row, 1)
        grid.setRowStretch(len(section.questions), 1)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setWidget(body)
        return scroll

    def _field(self, question: sp.Question) -> QWidget:
        value = self.answers.get(question.key)
        if question.kind == sp.LONG:
            field = QPlainTextEdit(str(value or ""))
            field.setMaximumHeight(METRICS.space(24))
            field.setPlaceholderText(question.hint)
        elif question.kind == sp.CHOICE:
            field = QComboBox()
            field.addItem("— בחרו —", "")
            for option in question.options:
                field.addItem(option, option)
            index = field.findData(value) if value else 0
            field.setCurrentIndex(max(0, index))
            field.setMinimumWidth(METRICS.space(44))
        elif question.kind == sp.MULTI:
            field = QWidget()
            field.setObjectName("ChoiceGrid")
            boxes = QGridLayout(field)
            boxes.setContentsMargins(0, 0, 0, 0)
            boxes.setHorizontalSpacing(METRICS.space(4))
            chosen = set(value or [])
            checks = []
            for index, option in enumerate(question.options):
                box = QCheckBox(option)
                box.setChecked(option in chosen)
                boxes.addWidget(box, index // 2, index % 2)
                checks.append(box)
            field.checks = checks  # type: ignore[attr-defined]
        elif question.kind == sp.NUMBER:
            field = QDoubleSpinBox()
            field.setRange(0.0, question.high)
            # Whole numbers, but for a blade's width (4.2 mm).
            field.setDecimals(1 if question.key == "kerf" else 0)
            # Empty means not answered — never a zero that looks like an answer.
            field.setSpecialValueText("—")
            if question.unit:
                field.setSuffix(f" {question.unit}")
            field.setValue(float(value or 0.0))
            field.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
            field.setMaximumWidth(METRICS.space(44))
        else:
            field = QLineEdit(str(value or ""))
            if question.key in ("email", "review_link", "phone", "owner_phone",
                                "registration_number"):
                field.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.inputs[question.key] = field
        return field

    def _summary_page(self) -> QWidget:
        page = QWidget()
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(METRICS.space(3))
        self.summary_text = QPlainTextEdit()
        self.summary_text.setReadOnly(True)
        # Every paragraph right to left and to the right, bullets included.
        option = self.summary_text.document().defaultTextOption()
        option.setTextDirection(Qt.LayoutDirection.RightToLeft)
        option.setAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignAbsolute)
        self.summary_text.document().setDefaultTextOption(option)
        self.summary_text.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        layout.addWidget(self.summary_text, 1)
        row = QHBoxLayout()
        self.send_button = QPushButton("שלח בוואטסאפ")
        self.send_button.setObjectName("WhatsApp")
        self.send_button.clicked.connect(self.send)
        copy = QPushButton("העתק")
        copy.clicked.connect(self.copy)
        self.open_button = QPushButton("פתח את הקובץ")
        self.open_button.clicked.connect(self.open_file)
        row.addWidget(self.send_button)
        row.addWidget(copy)
        row.addWidget(self.open_button)
        row.addStretch(1)
        layout.addLayout(row)
        return page

    # -- reading ---------------------------------------------------------- #
    def read(self) -> dict[str, Any]:
        """What is on screen now, by question."""
        answers: dict[str, Any] = {}
        for key, field in self.inputs.items():
            if isinstance(field, QPlainTextEdit):
                answers[key] = field.toPlainText().strip()
            elif isinstance(field, QComboBox):
                answers[key] = field.currentData() or ""
            elif isinstance(field, QDoubleSpinBox):
                answers[key] = field.value()
            elif isinstance(field, QLineEdit):
                answers[key] = field.text().strip()
            else:
                answers[key] = [box.text() for box in field.checks if box.isChecked()]
        return {key: value for key, value in answers.items() if sp.answered(value)}

    # -- moving ----------------------------------------------------------- #
    def _show(self, index: int) -> None:
        self.pages.setCurrentIndex(index)
        sections = len(sp.SECTIONS)
        if index < sections:
            section = sp.SECTIONS[index]
            self.step_label.setText(f"שלב ⁦{index + 1}⁩ מתוך ⁦{sections}⁩")
            self.title.setText(section.title)
            self.why.setText(section.why)
            self.next_button.setText("סיום ועדכון ההגדרות" if index == sections - 1 else "הבא")
            self.next_button.setVisible(True)
            self.later_button.setText("שמור והמשך אחר כך" if self.can_save else "סגור")
            self.later_button.setVisible(True)
        else:
            done, total = sp.progress(self.answers)
            self.step_label.setText(f"נענו ⁦{done}⁩ מתוך ⁦{total}⁩ שאלות")
            self.title.setText("תודה — זה מה שלמדנו")
            self.why.setText("התשובות, מה הוגדר מהן בתוכנה, והצעדים הבאים שמתאימים לכם."
                             + (" הסיכום נשמר גם כקובץ בתיקיית המסמכים."
                                if self.summary_path is not None else ""))
            self.next_button.setVisible(False)
            self.later_button.setText("סגור")
            self.later_button.setVisible(True)
        self.back_button.setEnabled(index > 0)

    def _keep(self, finished: bool = False) -> bool:
        self.answers = self.read()
        if not self.can_save:
            return False
        index = self.pages.currentIndex()
        step = index if index < len(sp.SECTIONS) else None
        try:
            sp.save_answers(self.answers, finished=finished, step=step)
        except Exception as exc:  # noqa: BLE001 - said in the window
            self.problem.setText("התשובות לא נשמרו. " + _said(exc, "בדקו שיש מקום בדיסק ונסו שוב."))
            return False
        return True

    def _step_problem(self, index: int) -> str:
        """What on this step cannot be right, said on the step itself."""
        keys = {q.key for q in sp.SECTIONS[index].questions}
        return " ".join(text for key, text in sp.problems_by_question(self.answers).items()
                        if key in keys)

    def next_step(self) -> None:
        index = self.pages.currentIndex()
        said = self.problem.text()
        kept = self._keep()
        wrong = self._step_problem(index)
        if wrong and wrong != said:
            # Said once, on the step; pressing again moves on (it is not used).
            self.problem.setText(wrong)
            return
        if kept:
            self.problem.setText("")
        if index == len(sp.SECTIONS) - 1:
            self.finish()
            return
        self._show(index + 1)

    def previous_step(self) -> None:
        index = self.pages.currentIndex()
        if index < len(sp.SECTIONS):
            self._keep()
        self._show(max(0, min(index, len(sp.SECTIONS)) - 1))

    def save_and_close(self) -> None:
        if self.pages.currentIndex() < len(sp.SECTIONS):
            self._keep()
        self.accept()

    def reject(self) -> None:
        """Esc or the window's close: what was typed is kept, never dropped."""
        if self.pages.currentIndex() < len(sp.SECTIONS):
            self._keep()
        super().reject()

    def finish(self) -> None:
        """Set what the answers set, then show and keep the summary."""
        applied: list[str] = []
        notes: list[str] = []
        if self._keep(finished=True):
            try:
                from ..core.config import get_settings, save_settings

                settings = get_settings()
                applied = sp.apply_to_settings(self.answers, settings)
                if applied:
                    save_settings(settings)
                    if any(item == "פרטי העסק" for item in applied):
                        from ..branding import set_active_brand

                        set_active_brand("custom")
            except Exception as exc:  # noqa: BLE001 - the answers are kept; said
                applied = []
                _log.exception("Questionnaire settings not applied")
                notes.append("ההגדרות לא עודכנו. התשובות שמורות, ואפשר לסיים את השאלון שוב. "
                             + _said(exc, ""))
        else:
            notes.append(self.problem.text() or "השאלון לא נשמר.")
        text = sp.summary(self.answers, applied=applied)
        try:
            from .widgets import documents_dir

            self.summary_path = sp.write_summary(text, documents_dir(),
                                                 str(self.answers.get("name", "")))
        except Exception as exc:  # noqa: BLE001 - shown on screen either way
            self.summary_path = None
            _log.exception("Questionnaire summary file not written")
            notes.append("קובץ הסיכום לא נשמר. אפשר להעתיק אותו או לשלוח בוואטסאפ מכאן. "
                         + _said(exc, ""))
        self.summary_text.setPlainText(text)
        self.open_button.setEnabled(self.summary_path is not None)
        self.problem.setText(" ".join(notes))
        self._show(len(sp.SECTIONS))

    # -- sharing ---------------------------------------------------------- #
    def copy(self) -> None:
        QGuiApplication.clipboard().setText(self.summary_text.toPlainText())
        self.problem.setText("הסיכום הועתק — אפשר להדביק בוואטסאפ או במייל.")

    def send(self) -> None:
        from ..sharing import whatsapp_link

        QDesktopServices.openUrl(QUrl(whatsapp_link("", self.summary_text.toPlainText())))

    def open_file(self) -> None:
        if self.summary_path is not None:
            QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.summary_path)))


def ask(parent: QWidget | None = None) -> ShopProfileDialog:
    dialog = ShopProfileDialog(parent)
    dialog.exec()
    return dialog


__all__ = ["ShopProfileDialog", "ask"]
