// Runs a Firefox autoconfig file (tabula.cfg) outside Firefox, for the tests
// in test_autoconfig.py. No dependencies: node executar-cfg.js < input.json
//
// Input on stdin: {"cfg": "<file text>", "env": {"USER": "..."}, "defaults": {"pref.name": value},
//                  "privilegiado": "sim" | "falha" (optional)}
// Output on stdout: {"locked", "defaults", "user", "sheets", "errors", "threw"}
//   locked    prefs locked by lockPref (name -> value), minus unlockPref
//   defaults  prefs set by defaultPref (name -> value)
//   user      prefs set by pref (name -> value), minus clearPref
//   sheets    style sheets registered with the style sheet service, as {uri, type}
//   errors    displayError calls, as "funcname: message"
//   threw     the uncaught exception as text, or null
// A file that does not compile prints the error on stderr and exits 2.
//
// The fake API follows Firefox's prefcalls.js: getenv returns "" for an unset
// variable and getPref returns null for a missing pref. By default the context
// has no Services, Components or ChromeUtils, like the autoconfig sandbox.
// With "privilegiado" it also has a fake Services, Cc and Ci with just the
// style sheet service, as Firefox ESR has without the sandbox; with "falha"
// that service throws, as a missing one would.
"use strict";

const vm = require("vm");

function principal(entrada) {
  const env = entrada.env || {};
  const padrao = Object.assign({}, entrada.defaults || {});
  const resultado = { locked: {}, defaults: {}, user: {}, sheets: [], errors: [], threw: null };
  const valido = (v) => ["string", "number", "boolean"].includes(typeof v);
  const tem = (obj, nome) => Object.prototype.hasOwnProperty.call(obj, nome);

  const api = {
    getenv(nome) {
      const v = tem(env, nome) ? env[nome] : undefined;
      return typeof v == "string" ? v : "";
    },
    getPref(nome) {
      if (tem(resultado.locked, nome)) return resultado.locked[nome];
      if (tem(resultado.user, nome)) return resultado.user[nome];
      if (tem(padrao, nome)) return padrao[nome];
      return null;
    },
    defaultPref(nome, valor) {
      if (!valido(valor)) return api.displayError("defaultPref", "bad value for " + nome);
      padrao[nome] = valor;
      resultado.defaults[nome] = valor;
    },
    pref(nome, valor) {
      if (!valido(valor)) return api.displayError("pref", "bad value for " + nome);
      resultado.user[nome] = valor;
    },
    lockPref(nome, valor) {
      if (!valido(valor)) return api.displayError("lockPref", "bad value for " + nome);
      // Firefox sets the default value, then locks the pref.
      padrao[nome] = valor;
      resultado.locked[nome] = valor;
    },
    unlockPref(nome) {
      delete resultado.locked[nome];
    },
    clearPref(nome) {
      delete resultado.user[nome];
    },
    displayError(funcao, mensagem) {
      resultado.errors.push(String(funcao) + ": " + String(mensagem));
    },
  };

  // Firefox skips the first line of the file.
  const texto = String(entrada.cfg);
  const quebra = texto.indexOf("\n");
  const codigo = quebra < 0 ? "" : texto.slice(quebra + 1);

  let script;
  try {
    script = new vm.Script(codigo, { filename: "tabula.cfg" });
  } catch (e) {
    process.stderr.write("executar-cfg: " + String(e) + "\n");
    process.exit(2);
  }

  const privilegios = {};
  if (entrada.privilegiado) {
    const folhas = {
      // nsIStyleSheetService's values.
      AGENT_SHEET: 0,
      USER_SHEET: 1,
      AUTHOR_SHEET: 2,
      loadAndRegisterSheet(uri, tipo) {
        resultado.sheets.push({ uri: uri.spec, type: tipo });
      },
    };
    privilegios.Services = { io: { newURI: (spec) => ({ spec: String(spec) }) } };
    privilegios.Ci = { nsIStyleSheetService: { name: "nsIStyleSheetService" } };
    privilegios.Cc = {
      "@mozilla.org/content/style-sheet-service;1": {
        getService(iface) {
          if (entrada.privilegiado == "falha" || iface !== privilegios.Ci.nsIStyleSheetService) {
            throw new Error("NS_ERROR_XPC_GS_RETURNED_FAILURE");
          }
          return folhas;
        },
      },
    };
  }

  const contexto = vm.createContext(Object.assign({}, api, privilegios));
  try {
    script.runInContext(contexto, { timeout: 5000 });
  } catch (e) {
    resultado.threw = String(e);
  }
  process.stdout.write(JSON.stringify(resultado) + "\n");
}

let dados = "";
process.stdin.setEncoding("utf8");
process.stdin.on("data", (parte) => {
  dados += parte;
});
process.stdin.on("end", () => {
  principal(JSON.parse(dados));
});
