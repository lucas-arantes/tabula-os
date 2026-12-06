<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<!-- Tabula corrections to Calamares 3.3.14 lang/calamares_pt_BR.ts (vendored as
     calamares_pt_BR.upstream.ts). debian/rules merges the two with lconvert, this
     file last so its translations win, and tools/verificar-overrides.py checks that
     every message here still exists upstream with the same %N placeholders. -->
<TS language="pt_BR" version="2.1">
  <context>
    <name>CalamaresWindow</name>
    <message>
      <source>%1 Installer</source>
      <translation>Instalador do %1</translation>
    </message>
  </context>
  <context>
    <name>WelcomePage</name>
    <message>
      <source>Select application and system language</source>
      <translation>Escolha o idioma do sistema e dos programas</translation>
    </message>
  </context>
  <context>
    <name>Config</name>
    <message>
      <source>&lt;h1&gt;Welcome to the %1 installer&lt;/h1&gt;</source>
      <translation>&lt;h1&gt;Bem-vindo ao instalador do %1&lt;/h1&gt;</translation>
    </message>
    <message>
      <source>This program will ask you some questions and set up %2 on your computer.</source>
      <translation>Este programa vai fazer algumas perguntas e instalar o %2 neste computador.</translation>
    </message>
    <message>
      <source>This computer does not satisfy the minimum requirements for installing %1.&lt;br/&gt;Installation cannot continue.</source>
      <translation>Este computador não tem o mínimo necessário para instalar o %1.&lt;br/&gt;Não é possível continuar a instalação.</translation>
    </message>
    <message>
      <source>This computer does not satisfy some of the recommended requirements for installing %1.&lt;br/&gt;Installation can continue, but some features might be disabled.</source>
      <translation>Este computador não tem tudo o que é recomendado para instalar o %1.&lt;br/&gt;Você pode continuar a instalação, mas alguns recursos podem ficar desligados.</translation>
    </message>
    <message>
      <source>Set timezone to %1.</source>
      <comment>@action</comment>
      <translation>O fuso horário será definido como %1.</translation>
    </message>
    <message>
      <source>The numbers and dates locale will be set to %1.</source>
      <comment>@info</comment>
      <translation>O formato de números e datas será definido como %1.</translation>
    </message>
    <message>
      <source>Keyboard model has been set to %1.</source>
      <comment>@label, %1 is keyboard model, as in Apple Magic Keyboard</comment>
      <translation>O modelo do teclado será definido como %1.</translation>
    </message>
    <message>
      <source>Keyboard layout has been set to %1/%2.</source>
      <comment>@label, %1 is layout, %2 is layout variant</comment>
      <translation>O layout do teclado será definido como %1/%2.</translation>
    </message>
    <message>
      <source>Package Selection</source>
      <translation>Escolha na lista</translation>
    </message>
    <message>
      <source>Please pick a product from the list. The selected product will be installed.</source>
      <translation>Clique em um item da lista para ver a explicação e escolher.</translation>
    </message>
    <message>
      <source>Your passwords do not match!</source>
      <translation>As senhas não são iguais.</translation>
    </message>
    <message>
      <source>Your hostname is too short.</source>
      <translation>O nome do computador é muito curto.</translation>
    </message>
    <message>
      <source>Your hostname is too long.</source>
      <translation>O nome do computador é muito longo.</translation>
    </message>
    <message>
      <source>'%1' is not allowed as hostname.</source>
      <translation>'%1' não pode ser usado como nome do computador.</translation>
    </message>
    <message>
      <source>'%1' is not allowed as username.</source>
      <translation>'%1' não pode ser usado como nome de usuário.</translation>
    </message>
    <message>
      <source>Only lowercase letters, numbers, underscore and hyphen are allowed.</source>
      <translation>Use só letras minúsculas, números, sublinhado (_) e hífen (-).</translation>
    </message>
    <message>
      <source>Only letters, numbers, underscore and hyphen are allowed.</source>
      <translation>Use só letras, números, sublinhado (_) e hífen (-).</translation>
    </message>
    <message>
      <source>Your username must start with a lowercase letter or underscore.</source>
      <translation>O nome de usuário precisa começar com uma letra minúscula ou sublinhado (_).</translation>
    </message>
    <message>
      <source>This is an overview of what will happen once you start the install procedure.</source>
      <translation>Veja o que vai acontecer quando a instalação começar.</translation>
    </message>
    <message>
      <source>Installation Complete</source>
      <comment>@title</comment>
      <translation>Instalação concluída</translation>
    </message>
    <message>
      <source>The installation of %1 is complete.</source>
      <comment>@info</comment>
      <translation>A instalação do %1 terminou.</translation>
    </message>
    <message>
      <source>Installation Failed</source>
      <comment>@title</comment>
      <translation>A instalação falhou</translation>
    </message>
    <message>
      <source>The installation of %1 did not complete successfully.</source>
      <comment>@info</comment>
      <translation>A instalação do %1 não deu certo.</translation>
    </message>
  </context>
  <context>
    <name>GeneralRequirements</name>
    <message>
      <source>Please ensure the system has at least %1 GiB available drive space.</source>
      <translation>O computador precisa ter pelo menos %1 GiB livres no disco.</translation>
    </message>
    <message>
      <source>Available drive space is all of the hard disks and SSDs connected to the system.</source>
      <translation>O instalador soma o espaço de todos os discos rígidos e SSDs ligados ao computador.</translation>
    </message>
    <message>
      <source>There is not enough drive space. At least %1 GiB is required.</source>
      <translation>Não há espaço suficiente no disco. São necessários pelo menos %1 GiB.</translation>
    </message>
    <message>
      <source>The system does not have enough working memory. At least %1 GiB is required.</source>
      <translation>O computador não tem memória RAM suficiente. São necessários pelo menos %1 GiB.</translation>
    </message>
    <message>
      <source>The system is not plugged in to a power source.</source>
      <translation>O computador não está ligado na tomada.</translation>
    </message>
  </context>
  <context>
    <name>Calamares::RequirementsChecker</name>
    <message numerus="yes">
      <source>Waiting for %n module(s)…</source>
      <comment>@status</comment>
      <translation>
        <numerusform>Falta %n verificação…</numerusform>
        <numerusform>Faltam %n verificações…</numerusform>
      </translation>
    </message>
    <message>
      <source>Requirements checking for module '%1' is complete.</source>
      <comment>@info</comment>
      <translation>A verificação do módulo '%1' terminou.</translation>
    </message>
    <message>
      <source>System-requirements checking is complete.</source>
      <comment>@info</comment>
      <translation>A verificação do computador terminou.</translation>
    </message>
  </context>
  <context>
    <name>ResultsListWidget</name>
    <message>
      <source>Checking requirements again in a few seconds ...</source>
      <translation>Verificando de novo em alguns segundos…</translation>
    </message>
  </context>
  <context>
    <name>LocalePage</name>
    <message>
      <source>Zone:</source>
      <comment>@label</comment>
      <translation>Cidade:</translation>
    </message>
    <message>
      <source>&amp;Change…</source>
      <comment>@button</comment>
      <translation>&amp;Mudar…</translation>
    </message>
  </context>
  <context>
    <name>LCLocaleDialog</name>
    <message>
      <source>System Locale Setting</source>
      <comment>@title</comment>
      <translation>Configuração regional do sistema</translation>
    </message>
  </context>
  <context>
    <name>Page_Keyboard</name>
    <message>
      <source>Type here to test your keyboard</source>
      <translation>Digite aqui para testar o teclado</translation>
    </message>
    <message>
      <source>Switch Keyboard:</source>
      <translation>Atalho para trocar o teclado:</translation>
    </message>
  </context>
  <context>
    <name>PackageChooserPage</name>
    <message>
      <source>Package Selection</source>
      <translation>Escolha na lista</translation>
    </message>
    <message>
      <source>Please pick a product from the list. The selected product will be installed.</source>
      <translation>Clique em um item da lista para ver a explicação e escolher.</translation>
    </message>
  </context>
  <context>
    <name>ChoicePage</name>
    <message>
      <source>Select storage de&amp;vice:</source>
      <comment>@label</comment>
      <translation>Escolha o &amp;disco:</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Erase disk&lt;/strong&gt;&lt;br/&gt;This will &lt;font color="red"&gt;delete&lt;/font&gt; all data currently present on the selected storage device.</source>
      <translation>&lt;strong&gt;Apagar o disco&lt;/strong&gt;&lt;br/&gt;O instalador vai &lt;font color="red"&gt;apagar&lt;/font&gt; tudo o que está no disco escolhido.</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Install alongside&lt;/strong&gt;&lt;br/&gt;The installer will shrink a partition to make room for %1.</source>
      <translation>&lt;strong&gt;Instalar ao lado&lt;/strong&gt;&lt;br/&gt;O instalador diminui uma partição para abrir espaço para o %1.</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Replace a partition&lt;/strong&gt;&lt;br/&gt;Replaces a partition with %1.</source>
      <translation>&lt;strong&gt;Substituir uma partição&lt;/strong&gt;&lt;br/&gt;&lt;font color="red"&gt;Apaga&lt;/font&gt; tudo o que está em uma partição e instala o %1 no lugar.</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Manual partitioning&lt;/strong&gt;&lt;br/&gt;You can create or resize partitions yourself.</source>
      <translation>&lt;strong&gt;Particionamento manual&lt;/strong&gt;&lt;br/&gt;Você mesmo cria as partições ou muda o tamanho delas.</translation>
    </message>
    <message>
      <source>This storage device does not seem to have an operating system on it. What would you like to do?&lt;br/&gt;You will be able to review and confirm your choices before any change is made to the storage device.</source>
      <translation>Parece que este disco não tem nenhum sistema operacional. O que você quer fazer?&lt;br/&gt;Antes de qualquer mudança no disco, você vai poder revisar e confirmar suas escolhas.</translation>
    </message>
    <message>
      <source>This storage device has %1 on it. What would you like to do?&lt;br/&gt;You will be able to review and confirm your choices before any change is made to the storage device.</source>
      <translation>Este disco tem o %1. O que você quer fazer?&lt;br/&gt;Antes de qualquer mudança no disco, você vai poder revisar e confirmar suas escolhas.</translation>
    </message>
    <message>
      <source>This storage device already has an operating system on it. What would you like to do?&lt;br/&gt;You will be able to review and confirm your choices before any change is made to the storage device.</source>
      <translation>Este disco já tem um sistema operacional. O que você quer fazer?&lt;br/&gt;Antes de qualquer mudança no disco, você vai poder revisar e confirmar suas escolhas.</translation>
    </message>
    <message>
      <source>This storage device has multiple operating systems on it. What would you like to do?&lt;br/&gt;You will be able to review and confirm your choices before any change is made to the storage device.</source>
      <translation>Este disco tem vários sistemas operacionais. O que você quer fazer?&lt;br/&gt;Antes de qualquer mudança no disco, você vai poder revisar e confirmar suas escolhas.</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Select a partition to shrink, then drag the bottom bar to resize&lt;/strong&gt;</source>
      <translation>&lt;strong&gt;Escolha a partição que vai diminuir e arraste a barra de baixo para ajustar o tamanho&lt;/strong&gt;</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Select a partition to install on&lt;/strong&gt;</source>
      <comment>@label</comment>
      <translation>&lt;strong&gt;Escolha a partição onde instalar&lt;/strong&gt;</translation>
    </message>
    <message>
      <source>An EFI system partition cannot be found anywhere on this system. Please go back and use manual partitioning to set up %1.</source>
      <comment>@info, %1 is product name</comment>
      <translation>O instalador não encontrou nenhuma partição de sistema EFI neste computador. Volte e use o particionamento manual para instalar o %1.</translation>
    </message>
    <message>
      <source>This storage device has one of its partitions &lt;strong&gt;mounted&lt;/strong&gt;.</source>
      <comment>@info</comment>
      <translation>Uma das partições deste disco está &lt;strong&gt;em uso&lt;/strong&gt;.</translation>
    </message>
  </context>
  <context>
    <name>PartitionViewStep</name>
    <message>
      <source>&lt;strong&gt;Erase&lt;/strong&gt; disk &lt;strong&gt;%2&lt;/strong&gt; (%3) and install %1</source>
      <comment>@info</comment>
      <translation>&lt;strong&gt;Apagar&lt;/strong&gt; o disco &lt;strong&gt;%2&lt;/strong&gt; (%3) e instalar o %1</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Erase&lt;/strong&gt; disk and install %1</source>
      <comment>@label</comment>
      <translation>&lt;strong&gt;Apagar&lt;/strong&gt; o disco e instalar o %1</translation>
    </message>
    <message>
      <source>Install %1 &lt;strong&gt;alongside&lt;/strong&gt; another operating system on disk &lt;strong&gt;%2&lt;/strong&gt; (%3)</source>
      <comment>@info</comment>
      <translation>Instalar o %1 &lt;strong&gt;ao lado&lt;/strong&gt; de outro sistema operacional no disco &lt;strong&gt;%2&lt;/strong&gt; (%3)</translation>
    </message>
    <message>
      <source>Install %1 &lt;strong&gt;alongside&lt;/strong&gt; another operating system</source>
      <comment>@label</comment>
      <translation>Instalar o %1 &lt;strong&gt;ao lado&lt;/strong&gt; de outro sistema operacional</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Replace&lt;/strong&gt; a partition on disk &lt;strong&gt;%2&lt;/strong&gt; (%3) with %1</source>
      <comment>@info</comment>
      <translation>&lt;strong&gt;Substituir&lt;/strong&gt; uma partição do disco &lt;strong&gt;%2&lt;/strong&gt; (%3) pelo %1</translation>
    </message>
    <message>
      <source>&lt;strong&gt;Replace&lt;/strong&gt; a partition with %1</source>
      <comment>@label</comment>
      <translation>&lt;strong&gt;Substituir&lt;/strong&gt; uma partição pelo %1</translation>
    </message>
  </context>
  <context>
    <name>CreatePartitionTableJob</name>
    <message>
      <source>Creating new &lt;strong&gt;%1&lt;/strong&gt; partition table on &lt;strong&gt;%2&lt;/strong&gt; (%3)…</source>
      <comment>@status</comment>
      <translation>Criar uma nova tabela de partições &lt;strong&gt;%1&lt;/strong&gt; em &lt;strong&gt;%2&lt;/strong&gt; (%3)</translation>
    </message>
  </context>
  <context>
    <name>CreatePartitionJob</name>
    <message>
      <source>Create new &lt;strong&gt;%1MiB&lt;/strong&gt; partition on &lt;strong&gt;%3&lt;/strong&gt; (%2) with entries &lt;em&gt;%4&lt;/em&gt;</source>
      <comment>@info</comment>
      <translation>Criar uma partição de &lt;strong&gt;%1MiB&lt;/strong&gt; em &lt;strong&gt;%3&lt;/strong&gt; (%2), identificada como &lt;em&gt;%4&lt;/em&gt;</translation>
    </message>
    <message>
      <source>Create new %1MiB partition on %3 (%2) with entries %4</source>
      <comment>@title</comment>
      <translation>Criar uma partição de %1MiB em %3 (%2), identificada como %4</translation>
    </message>
    <message>
      <source>Create new &lt;strong&gt;%1MiB&lt;/strong&gt; partition on &lt;strong&gt;%3&lt;/strong&gt; (%2)</source>
      <comment>@info</comment>
      <translation>Criar uma partição de &lt;strong&gt;%1MiB&lt;/strong&gt; em &lt;strong&gt;%3&lt;/strong&gt; (%2)</translation>
    </message>
    <message>
      <source>Create new %1MiB partition on %3 (%2)</source>
      <comment>@title</comment>
      <translation>Criar uma partição de %1MiB em %3 (%2)</translation>
    </message>
    <message>
      <source>Create new &lt;strong&gt;%2MiB&lt;/strong&gt; partition on &lt;strong&gt;%4&lt;/strong&gt; (%3) with file system &lt;strong&gt;%1&lt;/strong&gt;</source>
      <comment>@info</comment>
      <translation>Criar uma partição &lt;strong&gt;%1&lt;/strong&gt; de &lt;strong&gt;%2MiB&lt;/strong&gt; em &lt;strong&gt;%4&lt;/strong&gt; (%3)</translation>
    </message>
    <message>
      <source>Create new %2MiB partition on %4 (%3) with file system %1</source>
      <comment>@title</comment>
      <translation>Criar uma partição %1 de %2MiB em %4 (%3)</translation>
    </message>
  </context>
  <context>
    <name>SetPartFlagsJob</name>
    <message>
      <source>Set flags on %1MiB &lt;strong&gt;%2&lt;/strong&gt; partition to &lt;strong&gt;%3&lt;/strong&gt;</source>
      <comment>@info</comment>
      <translation>Marcar a partição &lt;strong&gt;%2&lt;/strong&gt; de %1MiB como &lt;strong&gt;%3&lt;/strong&gt;</translation>
    </message>
    <message>
      <source>Set flags on new partition to &lt;strong&gt;%1&lt;/strong&gt;</source>
      <comment>@info</comment>
      <translation>Marcar a nova partição como &lt;strong&gt;%1&lt;/strong&gt;</translation>
    </message>
    <message>
      <source>Set flags on %1MiB %2 partition</source>
      <comment>@title</comment>
      <translation>Marcar a partição %2 de %1MiB</translation>
    </message>
  </context>
  <context>
    <name>FillGlobalStorageJob</name>
    <message>
      <source>Install %1 on &lt;strong&gt;new&lt;/strong&gt; %2 system partition</source>
      <comment>@info</comment>
      <translation>Instalar o %1 na &lt;strong&gt;nova&lt;/strong&gt; partição %2 do sistema</translation>
    </message>
    <message>
      <source>Install %1 on &lt;strong&gt;new&lt;/strong&gt; %2 system partition with features &lt;em&gt;%3&lt;/em&gt;</source>
      <comment>@info</comment>
      <translation>Instalar o %1 na &lt;strong&gt;nova&lt;/strong&gt; partição %2 do sistema, com os recursos &lt;em&gt;%3&lt;/em&gt;</translation>
    </message>
    <message>
      <source>Set up &lt;strong&gt;new&lt;/strong&gt; %2 partition with mount point &lt;strong&gt;%1&lt;/strong&gt;%3</source>
      <comment>@info</comment>
      <translation>Preparar a &lt;strong&gt;nova&lt;/strong&gt; partição %2, montada em &lt;strong&gt;%1&lt;/strong&gt;%3</translation>
    </message>
  </context>
  <context>
    <name>Page_UserSetup</name>
    <message>
      <source>Log in automatically without asking for the password.</source>
      <translation>Entrar automaticamente, sem pedir a senha.</translation>
    </message>
    <message>
      <source>&lt;small&gt;Enter the same password twice, so that it can be checked for typing errors. A good password will contain a mixture of letters, numbers and punctuation, should be at least eight characters long, and should be changed at regular intervals.&lt;/small&gt;</source>
      <translation>&lt;small&gt;Digite a mesma senha duas vezes, para conferir se não houve erro de digitação. Uma boa senha mistura letras, números e sinais de pontuação, tem pelo menos oito caracteres e deve ser trocada de tempos em tempos.&lt;/small&gt;</translation>
    </message>
    <message>
      <source>&lt;small&gt;Enter the same password twice, so that it can be checked for typing errors.&lt;/small&gt;</source>
      <translation>&lt;small&gt;Digite a mesma senha duas vezes, para conferir se não houve erro de digitação.&lt;/small&gt;</translation>
    </message>
    <message>
      <source>When this box is checked, password-strength checking is done and you will not be able to use a weak password.</source>
      <translation>Com esta opção marcada, o instalador confere a força da senha e não aceita senha fraca.</translation>
    </message>
  </context>
  <context>
    <name>PWQ</name>
    <message>
      <source>No password supplied</source>
      <translation>Nenhuma senha digitada</translation>
    </message>
  </context>
  <context>
    <name>Calamares::ViewManager</name>
    <message>
      <source>Continue with Installation?</source>
      <comment>@title</comment>
      <translation>Começar a instalação?</translation>
    </message>
    <message>
      <source>The %1 installer is about to make changes to your disk in order to install %2.&lt;br/&gt;&lt;strong&gt;You will not be able to undo these changes.&lt;/strong&gt;</source>
      <comment>%1 is short product name, %2 is short product name with version</comment>
      <translation>O instalador do %1 vai fazer mudanças no disco para instalar o %2.&lt;br/&gt;&lt;strong&gt;Você não vai poder desfazer essas mudanças.&lt;/strong&gt;</translation>
    </message>
    <message>
      <source>&amp;Install Now</source>
      <comment>@button</comment>
      <translation>&amp;Instalar agora</translation>
    </message>
    <message>
      <source>Cancel Installation?</source>
      <comment>@title</comment>
      <translation>Cancelar a instalação?</translation>
    </message>
    <message>
      <source>Do you really want to cancel the current install process?
The installer will quit and all changes will be lost.</source>
      <translation>Quer mesmo cancelar a instalação?
O instalador vai fechar. Se a instalação já começou, o computador pode ficar sem nenhum sistema que funcione.</translation>
    </message>
    <message>
      <source>Installation Failed</source>
      <comment>@title</comment>
      <translation>A instalação falhou</translation>
    </message>
  </context>
  <context>
    <name>FinishedPage</name>
    <message>
      <source>&lt;h1&gt;All done.&lt;/h1&gt;&lt;br/&gt;%1 has been installed on your computer.&lt;br/&gt;You may now restart into your new system, or continue using the %2 Live environment.</source>
      <comment>@info</comment>
      <translation>&lt;h1&gt;Tudo pronto.&lt;/h1&gt;&lt;br/&gt;O %1 foi instalado neste computador.&lt;br/&gt;Agora você pode reiniciar o computador ou continuar experimentando o %2.</translation>
    </message>
    <message>
      <source>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;When this box is checked, your system will restart immediately when you click on &lt;span style="font-style:italic;"&gt;Done&lt;/span&gt; or close the installer.&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</source>
      <comment>@tooltip</comment>
      <translation>&lt;html&gt;&lt;head/&gt;&lt;body&gt;&lt;p&gt;Com esta opção marcada, o computador reinicia assim que você clicar em &lt;span style="font-style:italic;"&gt;Concluído&lt;/span&gt; ou fechar o instalador.&lt;/p&gt;&lt;/body&gt;&lt;/html&gt;</translation>
    </message>
    <message>
      <source>&lt;h1&gt;Installation Failed&lt;/h1&gt;&lt;br/&gt;%1 has not been installed on your computer.&lt;br/&gt;The error message was: %2.</source>
      <comment>@info, %1 is product name with version</comment>
      <translation>&lt;h1&gt;A instalação falhou&lt;/h1&gt;&lt;br/&gt;O %1 não foi instalado neste computador.&lt;br/&gt;Mensagem de erro: %2.</translation>
    </message>
  </context>
</TS>
