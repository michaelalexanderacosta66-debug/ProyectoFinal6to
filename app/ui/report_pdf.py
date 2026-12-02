from pathlib import Path

from PySide6.QtCore import QIODevice, QMarginsF, QRectF, QSaveFile, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontMetricsF,
    QPageLayout,
    QPageSize,
    QPainter,
    QPdfWriter,
    QPen,
)
from PySide6.QtSvg import QSvgRenderer

from app.ui.fonts import register_ui_font
from core.models import Evaluation, PlanItem


_INK = QColor("#000000")
_MUTED = QColor("#555555")
_CARD_BACKGROUND = QColor("#f7f7f7")
_CARD_BORDER = QColor("#d0d0d0")


def export_evaluation_pdf(evaluation: Evaluation, destination: str | Path) -> None:
    font_family = register_ui_font()
    output = QSaveFile(str(destination))
    if not output.open(QIODevice.OpenModeFlag.WriteOnly):
        raise OSError(output.errorString())

    writer = QPdfWriter(output)
    writer.setTitle("Plan personal de bienestar")
    writer.setCreator("Kiosco de Bienestar")
    writer.setResolution(72)
    writer.setPageLayout(
        QPageLayout(
            QPageSize(QPageSize.PageSizeId.A4),
            QPageLayout.Orientation.Portrait,
            QMarginsF(14, 14, 14, 14),
        )
    )

    painter = QPainter(writer)
    if not painter.isActive():
        raise RuntimeError("No se pudo iniciar la generación del PDF.")
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    page_rect = writer.pageLayout().paintRect(QPageLayout.Unit.Point)
    fonts = _report_fonts(font_family)
    page_number = 1
    content_top = _draw_header(painter, page_rect, fonts["kicker"])
    content_bottom = page_rect.bottom() - 34

    title_height = _wrapped_height("Tu plan de bienestar", fonts["title"], page_rect.width())
    _draw_wrapped_text(
        painter,
        QRectF(page_rect.left(), content_top, page_rect.width(), title_height),
        "Tu plan de bienestar",
        fonts["title"],
        _INK,
    )
    y = content_top + title_height + 2
    subtitle = (
        "Ideas prácticas para adaptar a tu rutina · "
        f"{evaluation.created_at:%d/%m/%Y}"
    )
    subtitle_height = _draw_wrapped_text(
        painter,
        QRectF(page_rect.left(), y, page_rect.width(), 20),
        subtitle,
        fonts["small"],
        _MUTED,
    )
    y += subtitle_height + 16
    y = _draw_metrics(painter, page_rect.left(), y, page_rect.width(), evaluation, fonts)
    y += 12
    interpretation_height = _draw_wrapped_text(
        painter,
        QRectF(page_rect.left(), y, page_rect.width(), 46),
        evaluation.bmi_interpretation,
        fonts["body"],
        _MUTED,
    )
    y += interpretation_height + 18
    y = _draw_section_heading(painter, page_rect.left(), y, "Ideas para tu semana", fonts["section"])
    y += 8

    for item in evaluation.wellness_plan:
        card_height = _plan_card_height(item, page_rect.width(), fonts)
        if y + card_height > content_bottom:
            _draw_footer(painter, page_rect, page_number, fonts["small"])
            if not writer.newPage():
                raise RuntimeError("No se pudo crear una página del PDF.")
            page_number += 1
            content_top = _draw_header(painter, page_rect, fonts["kicker"])
            continuation_height = _draw_wrapped_text(
                painter,
                QRectF(page_rect.left(), content_top, page_rect.width(), 30),
                "Tu plan de bienestar · continuación",
                fonts["section"],
                _INK,
            )
            y = content_top + continuation_height + 14
        _draw_plan_card(
            painter,
            QRectF(page_rect.left(), y, page_rect.width(), card_height),
            item,
            fonts,
        )
        y += card_height + 8

    disclaimer = (
        "Este material es educativo y no es una puntuación clínica, diagnóstico, "
        "dieta ni tratamiento. Las sugerencias son opcionales: ajústalas a tus "
        "circunstancias. Si tienes una inquietud de salud, conversa con un "
        "profesional. Para menores, el IMC por sí solo no clasifica el crecimiento."
    )
    disclaimer_height = _wrapped_height(disclaimer, fonts["small"], page_rect.width())
    if y + disclaimer_height + 22 > content_bottom:
        _draw_footer(painter, page_rect, page_number, fonts["small"])
        if not writer.newPage():
            raise RuntimeError("No se pudo crear una página del PDF.")
        page_number += 1
        content_top = _draw_header(painter, page_rect, fonts["kicker"])
        y = content_top + 12

    painter.setPen(QPen(_CARD_BORDER, 1))
    painter.drawLine(
        page_rect.left(),
        y,
        page_rect.right(),
        y,
    )
    _draw_wrapped_text(
        painter,
        QRectF(page_rect.left(), y + 10, page_rect.width(), disclaimer_height),
        disclaimer,
        fonts["small"],
        _MUTED,
    )
    _draw_footer(painter, page_rect, page_number, fonts["small"])
    painter.end()
    del painter
    del writer

    if not output.commit():
        raise OSError(output.errorString())


def _report_fonts(family: str) -> dict[str, QFont]:
    return {
        "kicker": QFont(family, 8),
        "small": QFont(family, 9),
        "body": QFont(family, 10),
        "title": QFont(family, 25),
        "section": QFont(family, 16),
        "card_title": QFont(family, 12),
        "focus": QFont(family, 8),
        "cadence": QFont(family, 9),
    }


def _draw_header(
    painter: QPainter,
    page_rect: QRectF,
    kicker_font: QFont,
) -> float:
    logo_path = Path(__file__).with_name("logo.svg")
    logo = QSvgRenderer(str(logo_path))
    if not logo.isValid():
        raise RuntimeError(f"No se pudo cargar el logo del informe: {logo_path}")

    logo_size = logo.defaultSize()
    logo_width = min(210.0, page_rect.width() * 0.55)
    logo_height = logo_width * logo_size.height() / logo_size.width()
    logo.render(
        painter,
        QRectF(page_rect.left(), page_rect.top(), logo_width, logo_height),
    )
    painter.setFont(kicker_font)
    painter.setPen(_MUTED)
    painter.drawText(
        QRectF(
            page_rect.left() + page_rect.width() * 0.58,
            page_rect.top(),
            page_rect.width() * 0.42,
            logo_height,
        ),
        Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter,
        "ORIENTACIÓN PREVENTIVA",
    )
    line_y = page_rect.top() + logo_height + 12
    painter.setPen(QPen(_INK, 1.5))
    painter.drawLine(page_rect.left(), line_y, page_rect.right(), line_y)
    return line_y + 15


def _draw_metrics(
    painter: QPainter,
    x: float,
    y: float,
    width: float,
    evaluation: Evaluation,
    fonts: dict[str, QFont],
) -> float:
    gap = 8.0
    card_width = (width - 2 * gap) / 3
    card_height = 58.0
    metrics = (
        ("PESO", f"{evaluation.measurements.weight_kg:.1f} kg"),
        ("ESTATURA", f"{evaluation.measurements.height_cm:.1f} cm"),
        ("IMC INFORMATIVO", f"{evaluation.bmi:.1f}"),
    )
    for index, (label, value) in enumerate(metrics):
        left = x + index * (card_width + gap)
        rect = QRectF(left, y, card_width, card_height)
        painter.fillRect(rect, QColor("#f1f1f1"))
        painter.setPen(QPen(_INK, 1))
        painter.drawRect(rect)
        painter.setFont(fonts["kicker"])
        painter.setPen(_MUTED)
        painter.drawText(
            QRectF(left + 10, y + 6, card_width - 20, 16),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            label,
        )
        value_font = QFont(fonts["title"].family(), 15)
        painter.setFont(value_font)
        painter.setPen(_INK)
        painter.drawText(
            QRectF(left + 10, y + 23, card_width - 20, 28),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            value,
        )
    return y + card_height


def _draw_section_heading(
    painter: QPainter,
    x: float,
    y: float,
    text: str,
    font: QFont,
) -> float:
    height = _wrapped_height(text, font, 480)
    return y + _draw_wrapped_text(
        painter,
        QRectF(x, y, 480, height),
        text,
        font,
        _INK,
    )


def _plan_card_height(
    item: PlanItem,
    width: float,
    fonts: dict[str, QFont],
) -> float:
    text_width = width - 24
    return (
        27
        + _wrapped_height(item.focus.upper(), fonts["focus"], text_width)
        + _wrapped_height(item.title, fonts["card_title"], text_width)
        + _wrapped_height(item.action, fonts["body"], text_width)
        + _wrapped_height(item.cadence, fonts["cadence"], text_width)
    )


def _draw_plan_card(
    painter: QPainter,
    rect: QRectF,
    item: PlanItem,
    fonts: dict[str, QFont],
) -> None:
    painter.fillRect(rect, _CARD_BACKGROUND)
    painter.setPen(QPen(_CARD_BORDER, 1))
    painter.drawRect(rect)
    x = rect.left() + 12
    width = rect.width() - 24
    y = rect.top() + 8
    for text, key, color, gap in (
        (item.focus.upper(), "focus", _MUTED, 3),
        (item.title, "card_title", _INK, 4),
        (item.action, "body", _INK, 4),
        (item.cadence, "cadence", _MUTED, 0),
    ):
        height = _wrapped_height(text, fonts[key], width)
        _draw_wrapped_text(
            painter,
            QRectF(x, y, width, height),
            text,
            fonts[key],
            color,
        )
        y += height + gap


def _wrapped_height(text: str, font: QFont, width: float) -> float:
    metrics = QFontMetricsF(font)
    bounds = metrics.boundingRect(
        QRectF(0, 0, width, 1000),
        Qt.TextFlag.TextWordWrap,
        text,
    )
    return max(metrics.height(), bounds.height())


def _draw_wrapped_text(
    painter: QPainter,
    rect: QRectF,
    text: str,
    font: QFont,
    color: QColor,
) -> float:
    painter.setFont(font)
    painter.setPen(color)
    bounds = QFontMetricsF(font).boundingRect(
        QRectF(rect.x(), rect.y(), rect.width(), 1000),
        Qt.TextFlag.TextWordWrap,
        text,
    )
    height = max(QFontMetricsF(font).height(), bounds.height())
    painter.drawText(
        QRectF(rect.x(), rect.y(), rect.width(), height),
        Qt.AlignmentFlag.AlignLeft
        | Qt.AlignmentFlag.AlignTop
        | Qt.TextFlag.TextWordWrap,
        text,
    )
    return height


def _draw_footer(
    painter: QPainter,
    page_rect: QRectF,
    page_number: int,
    font: QFont,
) -> None:
    footer_y = page_rect.bottom() - 24
    painter.setPen(QPen(_CARD_BORDER, 1))
    painter.drawLine(page_rect.left(), footer_y, page_rect.right(), footer_y)
    painter.setFont(font)
    painter.setPen(_MUTED)
    painter.drawText(
        QRectF(page_rect.left(), footer_y + 6, page_rect.width(), 14),
        Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
        f"Kiosco de Bienestar · Página {page_number}",
    )
