<?xml version="1.0" encoding="utf-8"?>
<!DOCTYPE TS>
<TS version="2.1" language="pt_BR">
  <context>
    <name>AccessControlPage</name>
    <message>
      <source>Process access control rules</source>
      <translation>Processar regras de controle de acesso</translation>
    </message>
  </context>
  <context>
    <name>AccessControlProvider</name>
    <message>
      <source>Provider for access control features</source>
      <translation>Provedor de recursos de controle de acesso</translation>
    </message>
  </context>
  <context>
    <name>AccessControlRuleEditDialog</name>
    <message>
      <source>Edit access control rule</source>
      <translation>Editar regra de controle de acesso</translation>
    </message>
    <message>
      <source>Accessing user has one or more groups in common with local (logged on) user</source>
      <translation>O usuário acessando tem um ou mais grupos em comum com o usuário local (logado)</translation>
    </message>
    <message>
      <source>Accessing user is logged on user</source>
      <translation>O usuário acessando é o usuário logado</translation>
    </message>
    <message>
      <source>None (rule disabled)</source>
      <translation>Nenhuma (regra desativada)</translation>
    </message>
    <message>
      <source>Local (logged on) user</source>
      <translation>Usuário local (logado)</translation>
    </message>
  </context>
  <context>
    <name>AccessControlRulesTestDialog</name>
    <message>
      <source>There is no matching rule with a valid action. The access is therefore denied.</source>
      <translation>Não há nenhuma regra correspondente com uma ação válida. Por isso, o acesso foi negado.</translation>
    </message>
    <message>
      <source>Accessing user:</source>
      <translation>Usuário acessando:</translation>
    </message>
    <message>
      <source>Accessing computer:</source>
      <translation>Computador acessando:</translation>
    </message>
  </context>
  <context>
    <name>AuthKeysConfigurationPage</name>
    <message>
      <source>Please enter the name of the user group or role for which to import the authentication key.

Make sure that the names of the keys belonging to each other are identical on all computers.</source>
      <translation>Digite o nome do grupo de usuários ou da função para a qual deseja importar a chave de autenticação.

Verifique se as chaves que formam um par têm exatamente o mesmo nome em todos os computadores.</translation>
    </message>
    <message>
      <source>An authentication key pair consist of two coupled cryptographic keys, a private and a public key.
A private key allows users on the master computer to access client computers.
It is important that only authorized users have read access to the private key file.
The public key is used on client computers to authenticate incoming connection request.</source>
      <translation>Um par de chaves de autenticação consiste em duas chaves criptografadas, uma chave privada e uma chave pública.
A chave privada concede acesso ao computador cliente através do computador master.
É importante que somente usuários autorizados tenham acesso de leitura ao arquivo da chave privada.
A chave pública é usada nos computadores clientes para autenticar as requisições de conexão do computador master.</translation>
    </message>
  </context>
  <context>
    <name>AuthKeysManager</name>
    <message>
      <source>Invalid key type specified! Please specify "%1" or "%2".</source>
      <translation>Tipo de chave inválido! Especifique "%1" ou "%2".</translation>
    </message>
    <message>
      <source>Failed to create public or private key!</source>
      <translation>Falha ao criar uma chave pública ou privada!</translation>
    </message>
  </context>
  <context>
    <name>AuthKeysPlugin</name>
    <message>
      <source>This command creates a new authentication key pair with name &lt;NAME&gt; and saves private and public key to the configured key directories. The parameter must be a name for the key, which may only contain letters.</source>
      <translation>Este comando cria um novo par de chaves de autenticação com o nome &lt;NAME&gt; e salva a chave privada e a pública nos diretórios de chaves configurados. O parâmetro deve ser um nome para a chave, que pode conter apenas letras.</translation>
    </message>
    <message>
      <source>This command deletes the authentication key &lt;KEY&gt; from the configured key directory. Please note that a key can't be recovered once it has been deleted.</source>
      <translation>Este comando exclui a chave de autenticação &lt;KEY&gt; do diretório de chaves configurado. Atenção: uma chave excluída não pode ser recuperada.</translation>
    </message>
    <message>
      <source>This command extracts the public key part from the private key &lt;KEY&gt; and saves it as the corresponding public key. When setting up another master computer, it is therefore sufficient to transfer the private key only. The public key can then be extracted.</source>
      <translation>Este comando extrai a parte pública da chave privada &lt;KEY&gt; e a salva como a chave pública correspondente. Assim, ao configurar outro computador Mestre, basta transferir apenas a chave privada. A chave pública pode ser extraída depois.</translation>
    </message>
    <message>
      <source>This command exports the authentication key &lt;KEY&gt; to &lt;FILE&gt;. If &lt;FILE&gt; is not specified a name will be constructed from name and type of &lt;KEY&gt;.</source>
      <translation>Este comando exporta a chave de autenticação &lt;KEY&gt; para &lt;FILE&gt;. Se &lt;FILE&gt; não for especificado, um nome será criado a partir do nome e do tipo de &lt;KEY&gt;.</translation>
    </message>
    <message>
      <source>This command imports the authentication key &lt;KEY&gt; from &lt;FILE&gt;. If &lt;FILE&gt; is not specified a name will be constructed from name and type of &lt;KEY&gt;.</source>
      <translation>Este comando importa a chave de autenticação &lt;KEY&gt; de &lt;FILE&gt;. Se &lt;FILE&gt; não for especificado, um nome será criado a partir do nome e do tipo de &lt;KEY&gt;.</translation>
    </message>
    <message>
      <source>This command lists all available authentication keys in the configured key directory. If the option "%1" is specified a table with key details will be displayed instead. Some details might be missing if a key is not accessible e.g. due to the lack of read permissions.</source>
      <translation>Este comando lista todas as chaves de autenticação disponíveis no diretório de chaves configurado. Se a opção "%1" for especificada, uma tabela com detalhes da chave será exibida. Alguns detalhes podem estar faltando se uma chave não estiver acessível, por exemplo, devido à falta de permissões de leitura.</translation>
    </message>
    <message>
      <source>Please specify the key name (e.g. "teacher/public") as the first argument.</source>
      <translation>Por favor, especifique o nome da chave (ex.: "professor/public") como primeiro argumento.</translation>
    </message>
    <message>
      <source>Command line support for managing authentication keys</source>
      <translation>Suporte de linha de comando para gerenciar chaves de autenticação</translation>
    </message>
  </context>
  <context>
    <name>BuiltinDirectoryConfigurationPage</name>
    <message>
      <source>The import of CSV files is possible through the command line interface. For more information, see the &lt;a href="https://docs.veyon.io/en/latest/admin/cli.html#network-object-directory"&gt;online documentation&lt;/a&gt;.</source>
      <translation>A importação de arquivos CSV é possível através da interface de linha de comando. Para mais informações, consulte a &lt;a href="https://docs.veyon.io/en/latest/admin/cli.html#network-object-directory"&gt;documentação online&lt;/a&gt;.</translation>
    </message>
  </context>
  <context>
    <name>BuiltinDirectoryPlugin</name>
    <message>
      <source>Dump all or individual locations and computers</source>
      <translation>Mostrar todos os locais e computadores ou apenas alguns</translation>
    </message>
    <message>
      <source>List all locations and computers</source>
      <translation>Listar todos os locais e computadores</translation>
    </message>
    <message>
      <source>Remove a location or computer</source>
      <translation>Remover um local ou computador</translation>
    </message>
    <message>
      <source>FORMAT-STRING-WITH-PLACEHOLDERS</source>
      <translation>FORMAT-STRING-WITH-PLACEHOLDERS</translation>
    </message>
    <message>
      <source>REGULAR-EXPRESSION-WITH-PLACEHOLDER</source>
      <translation>REGULAR-EXPRESSION-WITH-PLACEHOLDER</translation>
    </message>
    <message>
      <source>Imports objects from the specified text file using the given format string or regular expression containing one or multiple placeholders. Valid placeholders are: %1</source>
      <translation>Importa objetos do arquivo de texto indicado usando a string de formato ou a expressão regular informada, que deve conter um ou mais marcadores. Os marcadores válidos são: %1</translation>
    </message>
    <message>
      <source>Import simple CSV file to a single room</source>
      <translation>Importar arquivo CSV simples para uma única sala</translation>
    </message>
    <message>
      <source>Import CSV file with location name in first column</source>
      <translation>Importar arquivo CSV com o nome do local na primeira coluna</translation>
    </message>
    <message>
      <source>Import text file with with key/value pairs using regular expressions</source>
      <translation>Importar arquivo de texto com pares chave/valor usando expressões regulares</translation>
    </message>
    <message>
      <source>Import arbitrarily formatted data</source>
      <translation>Importar dados em qualquer formato</translation>
    </message>
    <message>
      <source>Exports objects to the specified text file using the given format string containing one or multiple placeholders. Valid placeholders are: %1</source>
      <translation>Exporta objetos para o arquivo de texto indicado usando a string de formato informada, que deve conter um ou mais marcadores. Os marcadores válidos são: %1</translation>
    </message>
    <message>
      <source>Export all objects to a CSV file</source>
      <translation>Exportar todos os objetos para um arquivo CSV</translation>
    </message>
    <message>
      <source>Export all computers in a specific location to a CSV file</source>
      <translation>Exportar todos os computadores de um local específico para um arquivo CSV</translation>
    </message>
    <message>
      <source>PARENT</source>
      <translation>PAI</translation>
    </message>
    <message>
      <source>Adds an object where %1 can be one of "%2" or "%3". %4 can be specified by name or UUID.</source>
      <translation>Adiciona um objeto, onde %1 pode ser "%2" ou "%3". %4 pode ser informado pelo nome ou pelo UUID.</translation>
    </message>
    <message>
      <source>Add a room</source>
      <translation>Adicionar uma sala</translation>
    </message>
    <message>
      <source>Add a computer to room %1</source>
      <translation>Adicionar um computador à sala %1</translation>
    </message>
    <message>
      <source>Removes the specified object from the directory. %1 can be specified by name or UUID. Removing a location will also remove all related computers.</source>
      <translation>Remove do diretório o objeto indicado. %1 pode ser informado pelo nome ou pelo UUID. Remover um local também remove todos os computadores dele.</translation>
    </message>
    <message>
      <source>Remove an object by UUID</source>
      <translation>Remover um objeto pelo UUID</translation>
    </message>
    <message>
      <source>Parent UUID</source>
      <translation>UUID do objeto pai</translation>
    </message>
    <message>
      <source>Can't open file "%1" for writing!</source>
      <translation>Não é possível abrir o arquivo "%1" para gravação!</translation>
    </message>
    <message>
      <source>No format string specified!</source>
      <translation>Nenhuma string de formato especificada!</translation>
    </message>
    <message>
      <source>Location "%1"</source>
      <translation>Local "%1"</translation>
    </message>
    <message>
      <source>Builtin (computers and locations in local configuration)</source>
      <translation>Integrado (computadores e locais na configuração local)</translation>
    </message>
    <message>
      <source>Location</source>
      <translation>Local</translation>
    </message>
    <message>
      <source>Location "%1" not found.</source>
      <translation>Local "%1" não encontrado.</translation>
    </message>
    <message>
      <source>Object UUID</source>
      <translation>UUID do objeto</translation>
    </message>
  </context>
  <context>
    <name>ComputerControlListModel</name>
    <message>
      <source>Name: %1</source>
      <translation>Nome: %1</translation>
    </message>
    <message>
      <source>Location: %1</source>
      <translation>Local: %1</translation>
    </message>
    <message>
      <source>[no user]</source>
      <translation>[nenhum usuário]</translation>
    </message>
    <message>
      <source>Hostname could not be resolved</source>
      <translation>Não foi possível resolver o nome do host</translation>
    </message>
  </context>
  <context>
    <name>ComputerControlServer</name>
    <message>
      <source>User "%1" at host "%2" attempted to access this computer but could not authenticate successfully.</source>
      <translation>O usuário "%1" no host "%2" tentou acessar este computador, mas não conseguiu se autenticar.</translation>
    </message>
    <message>
      <source>User "%1" at host "%2" is now accessing this computer.</source>
      <translation>O usuário "%1" no host "%2" está acessando este computador agora.</translation>
    </message>
    <message>
      <source>User "%1" at host "%2" attempted to access this computer but has been blocked due to access control settings.</source>
      <translation>O usuário "%1" no host "%2" tentou acessar este computador, mas foi bloqueado pelas configurações de controle de acesso.</translation>
    </message>
    <message>
      <source>%1 Service %2 at %3:%4</source>
      <translation>Serviço %1 %2 em %3:%4</translation>
    </message>
    <message>
      <source>Active connections:</source>
      <translation>Conexões ativas:</translation>
    </message>
  </context>
  <context>
    <name>ComputerManager</name>
    <message>
      <source>Could not determine the location of this computer. This indicates a problem with the system configuration. All locations will be shown in the computer select panel instead.</source>
      <translation>Não foi possível determinar o local deste computador. Isso indica um problema na configuração do sistema. Por isso, todos os locais serão mostrados no painel de seleção de computadores.</translation>
    </message>
    <message>
      <source>%1 days</source>
      <translation>%1 dias</translation>
    </message>
  </context>
  <context>
    <name>ConfigCommands</name>
    <message>
      <source>Export configuration to given file</source>
      <translation>Exportar configuração para um dado arquivo</translation>
    </message>
    <message>
      <source>Read and output configuration value for given key</source>
      <translation>Ler e exibir o valor de configuração da chave informada</translation>
    </message>
  </context>
  <context>
    <name>ConfigurationManager</name>
    <message>
      <source>Could not configure the firewall configuration for the %1 Server.</source>
      <translation>Não foi possível configurar o firewall para o Servidor %1.</translation>
    </message>
    <message>
      <source>Could not configure the firewall configuration for the %1 Worker.</source>
      <translation>Não foi possível configurar o firewall para o Worker %1.</translation>
    </message>
    <message>
      <source>Could not apply platform-specific configuration settings.</source>
      <translation>Não foi possível aplicar as configurações específicas da plataforma.</translation>
    </message>
  </context>
  <context>
    <name>DemoConfigurationPage</name>
    <message>
      <source>Tunables</source>
      <translation>Ajustes</translation>
    </message>
    <message>
      <source>Key frame interval</source>
      <translation>Intervalo de quadros-chave</translation>
    </message>
  </context>
  <context>
    <name>DemoFeaturePlugin</name>
    <message>
      <source>Window demo</source>
      <translation>Exibir em janela</translation>
    </message>
  </context>
  <context>
    <name>DesktopServicesFeaturePlugin</name>
    <message>
      <source>Start apps and open websites in user sessions</source>
      <translation>Iniciar aplicativos e abrir sites nas sessões dos usuários</translation>
    </message>
  </context>
  <context>
    <name>DocumentationFigureCreator</name>
    <message>
      <source>generic-student-user</source>
      <translation>usuario-aluno-generico</translation>
    </message>
    <message>
      <source>Handout</source>
      <translation>Apostila</translation>
    </message>
    <message>
      <source>Room %1</source>
      <translation>Sala %1</translation>
    </message>
  </context>
  <context>
    <name>FeatureCommands</name>
    <message>
      <source>List names of all available features</source>
      <translation>Listar os nomes de todos os recursos disponíveis</translation>
    </message>
    <message>
      <source>Show table with details of all available features</source>
      <translation>Mostrar tabela com detalhes de todos os recursos disponíveis</translation>
    </message>
    <message>
      <source>Start a feature on a remote host</source>
      <translation>Iniciar um recurso em um host remoto</translation>
    </message>
    <message>
      <source>Stop a feature on a remote host</source>
      <translation>Parar um recurso em um host remoto</translation>
    </message>
    <message>
      <source>Displays a list with the names of all available features.</source>
      <translation>Mostra uma lista com os nomes de todos os recursos disponíveis.</translation>
    </message>
    <message>
      <source>Displays a table with detailed information about all available features. This information include a description, the UID, the name of the plugin providing the respective feature and some other implementation-related details.</source>
      <translation>Mostra uma tabela com informações detalhadas sobre todos os recursos disponíveis. Essas informações incluem uma descrição, o UID, o nome do plugin que fornece cada recurso e alguns outros detalhes de implementação.</translation>
    </message>
    <message>
      <source>Starts the specified feature on the specified host by connecting to the Veyon Server running remotely. The feature can be specified by name or UID. Use the ``show`` command to see all available features. Depending on the feature, additional arguments (such as the text message to display) encoded as a single JSON string have to be specified. Please refer to the developer documentation for more information</source>
      <translation>Inicia o recurso indicado no host indicado, conectando-se ao Servidor Veyon em execução nele. O recurso pode ser indicado pelo nome ou pelo UID. Use o comando ``show`` para ver todos os recursos disponíveis. Dependendo do recurso, é preciso informar argumentos adicionais (como a mensagem de texto a ser exibida) codificados em uma única string JSON. Consulte a documentação para desenvolvedores para mais informações</translation>
    </message>
    <message>
      <source>Stops the specified feature on the specified host by connecting to the Veyon Server running remotely. The feature can be specified by name or UID. Use the ``show`` command to see all available features.</source>
      <translation>Para o recurso indicado no host indicado, conectando-se ao Servidor Veyon em execução nele. O recurso pode ser indicado pelo nome ou pelo UID. Use o comando ``show`` para ver todos os recursos disponíveis.</translation>
    </message>
    <message>
      <source>Worker</source>
      <translation>Worker</translation>
    </message>
    <message>
      <source>UID</source>
      <translation>UID</translation>
    </message>
    <message>
      <source>Invalid feature name or UID specified</source>
      <translation>Nome ou UID de recurso inválido</translation>
    </message>
    <message>
      <source>Error parsing the JSON-encoded arguments: %1</source>
      <translation>Erro ao analisar os argumentos codificados em JSON: %1</translation>
    </message>
    <message>
      <source>Failed to initialize credentials</source>
      <translation>Falha ao inicializar as credenciais</translation>
    </message>
    <message>
      <source>Could not establish a connection to host %1</source>
      <translation>Não foi possível estabelecer uma conexão com o host %1</translation>
    </message>
    <message>
      <source>Failed to send feature control message to host %1</source>
      <translation>Falha ao enviar a mensagem de controle do recurso para o host %1</translation>
    </message>
    <message>
      <source>Feature-related CLI operations</source>
      <translation>Operações de linha de comando relacionadas a recursos</translation>
    </message>
    <message>
      <source>Commands for controlling features</source>
      <translation>Comandos para controlar recursos</translation>
    </message>
  </context>
  <context>
    <name>GeneralConfigurationPage</name>
    <message>
      <source>Authentication keys are not set up properly on this computer.</source>
      <translation>As chaves de autenticação não estão configuradas corretamente neste computador.</translation>
    </message>
    <message>
      <source>Include user groups from domain</source>
      <translation>Incluir grupos de usuários do domínio</translation>
    </message>
    <message>
      <source>No user groups plugin was found. Please check your installation!</source>
      <translation>Nenhum plugin de grupos de usuários foi encontrado. Verifique sua instalação!</translation>
    </message>
    <message>
      <source>Color scheme:</source>
      <translation>Esquema de cores:</translation>
    </message>
    <message>
      <source> seconds</source>
      <translation> segundos</translation>
    </message>
    <message>
      <source>Logging</source>
      <translation>Registros de log</translation>
    </message>
    <message>
      <source>Rotate log files</source>
      <translation>Rotacionar arquivos de log</translation>
    </message>
    <message>
      <source>Missing user groups backend</source>
      <translation>Sem back-end de grupos de usuários</translation>
    </message>
  </context>
  <context>
    <name>HeadlessVncServer</name>
    <message>
      <source>Headless VNC server</source>
      <translation>Servidor VNC sem tela (headless)</translation>
    </message>
  </context>
  <context>
    <name>LdapConfigurationPage</name>
    <message>
      <source>Query timeout</source>
      <translation>Tempo limite da consulta</translation>
    </message>
    <message>
      <source>Hostnames stored as fully qualified domain names (FQDN, e.g. myhost.example.org)</source>
      <translation>Nomes de host armazenados como nomes de domínio totalmente qualificados (FQDN, ex.: myhost.example.org)</translation>
    </message>
    <message>
      <source>Query options</source>
      <translation>Opções de consulta</translation>
    </message>
    <message>
      <source>Query nested user groups (supported by AD only)</source>
      <translation>Consultar grupos de usuários aninhados (suportado apenas pelo AD)</translation>
    </message>
    <message>
      <source>Configured attribute for user login name or computer hostname (OpenLDAP)</source>
      <translation>Atributo configurado para o nome de login do usuário ou o nome de host do computador (OpenLDAP)</translation>
    </message>
    <message>
      <source>Identify computer locations (e.g. rooms) via:</source>
      <translation>Identificar os locais dos computadores (ex.: salas) por meio de:</translation>
    </message>
    <message>
      <source>Location attribute in computer objects</source>
      <translation>Atributo de local nos objetos de computador</translation>
    </message>
    <message>
      <source>Could not query the configured base DN. Please check the base DN parameter.

%1</source>
      <translation>Não foi possível consultar o DN base configurado. Verifique o parâmetro DN base.

%1</translation>
    </message>
    <message>
      <source>The LDAP base DN has been queried successfully. The following entries were found:

%1</source>
      <translation>O DN base do LDAP foi consultado com sucesso. As seguintes entradas foram encontradas:

%1</translation>
    </message>
    <message>
      <source>Could not query the base DN via naming contexts. Please check the naming context attribute parameter.

%1</source>
      <translation>Não foi possível consultar o DN base pelos contextos de nomeação. Verifique o parâmetro do atributo de contexto de nomeação.

%1</translation>
    </message>
    <message>
      <source>Please enter a computer hostname to query:</source>
      <translation>Digite um nome de host de computador para consultar:</translation>
    </message>
    <message>
      <source>computer containers</source>
      <translation>contêineres de computador</translation>
    </message>
    <message>
      <source>Please enter a computer hostname whose group memberships to query:</source>
      <translation>Digite um nome de host de computador cujas associações de grupo deseja consultar:</translation>
    </message>
    <message>
      <source>location entries</source>
      <translation>entradas do local</translation>
    </message>
    <message>
      <source>Could not connect to the LDAP server. Please check the server parameters.

%1</source>
      <translation>Não foi possível conectar ao servidor LDAP. Verifique os parâmetros do servidor.

%1</translation>
    </message>
    <message>
      <source>Could not bind to the LDAP server. Please check the server parameters and bind credentials.

%1</source>
      <translation>Não foi possível fazer o bind no servidor LDAP. Verifique os parâmetros do servidor e as credenciais de bind.

%1</translation>
    </message>
    <message>
      <source>Could not query any entries in configured %1. Please check the parameter "%2".

%3</source>
      <translation>Não foi possível consultar nenhuma entrada na %1 configurada. Verifique o parâmetro "%2".

%3</translation>
    </message>
    <message>
      <source>Could not query any %1. Please check the parameter(s) %2 and enter the name of an existing object.

%3</source>
      <translation>Não foi possível consultar %1. Verifique o(s) parâmetro(s) %2 e digite o nome de um objeto existente.

%3</translation>
    </message>
    <message>
      <source>System defaults</source>
      <translation>Padrões do sistema</translation>
    </message>
    <message>
      <source>Filter for users</source>
      <translation>Filtro para usuários</translation>
    </message>
    <message>
      <source>Filter for user groups</source>
      <translation>Filtro para grupos de usuários</translation>
    </message>
    <message>
      <source>e.g. (objectClass=room) or (objectClass=computerLab)</source>
      <translation>ex.: (objectClass=room) ou (objectClass=computerLab)</translation>
    </message>
    <message>
      <source>Computer location attribute</source>
      <translation>Atributo de local do computador</translation>
    </message>
    <message>
      <source>The LDAP naming context has been queried successfully. The following base DN was found:
%1</source>
      <translation>O contexto de nomeação LDAP foi consultado com sucesso. O seguinte DN base foi encontrado:
%1</translation>
    </message>
    <message>
      <source>group members</source>
      <translation>membros do grupo</translation>
    </message>
    <message>
      <source>groups of user</source>
      <translation>grupos do usuário</translation>
    </message>
  </context>
  <context>
    <name>LdapPlugin</name>
    <message>
      <source>Please specify a valid LDAP url following the schema "ldap[s]://[user[:password]@]hostname[:port]"</source>
      <translation>Especifique uma URL LDAP válida, seguindo o esquema "ldap[s]://[user[:password]@]hostname[:port]"</translation>
    </message>
    <message>
      <source>No naming context attribute name given - falling back to configured value.</source>
      <translation>Nenhum nome de atributo de contexto de nomeação informado. Usando o valor configurado.</translation>
    </message>
    <message>
      <source>Could not query base DN. Please check your LDAP configuration.</source>
      <translation>Não foi possível consultar o DN base. Verifique sua configuração LDAP.</translation>
    </message>
    <message>
      <source>Configuring %1 as base DN and disabling naming context queries.</source>
      <translation>Configurando %1 como DN base e desativando as consultas de contexto de nomeação.</translation>
    </message>
    <message>
      <source>Basic LDAP/AD support for Veyon</source>
      <translation>Suporte básico a LDAP/AD para o Veyon</translation>
    </message>
    <message>
      <source>Query objects from LDAP directory</source>
      <translation>Consultar objetos do diretório LDAP</translation>
    </message>
    <message>
      <source>%1 (load computers and locations from LDAP/AD)</source>
      <translation>%1 (carregar computadores e locais do LDAP/AD)</translation>
    </message>
  </context>
  <context>
    <name>LinuxPlatformConfigurationPage</name>
    <message>
      <source>Custom PAM service for user authentication</source>
      <translation>Serviço PAM personalizado para autenticação de usuários</translation>
    </message>
    <message>
      <source>User sessions</source>
      <translation>Sessões de usuário</translation>
    </message>
    <message>
      <source>Minimum session lifetime before server start</source>
      <translation>Tempo mínimo de sessão antes de iniciar o servidor</translation>
    </message>
    <message>
      <source>Login key sequence</source>
      <translation>Sequência de teclas para login</translation>
    </message>
    <message>
      <source>User login</source>
      <translation>Login do usuário</translation>
    </message>
  </context>
  <context>
    <name>LocationDialog</name>
    <message>
      <source>Select location</source>
      <translation>Selecionar local</translation>
    </message>
  </context>
  <context>
    <name>MainToolBar</name>
    <message>
      <source>Disable tooltips</source>
      <translation>Desativar dicas</translation>
    </message>
  </context>
  <context>
    <name>MainWindow</name>
    <message>
      <source>&amp;View</source>
      <translation>&amp;Exibir</translation>
    </message>
    <message>
      <source>&amp;Save settings to file</source>
      <translation>Sal&amp;var configurações em arquivo</translation>
    </message>
    <message>
      <source>&amp;Standard</source>
      <translation>&amp;Padrão</translation>
    </message>
    <message>
      <source>&amp;Advanced</source>
      <translation>&amp;Avançado</translation>
    </message>
    <message>
      <source>Adjust size of computer icons automatically</source>
      <translation>Ajustar automaticamente o tamanho dos ícones dos computadores</translation>
    </message>
    <message>
      <source>Align computers to grid</source>
      <translation>Alinhar computadores à grade</translation>
    </message>
    <message>
      <source>Only show powered on computers</source>
      <translation>Mostrar apenas computadores ligados</translation>
    </message>
    <message>
      <source>Locations &amp;&amp; computers</source>
      <translation>Locais e computadores</translation>
    </message>
    <message>
      <source>Slideshow</source>
      <translation>Apresentação de slides</translation>
    </message>
    <message>
      <source>Spotlight</source>
      <translation>Destaque</translation>
    </message>
    <message>
      <source>Only show computers with logged on users</source>
      <translation>Mostrar apenas computadores com usuários logados</translation>
    </message>
    <message>
      <source>Could not start with administrative privileges. Please make sure a sudo-like program is installed for your desktop environment! The program will be run with normal user privileges.</source>
      <translation>Não foi possível iniciar com privilégios de administrador. Verifique se há um programa do tipo sudo instalado para o seu ambiente de trabalho! O programa será executado com privilégios normais de usuário.</translation>
    </message>
    <message>
      <source>Use custom computer arrangement.

Press and hold to load arrangement from a file or save current arrangement to a file.</source>
      <translation>Usar disposição personalizada dos computadores.

Mantenha pressionado para carregar a disposição de um arquivo ou salvar a disposição atual em um arquivo.</translation>
    </message>
    <message>
      <source>Load computer positions</source>
      <translation>Carregar posições dos computadores</translation>
    </message>
    <message>
      <source>Save computer positions</source>
      <translation>Salvar posições dos computadores</translation>
    </message>
    <message>
      <source>About Qt</source>
      <translation>Sobre o Qt</translation>
    </message>
    <message>
      <source>MainWindow</source>
      <translation>MainWindow</translation>
    </message>
    <message>
      <source>toolBar</source>
      <translation>Barra de ferramentas</translation>
    </message>
    <message>
      <source>No authentication key files were found or your current ones are outdated. Please create new key files using the %1 Configurator. Alternatively set up logon authentication using the %1 Configurator. Otherwise you won't be able to access computers using %1.</source>
      <translation>Nenhum arquivo de chave de autenticação foi encontrado ou os existentes estão desatualizados. Por favor crie novos arquivos de chave usando o Configurador %1. Alternativamente, configure a autenticação de logon usando o Configurador %1. Caso contrário você não poderá acessar computadores usando o %1.</translation>
    </message>
    <message>
      <source>According to the local configuration you're not allowed to access computers in the network. Please log in with a different account or let your system administrator check the local configuration.</source>
      <translation>De acordo com a configuração local você não tem permissão de acessar computadores na rede. Por favor entre com uma conta diferente ou peça ao seu administrador de sistemas para verificar a configuração local.</translation>
    </message>
    <message>
      <source>Feature active</source>
      <translation>Funcionalidade ativa</translation>
    </message>
  </context>
  <context>
    <name>MasterConfigurationPage</name>
    <message>
      <source>Text color</source>
      <translation>Cor do texto</translation>
    </message>
    <message>
      <source>Thumbnail spacing</source>
      <translation>Espaçamento das miniaturas</translation>
    </message>
    <message>
      <source>Computer thumbnail caption</source>
      <translation>Legenda das miniaturas dos computadores</translation>
    </message>
    <message>
      <source>Computer and user name</source>
      <translation>Nome do computador e do usuário</translation>
    </message>
    <message>
      <source>Only user name</source>
      <translation>Somente o nome do usuário</translation>
    </message>
    <message>
      <source>Only computer name</source>
      <translation>Somente o nome do computador</translation>
    </message>
    <message>
      <source>User and computer name</source>
      <translation>Nome do usuário e do computador</translation>
    </message>
    <message>
      <source>Thumbnail update interval</source>
      <translation>Intervalo de atualização das miniaturas</translation>
    </message>
    <message>
      <source>Sort order</source>
      <translation>Ordem de classificação</translation>
    </message>
    <message>
      <source>Thumbnail aspect ratio</source>
      <translation>Proporção das miniaturas</translation>
    </message>
    <message>
      <source>Highest</source>
      <translation>Máxima</translation>
    </message>
    <message>
      <source>High</source>
      <translation>Alta</translation>
    </message>
    <message>
      <source>Medium</source>
      <translation>Média</translation>
    </message>
    <message>
      <source>Low</source>
      <translation>Baixa</translation>
    </message>
    <message>
      <source>Lowest</source>
      <translation>Mínima</translation>
    </message>
    <message>
      <source>Image quality in monitoring mode</source>
      <translation>Qualidade da imagem no modo de monitoramento</translation>
    </message>
    <message>
      <source>Remote access image quality</source>
      <translation>Qualidade da imagem no acesso remoto</translation>
    </message>
    <message>
      <source>Perform access control</source>
      <translation>Aplicar controle de acesso</translation>
    </message>
    <message>
      <source>Automatically select current location</source>
      <translation>Selecionar automaticamente o local atual</translation>
    </message>
    <message>
      <source>Automatically adjust computer icon size</source>
      <translation>Ajustar automaticamente o tamanho dos ícones dos computadores</translation>
    </message>
    <message>
      <source>Automatically open computer select panel</source>
      <translation>Abrir automaticamente o painel de seleção de computadores</translation>
    </message>
    <message>
      <source>Computer locations</source>
      <translation>Locais dos computadores</translation>
    </message>
    <message>
      <source>Show current location only</source>
      <translation>Mostrar apenas o local atual</translation>
    </message>
    <message>
      <source>Allow adding hidden locations manually</source>
      <translation>Permitir adicionar locais ocultos manualmente</translation>
    </message>
    <message>
      <source>Hide local session</source>
      <translation>Ocultar sessão local</translation>
    </message>
    <message>
      <source>Hide empty locations</source>
      <translation>Ocultar locais vazios</translation>
    </message>
    <message>
      <source>Show confirmation dialog for potentially unsafe actions</source>
      <translation>Pedir confirmação para ações potencialmente perigosas</translation>
    </message>
    <message>
      <source>Open feature windows on the same screen as the main window</source>
      <translation>Abrir janelas de recursos na mesma tela da janela principal</translation>
    </message>
    <message>
      <source>Always expand all locations</source>
      <translation>Sempre expandir todos os locais</translation>
    </message>
    <message>
      <source>Configuration templates</source>
      <translation>Modelos de configuração</translation>
    </message>
    <message>
      <source>Advanced</source>
      <translation>Avançado</translation>
    </message>
    <message>
      <source>Computer name source</source>
      <translation>Origem do nome do computador</translation>
    </message>
    <message>
      <source>Default</source>
      <translation>Padrão</translation>
    </message>
    <message>
      <source>Session host name</source>
      <translation>Nome do host da sessão</translation>
    </message>
    <message>
      <source>Session metadata</source>
      <translation>Metadados da sessão</translation>
    </message>
    <message>
      <source>Computer UID role</source>
      <translation>Função do UID do computador</translation>
    </message>
    <message>
      <source>Session meta data hash</source>
      <translation>Hash dos metadados da sessão</translation>
    </message>
    <message>
      <source>Program start</source>
      <translation>Início do programa</translation>
    </message>
    <message>
      <source>All features</source>
      <translation>Todas as funcionalidades</translation>
    </message>
  </context>
  <context>
    <name>MonitoringMode</name>
    <message>
      <source>This mode allows you to monitor all computers at one or more locations.</source>
      <translation>Este modo permite monitorar todos os computadores de um ou mais locais.</translation>
    </message>
    <message>
      <source>Query application version of the server</source>
      <translation>Consultar a versão do aplicativo no servidor</translation>
    </message>
    <message>
      <source>Query active features</source>
      <translation>Consultar recursos ativos</translation>
    </message>
    <message>
      <source>Query properties of remotely available screens</source>
      <translation>Consultar propriedades das telas disponíveis remotamente</translation>
    </message>
  </context>
  <context>
    <name>NetworkObjectTreeModel</name>
    <message>
      <source>Locations/Computers</source>
      <translation>Locais/Computadores</translation>
    </message>
  </context>
  <context>
    <name>OpenWebsiteDialog</name>
    <message>
      <source>e.g. Veyon</source>
      <translation>ex.: Veyon</translation>
    </message>
    <message>
      <source>Remember and add to website menu</source>
      <translation>Lembrar e adicionar ao menu de sites</translation>
    </message>
    <message>
      <source>e.g. www.veyon.io</source>
      <translation>ex.: www.veyon.io</translation>
    </message>
  </context>
  <context>
    <name>PluginCommands</name>
    <message>
      <source>List names of all installed plugins</source>
      <translation>Listar os nomes de todos os plugins instalados</translation>
    </message>
    <message>
      <source>Show table with details of all installed plugins</source>
      <translation>Mostrar tabela com detalhes de todos os plugins instalados</translation>
    </message>
    <message>
      <source>Version</source>
      <translation>Versão</translation>
    </message>
    <message>
      <source>UID</source>
      <translation>UID</translation>
    </message>
    <message>
      <source>Plugin-related CLI operations</source>
      <translation>Operações de linha de comando relacionadas a plugins</translation>
    </message>
    <message>
      <source>Commands for managing plugins</source>
      <translation>Comandos para gerenciar plugins</translation>
    </message>
  </context>
  <context>
    <name>PowerControlFeaturePlugin</name>
    <message>
      <source>Power on a computer via Wake-on-LAN (WOL)</source>
      <translation>Ligar um computador via Wake-on-LAN (WOL)</translation>
    </message>
    <message>
      <source>Power down now</source>
      <translation>Desligar agora</translation>
    </message>
    <message>
      <source>Install updates and power down</source>
      <translation>Instalar atualizações e desligar</translation>
    </message>
    <message>
      <source>Power down after user confirmation</source>
      <translation>Desligar após confirmação do usuário</translation>
    </message>
    <message>
      <source>Power down after timeout</source>
      <translation>Desligar após tempo limite</translation>
    </message>
    <message>
      <source>This command broadcasts a Wake-on-LAN (WOL) packet to the network in order to power on the computer with the given MAC address.</source>
      <translation>Este comando envia para a rede um pacote Wake-on-LAN (WOL) para ligar o computador com o endereço MAC informado.</translation>
    </message>
    <message>
      <source>Do you really want to reboot &lt;b&gt;ALL&lt;/b&gt; computers?</source>
      <translation>Você realmente deseja reiniciar &lt;b&gt;TODOS&lt;/b&gt; os computadores?</translation>
    </message>
    <message>
      <source>Do you really want to power down &lt;b&gt;ALL&lt;/b&gt; computers?</source>
      <translation>Você realmente deseja desligar &lt;b&gt;TODOS&lt;/b&gt; os computadores?</translation>
    </message>
    <message>
      <source>Do you really want to power down the selected computers?</source>
      <translation>Você realmente deseja desligar os computadores selecionados?</translation>
    </message>
    <message>
      <source>Invalid MAC address specified!</source>
      <translation>Endereço MAC inválido!</translation>
    </message>
    <message>
      <source>The computer was remotely requested to power down. Do you want to power down the computer now?</source>
      <translation>Foi solicitado remotamente que este computador seja desligado. Deseja desligar o computador agora?</translation>
    </message>
    <message>
      <source>The computer will be powered down in %1 minutes, %2 seconds.

Please save your work and close all programs.</source>
      <translation>O computador será desligado em %1 minutos e %2 segundos.

Salve seu trabalho e feche todos os programas.</translation>
    </message>
    <message>
      <source>Commands for controlling power status of computers</source>
      <translation>Comandos para controlar o estado de energia dos computadores</translation>
    </message>
  </context>
  <context>
    <name>PowerDownTimeInputDialog</name>
    <message>
      <source>Please specify a timeout for powering down the selected computers:</source>
      <translation>Informe em quanto tempo os computadores selecionados devem ser desligados:</translation>
    </message>
    <message>
      <source>minutes</source>
      <translation>minutos</translation>
    </message>
    <message>
      <source>seconds</source>
      <translation>segundos</translation>
    </message>
  </context>
  <context>
    <name>RemoteAccessFeaturePlugin</name>
    <message>
      <source>Exchange clipboard contents</source>
      <translation>Trocar conteúdo da área de transferência</translation>
    </message>
    <message>
      <source>No computer has been selected so you can enter a hostname or IP address of a computer for manual access:</source>
      <translation>Nenhum computador foi selecionado. Você pode digitar o nome do host ou o endereço IP de um computador para acessá-lo manualmente:</translation>
    </message>
  </context>
  <context>
    <name>RemoteAccessWidget</name>
    <message>
      <source>%1 - %2 Remote Access</source>
      <translation>%1 - Acesso remoto %2</translation>
    </message>
    <message>
      <source>%1 - %2 - %3 Remote Access</source>
      <translation>%1 - %2 - Acesso remoto %3</translation>
    </message>
  </context>
  <context>
    <name>RemoteAccessWidgetToolBar</name>
    <message>
      <source>Select screen</source>
      <translation>Selecionar tela</translation>
    </message>
    <message>
      <source>Exit</source>
      <translation>Sair</translation>
    </message>
    <message>
      <source>Connecting...</source>
      <translation>Conectando...</translation>
    </message>
  </context>
  <context>
    <name>ScreenLockFeaturePlugin</name>
    <message>
      <source>Lock input devices</source>
      <translation>Bloquear dispositivos de entrada</translation>
    </message>
    <message>
      <source>Unlock input devices</source>
      <translation>Desbloquear dispositivos de entrada</translation>
    </message>
    <message>
      <source>To reclaim all user's full attention you can lock their computers using this button. In this mode all input devices are locked while the desktop is still visible.</source>
      <translation>Com este botão, você pode bloquear os computadores de todos os usuários para chamar a atenção deles. Neste modo, todos os dispositivos de entrada ficam bloqueados, mas a área de trabalho continua visível.</translation>
    </message>
  </context>
  <context>
    <name>Screenshot</name>
    <message>
      <source>Could not open screenshot file %1 for writing.</source>
      <translation>Não foi possível abrir o arquivo de captura de tela %1 para gravação.</translation>
    </message>
  </context>
  <context>
    <name>ScreenshotManagementPanel</name>
    <message>
      <source>Do you really want to delete all selected screenshots?</source>
      <translation>Você realmente deseja excluir todas as capturas de tela selecionadas?</translation>
    </message>
  </context>
  <context>
    <name>ServerAccessControlManager</name>
    <message>
      <source>Requested authentication method not available</source>
      <translation>O método de autenticação solicitado não está disponível</translation>
    </message>
    <message>
      <source>Access allowed by rule "%1"</source>
      <translation>Acesso permitido pela regra "%1"</translation>
    </message>
    <message>
      <source>Access denied by rule "%1"</source>
      <translation>Acesso negado pela regra "%1"</translation>
    </message>
    <message>
      <source>No rule allowed access</source>
      <translation>Nenhuma regra permitiu o acesso</translation>
    </message>
    <message>
      <source>Accessing user not member of an authorized user group</source>
      <translation>O usuário acessando não é membro de um grupo de usuários autorizado</translation>
    </message>
    <message>
      <source>User has denied access</source>
      <translation>O usuário negou o acesso</translation>
    </message>
    <message>
      <source>User confirmed access</source>
      <translation>O usuário confirmou o acesso</translation>
    </message>
  </context>
  <context>
    <name>ServiceConfigurationPage</name>
    <message>
      <source>Show notification when an unauthorized access is blocked</source>
      <translation>Mostrar notificação quando um acesso não autorizado for bloqueado</translation>
    </message>
    <message>
      <source>Show notification on remote connection</source>
      <translation>Mostrar notificação em conexões remotas</translation>
    </message>
    <message>
      <source>Session mode</source>
      <translation>Modo de sessão</translation>
    </message>
    <message>
      <source>Local session mode (single server instance for primary local session)</source>
      <translation>Modo de sessão local (uma única instância do servidor para a sessão local principal)</translation>
    </message>
    <message>
      <source>Enabling this option will make the service launch a server process for every interactive session on a computer.
Typically this is required to support terminal servers.</source>
      <translation>Com esta opção ativada, o serviço inicia um processo de servidor para cada sessão interativa em um computador.
Normalmente isso é necessário para servidores de terminal.</translation>
    </message>
    <message>
      <source>Active session mode (single server instance for active local or remote session)</source>
      <translation>Modo de sessão ativa (uma única instância do servidor para a sessão local ou remota ativa)</translation>
    </message>
    <message>
      <source>Multi session mode (distinct server instance for each local and remote desktop session)</source>
      <translation>Modo multissessão (uma instância do servidor separada para cada sessão de área de trabalho local e remota)</translation>
    </message>
    <message>
      <source>Maximum session count</source>
      <translation>Número máximo de sessões</translation>
    </message>
    <message>
      <source>Network port numbers</source>
      <translation>Números das portas de rede</translation>
    </message>
    <message>
      <source>Veyon server</source>
      <translation>Servidor Veyon</translation>
    </message>
    <message>
      <source>Internal VNC server</source>
      <translation>Servidor VNC interno</translation>
    </message>
    <message>
      <source>Feature manager</source>
      <translation>Gerenciador de recursos</translation>
    </message>
    <message>
      <source>Miscellaneous settings</source>
      <translation>Configurações diversas</translation>
    </message>
    <message>
      <source>Disable clipboard synchronization</source>
      <translation>Desativar sincronização da área de transferência</translation>
    </message>
    <message>
      <source>Session metadata</source>
      <translation>Metadados da sessão</translation>
    </message>
    <message>
      <source>Content</source>
      <translation>Conteúdo</translation>
    </message>
    <message>
      <source>Value of an environment variable</source>
      <translation>Valor de uma variável de ambiente</translation>
    </message>
    <message>
      <source>Value of a registry key</source>
      <translation>Valor de uma chave do registro</translation>
    </message>
    <message>
      <source>Environment variable name:</source>
      <translation>Nome da variável de ambiente:</translation>
    </message>
    <message>
      <source>Registry key name:</source>
      <translation>Nome da chave do registro:</translation>
    </message>
    <message>
      <source>Enable if a single Veyon Server instance should be launched for the currently active session, no matter if local or remote.</source>
      <translation>Ative se uma única instância do Servidor Veyon deve ser iniciada para a sessão ativa no momento, seja ela local ou remota.</translation>
    </message>
  </context>
  <context>
    <name>ServiceControl</name>
    <message>
      <source>Service control</source>
      <translation>Controle do serviço</translation>
    </message>
    <message>
      <source>Starting %1</source>
      <translation>Iniciando %1</translation>
    </message>
    <message>
      <source>Stopping %1</source>
      <translation>Parando %1</translation>
    </message>
    <message>
      <source>Restarting %1</source>
      <translation>Reiniciando %1</translation>
    </message>
    <message>
      <source>Registering %1</source>
      <translation>Registrando %1</translation>
    </message>
    <message>
      <source>Unregistering %1</source>
      <translation>Cancelando o registro de %1</translation>
    </message>
  </context>
  <context>
    <name>ServiceControlCommands</name>
    <message>
      <source>Query status of Veyon Service</source>
      <translation>Consultar o estado do Serviço Veyon</translation>
    </message>
  </context>
  <context>
    <name>ShellCommands</name>
    <message>
      <source>Run command file</source>
      <translation>Executar arquivo de comandos</translation>
    </message>
    <message>
      <source>Interactive shell and script execution for Veyon CLI</source>
      <translation>Shell interativo e execução de scripts para o Veyon CLI</translation>
    </message>
    <message>
      <source>Commands for shell functionalities</source>
      <translation>Comandos para funcionalidades do shell</translation>
    </message>
  </context>
  <context>
    <name>SlideshowPanel</name>
    <message>
      <source>Previous</source>
      <translation>Anterior</translation>
    </message>
    <message>
      <source>Start/pause</source>
      <translation>Iniciar/pausar</translation>
    </message>
    <message>
      <source>Next</source>
      <translation>Próximo</translation>
    </message>
    <message>
      <source>View in separate window</source>
      <translation>Ver em janela separada</translation>
    </message>
    <message>
      <source>%1 Master – Slideshow</source>
      <translation>%1 Mestre - Apresentação de slides</translation>
    </message>
  </context>
  <context>
    <name>SpotlightPanel</name>
    <message>
      <source>Add computers by clicking with the middle mouse button or clicking the first button below.</source>
      <translation>Adicione computadores clicando neles com o botão do meio do mouse ou clicando no primeiro botão abaixo.</translation>
    </message>
    <message>
      <source>Spotlight</source>
      <translation>Destaque</translation>
    </message>
  </context>
  <context>
    <name>StartAppDialog</name>
    <message>
      <source>Remember and add to application menu</source>
      <translation>Lembrar e adicionar ao menu de aplicativos</translation>
    </message>
    <message>
      <source>e.g. VLC</source>
      <translation>ex.: VLC</translation>
    </message>
    <message>
      <source>Please enter the applications to start on the selected computers. You can separate multiple applications by line.</source>
      <translation>Digite os aplicativos a serem iniciados nos computadores selecionados. Para vários aplicativos, coloque um por linha.</translation>
    </message>
  </context>
  <context>
    <name>SystemUserGroupsPlugin</name>
    <message>
      <source>User groups backend for system user groups</source>
      <translation>Back-end de grupos de usuários para os grupos de usuários do sistema</translation>
    </message>
    <message>
      <source>Default (system user groups)</source>
      <translation>Padrão (grupos de usuários do sistema)</translation>
    </message>
  </context>
  <context>
    <name>TestingCommandLinePlugin</name>
    <message>
      <source>Test internal Veyon components and functions</source>
      <translation>Testar componentes e funções internos do Veyon</translation>
    </message>
    <message>
      <source>Commands for testing internal components and functions of Veyon</source>
      <translation>Comandos para testar componentes e funções internos do Veyon</translation>
    </message>
  </context>
  <context>
    <name>UltraVncConfigurationWidget</name>
    <message>
      <source>Enable Desktop Duplication Engine on Windows 8 and newer</source>
      <translation>Ativar o Desktop Duplication Engine no Windows 8 e mais recentes</translation>
    </message>
    <message>
      <source>Enable multi monitor support</source>
      <translation>Ativar suporte a vários monitores</translation>
    </message>
  </context>
  <context>
    <name>UserLoginDialog</name>
    <message>
      <source>User login</source>
      <translation>Login do usuário</translation>
    </message>
  </context>
  <context>
    <name>UserSessionControlPlugin</name>
    <message>
      <source>Do you really want to log off &lt;b&gt;ALL&lt;/b&gt; users?</source>
      <translation>Você realmente deseja encerrar a sessão de &lt;b&gt;TODOS&lt;/b&gt; os usuários?</translation>
    </message>
    <message>
      <source>Do you really want to log off the selected users?</source>
      <translation>Você realmente deseja encerrar a sessão dos usuários selecionados?</translation>
    </message>
  </context>
  <context>
    <name>VeyonCore</name>
    <message>
      <source>Screen %1</source>
      <translation>Tela %1</translation>
    </message>
    <message>
      <source>Not enough arguments given - use "%1 help" for more information</source>
      <translation>Argumentos insuficientes - use "%1 help" para mais informações</translation>
    </message>
  </context>
  <context>
    <name>VeyonServiceControl</name>
    <message>
      <source>Veyon Service</source>
      <translation>Serviço Veyon</translation>
    </message>
  </context>
  <context>
    <name>WebApiConfigurationPage</name>
    <message>
      <source>Web API</source>
      <translation>Web API</translation>
    </message>
    <message>
      <source>Network port</source>
      <translation>Porta de rede</translation>
    </message>
    <message>
      <source>Enable WebAPI server</source>
      <translation>Ativar servidor WebAPI</translation>
    </message>
    <message>
      <source>Connection settings</source>
      <translation>Configurações de conexão</translation>
    </message>
    <message>
      <source>Lifetime</source>
      <translation>Duração máxima</translation>
    </message>
    <message>
      <source> h</source>
      <translation> h</translation>
    </message>
    <message>
      <source>Idle timeout</source>
      <translation>Tempo limite de inatividade</translation>
    </message>
    <message>
      <source>Authentication timeout</source>
      <translation>Tempo limite de autenticação</translation>
    </message>
    <message>
      <source>Maximum number of open connections</source>
      <translation>Número máximo de conexões abertas</translation>
    </message>
    <message>
      <source>Connection encryption</source>
      <translation>Criptografia da conexão</translation>
    </message>
    <message>
      <source>TLS certificate file</source>
      <translation>Arquivo de certificado TLS</translation>
    </message>
    <message>
      <source>TLS private key file</source>
      <translation>Arquivo de chave privada TLS</translation>
    </message>
    <message>
      <source>Use HTTPS with TLS 1.3 instead of HTTP</source>
      <translation>Usar HTTPS com TLS 1.3 em vez de HTTP</translation>
    </message>
  </context>
  <context>
    <name>WebApiPlugin</name>
    <message>
      <source>Run WebAPI server</source>
      <translation>Executar servidor WebAPI</translation>
    </message>
    <message>
      <source>Failed to start WebAPI server at port %1</source>
      <translation>Falha ao iniciar o servidor WebAPI na porta %1</translation>
    </message>
    <message>
      <source>WebAPI server running at port %1</source>
      <translation>Servidor WebAPI em execução na porta %1</translation>
    </message>
    <message>
      <source>Provide access to a computer via HTTP</source>
      <translation>Fornecer acesso a um computador via HTTP</translation>
    </message>
    <message>
      <source>Commands for running the WebAPI server</source>
      <translation>Comandos para executar o servidor WebAPI</translation>
    </message>
  </context>
  <context>
    <name>WindowsPlatformConfigurationPage</name>
    <message>
      <source>Confirm legal notice (message displayed before user logs in)</source>
      <translation>Confirmar aviso legal (mensagem exibida antes de o usuário entrar)</translation>
    </message>
    <message>
      <source>Use input device interception driver</source>
      <translation>Usar driver de interceptação de dispositivos de entrada</translation>
    </message>
    <message>
      <source>Use custom power scheme with disabled power button</source>
      <translation>Usar plano de energia personalizado com o botão liga/desliga desativado</translation>
    </message>
    <message>
      <source>User login</source>
      <translation>Login do usuário</translation>
    </message>
    <message>
      <source>Input start delay</source>
      <translation>Atraso para início da entrada</translation>
    </message>
  </context>
  <context>
    <name>WindowsPlatformPlugin</name>
    <message>
      <source>Internal display</source>
      <translation>Tela interna</translation>
    </message>
    <message>
      <source>Plugin implementing abstract functions for the Windows platform</source>
      <translation>Plugin implementando funções abstratas para a plataforma Windows</translation>
    </message>
  </context>
  <context>
    <name>WindowsServiceControl</name>
    <message>
      <source>The service "%1" is already installed.</source>
      <translation>O serviço "%1" já está instalado.</translation>
    </message>
    <message>
      <source>The service "%1" could not be installed (error %2).</source>
      <translation>Não foi possível instalar o serviço "%1" (erro %2).</translation>
    </message>
    <message>
      <source>Could not change the failure actions config for service "%1" (error %2).</source>
      <translation>Não foi possível alterar a configuração das ações em caso de falha do serviço "%1" (erro %2).</translation>
    </message>
    <message>
      <source>The service "%1" has been installed successfully.</source>
      <translation>O serviço "%1" foi instalado com sucesso.</translation>
    </message>
    <message>
      <source>The service "%1" could not be uninstalled (error %2).</source>
      <translation>Não foi possível desinstalar o serviço "%1" (erro %2).</translation>
    </message>
    <message>
      <source>The service "%1" has been uninstalled successfully.</source>
      <translation>O serviço "%1" foi desinstalado com sucesso.</translation>
    </message>
    <message>
      <source>The start type of service "%1" could not be changed (error %2).</source>
      <translation>Não foi possível alterar o tipo de inicialização do serviço "%1" (erro %2).</translation>
    </message>
  </context>
</TS>
