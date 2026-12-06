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
                text: "Cada faixa de idade que você marcou ganha uma conta sem senha. Se marcou só uma, essa conta entra sozinha quando o computador ligar. Se marcou mais de uma, cada pessoa escolhe a sua na tela de entrada."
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
                text: "A senha que você criou é do adulto que cuida do computador. Ela é pedida para entrar na conta do adulto e para mudar configurações. No modo Infantil, ela também é pedida para sair."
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
                text: "Na escola, as contas dos alunos voltam ao estado original a cada entrada, e os trabalhos ficam guardados em \"Meus Trabalhos\". Em casa, nada é apagado entre um uso e outro."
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
