/* Black Devin Calamares installation slideshow */
import QtQuick 2.0;
import calamares.slideshow 1.0;

Presentation
{
    id: presentation

    Rectangle {
        anchors.fill: parent
        color: "#0a0f18"
    }

    Timer {
        interval: 20000
        repeat: true
        onTriggered: presentation.goToNextSlide()
    }

    Slide {
        Image {
            id: background1
            source: "slide1.png"
            width: 520; height: 292
            fillMode: Image.PreserveAspectFit
            anchors.centerIn: parent
            anchors.verticalCenterOffset: -20
        }
        Text {
            anchors.horizontalCenter: background1.horizontalCenter
            anchors.top: background1.bottom
            anchors.topMargin: 12
            color: "#cbd5e1"
            font.pixelSize: 13
            text: qsTr("Welcome to Black Devin.<br/>" +
                  "Privacy-hardened Debian 13 with full kernel &amp; sudo control.<br/>" +
                  "Installation will complete in a few minutes.")
            wrapMode: Text.WordWrap
            width: 600
            horizontalAlignment: Text.Center
        }
    }
}
