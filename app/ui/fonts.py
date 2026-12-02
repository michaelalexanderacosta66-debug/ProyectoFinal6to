from PySide6.QtCore import QStandardPaths
from PySide6.QtGui import QFontDatabase


def register_ui_font() -> str:
    families = set(QFontDatabase.families())
    for preferred in ("Segoe UI", "Arial"):
        if preferred in families:
            return preferred
    if families:
        return sorted(families)[0]

    for filename in ("segoeui.ttf", "arial.ttf"):
        path = QStandardPaths.locate(
            QStandardPaths.StandardLocation.FontsLocation,
            filename,
        )
        if not path:
            continue
        font_id = QFontDatabase.addApplicationFont(path)
        if font_id >= 0:
            loaded_families = QFontDatabase.applicationFontFamilies(font_id)
            if loaded_families:
                return loaded_families[0]

    raise RuntimeError(
        "No se encontró una fuente del sistema compatible con la interfaz."
    )
