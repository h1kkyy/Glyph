import QtQuick
import QtQuick.Controls
import QtQuick.Layouts

ApplicationWindow {
    id: window
    required property QtObject backend
    objectName: "glyphWindow"
    title: "Glyph"
    width: 1180
    height: 760
    minimumWidth: 950
    minimumHeight: 680
    color: theme.background
    visible: false
    onClosing: backend.requestQuit()

    readonly property var theme: backend.theme
    readonly property color ink: theme.ink
    readonly property color muted: theme.muted
    readonly property color accent: theme.accent
    readonly property color panel: theme.panel
    readonly property color line: theme.line
    readonly property string family: "Segoe UI"
    property int page: 0

    // Keep model identifiers unchanged when switching languages.
    function t(value) {
        return backend?.language === "en" ? backend.localizedLabel(value) : value;
    }

    palette.window: color
    palette.windowText: ink
    palette.base: theme.input
    palette.alternateBase: theme.card
    palette.text: ink
    palette.button: theme.card
    palette.buttonText: ink
    palette.highlight: accent
    palette.highlightedText: theme.onAccent
    palette.placeholderText: muted
    palette.toolTipBase: theme.card
    palette.toolTipText: ink
    palette.mid: line
    palette.dark: theme.background
    font.family: family

    component Rule: Rectangle {
        color: window.line
        implicitHeight: 1
        Layout.fillWidth: true
    }

    component SectionTitle: Text {
        color: window.ink
        font.family: window.family
        font.pixelSize: 17
        font.weight: Font.DemiBold
    }

    component SmallText: Text {
        color: window.muted
        font.family: window.family
        font.pixelSize: 13
    }

    component OptionSwitch: Switch {
        id: option
        Layout.fillWidth: true
        implicitHeight: 40
        hoverEnabled: true
        font.family: window.family
        font.pixelSize: 14
        indicator: Rectangle {
            x: option.width - width - 2
            anchors.verticalCenter: parent.verticalCenter
            width: 39
            height: 22
            radius: 11
            color: option.checked ? window.accent : window.theme.input
            border.color: option.visualFocus ? window.ink : window.theme.selectionLine
            Behavior on color { ColorAnimation { duration: 155 } }
            Rectangle {
                x: option.checked ? 21 : 3
                y: 3
                width: 15
                height: 15
                radius: 8
                color: option.checked ? window.theme.onAccent : window.muted
                Behavior on x { NumberAnimation { duration: 155; easing.type: Easing.OutCubic } }
                Behavior on color { ColorAnimation { duration: 155 } }
            }
        }
        contentItem: Text {
            text: option.text
            font: option.font
            color: option.hovered ? window.ink : window.muted
            verticalAlignment: Text.AlignVCenter
            rightPadding: 49
            elide: Text.ElideRight
        }
    }

    component Card: Rectangle {
        color: window.panel
        border.color: window.line
        radius: 16
        Layout.fillWidth: true
    }

    component ThemeScrollbar: ScrollBar {
        id: scrollbar
        width: 8
        padding: 1
        contentItem: Rectangle {
            implicitWidth: 6
            implicitHeight: 6
            radius: 3
            color: scrollbar.pressed ? window.accent : window.theme.scroll
            opacity: scrollbar.size < 1 && (scrollbar.active || scrollbar.policy === ScrollBar.AlwaysOn) ? 1 : 0
        }
    }

    component ShortcutCombo: ComboBox {
        id: combo
        implicitHeight: 39
        leftPadding: 11
        rightPadding: 32
        hoverEnabled: true
        onVisibleChanged: {
            if (!visible && popup && popup.visible)
                popup.close();
        }
        font.family: window.family
        font.pixelSize: 13
        indicator: Text {
            x: combo.width - width - 12
            anchors.verticalCenter: parent.verticalCenter
            text: "⌄"
            color: window.accent
            font.pixelSize: 17
        }
        contentItem: Text {
            text: window.t(combo.displayText)
            color: window.ink
            font: combo.font
            verticalAlignment: Text.AlignVCenter
            elide: Text.ElideRight
        }
        background: Rectangle {
            radius: 8
            color: combo.hovered ? window.theme.hover : window.theme.card
            border.color: combo.visualFocus || combo.popup.visible ? window.accent : window.line
            Behavior on color { ColorAnimation { duration: 150 } }
        }
        delegate: ItemDelegate {
            id: optionRow
            required property string modelData
            required property int index
            objectName: "shortcutOption" + index
            width: optionList.width
            implicitHeight: 36
            leftPadding: 10
            rightPadding: 21
            hoverEnabled: true
            highlighted: combo.highlightedIndex === index
            readonly property bool chosen: combo.currentIndex === index
            readonly property bool activeRow: hovered || highlighted || down
            text: window.t(modelData)
            contentItem: Text {
                text: optionRow.text
                font: combo.font
                color: window.ink
                elide: Text.ElideRight
                verticalAlignment: Text.AlignVCenter
            }
            background: Rectangle {
                radius: 6
                color: optionRow.activeRow ? window.theme.selectionHover
                     : optionRow.chosen ? window.theme.selection : "transparent"
            }
            Rectangle {
                visible: optionRow.chosen
                anchors.verticalCenter: parent.verticalCenter
                anchors.right: parent.right
                anchors.rightMargin: 9
                width: 6
                height: 6
                radius: 3
                color: window.accent
            }
        }
        popup: Popup {
            objectName: combo.objectName + "Popup"
            y: combo.height + 4
            width: combo.width
            padding: 5
            topMargin: 6
            bottomMargin: 6
            height: Math.min(combo.count * 36 + topPadding + bottomPadding, 265,
                             window.height - topMargin - bottomMargin)
            contentItem: ListView {
                id: optionList
                objectName: combo.objectName + "List"
                clip: true
                model: combo.popup.visible ? combo.delegateModel : null
                currentIndex: combo.highlightedIndex
                ScrollBar.vertical: ThemeScrollbar {}
            }
            background: Rectangle { radius: 10; color: window.panel; border.color: window.theme.selectionLine }
        }
    }

    header: Rectangle {
        height: 69
        color: window.theme.bar
        Rectangle { anchors.bottom: parent.bottom; width: parent.width; height: 1; color: window.line }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 26
            anchors.rightMargin: 26
            spacing: 12
            Image {
                source: backend.iconUrl
                sourceSize.width: 36
                sourceSize.height: 36
                Layout.preferredWidth: 36
                Layout.preferredHeight: 36
                fillMode: Image.PreserveAspectFit
            }
            Text {
                text: "Glyph"
                color: window.ink
                font.pixelSize: 21
                font.weight: Font.DemiBold
                Layout.rightMargin: 20
            }
            GlyphButton {
                text: window.t("Главная")
                objectName: "openHome"
                quiet: !selected
                selected: window.page === 0
                onClicked: window.page = 0
            }
            GlyphButton {
                text: window.t("Настройки")
                objectName: "openSettings"
                quiet: !selected
                selected: window.page === 1
                onClicked: window.page = 1
            }
            Item { Layout.fillWidth: true }
            GlyphButton {
                text: window.t("Инструкция")
                objectName: "openGuide"
                quiet: true
                onClicked: backend.openGuide()
            }
            GlyphButton {
                text: window.t("В трей")
                onClicked: backend.hideToTray()
            }
        }
    }

    footer: Rectangle {
        height: 48
        color: window.theme.bar
        Rectangle { width: parent.width; height: 1; color: window.line }
        RowLayout {
            anchors.fill: parent
            anchors.leftMargin: 25
            anchors.rightMargin: 25
            spacing: 10
            Rectangle {
                width: 7; height: 7; radius: 4
                color: backend.statusColor
                Behavior on color { ColorAnimation { duration: 180 } }
            }
            SmallText {
                text: backend.statusText
                color: backend.statusColor
                elide: Text.ElideRight
                Layout.fillWidth: true
            }
            Rectangle {
                Layout.minimumWidth: keyLabel.implicitWidth + 18
                Layout.preferredHeight: 25
                radius: 6
                color: window.theme.selection
                SmallText { id: keyLabel; anchors.centerIn: parent; text: backend.shortcut + window.t(" + ЛКМ"); color: window.accent }
            }
        }
    }

    component MainPage: Loader {
        id: loader
        onVisibleChanged: {
            if (visible)
                entrance.restart();
        }
        NumberAnimation {
            id: entrance
            target: loader
            property: "opacity"
            from: 0.6
            to: 1
            duration: 150
            easing.type: Easing.OutCubic
        }
    }

    StackLayout {
        anchors.fill: parent
        currentIndex: window.page
        MainPage { sourceComponent: home }
        MainPage { sourceComponent: settingsScreen }
    }

    Component {
        id: home
        Item {
            objectName: "homePage"
            ColumnLayout {
                anchors.fill: parent
                anchors.margins: 24
                spacing: 16

                Card {
                    Layout.preferredHeight: 112
                    clip: true
                    gradient: Gradient {
                        orientation: Gradient.Horizontal
                        GradientStop { position: 0; color: window.theme.heroStart }
                        GradientStop { position: 1; color: window.theme.heroEnd }
                    }
                    Column {
                        anchors.left: parent.left
                        anchors.leftMargin: 22
                        anchors.verticalCenter: parent.verticalCenter
                        spacing: 5
                        Text {
                            text: window.t("Назначения жестов")
                            color: window.ink
                            font.family: window.family
                            font.pixelSize: 31
                            font.weight: Font.DemiBold
                        }
                        SmallText { text: window.t("Выбери действие слева, затем свободную фигуру.") }
                    }
                    Canvas {
                        property color strokeColor: window.accent
                        onStrokeColorChanged: requestPaint()
                        anchors.right: parent.right
                        anchors.rightMargin: 12
                        width: 256
                        height: parent.height
                        onPaint: {
                            const ctx = getContext("2d");
                            ctx.clearRect(0, 0, width, height);
                            ctx.strokeStyle = window.theme.rings;
                            ctx.lineWidth = 1;
                            for (let r = 30; r < 100; r += 16) {
                                ctx.beginPath();
                                ctx.arc(157, 59, r, 0, Math.PI * 2);
                                ctx.stroke();
                            }
                            ctx.strokeStyle = strokeColor;
                            ctx.lineWidth = 3;
                            ctx.lineCap = "round";
                            ctx.beginPath();
                            ctx.moveTo(52, 72);
                            ctx.bezierCurveTo(85, 13, 135, 101, 178, 52);
                            ctx.quadraticCurveTo(192, 34, 218, 37);
                            ctx.stroke();
                            ctx.fillStyle = window.theme.softInk;
                            ctx.beginPath();
                            ctx.arc(218, 37, 4, 0, Math.PI * 2);
                            ctx.fill();
                        }
                    }
                }

                RowLayout {
                    Layout.fillWidth: true
                    Layout.fillHeight: true
                    spacing: 16
                    Card {
                        Layout.preferredWidth: 282
                        Layout.fillWidth: false
                        Layout.fillHeight: true
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 9
                            SectionTitle { text: window.t("Действия"); Layout.leftMargin: 3; Layout.topMargin: 2 }
                            RowLayout {
                                Layout.fillWidth: true
                                spacing: 3
                                Repeater {
                                    model: ["Медиа", "Программы", "Система"]
                                    GlyphButton {
                                        required property string modelData
                                        Layout.fillWidth: true
                                        Layout.preferredHeight: 34
                                        leftPadding: 8
                                        rightPadding: 8
                                        text: window.t(modelData)
                                        font.pixelSize: 12
                                        quiet: !selected
                                        selected: backend.category === modelData
                                        onClicked: {
                                            backend.chooseCategory(modelData);
                                            actionList.positionViewAtBeginning();
                                        }
                                    }
                                }
                            }
                            Rule {}
                            ListView {
                                id: actionList
                                objectName: "actionList"
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                spacing: 5
                                model: backend.actions
                                ScrollBar.vertical: ThemeScrollbar { policy: ScrollBar.AsNeeded }
                                delegate: RowLayout {
                                    id: actionRow
                                    width: actionList.width - 8
                                    height: 39
                                    spacing: 4
                                    required property string modelData
                                    GlyphButton {
                                        Layout.fillWidth: true
                                        Layout.fillHeight: true
                                        text: window.t(actionRow.modelData)
                                        textAlignment: Text.AlignLeft
                                        quiet: !selected
                                        selected: backend.selectedAction === actionRow.modelData
                                        onClicked: backend.selectAction(actionRow.modelData)
                                        ToolTip.visible: hovered && text.length > 27
                                        ToolTip.delay: 450
                                        ToolTip.text: text
                                    }
                                    Rectangle {
                                        visible: backend.assignedActions.indexOf(actionRow.modelData) >= 0
                                        Layout.preferredWidth: 6; Layout.preferredHeight: 6
                                        radius: 3
                                        color: window.accent
                                    }
                                    GlyphButton {
                                        visible: backend.category === "Программы" && actionRow.modelData !== backend.closeWindowAction
                                        text: "×"
                                        quiet: true
                                        danger: true
                                        leftPadding: 8
                                        rightPadding: 8
                                        Accessible.name: window.t("Удалить программу")
                                        onClicked: backend.removeProgram(actionRow.modelData)
                                    }
                                }
                            }
                            GlyphButton {
                                visible: backend.category === "Программы"
                                objectName: "addOpenProgram"
                                text: window.t("＋ Добавить открытую программу")
                                selected: true
                                Layout.fillWidth: true
                                onClicked: programDialog.open()
                            }
                            GlyphButton {
                                visible: backend.category === "Программы"
                                objectName: "addProgramFile"
                                text: window.t("＋ Добавить из файла")
                                Layout.fillWidth: true
                                onClicked: backend.chooseProgram()
                            }
                            Connections {
                                target: programDialog
                                function onChosen() {
                                    Qt.callLater(function() {
                                        const index = backend.actions.indexOf(backend.selectedAction);
                                        if (index >= 0)
                                            actionList.positionViewAtIndex(index, ListView.Contain);
                                    });
                                }
                            }
                        }
                    }
                    Card {
                        Layout.fillWidth: true
                        Layout.fillHeight: true
                        ColumnLayout {
                            anchors.fill: parent
                            anchors.margins: 14
                            spacing: 10
                            RowLayout {
                                Layout.fillWidth: true
                                SectionTitle { text: window.t("Фигуры"); Layout.leftMargin: 3; Layout.fillWidth: true }
                                GlyphButton { text: window.t("Сбросить бинды"); danger: true; quiet: true; onClicked: backend.resetBindings() }
                                GlyphButton { objectName: "newFigure"; text: window.t("＋ Своя фигура"); primary: true; onClicked: figureDialog.open() }
                            }
                            Rule {}
                            Menu {
                                id: customActions
                                objectName: "customActions"
                                property string figureName
                                width: 184
                                padding: 5
                                margins: 8
                                modal: true
                                background: Rectangle {
                                    color: window.panel
                                    border.color: window.theme.selectionLine
                                    radius: 11
                                }
                                MenuItem {
                                    objectName: "removeBinding"
                                    text: window.t("Снять назначение")
                                    onTriggered: backend.unassign(customActions.figureName)
                                }
                                MenuItem {
                                    objectName: "removeShape"
                                    text: window.t("Удалить фигуру")
                                    palette.buttonText: "#ffb5bc"
                                    onTriggered: backend.deleteFigure(customActions.figureName)
                                }
                            }
                            GridView {
                                id: figureGrid
                                objectName: "figureGrid"
                                Layout.fillWidth: true
                                Layout.fillHeight: true
                                clip: true
                                cellWidth: Math.floor((width - 8) / 3)
                                cellHeight: Math.max(126, Math.min(175, Math.floor(height / 3)))
                                model: backend.figures
                                ScrollBar.vertical: ThemeScrollbar {
                                    policy: figureGrid.contentHeight > figureGrid.height ? ScrollBar.AlwaysOn : ScrollBar.AlwaysOff
                                }
                                delegate: Item {
                                    id: tile
                                    required property var modelData
                                    readonly property string name: modelData.name
                                    readonly property string label: modelData.custom ? name : window.t(name)
                                    readonly property string bindingName: backend.bindings[name] || ""
                                    width: figureGrid.cellWidth
                                    height: figureGrid.cellHeight
                                    Button {
                                        id: tileButton
                                        objectName: "figure-" + tile.name
                                        anchors.fill: parent
                                        anchors.margins: 5
                                        hoverEnabled: true
                                        enabled: tile.bindingName === ""
                                        Accessible.name: tile.label
                                        onClicked: backend.assign(tile.name)
                                        scale: down ? 0.98 : 1
                                        Behavior on scale { NumberAnimation { duration: 110; easing.type: Easing.OutCubic } }
                                        background: Rectangle {
                                            radius: 13
                                            color: tile.bindingName ? window.theme.selection
                                                 : tileButton.hovered ? window.theme.heroStart : window.theme.card
                                            border.color: tileButton.visualFocus || tileButton.hovered ? window.theme.focusLine
                                                       : tile.bindingName ? window.theme.selectionLine : window.line
                                            Behavior on color { ColorAnimation { duration: 170 } }
                                            Behavior on border.color { ColorAnimation { duration: 170 } }
                                        }
                                        contentItem: Column {
                                            spacing: 3
                                            topPadding: Math.max(1, (height - 109) / 2)
                                            Canvas {
                                                property color strokeColor: window.accent
                                                onStrokeColorChanged: requestPaint()
                                                width: 64; height: 64
                                                anchors.horizontalCenter: parent.horizontalCenter
                                                onPaint: {
                                                    const path = tile.modelData.path;
                                                    const ctx = getContext("2d");
                                                    ctx.clearRect(0, 0, width, height);
                                                    ctx.lineWidth = 2.8;
                                                    ctx.lineCap = "round";
                                                    ctx.lineJoin = "round";
                                                    ctx.strokeStyle = strokeColor;
                                                    ctx.beginPath();
                                                    ctx.moveTo(path[0], path[1]);
                                                    for (let i = 2; i < path.length; i += 2)
                                                        ctx.lineTo(path[i], path[i + 1]);
                                                    ctx.stroke();
                                                }
                                            }
                                            Text {
                                                width: parent.width
                                                text: tile.label
                                                color: window.ink
                                                font.pixelSize: 14
                                                font.weight: Font.DemiBold
                                                horizontalAlignment: Text.AlignHCenter
                                                elide: Text.ElideRight
                                            }
                                            SmallText {
                                                width: parent.width
                                                text: window.t(tile.bindingName) || window.t("Свободна")
                                                horizontalAlignment: Text.AlignHCenter
                                                elide: Text.ElideRight
                                                ToolTip.visible: bindingHover.hovered && truncated
                                                ToolTip.text: text
                                                HoverHandler { id: bindingHover }
                                            }
                                        }
                                    }
                                    Button {
                                        id: helpButton
                                        objectName: "help-" + tile.name
                                        anchors.top: parent.top
                                        anchors.left: parent.left
                                        anchors.margins: 9
                                        width: 32; height: 32
                                        padding: 0
                                        hoverEnabled: true
                                        highlighted: hovered || visualFocus
                                        Accessible.name: window.t("Как нарисовать жест") + " · " + tile.label
                                        ToolTip.delay: 600
                                        ToolTip.visible: hovered && !demo.visible
                                        ToolTip.text: window.t("Как нарисовать жест")
                                        background: Item {
                                            Rectangle {
                                                anchors.centerIn: parent
                                                width: 20; height: 20; radius: 10
                                                border.color: helpButton.highlighted ? window.accent : window.muted
                                                color: helpButton.highlighted ? window.accent : "transparent"
                                                Behavior on color { ColorAnimation { duration: 120 } }
                                            }
                                        }
                                        contentItem: Text {
                                            text: "?"
                                            font.pixelSize: 13
                                            font.weight: Font.DemiBold
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                            color: helpButton.highlighted ? window.theme.onAccent : window.muted
                                            Behavior on color { ColorAnimation { duration: 120 } }
                                        }
                                        onClicked: demo.showStroke(tile.name, tile.label)
                                    }
                                    GlyphButton {
                                        id: removeButton
                                        objectName: "remove-" + tile.name
                                        visible: tile.modelData.custom || tile.bindingName !== ""
                                        text: "×"
                                        quiet: true
                                        danger: true
                                        implicitHeight: 30
                                        anchors.top: parent.top
                                        anchors.right: parent.right
                                        anchors.margins: 8
                                        Accessible.name: !tile.modelData.custom ? window.t("Снять назначение")
                                            : tile.bindingName ? window.t("Снять назначение") + " / " + window.t("Удалить фигуру")
                                                               : window.t("Удалить фигуру")
                                        ToolTip.delay: 600
                                        ToolTip.visible: hovered && !customActions.visible
                                        ToolTip.text: Accessible.name
                                        onClicked: {
                                            if (!tile.modelData.custom) {
                                                backend.unassign(tile.name);
                                            } else if (!tile.bindingName) {
                                                backend.deleteFigure(tile.name);
                                            } else {
                                                customActions.figureName = tile.name;
                                                customActions.popup(removeButton, width - customActions.width, height);
                                            }
                                        }
                                    }
                                }
                            }
                        }
                    }
                }
            }
        }
    }

    Component {
        id: settingsScreen
        ScrollView {
            id: settingsView
            objectName: "settingsPage"
            contentWidth: availableWidth
            contentHeight: settingsForm.implicitHeight + 44
            ScrollBar.vertical: ThemeScrollbar {}
            clip: true
            Connections {
                target: backend
                function onLanguageChanged() {
                    shortcutStatus.text = "";
                    startupError.text = "";
                }
            }
            ColumnLayout {
                id: settingsForm
                x: 24
                y: 20
                width: Math.max(0, Math.min(settingsView.availableWidth - 48, 890))
                spacing: 12
                RowLayout {
                    Layout.fillWidth: true
                    spacing: 6
                    Text {
                        text: window.t("Настройки")
                        color: window.ink
                        font.pixelSize: 31
                        font.weight: Font.DemiBold
                        Layout.fillWidth: true
                    }
                    SmallText { text: window.t("Язык"); Layout.rightMargin: 6 }
                    GlyphButton {
                        objectName: "settingsRussian"
                        text: "Русский"
                        selected: backend.language === "ru"
                        onClicked: backend.setLanguage("ru")
                    }
                    GlyphButton {
                        objectName: "settingsEnglish"
                        text: "English"
                        selected: backend.language === "en"
                        onClicked: backend.setLanguage("en")
                    }
                }
                Card {
                    implicitHeight: themeCard.implicitHeight + 24
                    ColumnLayout {
                        id: themeCard
                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                        anchors.margins: 12
                        spacing: 9
                        RowLayout {
                            Layout.fillWidth: true
                            SectionTitle { text: window.t("Цвет интерфейса") }
                            Item { Layout.fillWidth: true }
                            SmallText {
                                text: window.t("Свои цвета   ") + backend.customColors.length + " / " + backend.maxCustomColors
                            }
                        }
                        RowLayout {
                            Layout.fillWidth: true
                            spacing: 7
                            Repeater {
                                model: backend.themeOptions
                                GlyphButton {
                                    id: themeOption
                                    required property var modelData
                                    objectName: "theme-" + modelData.key
                                    text: window.t(modelData.label)
                                    leftPadding: 28
                                    rightPadding: 10
                                    selected: backend.themeName === modelData.key
                                    Accessible.description: selected ? window.t("Текущий цвет интерфейса") : ""
                                    onClicked: backend.chooseTheme(modelData.key)
                                    Rectangle {
                                        anchors.left: parent.left
                                        anchors.leftMargin: 10
                                        anchors.verticalCenter: parent.verticalCenter
                                        width: 11
                                        height: 11
                                        radius: 6
                                        color: themeOption.modelData.accent
                                    }
                                }
                            }
                            Rectangle {
                                Layout.leftMargin: 5
                                Layout.rightMargin: 5
                                implicitWidth: 1
                                implicitHeight: 28
                                color: window.theme.selectionLine
                            }
                            Repeater {
                                model: backend.customColors
                                Item {
                                    id: swatch
                                    required property string modelData
                                    implicitWidth: 42
                                    implicitHeight: 40
                                    GlyphButton {
                                        objectName: "theme-" + swatch.modelData
                                        anchors.fill: parent
                                        selected: backend.themeName === swatch.modelData
                                        Accessible.name: window.t("Цвет ") + swatch.modelData
                                        ToolTip.visible: hovered
                                        ToolTip.text: swatch.modelData.toUpperCase()
                                        onClicked: backend.chooseTheme(swatch.modelData)
                                        Rectangle {
                                            anchors.centerIn: parent
                                            width: 21; height: 21; radius: 11
                                            color: swatch.modelData
                                            border.color: parent.selected ? window.ink : window.theme.selectionLine
                                            border.width: parent.selected ? 2 : 1
                                        }
                                    }
                                    Button {
                                        id: removeColor
                                        objectName: "remove-" + swatch.modelData
                                        anchors.right: parent.right
                                        anchors.top: parent.top
                                        anchors.margins: -4
                                        width: 18; height: 18
                                        padding: 0
                                        hoverEnabled: true
                                        Accessible.name: window.t("Удалить цвет ") + swatch.modelData
                                        onClicked: backend.removeColor(swatch.modelData)
                                        background: Rectangle {
                                            radius: 9
                                            color: removeColor.hovered ? "#743748" : window.theme.input
                                            border.color: removeColor.visualFocus ? window.ink : window.theme.selectionLine
                                        }
                                        contentItem: Text {
                                            text: "×"
                                            font.pixelSize: 14
                                            color: window.ink
                                            horizontalAlignment: Text.AlignHCenter
                                            verticalAlignment: Text.AlignVCenter
                                        }
                                    }
                                }
                            }
                            GlyphButton {
                                objectName: "addColor"
                                visible: backend.customColors.length < backend.maxCustomColors
                                text: window.t("＋ Добавить цвет")
                                onClicked: colorDialog.open()
                            }
                            Item { Layout.fillWidth: true }
                        }
                    }
                }
                Card {
                    implicitHeight: shortcutCard.implicitHeight + 24
                    ColumnLayout {
                        id: shortcutCard
                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                        anchors.margins: 12
                        spacing: 4
                        SectionTitle { text: window.t("Бинд жестов") }
                        SmallText { text: window.t("Alt означает левую клавишу. Боковые кнопки работают при удержании.") }
                        RowLayout {
                            Layout.fillWidth: true
                            Layout.topMargin: 5
                            ColumnLayout {
                                SmallText { text: window.t("Модификаторы") }
                                ShortcutCombo {
                                    id: modifiers
                                    objectName: "shortcutModifiers"
                                    model: backend.modifierOptions
                                    Accessible.name: window.t("Модификаторы")
                                    currentIndex: backend.modifierOptions.indexOf(backend.shortcutSettings.modifiers)
                                    Layout.preferredWidth: 165
                                }
                            }
                            ColumnLayout {
                                SmallText { text: window.t("Дополнительная клавиша") }
                                ShortcutCombo {
                                    id: extra
                                    objectName: "shortcutExtra"
                                    model: backend.keyOptions
                                    Accessible.name: window.t("Дополнительная клавиша")
                                    currentIndex: backend.keyOptions.indexOf(backend.shortcutSettings.extra)
                                    Layout.preferredWidth: 180
                                }
                            }
                            Item { Layout.fillWidth: true }
                            GlyphButton {
                                text: window.t("Применить")
                                primary: true
                                Layout.alignment: Qt.AlignBottom
                                onClicked: shortcutStatus.text = backend.saveShortcut(modifiers.currentText, extra.currentText,
                                                                                     mouse4.checked, mouse5.checked)
                            }
                        }
                        OptionSwitch { id: mouse4; text: window.t("Mouse 4 (Назад)"); checked: backend.shortcutSettings.mouse4 }
                        OptionSwitch { id: mouse5; text: window.t("Mouse 5 (Вперёд)"); checked: backend.shortcutSettings.mouse5 }
                        SmallText { id: shortcutStatus; visible: text.length > 0; color: window.accent }
                    }
                }
                Card {
                    implicitHeight: visualCard.implicitHeight + 24
                    ColumnLayout {
                        id: visualCard
                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                        anchors.margins: 12
                        spacing: 4
                        SectionTitle { text: window.t("Подсказки при рисовании") }
                        OptionSwitch {
                            text: window.t("Показывать след курсора")
                            checked: backend.settings.trace
                            onToggled: backend.setOption("trace", checked)
                        }
                        OptionSwitch {
                            text: window.t("Показывать трафарет при удержании бинда")
                            checked: backend.settings.stencil
                            onToggled: backend.setOption("stencil", checked)
                        }
                        SmallText { text: window.t("Удерживай бинд и нажимай ← или →, чтобы листать трафареты.") }
                    }
                }
                Card {
                    implicitHeight: notificationCard.implicitHeight + 24
                    ColumnLayout {
                        id: notificationCard
                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                        anchors.margins: 12
                        spacing: 4
                        SectionTitle { text: window.t("Уведомления") }
                        OptionSwitch {
                            text: window.t("Показывать уведомления после выполненного жеста")
                            checked: backend.settings.notifications
                            onToggled: backend.setOption("notifications", checked)
                        }
                    }
                }
                Card {
                    implicitHeight: startupCard.implicitHeight + 24
                    ColumnLayout {
                        id: startupCard
                        anchors.left: parent.left; anchors.right: parent.right; anchors.top: parent.top
                        anchors.margins: 12
                        spacing: 4
                        SectionTitle { text: window.t("Автозагрузка") }
                        OptionSwitch {
                            objectName: "startupSwitch"
                            text: window.t("Запускать Glyph при входе в Windows")
                            checked: backend.startup
                            onToggled: startupError.text = backend.setStartup(checked)
                        }
                        SmallText {
                            id: startupError
                            visible: text.length > 0
                            Layout.fillWidth: true
                            wrapMode: Text.WordWrap
                            color: "#ffb5bc"
                        }
                    }
                }
            }
        }
    }

    component GlyphPopup: Popup {
        anchors.centerIn: Overlay.overlay
        width: 520
        padding: 22
        modal: true
        focus: true
        closePolicy: Popup.CloseOnEscape
        background: Rectangle { radius: 17; color: window.panel; border.color: window.theme.selectionLine }
        Overlay.modal: Rectangle { color: window.color; opacity: 0.72 }
        enter: Transition {
            ParallelAnimation {
                NumberAnimation { property: "opacity"; from: 0; to: 1; duration: 155 }
                NumberAnimation { property: "scale"; from: 0.975; to: 1; duration: 170; easing.type: Easing.OutCubic }
            }
        }
        exit: Transition { NumberAnimation { property: "opacity"; from: 1; to: 0; duration: 105 } }
    }

    Connections {
        target: backend
        function onLanguageRequested() { languageDialog.open() }
        function onGuideRequested() { guideDialog.open() }
    }

    GlyphPopup {
        id: languageDialog
        objectName: "languagePopup"
        width: 424
        padding: 28
        closePolicy: Popup.NoAutoClose
        function choose(code) {
            backend.setLanguage(code);
            close();
        }
        onClosed: guideDialog.open()
        contentItem: ColumnLayout {
            spacing: 6
            Image {
                Layout.alignment: Qt.AlignHCenter
                Layout.preferredWidth: 48
                Layout.preferredHeight: 48
                Layout.bottomMargin: 8
                source: backend.iconUrl
                fillMode: Image.PreserveAspectFit
            }
            SectionTitle {
                text: "Выберите язык"
                font.pixelSize: 23
                Layout.alignment: Qt.AlignHCenter
            }
            SmallText {
                text: "Choose your language"
                font.pixelSize: 17
                Layout.alignment: Qt.AlignHCenter
            }
            RowLayout {
                Layout.fillWidth: true
                Layout.topMargin: 17
                spacing: 12
                GlyphButton {
                    objectName: "firstRussian"
                    text: "Русский"
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.preferredHeight: 46
                    font.pixelSize: 15
                    onClicked: languageDialog.choose("ru")
                }
                GlyphButton {
                    objectName: "firstEnglish"
                    text: "English"
                    Layout.fillWidth: true
                    Layout.preferredWidth: 1
                    Layout.preferredHeight: 46
                    font.pixelSize: 15
                    onClicked: languageDialog.choose("en")
                }
            }
        }
    }

    GlyphPopup {
        id: programDialog
        objectName: "openProgramPopup"
        width: 454
        signal chosen()

        function reload() {
            programs.model = backend.openPrograms();
            programs.positionViewAtBeginning();
            programs.currentIndex = -1;
        }
        function choose(index) {
            if (index < 0 || index >= programs.count)
                return;
            backend.chooseOpenProgram(index);
            chosen();
            close();
        }
        onAboutToShow: {
            backend.setFigureEditing(true);
            reload();
        }
        onOpened: programs.forceActiveFocus()
        onClosed: backend.setFigureEditing(false)
        contentItem: ColumnLayout {
            spacing: 14
            SectionTitle { text: window.t("Запущенные программы"); font.pixelSize: 24 }
            ListView {
                id: programs
                objectName: "openProgramList"
                Layout.fillWidth: true
                Layout.preferredHeight: Math.min(364, Math.max(116, count * 52))
                clip: true
                boundsBehavior: Flickable.StopAtBounds
                ScrollBar.vertical: ThemeScrollbar {}
                Keys.onReturnPressed: programDialog.choose(currentIndex)
                Keys.onEnterPressed: programDialog.choose(currentIndex)
                delegate: ItemDelegate {
                    id: programRow
                    required property var modelData
                    required property int index
                    objectName: "openProgram-" + index
                    width: programs.width - 10
                    height: 52
                    hoverEnabled: true
                    Accessible.name: modelData.name
                    ToolTip.visible: hovered
                    ToolTip.delay: 750
                    ToolTip.text: modelData.folder
                    onClicked: programDialog.choose(index)
                    background: Rectangle {
                        radius: 10
                        color: programRow.down ? window.theme.selectionHover
                             : programRow.hovered || programRow.ListView.isCurrentItem
                             ? window.theme.hover : "transparent"
                        Behavior on color { ColorAnimation { duration: 110 } }
                    }
                    contentItem: RowLayout {
                        spacing: 12
                        Image {
                            Layout.preferredWidth: 28
                            Layout.preferredHeight: 28
                            source: programRow.modelData.icon
                            fillMode: Image.PreserveAspectFit
                            visible: source.toString().length > 0
                        }
                        Text {
                            Layout.fillWidth: true
                            text: programRow.modelData.name
                            textFormat: Text.PlainText
                            font.pixelSize: 15
                            font.weight: Font.DemiBold
                            color: window.ink
                            elide: Text.ElideRight
                        }
                        SmallText {
                            visible: programRow.modelData.background
                            text: window.t("В фоне")
                        }
                        SmallText {
                            text: programRow.modelData.added ? window.t("Добавлено") : "+"
                            color: window.accent
                            font.pixelSize: programRow.modelData.added ? 12 : 21
                            Layout.rightMargin: 6
                        }
                    }
                }
                SmallText {
                    anchors.centerIn: parent
                    visible: programs.count === 0
                    text: window.t("Нет доступных запущенных программ")
                }
            }
            Rule {}
            RowLayout {
                Layout.fillWidth: true
                GlyphButton { text: window.t("Обновить"); objectName: "refreshPrograms"; onClicked: programDialog.reload() }
                Item { Layout.fillWidth: true }
                GlyphButton { text: window.t("Отмена"); quiet: true; onClicked: programDialog.close() }
            }
        }
    }

    GlyphPopup {
        id: colorDialog
        objectName: "colorPopup"
        width: 536
        property real hue: 0
        property real saturation: 0
        property real brightness: 1
        property color original
        readonly property color sample: Qt.hsva(hue, saturation, brightness, 1)

        function setColor(value: color) {
            if (value.hsvHue >= 0)
                hue = value.hsvHue;
            saturation = value.hsvSaturation;
            brightness = value.hsvValue;
        }
        onAboutToShow: {
            backend.setFigureEditing(true);
            original = backend.themeName.startsWith("#") ? backend.themeName : window.accent;
            hue = 0;
            setColor(original);
            colorError.text = "";
        }
        onClosed: backend.setFigureEditing(false)
        onSampleChanged: colorError.text = ""

        contentItem: ColumnLayout {
            spacing: 16
            SectionTitle { text: window.t("Новый цвет"); font.pixelSize: 24 }
            RowLayout {
                Layout.fillWidth: true
                spacing: 22
                ColumnLayout {
                    spacing: 15
                    Layout.preferredWidth: 318
                    Layout.maximumWidth: 318
                    Rectangle {
                        id: colorSquare
                        objectName: "colorSquare"
                        Layout.fillWidth: true
                        Layout.preferredHeight: 213
                        gradient: Gradient {
                            orientation: Gradient.Horizontal
                            GradientStop { position: 0; color: "white" }
                            GradientStop { position: 1; color: Qt.hsva(colorDialog.hue, 1, 1, 1) }
                        }
                        Rectangle {
                            anchors.fill: parent
                            gradient: Gradient {
                                GradientStop { position: 0; color: "#00000000" }
                                GradientStop { position: 1; color: "#ff000000" }
                            }
                        }
                        Rectangle {
                            width: 16; height: 16; radius: 8
                            x: colorDialog.saturation * parent.width - width / 2
                            y: (1 - colorDialog.brightness) * parent.height - height / 2
                            color: "transparent"
                            border.color: "#262626"
                            Rectangle {
                                anchors.fill: parent; anchors.margins: 1
                                radius: 7; color: "transparent"; border.color: "white"; border.width: 2
                            }
                        }
                        MouseArea {
                            anchors.fill: parent
                            cursorShape: Qt.CrossCursor
                            function pick(x, y) {
                                colorDialog.saturation = Math.max(0, Math.min(1, x / width));
                                colorDialog.brightness = 1 - Math.max(0, Math.min(1, y / height));
                            }
                            onPressed: mouse => { forceActiveFocus(); pick(mouse.x, mouse.y); }
                            onPositionChanged: mouse => { if (pressed) pick(mouse.x, mouse.y); }
                        }
                    }
                    Slider {
                        id: hueBar
                        objectName: "colorHue"
                        Accessible.name: window.t("Оттенок")
                        Layout.fillWidth: true
                        padding: 0
                        value: colorDialog.hue
                        onMoved: {
                            forceActiveFocus();
                            colorDialog.hue = value;
                        }
                        background: Rectangle {
                            height: 14
                            y: (hueBar.height - height) / 2
                            width: hueBar.width
                            radius: 7
                            gradient: Gradient {
                                orientation: Gradient.Horizontal
                                GradientStop { position: 0; color: "#ff0000" }
                                GradientStop { position: 1/6; color: "#ffff00" }
                                GradientStop { position: 2/6; color: "#00ff00" }
                                GradientStop { position: 3/6; color: "#00ffff" }
                                GradientStop { position: 4/6; color: "#0000ff" }
                                GradientStop { position: 5/6; color: "#ff00ff" }
                                GradientStop { position: 1; color: "#ff0000" }
                            }
                        }
                        handle: Rectangle {
                            x: hueBar.visualPosition * (hueBar.availableWidth - width)
                            y: (hueBar.height - height) / 2
                            implicitWidth: 14; implicitHeight: 22
                            radius: 5
                            border.width: 2; border.color: "white"
                            color: Qt.hsva(colorDialog.hue, 1, 1, 1)
                        }
                    }
                }
                ColumnLayout {
                    Layout.fillWidth: true
                    spacing: 8
                    RowLayout {
                        Layout.fillWidth: true
                        SmallText { text: window.t("Новый") }
                        Item { Layout.fillWidth: true }
                        SmallText { text: window.t("Текущий") }
                    }
                    RowLayout {
                        spacing: 0
                        Rectangle { Layout.fillWidth: true; implicitHeight: 44; color: colorDialog.sample }
                        Rectangle { Layout.fillWidth: true; implicitHeight: 44; color: colorDialog.original }
                    }
                    Text {
                        text: colorDialog.sample.toString().toUpperCase()
                        color: window.ink
                        font.family: "Consolas"
                        font.pixelSize: 17
                        Layout.topMargin: 2
                        Layout.bottomMargin: 2
                    }
                    Repeater {
                        model: ["R", "G", "B"]
                        RowLayout {
                            id: channelRow
                            required property string modelData
                            required property int index
                            spacing: 10
                            SmallText { text: channelRow.modelData; Layout.preferredWidth: 15 }
                            TextField {
                                objectName: "channel" + channelRow.modelData
                                Accessible.name: channelRow.modelData
                                Layout.fillWidth: true
                                Layout.preferredHeight: 36
                                leftPadding: 10
                                color: window.ink
                                font.pixelSize: 14
                                selectByMouse: true
                                validator: RegularExpressionValidator {
                                    regularExpression: /[0-9]{1,3}/
                                }
                                readonly property int channelValue: Math.round(255 * [
                                    colorDialog.sample.r, colorDialog.sample.g, colorDialog.sample.b
                                ][channelRow.index])
                                Component.onCompleted: text = String(channelValue)
                                onChannelValueChanged: if (!activeFocus) text = String(channelValue)
                                onActiveFocusChanged: {
                                    if (!activeFocus)
                                        text = String(channelValue);
                                }
                                onTextEdited: {
                                    if (!text.length)
                                        return;
                                    if (Number(text) > 255)
                                        text = "255";
                                    const current = colorDialog.sample;
                                    let rgb = [current.r, current.g, current.b];
                                    rgb[channelRow.index] = Number(text) / 255;
                                    colorDialog.setColor(Qt.rgba(rgb[0], rgb[1], rgb[2], 1));
                                }
                                background: Rectangle {
                                    color: window.theme.input
                                    border.color: parent.activeFocus ? window.accent : window.line
                                    radius: 8
                                }
                            }
                        }
                    }
                }
            }
            SmallText {
                id: colorError
                visible: text.length > 0
                color: "#ffb5bc"
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
            }
            RowLayout {
                Layout.fillWidth: true
                Item { Layout.fillWidth: true }
                GlyphButton { objectName: "cancelColor"; text: window.t("Отмена"); quiet: true; onClicked: colorDialog.close() }
                GlyphButton {
                    objectName: "confirmColor"
                    text: window.t("Подтвердить")
                    primary: true
                    onClicked: {
                        const error = backend.addColor(colorDialog.sample.toString());
                        if (error)
                            colorError.text = error;
                        else
                            colorDialog.close();
                    }
                }
            }
        }
    }

    GlyphPopup {
        id: guideDialog
        objectName: "guidePopup"
        onClosed: backend.finishGuide()
        contentItem: ColumnLayout {
            spacing: 11
            Text { text: window.t("Как пользоваться Glyph"); color: window.ink; font.pixelSize: 25; font.weight: Font.DemiBold }
            Repeater {
                model: [
                    [window.t("Назначь действие"), window.t("Выбери действие в разделе «Медиа», «Программы» или «Система», затем нажми на свободную фигуру.")],
                    [window.t("Нарисуй жест"), window.t("Удерживай бинд и рисуй с зажатой ЛКМ. После рисунка отпусти клавиши. С боковой кнопкой достаточно зажать её, нарисовать фигуру и отпустить.")],
                    [window.t("Жесты по направлению"), window.t("Проведи одну прямую линию в сторону стрелки. Наконечник рисовать не нужно.")],
                    [window.t("Переключай трафареты"), window.t("Включи подсказки в настройках, удерживай бинд и нажимай ← или →.")],
                    [window.t("Задай свои жесты"), window.t("Нажми «Своя фигура» и нарисуй её одним движением. Glyph продолжает принимать жесты в трее.")]
                ]
                ColumnLayout {
                    required property var modelData
                    spacing: 3
                    SectionTitle { text: modelData[0]; font.pixelSize: 15 }
                    SmallText { text: modelData[1]; wrapMode: Text.WordWrap; Layout.fillWidth: true }
                }
            }
            GlyphButton { objectName: "finishGuide"; text: window.t("Понятно"); primary: true; Layout.alignment: Qt.AlignRight; onClicked: guideDialog.close() }
        }
    }

    GlyphPopup {
        id: demo
        objectName: "gestureDemo"
        width: 470
        closePolicy: Popup.CloseOnEscape | Popup.CloseOnPressOutside
        property string label: ""
        property var stroke: ({trace: [], swipe: false})
        readonly property var points: stroke.trace
        readonly property real distance: points.length ? points[points.length - 1][2] : 0
        property real progress: 0

        function showStroke(name, title) {
            label = title;
            stroke = backend.demoStroke(name);
            progress = 0;
            trail.opacity = 1;
            open();
            guide.requestPaint();
            trail.requestPaint();
        }

        onAboutToShow: backend.setFigureEditing(true)
        onOpened: playback.start()
        onAboutToHide: playback.stop()
        onClosed: backend.setFigureEditing(false)
        onProgressChanged: trail.requestPaint()

        Connections {
            target: window
            function onVisibilityChanged() {
                if (demo.visible && (!window.visible || window.visibility === Window.Minimized))
                    demo.close();
            }
        }

        SequentialAnimation {
            id: playback
            loops: Animation.Infinite
            PropertyAction { target: demo; property: "progress"; value: 0 }
            PropertyAction { target: trail; property: "opacity"; value: 1 }
            PauseAnimation { duration: 420 }
            NumberAnimation {
                target: demo; property: "progress"; from: 0; to: 1
                duration: Math.min(5000, 800 + demo.distance * 2.8)
                easing.type: Easing.InOutSine
            }
            PauseAnimation { duration: 880 }
            NumberAnimation { target: trail; property: "opacity"; to: 0; duration: 240 }
        }

        contentItem: ColumnLayout {
            spacing: 14
            RowLayout {
                Layout.fillWidth: true
                SectionTitle {
                    text: demo.label
                    textFormat: Text.PlainText
                    font.pixelSize: 22
                    Layout.fillWidth: true
                    elide: Text.ElideRight
                }
                GlyphButton {
                    objectName: "closeDemo"
                    text: "×"
                    font.pixelSize: 19
                    quiet: true
                    implicitHeight: 32
                    Accessible.name: window.t("Закрыть")
                    onClicked: demo.close()
                }
            }
            SmallText {
                Layout.topMargin: -10
                Layout.fillWidth: true
                wrapMode: Text.WordWrap
                text: demo.stroke.swipe
                    ? window.t("Начни с точки и проведи прямую без наконечника.")
                    : window.t("Начни с точки и обведи контур одним движением.")
            }
            Rectangle {
                Layout.fillWidth: true
                implicitHeight: 268
                radius: 13
                color: window.theme.input
                border.color: window.line
                Canvas {
                    id: guide
                    anchors.fill: parent
                    onPaint: {
                        const pts = demo.points;
                        if (!pts.length) return;
                        const ctx = getContext("2d");
                        ctx.reset();
                        ctx.translate(width / 2, height / 2);
                        ctx.fillStyle = window.line;
                        for (let x = -192; x <= 192; x += 24)
                            for (let y = -120; y <= 120; y += 24)
                                ctx.fillRect(x - 1, y - 1, 2, 2);
                        ctx.lineJoin = "round";
                        ctx.lineCap = "round";
                        ctx.lineWidth = 4;
                        ctx.strokeStyle = window.accent;
                        ctx.globalAlpha = 0.22;
                        ctx.beginPath();
                        ctx.moveTo(pts[0][0], pts[0][1]);
                        for (let i = 1; i < pts.length; ++i)
                            ctx.lineTo(pts[i][0], pts[i][1]);
                        ctx.stroke();
                        ctx.globalAlpha = 1;
                        ctx.lineWidth = 1.5;
                        ctx.beginPath();
                        ctx.arc(pts[0][0], pts[0][1], 8, 0, 2 * Math.PI);
                        ctx.fillStyle = window.theme.input;
                        ctx.fill();
                        ctx.stroke();
                    }
                }
                Canvas {
                    id: trail
                    objectName: "demoTrail"
                    anchors.fill: parent
                    onPaint: {
                        const pts = demo.points;
                        if (!pts.length) return;
                        const ctx = getContext("2d");
                        ctx.reset();
                        ctx.translate(width / 2, height / 2);
                        ctx.lineWidth = 4;
                        ctx.lineJoin = "round";
                        ctx.lineCap = "round";
                        ctx.strokeStyle = window.accent;
                        const end = demo.distance * demo.progress;
                        let x = pts[0][0], y = pts[0][1];
                        ctx.beginPath();
                        ctx.moveTo(x, y);
                        for (let i = 1; i < pts.length; ++i) {
                            const a = pts[i - 1], b = pts[i];
                            const f = Math.min(1, (end - a[2]) / (b[2] - a[2]));
                            x = a[0] + f * (b[0] - a[0]);
                            y = a[1] + f * (b[1] - a[1]);
                            ctx.lineTo(x, y);
                            if (end <= b[2]) break;
                        }
                        ctx.stroke();
                        ctx.fillStyle = window.accent;
                        ctx.globalAlpha = 0.2;
                        ctx.beginPath();
                        ctx.arc(x, y, 15, 0, 2 * Math.PI);
                        ctx.fill();
                        ctx.globalAlpha = 1;
                        ctx.fillStyle = window.ink;
                        ctx.beginPath();
                        ctx.arc(x, y, 6, 0, 2 * Math.PI);
                        ctx.fill();
                    }
                }
            }
            RowLayout {
                Layout.fillWidth: true
                spacing: 14
                GlyphButton {
                    objectName: "pauseDemo"
                    enabled: demo.opened
                    text: playback.paused ? window.t("Продолжить") : window.t("Пауза")
                    Layout.preferredWidth: 112
                    onClicked: playback.paused ? playback.resume() : playback.pause()
                }
                Rectangle {
                    Layout.fillWidth: true
                    implicitHeight: 4
                    color: window.line
                    radius: 2
                    Rectangle {
                        height: parent.height
                        width: parent.width * demo.progress
                        radius: 2
                        color: window.accent
                    }
                }
                GlyphButton {
                    objectName: "replayDemo"
                    enabled: demo.opened
                    text: window.t("Повторить")
                    primary: true
                    onClicked: playback.restart()
                }
            }
        }
    }

    GlyphPopup {
        id: figureDialog
        objectName: "figurePopup"
        property var points: []
        onAboutToShow: {
            backend.setFigureEditing(true);
            nameField.text = "";
            points = [];
            sketch.requestPaint();
            drawingHint.text = window.t("Для открытого жеста важно направление.");
        }
        onOpened: nameField.forceActiveFocus()
        onClosed: backend.setFigureEditing(false)
        contentItem: ColumnLayout {
            spacing: 10
            Text { text: window.t("Своя фигура"); color: window.ink; font.pixelSize: 25; font.weight: Font.DemiBold }
            TextField {
                id: nameField
                objectName: "figureName"
                Layout.fillWidth: true
                placeholderText: window.t("Название фигуры")
                maximumLength: 40
                selectByMouse: true
            }
            Rectangle {
                Layout.fillWidth: true
                Layout.preferredHeight: 214
                color: window.theme.input
                radius: 9
                border.color: window.line
                clip: true
                Canvas {
                    id: sketch
                    property color strokeColor: window.accent
                    onStrokeColorChanged: requestPaint()
                    anchors.fill: parent
                    onPaint: {
                        const points = figureDialog.points;
                        const ctx = getContext("2d");
                        ctx.clearRect(0, 0, width, height);
                        if (points.length < 4)
                            return;
                        ctx.strokeStyle = strokeColor;
                        ctx.lineWidth = 3;
                        ctx.lineJoin = "round";
                        ctx.lineCap = "round";
                        ctx.beginPath();
                        ctx.moveTo(points[0], points[1]);
                        for (let i = 2; i < points.length; i += 2)
                            ctx.lineTo(points[i], points[i + 1]);
                        ctx.stroke();
                    }
                    MouseArea {
                        objectName: "figureSketch"
                        anchors.fill: parent
                        cursorShape: Qt.CrossCursor
                        onPressed: function(mouse) {
                            figureDialog.points = [mouse.x, mouse.y];
                            sketch.requestPaint();
                        }
                        onPositionChanged: function(mouse) {
                            if (!pressed)
                                return;
                            figureDialog.points.push(mouse.x, mouse.y);
                            sketch.requestPaint();
                        }
                        onReleased: function(mouse) {
                            figureDialog.points.push(mouse.x, mouse.y);
                            sketch.requestPaint();
                        }
                    }
                }
            }
            SmallText { id: drawingHint; text: window.t("Для открытого жеста важно направление."); wrapMode: Text.WordWrap; Layout.fillWidth: true }
            RowLayout {
                Layout.alignment: Qt.AlignRight
                GlyphButton { text: window.t("Отмена"); quiet: true; onClicked: figureDialog.close() }
                GlyphButton {
                    text: window.t("Сохранить фигуру")
                    objectName: "saveFigure"
                    primary: true
                    onClicked: {
                        const error = backend.saveFigure(nameField.text, figureDialog.points);
                        if (error)
                            drawingHint.text = error;
                        else
                            figureDialog.close();
                    }
                }
            }
        }
    }
}
