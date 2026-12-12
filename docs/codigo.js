/*
 * Códigos únicos con dígito de control Luhn mod 32.
 * Misma regla que codigos_qr/codigo.py: un código generado en Python valida aquí y al revés.
 */
(function (raiz, fabrica) {
  if (typeof module === "object" && module.exports) {
    module.exports = fabrica();
  } else {
    raiz.CodigoUnico = fabrica();
  }
})(typeof self !== "undefined" ? self : this, function () {
  "use strict";

  const ALFABETO = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";
  const BASE = ALFABETO.length;
  const LONGITUD_ALEATORIA = 9;
  const PREFIJO = /^[A-Z0-9]{2,6}$/;
  const CODIGO = /^([A-Z0-9]{2,6})-?([0-9A-Z]{5})-?([0-9A-Z]{5})$/;
  const EQUIVALENCIAS = { O: "0", I: "1", L: "1" };

  function digitoControl(cuerpo) {
    let factor = 2;
    let suma = 0;
    for (let i = cuerpo.length - 1; i >= 0; i -= 1) {
      const valor = ALFABETO.indexOf(cuerpo[i]) * factor;
      suma += Math.floor(valor / BASE) + (valor % BASE);
      factor = factor === 2 ? 1 : 2;
    }
    return ALFABETO[(BASE - (suma % BASE)) % BASE];
  }

  function formatear(prefijo, cuerpoConControl) {
    return `${prefijo}-${cuerpoConControl.slice(0, 5)}-${cuerpoConControl.slice(5)}`;
  }

  function validarPrefijo(prefijo) {
    const limpio = String(prefijo || "").trim().toUpperCase();
    if (!PREFIJO.test(limpio)) {
      throw new Error("El prefijo debe tener de 2 a 6 letras o números, sin espacios ni tildes.");
    }
    return limpio;
  }

  function aleatorio(longitud) {
    // 256 es múltiplo de 32: el módulo no introduce sesgo.
    const bytes = new Uint8Array(longitud);
    globalThis.crypto.getRandomValues(bytes);
    return Array.from(bytes, (b) => ALFABETO[b % BASE]).join("");
  }

  function generar(prefijo, emitidos) {
    const limpio = validarPrefijo(prefijo);
    const conjunto = emitidos || new Set();
    for (let intento = 0; intento < 1000; intento += 1) {
      const cuerpo = aleatorio(LONGITUD_ALEATORIA);
      const codigo = formatear(limpio, cuerpo + digitoControl(cuerpo));
      if (!conjunto.has(codigo)) {
        conjunto.add(codigo);
        return codigo;
      }
    }
    throw new Error("No se encontró un código libre.");
  }

  function validar(texto) {
    const limpio = String(texto || "").replace(/\s+/g, "").toUpperCase();
    const partes = CODIGO.exec(limpio);
    if (!partes) {
      return { valido: false, codigo: null, motivo: "El formato no corresponde a PREFIJO-XXXXX-XXXXX." };
    }
    const cuerpo = (partes[2] + partes[3]).replace(/[OIL]/g, (c) => EQUIVALENCIAS[c]);
    if ([...cuerpo].some((c) => !ALFABETO.includes(c))) {
      return {
        valido: false,
        codigo: null,
        motivo: "El código tiene caracteres que no usa este formato (por ejemplo, la U).",
      };
    }
    const codigo = formatear(partes[1], cuerpo);
    if (digitoControl(cuerpo.slice(0, -1)) !== cuerpo.slice(-1)) {
      return { valido: false, codigo, motivo: "El dígito de control no coincide: hay un carácter mal escrito." };
    }
    return { valido: true, codigo, motivo: "Código válido." };
  }

  return { ALFABETO, digitoControl, formatear, generar, validar, validarPrefijo };
});
