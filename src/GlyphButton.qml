import QtQuick
import QtQuick.Controls

Button {
    id: control
    property bool selected: false
    property bool primary: false
    property bool quiet: false
    property bool danger: false
    property int textAlignment: Text.AlignHCenter
    readonly property var theme: ApplicationWindow.window ? ApplicationWindow.window.theme : null
    hoverEnabled: true
    implicitHeight: 40
    leftPadding: 13
    rightPadding: 13
    font.family: "Segoe UI"
    font.pixelSize: 13
    font.weight: Font.DemiBold
    scale: down ? 0.975 : 1
    Behavior on scale { NumberAnimation { duration: 95; easing.type: Easing.OutCubic } }

    contentItem: Text {
        text: control.text
        font: control.font
        elide: Text.ElideRight
        verticalAlignment: Text.AlignVCenter
        horizontalAlignment: control.textAlignment
        color: !control.enabled ? (control.theme?.disabled ?? "#677778")
             : control.primary ? (control.theme?.onAccent ?? "#101719")
             : control.danger ? "#ffb5bc"
             : control.selected ? (control.theme?.softInk ?? "#edf7f4")
             : control.hovered ? (control.theme?.ink ?? "#edf7f4") : (control.theme?.muted ?? "#b7c8ca")
        Behavior on color { ColorAnimation { duration: 150 } }
    }

    background: Rectangle {
        radius: 9
        color: control.primary ? (control.hovered ? (control.theme?.accentHover ?? control.palette.highlight)
                                                  : control.palette.highlight)
             : control.danger && control.hovered ? "#432a34"
             : control.selected ? (control.hovered ? control.theme?.selectionHover : control.theme?.selection) ?? "#243b34"
             : control.hovered ? (control.theme?.hover ?? "#263737")
             : control.quiet ? "transparent" : (control.theme?.card ?? "#1d2b2e")
        border.width: 1
        border.color: control.visualFocus ? control.palette.highlight
                    : control.primary || control.quiet ? "transparent"
                    : control.selected ? (control.theme?.selectionLine ?? "#3d6252") : (control.theme?.line ?? "#304143")
        Behavior on color { ColorAnimation { duration: 150 } }
        Behavior on border.color { ColorAnimation { duration: 150 } }
    }
}
