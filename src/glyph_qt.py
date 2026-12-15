import ctypes
import faulthandler
import math
import os
from pathlib import Path
import sys
import tkinter as tk
from _tkinter import DONT_WAIT, WINDOW_EVENTS

from PySide6.QtCore import (
    QBuffer, QEasingCurve, QFile, QFileInfo, QIODevice, QObject, Property, QPropertyAnimation, QSequentialAnimationGroup,
    Qt, QTimer, QUrl, Signal, Slot,
)
from PySide6.QtGui import QColor, QCursor, QIcon, QLinearGradient, QPainter, QPainterPath, QPalette, QPen, QPixmap
from PySide6.QtQml import QQmlApplicationEngine
from PySide6.QtQuickControls2 import QQuickStyle
from PySide6.QtWidgets import (
    QApplication, QFileDialog, QFileIconProvider, QFrame, QHBoxLayout, QLabel, QMenu, QMessageBox, QSystemTrayIcon,
    QVBoxLayout, QWidget,
)
from glyph_i18n import translate

from glyph import (
    ACCENT,
    ACTIONS,
    APP_DIR,
    DEFAULT_THEME,
    DIRECTIONS,
    EXTRA_KEYS,
    FLOAT_ERROR,
    ICON_PATH,
    MAX_CUSTOM_COLORS,
    MODIFIER_COMBINATIONS,
    MUTED,
    SIDE_BUTTONS,
    THEME_CHOICES,
    GestureApp,
    create_quit_event,
    figure_names,
    gesture_outline,
    preview_points,
    profile_dir,
    program_key,
    program_windows,
    template_points,
)


def pixmap_url(pixmap):
    if pixmap.isNull():
        return ""
    buffer = QBuffer()
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    pixmap.save(buffer, "PNG")
    return "data:image/png;base64," + bytes(buffer.data().toBase64()).decode("ascii")


def program_name(path):
    stem = Path(path).stem
    names = {
        "explorer": "Проводник", "notepad": "Блокнот", "calculatorapp": "Калькулятор",
        "msedge": "Microsoft Edge", "systemsettings": "Параметры Windows",
    }
    return names.get(stem.lower(), stem[:1].upper() + stem[1:])


def startup_shortcut():
    folder = ctypes.create_unicode_buffer(260)
    # CSIDL_STARTUP resolves the user's Startup folder even when redirected.
    if ctypes.windll.shell32.SHGetFolderPathW(None, 7, None, 0, folder) != 0:
        raise OSError("Не удалось найти папку автозагрузки Windows.")
    return Path(folder.value) / "Glyph.lnk"


def startup_target():
    if getattr(sys, "frozen", False):
        return Path(sys.executable)
    return Path(APP_DIR) / "Запустить Glyph.vbs"


def startup_enabled():
    shortcut = QFileInfo(str(startup_shortcut()))
    return shortcut.isShortcut() and Path(shortcut.symLinkTarget()) == startup_target()


def set_startup(enabled, language="ru"):
    if startup_enabled() == enabled:
        return
    shortcut = startup_shortcut()
    if not enabled:
        shortcut.unlink(missing_ok=True)
        return
    if shortcut.exists():
        raise OSError("В папке автозагрузки уже есть другой ярлык Glyph.")
    target = startup_target()
    if not target.is_file():
        raise OSError(translate(language, "Файл запуска не найден: {name}", name=target.name))
    shortcut.parent.mkdir(parents=True, exist_ok=True)
    source = QFile(str(target))
    if not source.link(str(shortcut)):
        raise OSError(source.errorString())


def reset_profile():
    # Called only by the explicit reset launcher, after acquiring the app mutex.
    set_startup(False)
    for filename in ("crash.log", "gestures.json"):
        (profile_dir() / filename).unlink(missing_ok=True)


def make_theme_mark(colors):
    mark = QPixmap(96, 96)
    mark.fill(Qt.GlobalColor.transparent)
    painter = QPainter(mark)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    fill = QLinearGradient(5, 5, 90, 90)
    fill.setColorAt(0, QColor(colors["accentHover"]))
    fill.setColorAt(1, QColor(colors["accent"]))
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(fill)
    painter.drawRoundedRect(7, 7, 82, 82, 17, 17)
    check = QPainterPath()
    check.moveTo(26, 48)
    check.lineTo(41, 63)
    check.lineTo(69, 33)
    pen = QPen(QColor(colors["onAccent"]), 9, Qt.PenStyle.SolidLine,
               Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)
    painter.drawPath(check)
    painter.end()
    return mark


class ActionToast(QWidget):
    def __init__(self, message, colors, mark, is_error):
        flags = (Qt.WindowType.Tool | Qt.WindowType.FramelessWindowHint | Qt.WindowType.WindowStaysOnTopHint
                 | Qt.WindowType.WindowTransparentForInput | Qt.WindowType.WindowDoesNotAcceptFocus)
        super().__init__(None, flags)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        accent = FLOAT_ERROR if is_error else colors["accent"]
        badge_color = "#402b34" if is_error else colors["selection"]
        border = "#69414c" if is_error else colors["selectionLine"]
        self.setFixedWidth(374)
        self.setWindowOpacity(0)

        card = QFrame()
        card.setObjectName("toastCard")
        card.setStyleSheet(f"QFrame#toastCard {{ background-color: {colors['panel']};"
                           f"border: 1px solid {border}; border-radius: 15px; }}")
        content = QHBoxLayout(card)
        content.setContentsMargins(14, 14, 15, 14)
        content.setSpacing(12)
        badge = QLabel("!" if is_error else "")
        badge.setFixedSize(37, 37)
        badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        badge.setStyleSheet(f"background: {badge_color}; border: 1px solid {border};"
                            f"border-radius: 9px; color: {accent}; font: bold 16px 'Segoe UI';")
        if not is_error:
            badge.setPixmap(mark.scaled(29, 29, Qt.AspectRatioMode.KeepAspectRatio,
                                        Qt.TransformationMode.SmoothTransformation))
        content.addWidget(badge, alignment=Qt.AlignmentFlag.AlignTop)

        title = QLabel("Glyph")
        title.setStyleSheet(f"color: {accent}; font: bold 12px 'Segoe UI';")
        message = " ".join(message.split())
        self.message = QLabel(message if len(message) <= 280 else message[:279] + "…")
        self.message.setTextFormat(Qt.TextFormat.PlainText)
        self.message.setWordWrap(True)
        self.message.setStyleSheet(f"color: {colors['ink']}; font: 14px 'Segoe UI';")
        labels = QVBoxLayout()
        labels.setSpacing(4)
        labels.addWidget(title)
        labels.addWidget(self.message)
        content.addLayout(labels, stretch=1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(card)

        self.fade = QSequentialAnimationGroup(self)
        for pause, start, end, duration, easing in ((0, 0, 1, 240, QEasingCurve.Type.OutCubic),
                                                    (3000, 1, 0, 180, QEasingCurve.Type.InQuad)):
            if pause:
                self.fade.addPause(pause)
            animation = QPropertyAnimation(self, b"windowOpacity")
            animation.setStartValue(start)
            animation.setEndValue(end)
            animation.setDuration(duration)
            animation.setEasingCurve(easing)
            self.fade.addAnimation(animation)

    def present(self, screen):
        self.adjustSize()
        bounds = screen.availableGeometry()
        self.move(bounds.right() + 1 - self.width() - 16, bounds.bottom() + 1 - self.height() - 16)
        self.show()
        self.fade.start()


class GlyphControls(QObject):
    statusChanged = Signal()
    actionsChanged = Signal()
    figuresChanged = Signal()
    bindingsChanged = Signal()
    settingsChanged = Signal()
    shortcutChanged = Signal()
    themeChanged = Signal()
    customColorsChanged = Signal()
    startupChanged = Signal()
    guideRequested = Signal()
    languageRequested = Signal()
    languageChanged = Signal()

    def __init__(self, app):
        super().__init__()
        self.app = app
        self._status = app.tr("Выбери действие, затем фигуру")
        self._status_color = MUTED
        self._open_programs = []
        try:
            self._startup = startup_enabled()
        except OSError:
            self._startup = False

    @Property(str, notify=languageChanged)
    def language(self):
        return self.app.language or "ru"

    @Slot(str, result=str)
    def localizedLabel(self, text):
        return self.app.action_label(text)

    @Slot(str)
    def setLanguage(self, language):
        if language not in ("ru", "en") or language == self.app.language:
            return
        self.app.language = language
        self.app.dismiss_toast()
        self.app.overlay.hide()
        self.app.update_tray_language()
        self.languageChanged.emit()
        if self.app.selected_action:
            self.app.select_action(self.app.selected_action)
        else:
            self.config(text=self.app.tr("Выбери действие, затем фигуру"))
        self.app.save_profile()

    @Property(bool, notify=startupChanged)
    def startup(self):
        return self._startup

    @Slot(bool, result=str)
    def setStartup(self, enabled):
        try:
            set_startup(enabled, self.language)
            self._startup = startup_enabled()
        except OSError as error:
            return self.app.tr("Не удалось изменить автозагрузку.") + " " + self.app.tr(str(error))
        finally:
            self.startupChanged.emit()
        return "" if self._startup == enabled else self.app.tr("Не удалось изменить автозагрузку.")

    def config(self, *, text, fg=MUTED):
        self._status, self._status_color = text, fg
        self.statusChanged.emit()

    @Property(str, notify=statusChanged)
    def statusText(self):
        return self._status

    @Property(str, notify=statusChanged)
    def statusColor(self):
        role = {ACCENT: "accent", MUTED: "muted", "#91e0b0": "accent"}.get(self._status_color)
        return self.theme[role] if role else self._status_color

    @Property("QVariantList", constant=True)
    def themeOptions(self):
        return [{"key": key, "label": name, "accent": accent}
                for key, (name, accent, _) in THEME_CHOICES.items()]

    @Property("QStringList", notify=customColorsChanged)
    def customColors(self):
        return self.app.custom_colors

    @Property(int, constant=True)
    def maxCustomColors(self):
        return MAX_CUSTOM_COLORS

    @Slot(str, result=str)
    def addColor(self, color):
        if len(self.customColors) >= MAX_CUSTOM_COLORS:
            return self.app.tr("Можно сохранить до шести своих цветов.")
        if not self.app.add_theme(color):
            return self.app.tr("Такой цвет уже есть. Выбери другой оттенок.")
        self.customColorsChanged.emit()
        self.chooseTheme(color.lower())
        return ""

    @Slot(str)
    def removeColor(self, color):
        if color not in self.customColors:
            return
        del self.app.themes[color]
        if self.themeName == color:
            self.chooseTheme(DEFAULT_THEME)
        else:
            self.app.save_profile()
        self.customColorsChanged.emit()

    @Property(str, notify=themeChanged)
    def themeName(self):
        return self.app.theme_name

    @Property("QVariantMap", notify=themeChanged)
    def theme(self):
        return self.app.themes[self.app.theme_name]

    @Slot(str)
    def chooseTheme(self, name):
        if name == self.app.theme_name or name not in self.app.themes:
            return
        self.app.theme_name = name
        self.app.overlay.hide()
        self.app.dismiss_toast()
        self.app.apply_theme()
        self.themeChanged.emit()
        self.statusChanged.emit()
        self.app.save_profile()

    @Property(str, notify=actionsChanged)
    def category(self):
        return self.app.category

    @Property("QStringList", notify=actionsChanged)
    def actions(self):
        if self.category == "Программы":
            builtin = self.app.close_current_action
            return [builtin, *(name for name in self.app.program_actions if name != builtin)]
        if self.category == "Система":
            return list(self.app.system_actions)
        return ACTIONS

    @Property("QVariantList", notify=figuresChanged)
    def figures(self):
        figures = []
        for name in figure_names(self.app.custom_figures):
            custom = name in self.app.custom_figures
            points = preview_points(name, self.app.custom_figures)
            path = gesture_outline(points, 32, 32, 40)
            figures.append({"name": name, "custom": custom, "path": [coordinate for pair in path for coordinate in pair]})
        return figures

    @Slot(str, result="QVariantMap")
    def demoStroke(self, name):
        # Use the actual stroke, without the arrowheads used on the cards.
        points = self.app.custom_figures.get(name)
        if points is None:
            points = template_points(name)
        path = gesture_outline(points, 0, 0, 200)
        # Animate by distance so sparse corners and dense curves move at the same speed.
        trace = [[*path[0], 0.0]]
        for start, end in zip(path, path[1:]):
            length = math.dist(start, end)
            if length:
                trace.append([*end, trace[-1][2] + length])
        return {"trace": trace, "swipe": name in DIRECTIONS}

    @Property(str, notify=bindingsChanged)
    def selectedAction(self):
        return self.app.selected_action or ""

    @Property("QVariantMap", notify=bindingsChanged)
    def bindings(self):
        return self.app.assignments

    @Property("QStringList", notify=bindingsChanged)
    def assignedActions(self):
        return list(self.app.assignments.values())

    @Property(str, constant=True)
    def closeWindowAction(self):
        return self.app.close_current_action

    @Property(str, notify=themeChanged)
    def iconUrl(self):
        return self.app.theme_mark_url

    @Property("QStringList", constant=True)
    def modifierOptions(self):
        return list(MODIFIER_COMBINATIONS)

    @Property("QStringList", constant=True)
    def keyOptions(self):
        return ["Без доп. клавиши", *EXTRA_KEYS]

    @Property(str, notify=shortcutChanged)
    def shortcut(self):
        return self.app.shortcut_label.get()

    @Property("QVariantMap", notify=shortcutChanged)
    def shortcutSettings(self):
        return {
            "modifiers": self.app.hotkey_modifiers,
            "extra": self.app.hotkey_extra or self.keyOptions[0],
            "mouse4": 1 in self.app.side_buttons,
            "mouse5": 2 in self.app.side_buttons,
        }

    @Property("QVariantMap", notify=settingsChanged)
    def settings(self):
        return {
            "trace": self.app.show_trace.get(),
            "stencil": self.app.show_stencil.get(),
            "notifications": self.app.notifications_enabled.get(),
        }

    @Slot(str)
    def chooseCategory(self, name):
        self.app.show_category(name)

    @Slot(str)
    def selectAction(self, name):
        self.app.select_action(name)

    @Slot(str)
    def assign(self, name):
        self.app.assign(name)

    @Slot(str)
    def unassign(self, name):
        self.app.unassign_figure(name)

    @Slot(str)
    def deleteFigure(self, name):
        self.app.delete_figure(name)

    @Slot(str)
    def removeProgram(self, name):
        self.app.remove_program_action(name)

    @Slot()
    def chooseProgram(self):
        self.app.choose_program()

    @Slot(result="QVariantList")
    def openPrograms(self):
        saved = {program_key(path): action for action, (mode, path) in self.app.program_actions.items()
                 if mode == "open"}
        known = set(saved)
        known.update(path for _, path, _, _ in self._open_programs)
        unique = {}
        visible = set()
        for hwnd, path, target in program_windows(picker=True, known_targets=known):
            key = program_key(target)
            if hwnd is not None:
                visible.add(key)
            if key not in unique:
                action = saved.get(key) or saved.get(program_key(path))
                unique[key] = (program_name(path), path, target, action)
        self._open_programs = sorted(unique.values(), key=lambda item: (
            program_key(item[2]) not in visible, item[0].casefold(), item[1]))
        icons = QFileIconProvider()
        rows = []
        for name, path, target, action in self._open_programs:
            icon = icons.icon(QFileInfo(path)).pixmap(32, 32)
            rows.append({"name": self.app.program_label(name), "icon": pixmap_url(icon), "added": bool(action),
                         "background": program_key(target) not in visible,
                         "folder": str(Path(path).parent)})
        return rows

    @Slot(int)
    def chooseOpenProgram(self, index):
        if not 0 <= index < len(self._open_programs):
            return
        name, _, target, action = self._open_programs[index]
        if action and action in self.app.program_actions:
            self.app.select_action(action)
        else:
            self.app.add_program_path(target, name)

    @Slot()
    def resetBindings(self):
        self.app.confirm_reset_bindings()

    @Slot(bool)
    def setFigureEditing(self, active):
        self.app.figure_editor = True if active else None
        if active:
            self.app.overlay.hide()

    @Slot(str, "QVariantList", result=str)
    def saveFigure(self, name, coordinates):
        if len(coordinates) < 4:
            return self.app.tr("Нарисуй фигуру одним движением.")
        points = list(zip(coordinates[::2], coordinates[1::2]))
        return self.app.save_drawn_figure(name, points)

    @Slot(str, bool)
    def setOption(self, name, enabled):
        if name == "notifications":
            self.app.notifications_enabled.set(enabled)
        else:
            variable = {"trace": self.app.show_trace, "stencil": self.app.show_stencil}[name]
            variable.set(enabled)
            self.app.stencils_enabled = self.app.show_stencil.get()
            self.app.overlay.hide()
        self.app.save_profile()
        self.settingsChanged.emit()

    @Slot(str, str, bool, bool, result=str)
    def saveShortcut(self, modifiers, key, mouse4, mouse5):
        extra = key if key in EXTRA_KEYS else ""
        if modifiers not in MODIFIER_COMBINATIONS or (len(MODIFIER_COMBINATIONS[modifiers]) < 2 and not extra):
            return self.app.tr("Выбери два модификатора или добавь клавишу.")
        self.app.hotkey_modifiers = modifiers
        self.app.hotkey_extra = extra
        self.app.side_buttons = {button for button, active in zip(SIDE_BUTTONS, (mouse4, mouse5)) if active}
        self.app.update_shortcut()
        self.shortcutChanged.emit()
        return self.app.tr("Бинд сохранён." if self.app.save_profile() else "Бинд изменён до выхода.")

    @Slot()
    def openGuide(self):
        self.app.show_guide()

    @Slot()
    def finishGuide(self):
        self.app.guide_window = None
        if not self.app.guide_seen:
            self.app.guide_seen = True
            self.app.save_profile()

    @Slot()
    def hideToTray(self):
        self.app.hide_to_tray()

    @Slot()
    def requestQuit(self):
        QApplication.instance().quit()


class QtGestureApp(GestureApp):
    def build_ui(self):
        self.category = "Медиа"
        self.figure_page = 0
        self.status = self.controls = GlyphControls(self)
        self.apply_theme()
        self.engine = QQmlApplicationEngine()
        self.engine.setInitialProperties({"backend": self.controls})
        self.engine.load(QUrl.fromLocalFile(str(ICON_PATH.with_name("Glyph.qml"))))
        if not self.engine.rootObjects():
            raise RuntimeError("Не удалось загрузить интерфейс Glyph из Glyph.qml")
        self.window = self.engine.rootObjects()[0]
        self.window.setIcon(QApplication.windowIcon())

    def enable_taskbar_button(self):
        self.taskbar_hwnd = int(self.window.winId())
        self.apply_window_theme(self.themes[self.theme_name])

    def apply_window_theme(self, colors):
        setter = ctypes.windll.dwmapi.DwmSetWindowAttribute
        setter.argtypes = [ctypes.c_void_p, ctypes.c_uint, ctypes.c_void_p, ctypes.c_uint]
        dark = ctypes.c_int(1)
        setter(self.taskbar_hwnd, 20, ctypes.byref(dark), ctypes.sizeof(dark))
        if sys.getwindowsversion().build >= 22000:
            for attribute, role in ((34, "line"), (35, "bar"), (36, "ink")):
                # COLORREF stores the red channel in the least significant byte.
                value = ctypes.c_uint(int.from_bytes(bytes.fromhex(colors[role][1:]), "little"))
                setter(self.taskbar_hwnd, attribute, ctypes.byref(value), ctypes.sizeof(value))

    def apply_theme(self):
        colors = self.themes[self.theme_name]
        self.theme_mark = make_theme_mark(colors)
        self.theme_mark_url = pixmap_url(self.theme_mark)
        icon = QIcon(self.theme_mark)
        qt_app = QApplication.instance()
        qt_app.setWindowIcon(icon)
        palette = QPalette()
        roles = QPalette.ColorRole
        for role, name in (
            (roles.Window, "panel"), (roles.WindowText, "ink"), (roles.Base, "input"),
            (roles.AlternateBase, "card"), (roles.Text, "ink"), (roles.Button, "card"),
            (roles.ButtonText, "ink"), (roles.ToolTipBase, "card"), (roles.ToolTipText, "ink"),
            (roles.Highlight, "accent"), (roles.HighlightedText, "onAccent"),
            (roles.PlaceholderText, "muted"), (roles.Mid, "line"), (roles.Midlight, "hover"),
            (roles.Light, "selectionLine"), (roles.Dark, "background"), (roles.Shadow, "background"),
        ):
            palette.setColor(role, QColor(colors[name]))
        for role in (roles.Text, roles.WindowText, roles.ButtonText):
            palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(colors["disabled"]))
        qt_app.setPalette(palette)
        if getattr(self, "window", None):
            self.window.setIcon(icon)
            self.apply_window_theme(colors)
        if getattr(self, "tray_icon", None):
            self.tray_icon.setIcon(icon)

    def start_tray(self):
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return
        self.tray_icon = QSystemTrayIcon(QApplication.windowIcon())
        self.tray_icon.setToolTip("Glyph")
        self.tray_menu = QMenu()
        self.tray_open = self.tray_menu.addAction("", self.restore_window)
        self.tray_exit = self.tray_menu.addAction("", QApplication.instance().quit)
        self.update_tray_language()
        self.tray_icon.setContextMenu(self.tray_menu)
        self.tray_icon.activated.connect(self.tray_activated)
        self.tray_icon.show()

    def update_tray_language(self):
        if getattr(self, "tray_menu", None):
            self.tray_open.setText(self.tr("Открыть Glyph"))
            self.tray_exit.setText(self.tr("Выход"))

    def tray_activated(self, reason):
        if reason in (QSystemTrayIcon.ActivationReason.Trigger, QSystemTrayIcon.ActivationReason.DoubleClick):
            self.restore_window()

    def stop_tray(self):
        if getattr(self, "tray_icon", None):
            self.tray_icon.hide()

    def hide_to_tray(self):
        if getattr(self, "tray_icon", None):
            self.window.hide()
        else:
            self.window.showMinimized()

    def restore_window(self):
        self.window.show()
        if self.window.visibility() == self.window.Visibility.Minimized:
            self.window.showNormal()
        self.window.raise_()
        self.window.requestActivate()

    def refresh(self):
        self.controls.bindingsChanged.emit()

    def show_category(self, name):
        self.category = name
        self.controls.actionsChanged.emit()

    def add_action_button(self, action):
        # add_program_path refreshes the whole category after inserting a program.
        pass

    def remove_program_button(self, action):
        self.controls.actionsChanged.emit()

    def render_figures(self, page):
        self.figure_page = page
        self.controls.figuresChanged.emit()
        self.refresh()

    def choose_program(self):
        dialog = QFileDialog()
        dialog.setWindowTitle(self.tr("Выбери исполняемый файл программы"))
        dialog.setNameFilters([self.tr("Программы Windows (*.exe)"), self.tr("Все файлы (*)")])
        dialog.setFileMode(QFileDialog.FileMode.ExistingFile)
        self.parent_dialog(dialog)
        if dialog.exec():
            self.add_program_path(dialog.selectedFiles()[0])

    def parent_dialog(self, dialog):
        dialog.winId()
        dialog.windowHandle().setTransientParent(self.window)

    def confirm(self, title, question):
        dialog = QMessageBox(QMessageBox.Icon.Question, title, question)
        yes = dialog.addButton(self.tr("Да"), QMessageBox.ButtonRole.YesRole)
        dialog.addButton(self.tr("Отмена"), QMessageBox.ButtonRole.RejectRole)
        self.parent_dialog(dialog)
        dialog.exec()
        return dialog.clickedButton() is yes

    def warn_profile(self, error):
        dialog = QMessageBox(QMessageBox.Icon.Warning, "Glyph",
                             self.tr("Изменения действуют до выхода. Ошибка сохранения профиля:\n{error}", error=error))
        self.parent_dialog(dialog)
        dialog.exec()

    def schedule_guide(self):
        QTimer.singleShot(0, self.show_guide)

    def show_guide(self):
        self.guide_window = True
        if self.language is None:
            self.controls.languageRequested.emit()
        else:
            self.controls.guideRequested.emit()

    def show_toast(self, message, *, is_error=False):
        self.dismiss_toast()
        toast = ActionToast(message, self.themes[self.theme_name], self.theme_mark, is_error)
        self.toast_window = toast
        toast.fade.finished.connect(self.dismiss_toast)
        toast.present(QApplication.screenAt(QCursor.pos()) or self.window.screen())

    def dismiss_toast(self):
        toast = self.toast_window
        if toast is not None:
            self.toast_window = None
            toast.fade.stop()
            toast.hide()
            toast.deleteLater()

    def start_input_poll(self):
        # A full Tk update inside Qt can re-enter Python through Windows events.
        # Use Qt for timing and process Tk window events only on an active overlay.
        self.input_timer = QTimer(self.controls)
        self.input_timer.setTimerType(Qt.TimerType.PreciseTimer)
        self.input_timer.timeout.connect(self.poll_global_input)
        self.input_timer.start(12)

    def poll_global_input(self):
        super().poll_global_input()
        if self.overlay.visible:
            # Canvas geometry changes arrive as window events before the idle paint.
            for _ in range(64):
                if not self.root.tk.dooneevent(WINDOW_EVENTS | DONT_WAIT):
                    break
            self.root.update_idletasks()

    def stop_input_poll(self):
        self.input_timer.stop()


def run():
    # Keep a native stack trace when pythonw has no console.
    log_dir = profile_dir()
    try:
        log_dir.mkdir(parents=True, exist_ok=True)
        crash_log = (log_dir / "crash.log").open("a", encoding="utf-8")
    except OSError:
        return run_window()
    with crash_log:
        faulthandler.enable(file=crash_log)
        try:
            return run_window()
        finally:
            faulthandler.disable()


def run_window():
    QQuickStyle.setStyle("Basic")
    qt_app = QApplication([sys.argv[0]])
    qt_app.setApplicationName("Glyph")
    qt_app.setWindowIcon(QIcon(str(ICON_PATH)))
    qt_app.setQuitOnLastWindowClosed(False)
    root = tk.Tk()
    root.withdraw()
    app = QtGestureApp(root)
    qt_app.aboutToQuit.connect(app.quit_app)
    app.restore_window()
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    event = create_quit_event(kernel)
    quit_timer = QTimer(qt_app)

    def check_quit_request():
        if kernel.WaitForSingleObject(event, 0) == 0:
            qt_app.quit()

    quit_timer.timeout.connect(check_quit_request)
    quit_timer.start(500)
    try:
        return qt_app.exec()
    finally:
        quit_timer.stop()
        kernel.CloseHandle(ctypes.c_void_p(event))
