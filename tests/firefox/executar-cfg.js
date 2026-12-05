// Runs a Firefox autoconfig file (tabula.cfg) outside Firefox, for the tests
// in test_autoconfig.py. No dependencies: node executar-cfg.js < input.json
//
// Input on stdin: {"cfg": "<file text>", "env": {"USER": "..."}, "defaults": {"pref.name": value}}
// Output on stdout: {"locked", "defaults", "user", "errors", "threw"}
//   locked    prefs locked by lockPref (name -> value), minus unlockPref
//   defaults  prefs set by defaultPref (name -> value)
//   user      prefs set by pref (name -> value), minus clearPref
//   errors    displayError calls, as "funcname: message"
//   threw     the uncaught exception as text, or null
// A file that does not compile prints the error on stderr and exits 2.
//
// The fake API follows Firefox's prefcalls.js: getenv returns "" for an unset
// variable and getPref returns null for a missing pref. The context has no
// Services, Components or ChromeUtils, like the autoconfig sandbox.
"use strict";

const vm = require("vm");

function principal(entrada) {
  const env = entrada.env || {};
  const padrao = Object.assign({}, entrada.defaults || {});
  const resultado = { locked: {}, defaults: {}, user: {}, errors: [], threw: null };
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

  const contexto = vm.createContext(Object.assign({}, api));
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
