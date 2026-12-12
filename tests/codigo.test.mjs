// Pruebas de la versión web con los mismos vectores que usa pytest.
// Ejecutar con: node --test tests/codigo.test.mjs
import assert from "node:assert/strict";
import { readFileSync } from "node:fs";
import { createRequire } from "node:module";
import test from "node:test";

const require = createRequire(import.meta.url);
const CodigoUnico = require("../docs/codigo.js");
const vectores = JSON.parse(readFileSync(new URL("./vectores.json", import.meta.url), "utf8"));

test("los vectores compartidos dan el mismo resultado que en Python", () => {
  for (const caso of vectores) {
    assert.equal(CodigoUnico.validar(caso.codigo).valido, caso.valido, caso.codigo);
  }
});

test("los códigos generados en el navegador son válidos y no se repiten", () => {
  const emitidos = new Set();
  for (let i = 0; i < 20000; i += 1) {
    const codigo = CodigoUnico.generar("EVT", emitidos);
    assert.ok(CodigoUnico.validar(codigo).valido, codigo);
  }
  assert.equal(emitidos.size, 20000);
});

test("corrige O por 0 e I o L por 1, y acepta minúsculas", () => {
  const cuerpo = "000001111";
  const codigo = CodigoUnico.formatear("EVT", cuerpo + CodigoUnico.digitoControl(cuerpo));
  const escrito = codigo.toLowerCase().replaceAll("0", "o").replaceAll("1", "l");
  assert.deepEqual(CodigoUnico.validar(escrito), { valido: true, codigo, motivo: "Código válido." });
});

test("rechaza prefijos inválidos", () => {
  for (const prefijo of ["E", "EVENTOS", "EV T", "ÑAN"]) {
    assert.throws(() => CodigoUnico.generar(prefijo));
  }
});
