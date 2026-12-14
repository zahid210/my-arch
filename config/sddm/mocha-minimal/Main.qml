import QtQuick
import QtQuick.Controls
import QtQuick.Effects
import QtQuick.Layouts

Rectangle {
    id: root
    width: 1920
    height: 1080
    color: "#09090b"

    // Parámetros leídos desde theme.conf (variable única glassBg para revertir fácilmente)
    readonly property string themeFont: config.font || "Inter"
    readonly property string displayFont: config.fontDisplay || "Inter Display"
    readonly property string iconFont: config.iconFont || "JetBrainsMono Nerd Font"
    readonly property color colGlassBg: config.glassBg || "#59262628"
    readonly property color colGlassEdge: config.glassEdge || "#2effffff"
    readonly property color colBase: config.base || "#121214"
    readonly property color colText: config.text || "#ffffff"
    readonly property real bgBlur: config.blur !== undefined ? Number(config.blur) : 1.0

    readonly property string currentUser: (userModel && userModel.lastUser) ? userModel.lastUser : "mato5"
    property int currentSessionIndex: 0
    property bool loggingIn: false
    property bool entered: false
    property bool unlocking: false
    property bool inputRevealed: false
    property date currentTime: new Date()

    readonly property bool shouldShowInput: inputRevealed || passwordInput.text.length > 0 || loggingIn
    property real morphT: shouldShowInput ? 1.0 : 0.0

    Behavior on morphT {
        NumberAnimation {
            duration: 480
            easing.type: Easing.OutCubic
        }
    }

    // Crossfade no solapado idéntico al parche de hyprlock-custom
    readonly property real userLabelOpacity: Math.max(0.0, Math.min(1.0, 1.0 - morphT * 2.4))
    readonly property real contentFade: Math.max(0.0, Math.min(1.0, (morphT - 0.25) / 0.75))

    // Fecha limpia en español capitalizada (idéntica a hyprlock: "Sábado, 12 de Diciembre")
    function formatSpanishDate(d) {
        var days = ["Domingo", "Lunes", "Martes", "Miércoles", "Jueves", "Viernes", "Sábado"]
        var months = [
            "Enero", "Febrero", "Marzo", "Abril", "Mayo", "Junio",
            "Julio", "Agosto", "Septiembre", "Octubre", "Noviembre", "Diciembre"
        ]
        return days[d.getDay()] + ", " + d.getDate() + " de " + months[d.getMonth()]
    }

    function resolveInitialSessionIndex() {
        var total = sessionBox.count
        if (total <= 0)
            return 0
        if (sessionModel && sessionModel.lastIndex >= 0 && sessionModel.lastIndex < total)
            return sessionModel.lastIndex
        for (var i = 0; i < total; i++) {
            if (sessionBox.textAt(i) === "Hyprland")
                return i
        }
        for (var j = 0; j < total; j++) {
            var low = String(sessionBox.textAt(j) || "").toLowerCase()
            if (low.indexOf("hyprland") !== -1 && low.indexOf("uwsm") === -1)
                return j
        }
        return 0
    }

    function revealInput() {
        inputRevealed = true
        passwordInput.forceActiveFocus()
        if (passwordInput.text.length === 0 && !loggingIn)
            inactivityTimer.restart()
        else
            inactivityTimer.stop()
    }

    function collapseInput() {
        if (passwordInput.text.length > 0 || loggingIn)
            return
        inactivityTimer.stop()
        inputRevealed = false
    }

    function submitLogin() {
        if (loggingIn || passwordInput.text.length === 0)
            return
        inactivityTimer.stop()
        loggingIn = true
        sddm.login(currentUser, passwordInput.text, root.currentSessionIndex)
    }

    function syncDots(targetLen) {
        var clamped = Math.min(targetLen, 22)
        while (dotsModel.count < clamped)
            dotsModel.append({})
        while (dotsModel.count > clamped)
            dotsModel.remove(dotsModel.count - 1)
    }

    ListModel {
        id: dotsModel
    }

    Timer {
        interval: 1000
        running: true
        repeat: true
        onTriggered: root.currentTime = new Date()
    }

    // Replegar suavemente tras 3 s de inactividad con el campo vacío (igual que fade_timeout = 3000)
    Timer {
        id: inactivityTimer
        interval: 3000
        repeat: false
        onTriggered: root.collapseInput()
    }

    Connections {
        target: sddm
        function onLoginFailed() {
            root.loggingIn = false
            root.unlocking = false
            root.inputRevealed = true
            passwordInput.text = ""
            shakeAnim.restart()
            inactivityTimer.restart()
            passwordInput.forceActiveFocus()
        }
        function onLoginSucceeded() {
            root.loggingIn = false
            root.unlocking = true
            inactivityTimer.stop()
        }
    }

    // Fondo local dentro de la carpeta del tema (con entrada suave)
    Item {
        id: bgLayer
        anchors.fill: parent
        opacity: root.entered ? 1.0 : 0.0
        scale: root.entered ? 1.0 : 1.03

        Behavior on opacity {
            NumberAnimation { duration: 480; easing.type: Easing.OutCubic }
        }
        Behavior on scale {
            NumberAnimation { duration: 600; easing.type: Easing.OutCubic }
        }

        Image {
            id: wallpaper
            anchors.fill: parent
            source: config.background || "arch_black.jpg"
            fillMode: Image.PreserveAspectCrop
            smooth: true
            asynchronous: false
            visible: root.bgBlur <= 0
        }

        // Desenfoque equivalente a hyprlock (blur_passes=4, blur_size=8 Kawase -> MultiEffect)
        MultiEffect {
            anchors.fill: wallpaper
            source: wallpaper
            visible: root.bgBlur > 0
            blurEnabled: true
            blur: root.bgBlur
            blurMax: 64
            blurMultiplier: 1.6
            autoPaddingEnabled: false
        }
    }

    // Fuente en GPU del fondo desenfocado para el shader Liquid Glass de la píldora
    ShaderEffectSource {
        id: bgEffectSource
        sourceItem: bgLayer
        hideSource: false
        live: true
        smooth: true
        visible: false
    }

    // Contenedor general de interfaz (permite fade-out suave al iniciar sesión)
    Item {
        id: uiLayer
        anchors.fill: parent
        opacity: root.unlocking ? 0.0 : 1.0
        scale: root.unlocking ? 1.02 : 1.0

        Behavior on opacity {
            NumberAnimation { duration: 240; easing.type: Easing.OutCubic }
        }
        Behavior on scale {
            NumberAnimation { duration: 240; easing.type: Easing.OutCubic }
        }

        // Fecha en español (-9.5% desde arriba, Inter SemiBold 20px)
        Text {
            id: dateLabel
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: Math.round(parent.height * 0.095) + (root.entered ? 0 : -12)
            text: root.formatSpanishDate(root.currentTime)
            color: Qt.rgba(1.0, 1.0, 1.0, 0.70)
            font.family: root.themeFont
            font.pixelSize: 20
            font.weight: Font.DemiBold
            opacity: root.entered ? 1.0 : 0.0

            Behavior on anchors.topMargin {
                NumberAnimation { duration: 460; easing.type: Easing.OutCubic }
            }
            Behavior on opacity {
                NumberAnimation { duration: 440; easing.type: Easing.OutCubic }
            }
        }

        // Reloj 24 h (-12.5% desde arriba, Inter Display Bold 112px)
        Text {
            id: clockLabel
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.top: parent.top
            anchors.topMargin: Math.round(parent.height * 0.125) + (root.entered ? 0 : -12)
            text: Qt.formatTime(root.currentTime, "HH:mm")
            color: Qt.rgba(1.0, 1.0, 1.0, 0.90)
            font.family: root.displayFont
            font.pixelSize: 112
            font.weight: Font.Bold
            opacity: root.entered ? 1.0 : 0.0

            Behavior on anchors.topMargin {
                NumberAnimation { duration: 460; easing.type: Easing.OutCubic }
            }
            Behavior on opacity {
                NumberAnimation { duration: 440; easing.type: Easing.OutCubic }
            }
        }

        // Bloque inferior centrado en y = 92% (position = 0, -42% desde centro, sin avatar):
        // mato5 <-> píldora Liquid Glass con morphing en el mismo centro exacto
        Item {
            id: bottomAuthSlot
            readonly property real fullW: Math.max(250, Math.round(root.width * 0.15))
            readonly property real fullH: Math.max(40, Math.round(root.height * 0.042))
            readonly property real collapsedW: Math.min(fullW, Math.max(fullH * 2.4, fullW * 0.42))

            width: fullW
            height: fullH
            anchors.horizontalCenter: parent.horizontalCenter
            anchors.verticalCenter: parent.verticalCenter
            anchors.verticalCenterOffset: Math.round(parent.height * 0.42) + (root.entered ? 0 : 12)
            opacity: root.entered ? 1.0 : 0.0

            Behavior on anchors.verticalCenterOffset {
                NumberAnimation { duration: 500; easing.type: Easing.OutCubic }
            }
            Behavior on opacity {
                NumberAnimation { duration: 480; easing.type: Easing.OutCubic }
            }

            // Píldora Liquid Glass sin borde sólido (rounding completo), se expande desde el centro de mato5
            Item {
                id: pillContainer
                readonly property real animW: bottomAuthSlot.collapsedW + (bottomAuthSlot.fullW - bottomAuthSlot.collapsedW) * root.morphT
                property real shakeX: 0

                width: animW
                height: bottomAuthSlot.fullH
                x: (bottomAuthSlot.width - width) / 2.0 + shakeX
                y: 0
                visible: root.morphT > 0.002

                // Shader Liquid Glass adaptativo sin borde (idéntico a hyprlock-custom)
                ShaderEffect {
                    id: pillBg
                    anchors.fill: parent
                    opacity: root.morphT
                    property variant bgSource: bgEffectSource
                    property vector2d pillSize: Qt.vector2d(width, height)
                    property vector4d pillRect: Qt.vector4d(bottomAuthSlot.x + pillContainer.x, bottomAuthSlot.y + pillContainer.y, width, height)
                    property vector2d rootSize: Qt.vector2d(root.width, root.height)
                    property color tintColor: root.colGlassBg
                    fragmentShader: "liquidglass.frag.qsb"
                }

                // Respaldo seguro solo si el shader fallara en algún driver
                Rectangle {
                    anchors.fill: parent
                    visible: pillBg.status === ShaderEffect.Error
                    radius: height / 2
                    color: root.colGlassBg
                    opacity: root.morphT
                    border.width: 0
                }

                // Placeholder "Contraseña" que aparece tras disolverse mato5
                Text {
                    id: placeholderLabel
                    anchors.centerIn: parent
                    text: "Contraseña"
                    color: Qt.rgba(1.0, 1.0, 1.0, 0.55)
                    font.family: root.themeFont
                    font.pixelSize: Math.round(bottomAuthSlot.fullH / 3.4)
                    opacity: passwordInput.text.length === 0 ? root.contentFade : 0.0
                }

                // Puntos ● blancos sin parpadeo (ListModel incremental: solo anima el punto nuevo)
                Row {
                    id: dotsRow
                    anchors.centerIn: parent
                    spacing: 7
                    visible: dotsModel.count > 0
                    opacity: root.contentFade

                    move: Transition {
                        NumberAnimation { properties: "x"; duration: 120; easing.type: Easing.OutCubic }
                    }

                    Repeater {
                        model: dotsModel
                        delegate: Rectangle {
                            width: 8
                            height: 8
                            radius: 4
                            color: Qt.rgba(1.0, 1.0, 1.0, 0.92)
                            opacity: 0.0
                            scale: 0.55

                            Component.onCompleted: {
                                opacity = 1.0
                                scale = 1.0
                            }

                            Behavior on opacity {
                                NumberAnimation { duration: 110; easing.type: Easing.OutCubic }
                            }
                            Behavior on scale {
                                NumberAnimation { duration: 130; easing.type: Easing.OutCubic }
                            }
                        }
                    }
                }

                // Shake horizontal idéntico a macOS / hyprlock-custom (279 ms)
                SequentialAnimation {
                    id: shakeAnim
                    NumberAnimation { target: pillContainer; property: "shakeX"; to: -10; duration: 42; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pillContainer; property: "shakeX"; to:  10; duration: 42; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pillContainer; property: "shakeX"; to:  -7; duration: 42; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pillContainer; property: "shakeX"; to:   7; duration: 42; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pillContainer; property: "shakeX"; to:  -4; duration: 38; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pillContainer; property: "shakeX"; to:   4; duration: 38; easing.type: Easing.InOutQuad }
                    NumberAnimation { target: pillContainer; property: "shakeX"; to:   0; duration: 35; easing.type: Easing.OutQuad }
                }
            }

            // TextField siempre enfocado (permite empezar a escribir directamente sin hacer clic antes)
            TextField {
                id: passwordInput
                anchors.fill: parent
                echoMode: TextInput.Password
                color: "transparent"
                selectionColor: "transparent"
                selectedTextColor: "transparent"
                cursorVisible: false
                cursorDelegate: Item { width: 0; height: 0 }
                enabled: !root.loggingIn
                focus: true
                background: Item {}

                onTextChanged: {
                    root.syncDots(text.length)
                    if (text.length > 0) {
                        root.inputRevealed = true
                        inactivityTimer.stop()
                    } else if (root.inputRevealed && !root.loggingIn) {
                        inactivityTimer.restart()
                    }
                }

                Keys.onReturnPressed: root.submitLogin()
                Keys.onEnterPressed: root.submitLogin()
                Keys.onEscapePressed: {
                    if (passwordInput.text.length > 0) {
                        passwordInput.text = ""
                    } else {
                        root.collapseInput()
                    }
                }
            }

            // Cursor I-beam cuando la píldora está desplegada
            MouseArea {
                anchors.fill: parent
                enabled: root.morphT >= 0.5
                hoverEnabled: true
                cursorShape: Qt.IBeamCursor
                onClicked: {
                    passwordInput.forceActiveFocus()
                    if (passwordInput.text.length === 0 && !root.loggingIn)
                        inactivityTimer.restart()
                }
            }

            // Nombre de usuario mato5 en el mismo centro exacto: clic despliega la píldora
            Text {
                id: userLabel
                anchors.centerIn: parent
                text: root.currentUser
                color: Qt.rgba(1.0, 1.0, 1.0, 0.78)
                font.family: root.themeFont
                font.pixelSize: 15
                font.weight: Font.DemiBold
                opacity: root.userLabelOpacity
                visible: root.userLabelOpacity > 0.002

                MouseArea {
                    anchors.fill: parent
                    anchors.leftMargin: -18
                    anchors.rightMargin: -18
                    anchors.topMargin: -12
                    anchors.bottomMargin: -12
                    enabled: root.morphT < 0.5
                    hoverEnabled: true
                    cursorShape: Qt.PointingHandCursor
                    onClicked: root.revealInput()
                }
            }
        }

        // Selector discreto de sesión abajo a la izquierda (esquinas rectas, Inter, Liquid Glass)
        ComboBox {
            id: sessionBox
            anchors.left: parent.left
            anchors.bottom: parent.bottom
            anchors.leftMargin: 24
            anchors.bottomMargin: 20
            width: 170
            height: 30
            hoverEnabled: true
            opacity: root.entered ? 0.78 : 0.0
            model: sessionModel
            textRole: "name"
            currentIndex: root.currentSessionIndex
            onActivated: function(idx) {
                root.currentSessionIndex = idx
                passwordInput.forceActiveFocus()
            }
            font.family: root.themeFont
            font.pixelSize: 12

            Behavior on opacity {
                NumberAnimation { duration: 480; easing.type: Easing.OutCubic }
            }

            delegate: ItemDelegate {
                width: sessionBox.width
                contentItem: Text {
                    text: model.name
                    color: highlighted ? Qt.rgba(1.0, 1.0, 1.0, 0.96) : Qt.rgba(1.0, 1.0, 1.0, 0.75)
                    font.family: root.themeFont
                    font.pixelSize: 12
                    elide: Text.ElideRight
                    verticalAlignment: Text.AlignVCenter
                    Behavior on color { ColorAnimation { duration: 140 } }
                }
                highlighted: sessionBox.highlightedIndex === index
                background: Rectangle {
                    radius: 0
                    color: highlighted ? Qt.rgba(1.0, 1.0, 1.0, 0.14) : "transparent"
                    Behavior on color { ColorAnimation { duration: 140 } }
                }
            }

            contentItem: Text {
                leftPadding: 10
                rightPadding: 22
                text: sessionBox.displayText
                color: sessionBox.hovered ? Qt.rgba(1.0, 1.0, 1.0, 0.94) : Qt.rgba(1.0, 1.0, 1.0, 0.68)
                font.family: root.themeFont
                font.pixelSize: 12
                verticalAlignment: Text.AlignVCenter
                elide: Text.ElideRight
                Behavior on color { ColorAnimation { duration: 180 } }
            }

            indicator: Text {
                anchors.right: parent.right
                anchors.rightMargin: 9
                anchors.verticalCenter: parent.verticalCenter
                text: "▾"
                color: sessionBox.hovered ? Qt.rgba(1.0, 1.0, 1.0, 0.94) : Qt.rgba(1.0, 1.0, 1.0, 0.65)
                font.family: root.themeFont
                font.pixelSize: 11
                Behavior on color { ColorAnimation { duration: 180 } }
            }

            background: Rectangle {
                radius: 0
                color: sessionBox.hovered ? Qt.rgba(38/255, 38/255, 40/255, 0.55) : root.colGlassBg
                border.width: 0
                Behavior on color { ColorAnimation { duration: 180 } }
            }

            popup: Popup {
                y: -height - 4
                width: sessionBox.width
                padding: 2
                enter: Transition {
                    NumberAnimation { property: "opacity"; from: 0.0; to: 1.0; duration: 150; easing.type: Easing.OutCubic }
                }
                exit: Transition {
                    NumberAnimation { property: "opacity"; from: 1.0; to: 0.0; duration: 120; easing.type: Easing.OutCubic }
                }
                contentItem: ListView {
                    clip: true
                    implicitHeight: contentHeight
                    model: sessionBox.popup.visible ? sessionBox.delegateModel : null
                    currentIndex: sessionBox.highlightedIndex
                }
                background: Rectangle {
                    radius: 0
                    color: Qt.rgba(38/255, 38/255, 40/255, 0.85)
                    border.width: 1
                    border.color: root.colGlassEdge
                }
            }
        }

        // Botones discretos de reiniciar y apagar abajo a la derecha (esquinas rectas, monocromáticos blancos)
        Row {
            anchors.right: parent.right
            anchors.bottom: parent.bottom
            anchors.rightMargin: 24
            anchors.bottomMargin: 20
            spacing: 8
            opacity: root.entered ? 0.78 : 0.0

            Behavior on opacity {
                NumberAnimation { duration: 480; easing.type: Easing.OutCubic }
            }

            Button {
                id: rebootBtn
                width: 34
                height: 30
                hoverEnabled: true
                scale: pressed ? 0.94 : 1.0
                onClicked: sddm.reboot()
                ToolTip.visible: hovered
                ToolTip.text: "Reiniciar"

                Behavior on scale {
                    NumberAnimation { duration: 110; easing.type: Easing.OutCubic }
                }

                contentItem: Text {
                    text: "󰜉"
                    color: rebootBtn.hovered ? Qt.rgba(1.0, 1.0, 1.0, 0.96) : Qt.rgba(1.0, 1.0, 1.0, 0.68)
                    font.family: root.iconFont
                    font.pixelSize: 15
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    Behavior on color { ColorAnimation { duration: 180 } }
                }
                background: Rectangle {
                    radius: 0
                    color: rebootBtn.hovered ? Qt.rgba(38/255, 38/255, 40/255, 0.55) : root.colGlassBg
                    border.width: 0
                    Behavior on color { ColorAnimation { duration: 180 } }
                }
            }

            Button {
                id: powerBtn
                width: 34
                height: 30
                hoverEnabled: true
                scale: pressed ? 0.94 : 1.0
                onClicked: sddm.powerOff()
                ToolTip.visible: hovered
                ToolTip.text: "Apagar"

                Behavior on scale {
                    NumberAnimation { duration: 110; easing.type: Easing.OutCubic }
                }

                contentItem: Text {
                    text: "󰐥"
                    color: powerBtn.hovered ? Qt.rgba(1.0, 1.0, 1.0, 0.96) : Qt.rgba(1.0, 1.0, 1.0, 0.68)
                    font.family: root.iconFont
                    font.pixelSize: 15
                    horizontalAlignment: Text.AlignHCenter
                    verticalAlignment: Text.AlignVCenter
                    Behavior on color { ColorAnimation { duration: 180 } }
                }
                background: Rectangle {
                    radius: 0
                    color: powerBtn.hovered ? Qt.rgba(38/255, 38/255, 40/255, 0.55) : root.colGlassBg
                    border.width: 0
                    Behavior on color { ColorAnimation { duration: 180 } }
                }
            }
        }
    }

    Component.onCompleted: {
        root.currentSessionIndex = root.resolveInitialSessionIndex()
        passwordInput.forceActiveFocus()
        root.entered = true
    }
}
