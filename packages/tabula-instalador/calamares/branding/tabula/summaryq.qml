/* Tabula's "Resumo" page, for Calamares 3.3.14's summaryq module.

   The widget summary only shows the steps that write their own summary text,
   so it said nothing about "Uso", "Contas" or "Usuários", and it named the
   keyboard in English. This page reads those choices from Calamares' global
   storage instead:
     packagechooser_modo, packagechooser_contas  (packagechooser, legacy method)
     keyboardLayout, keyboardVariant             (keyboard, on leaving the page)
     fullname, username, hostname                (users)
   and keeps Calamares' own text for "Localização" and "Partições", which is
   already in Portuguese (tabula-instalador's translations). Only QtQuick is
   used: the image has no Qt Quick Controls or Kirigami.

   The account names repeat NOME_ESCOLA and NOME_CASA from
   /usr/share/tabula/perfis/*.conf; tools/lint.sh checks they match. */

import QtQuick
import io.calamares.core 1.0
import "teclados.js" as Teclados

Rectangle {
    id: pagina

    // Design tokens (design/tokens.yaml, light theme): text, text-secondary,
    // view and border.
    readonly property color corTexto: "#1C2530"

    readonly property var contas: ({
        "infantil": { "escola": "Educação Infantil", "casa": "Crianças pequenas", "idade": "crianças de 2 a 5 anos" },
        "fundamental": { "escola": "Alunos do Fundamental", "casa": "Crianças", "idade": "crianças de 6 a 14 anos" },
        "medio": { "escola": "Alunos do Médio", "casa": "Adolescentes", "idade": "adolescentes de 15 a 17 anos" }
    })

    // Read the values again each time the page opens: summaryq rebuilds its
    // model then, after every earlier page has stored its choices.
    // Never react to Global's own changed() signal. Calamares 3.3.14 emits it
    // while it still holds the storage lock (GlobalStorage.cpp, ~WriteLock),
    // so reading Global from that handler deadlocks the installer.
    property int geracao: 0
    Connections {
        target: config.summaryModel
        function onModelReset() {
            pagina.geracao++
            rolagem.contentY = 0
        }
    }

    function valor(chave) {
        geracao;
        var v = Global.contains(chave) ? Global.value(chave) : "";
        if (v === undefined || v === null)
            return "";
        if (Array.isArray(v))
            return v.join(",");
        return String(v);
    }

    function html(texto) {
        return texto.replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;");
    }

    readonly property string tituloTeclado: qsTranslate("KeyboardViewStep", "Keyboard", "@label")
    readonly property string tituloParticoes: qsTranslate("PartitionViewStep", "Partitions", "@label")

    readonly property string modo: valor("packagechooser_modo")
    readonly property var gruposEscolhidos: valor("packagechooser_contas").split(",").filter(function (g) { return g in contas })

    function textoTeclado() {
        var layout = valor("keyboardLayout");
        if (layout === "")
            return "";
        var variante = valor("keyboardVariant");
        var chave = variante === "" ? layout : layout + "(" + variante + ")";
        var nome = Teclados.nomes[chave];
        if (nome === undefined)
            nome = (Teclados.nomes[layout] || layout) + (variante === "" ? "" : " (" + variante + ")");
        return "O layout do teclado será definido como <strong>" + html(nome) + "</strong>.";
    }

    // Only "escola" means school. tabula-contas (calamares-modules/
    // tabula-contas/main.py) installs anything else, even a missing or odd
    // value, in home mode, so the page describes home use and the home
    // account names then. tests/test_tabula_contas.py runs these functions.
    function textoUso() {
        if (modo === "escola")
            return "O computador vai ser usado <strong>na escola</strong>.";
        return "O computador vai ser usado <strong>em casa</strong>.";
    }

    function textoContas() {
        var grupos = gruposEscolhidos;
        if (grupos.length === 0)
            return "";
        var linhas = [grupos.length === 1 ? "Esta conta sem senha vai ser criada:" : "Estas contas sem senha vão ser criadas:"];
        for (var i = 0; i < grupos.length; i++) {
            var c = contas[grupos[i]];
            linhas.push("• <strong>" + (modo === "escola" ? c.escola : c.casa) + "</strong>, para " + c.idade);
        }
        linhas.push(grupos.length === 1
            ? "Quando o computador ligar, essa conta entra sozinha."
            : "Quando o computador ligar, cada pessoa escolhe a sua conta na tela de entrada.");
        return linhas.join("<br/>");
    }

    function textoUsuarios() {
        var nome = valor("fullname");
        var usuario = valor("username");
        var computador = valor("hostname");
        var linhas = [];
        if (usuario !== "")
            linhas.push("Conta do adulto: <strong>" + html(nome !== "" ? nome : usuario) + "</strong>, com o nome de usuário <strong>" + html(usuario) + "</strong>.");
        if (computador !== "")
            linhas.push("Nome do computador: <strong>" + html(computador) + "</strong>.");
        return linhas.join("<br/>");
    }

    // Calamares' partition text: the disk line, then one line per job.
    function particaoPrincipal(mensagem) {
        var i = mensagem.indexOf("<br/>");
        return i < 0 ? mensagem : mensagem.substring(0, i);
    }
    function particaoDetalhes(mensagem) {
        var i = mensagem.indexOf("<br/>");
        return i < 0 ? "" : mensagem.substring(i + 5);
    }

    // The window color, like the widget pages around it (the QML view itself
    // is white).
    SystemPalette { id: paleta }
    color: paleta.window

    // Inline components do not see this file's ids: Secao has its own copy
    // of the colors and reads the application font itself.
    component Secao: Column {
        id: secao
        property string titulo
        property string texto
        property string detalhes: ""
        width: parent ? parent.width : 0
        spacing: 6
        visible: texto !== ""

        Text { id: fonteSecao; visible: false }

        Text {
            text: secao.titulo
            color: "#1C2530"
            font.pixelSize: Math.round(fonteSecao.font.pixelSize * 1.4)
            width: parent.width
            wrapMode: Text.Wrap
        }
        Rectangle {
            width: parent.width
            height: corpo.height + 16
            color: "#FFFFFF"
            border.color: "#D6D1C7"
            radius: 4
            Column {
                id: corpo
                x: 12
                y: 8
                width: parent.width - 24
                spacing: 6
                Text {
                    text: secao.texto
                    textFormat: Text.RichText
                    color: "#1C2530"
                    font.pixelSize: fonteSecao.font.pixelSize
                    lineHeight: 1.2
                    width: parent.width
                    wrapMode: Text.Wrap
                }
                Text {
                    visible: secao.detalhes !== ""
                    text: secao.detalhes
                    textFormat: Text.RichText
                    color: "#45525F"
                    font.pixelSize: Math.round(fonteSecao.font.pixelSize * 0.9)
                    width: parent.width
                    wrapMode: Text.Wrap
                }
            }
        }
    }

    // The application font, so the page matches the widget pages.
    Text { id: fonte; visible: false }

    Flickable {
        id: rolagem
        anchors.fill: parent
        anchors.margins: 10
        contentHeight: conteudo.height
        boundsBehavior: Flickable.StopAtBounds
        clip: true

        Column {
            id: conteudo
            width: rolagem.width - 14
            spacing: 10

            Text {
                text: config.message
                color: pagina.corTexto
                font.pixelSize: fonte.font.pixelSize
                width: parent.width
                wrapMode: Text.Wrap
            }

            // Every Calamares summary except the keyboard's (in English, and
            // replaced below) and the partitions' (shown after the accounts).
            Repeater {
                model: config.summaryModel
                delegate: Secao {
                    titulo: model.title
                    texto: (model.title === pagina.tituloTeclado || model.title === pagina.tituloParticoes) ? "" : model.message
                }
            }
            Secao { titulo: pagina.tituloTeclado; texto: pagina.textoTeclado() }
            Secao { titulo: "Uso"; texto: pagina.textoUso() }
            Secao { titulo: "Contas"; texto: pagina.textoContas() }
            Repeater {
                model: config.summaryModel
                delegate: Secao {
                    titulo: model.title
                    texto: model.title === pagina.tituloParticoes ? pagina.particaoPrincipal(model.message) : ""
                    detalhes: model.title === pagina.tituloParticoes ? pagina.particaoDetalhes(model.message) : ""
                }
            }
            Secao { titulo: "Usuários"; texto: pagina.textoUsuarios() }
        }
    }

    // A plain scroll bar: the image has no Qt Quick Controls.
    Rectangle {
        visible: rolagem.contentHeight > rolagem.height
        anchors.right: parent.right
        anchors.rightMargin: 2
        y: rolagem.y + rolagem.visibleArea.yPosition * rolagem.height
        width: 6
        height: rolagem.visibleArea.heightRatio * rolagem.height
        radius: 3
        color: "#848C96"
    }
}
