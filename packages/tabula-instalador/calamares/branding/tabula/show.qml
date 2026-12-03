/* Tabula installer slideshow, shown while files are copied. Tabula ships
 * in pt-BR only, so the text is written in Portuguese directly. */
import QtQuick 2.0
import calamares.slideshow 1.0

Presentation {
    id: presentation

    function nextSlide() {
        presentation.goToNextSlide();
    }

    Timer {
        id: advanceTimer
        interval: 15000
        running: presentation.activatedInCalamares
        repeat: true
        onTriggered: nextSlide()
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#F6F4EF"
            Text {
                anchors.centerIn: parent
                width: parent.width * 0.75
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                color: "#1C2530"
                font.pixelSize: 22
                text: "O Tabula está sendo instalado. Isso leva alguns minutos, e você pode deixar o computador trabalhando sozinho."
            }
        }
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#F6F4EF"
            Text {
                anchors.centerIn: parent
                width: parent.width * 0.75
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                color: "#1C2530"
                font.pixelSize: 22
                text: "Quando o computador ligar, ele abre o modo Infantil, com ícones grandes e sem acesso às configurações. Para sair, um adulto digita a senha que você está criando agora."
            }
        }
    }

    Slide {
        Rectangle {
            anchors.fill: parent
            color: "#F6F4EF"
            Text {
                anchors.centerIn: parent
                width: parent.width * 0.75
                wrapMode: Text.WordWrap
                horizontalAlignment: Text.AlignHCenter
                color: "#1C2530"
                font.pixelSize: 22
                text: "O Tabula funciona sem internet e não coleta dados sobre você nem sobre o uso do computador."
            }
        }
    }

    function onActivate() { }
    function onLeave() { }
}
