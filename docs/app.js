(function () {
  "use strict";

  const $ = (selector) => document.querySelector(selector);
  const TAMANO_MODULO = 8;
  const BORDE_MODULOS = 4;
  const ALTO_ROTULO = 44;
  let generados = [];

  qrcode.stringToBytes = qrcode.stringToBytesFuncs["UTF-8"];

  // ---------- Pestañas ----------
  function mostrarPestana(nombre) {
    for (const pestana of ["generar", "validar"]) {
      const activa = pestana === nombre;
      $(`#tab-${pestana}`).setAttribute("aria-selected", String(activa));
      $(`#panel-${pestana}`).hidden = !activa;
    }
  }
  $("#tab-generar").addEventListener("click", () => mostrarPestana("generar"));
  $("#tab-validar").addEventListener("click", () => mostrarPestana("validar"));

  // ---------- Lectura de la lista ----------
  function leerLista(texto) {
    const lineas = texto.split(/\r?\n/).map((l) => l.trim()).filter(Boolean);
    if (!lineas.length) return [];
    const separador = (lineas[0].match(/;/g) || []).length >= (lineas[0].match(/,/g) || []).length ? ";" : ",";
    let columnas = ["nombre", "correo"];
    const primera = lineas[0].toLowerCase().split(separador).map((c) => c.trim());
    if (primera.includes("nombre") || primera.includes("correo")) {
      columnas = primera;
      lineas.shift();
    }
    const iNombre = columnas.indexOf("nombre");
    const iCorreo = columnas.indexOf("correo");
    return lineas.map((linea, i) => {
      const celdas = linea.split(separador).map((c) => c.trim());
      return {
        fila: i + 1,
        nombre: iNombre >= 0 ? celdas[iNombre] || "" : "",
        correo: iCorreo >= 0 ? celdas[iCorreo] || "" : "",
      };
    });
  }

  $("#archivo").addEventListener("change", async (evento) => {
    const archivo = evento.target.files[0];
    if (!archivo) return;
    $("#lista").value = (await archivo.text()).replace(/^﻿/, "");
    evento.target.value = "";
  });

  // ---------- Dibujo del QR ----------
  function dibujarQR(contenido, rotulo) {
    const qr = qrcode(0, "Q");
    qr.addData(contenido);
    qr.make();
    const modulos = qr.getModuleCount();
    const lado = (modulos + BORDE_MODULOS * 2) * TAMANO_MODULO;
    const lienzo = document.createElement("canvas");
    lienzo.width = lado;
    lienzo.height = lado + ALTO_ROTULO - TAMANO_MODULO * 2;
    const ctx = lienzo.getContext("2d");
    ctx.fillStyle = "#ffffff";
    ctx.fillRect(0, 0, lienzo.width, lienzo.height);
    ctx.fillStyle = "#000000";
    for (let fila = 0; fila < modulos; fila += 1) {
      for (let col = 0; col < modulos; col += 1) {
        if (qr.isDark(fila, col)) {
          ctx.fillRect((col + BORDE_MODULOS) * TAMANO_MODULO, (fila + BORDE_MODULOS) * TAMANO_MODULO, TAMANO_MODULO, TAMANO_MODULO);
        }
      }
    }
    ctx.font = "700 20px 'JetBrains Mono', Consolas, monospace";
    ctx.textAlign = "center";
    ctx.textBaseline = "middle";
    ctx.fillText(rotulo, lado / 2, lado - TAMANO_MODULO * 2 + ALTO_ROTULO / 2);
    return lienzo;
  }

  function urlValidador(codigo) {
    const base = window.location.href.split(/[?#]/)[0];
    return `${base}?codigo=${encodeURIComponent(codigo)}`;
  }

  // ---------- Generar ----------
  function avisar(texto) {
    const aviso = $("#aviso-generar");
    aviso.textContent = texto || "";
    aviso.hidden = !texto;
  }

  $("#form-generar").addEventListener("submit", (evento) => {
    evento.preventDefault();
    avisar("");
    let prefijo;
    try {
      prefijo = CodigoUnico.validarPrefijo($("#prefijo").value);
    } catch (error) {
      avisar(error.message);
      return;
    }
    const personas = leerLista($("#lista").value);
    if (!personas.length) {
      avisar("La lista está vacía.");
      return;
    }

    const vistos = new Set();
    const emitidos = new Set();
    let omitidas = 0;
    generados = [];
    for (const persona of personas) {
      const clave = (persona.correo || persona.nombre).toLowerCase();
      if (!clave || vistos.has(clave)) {
        omitidas += 1;
        continue;
      }
      vistos.add(clave);
      generados.push({ ...persona, codigo: CodigoUnico.generar(prefijo, emitidos) });
    }
    pintarResultado(omitidas);
  });

  function pintarResultado(omitidas) {
    const abreValidador = $("#qr-abre-validador").checked;
    const cuerpo = $("#filas");
    cuerpo.replaceChildren();
    generados.forEach((persona, i) => {
      const lienzo = dibujarQR(abreValidador ? urlValidador(persona.codigo) : persona.codigo, persona.codigo);
      const fila = document.createElement("tr");
      const celdas = [String(i + 1), persona.nombre || "—", persona.correo || "—"];
      for (const texto of celdas) {
        const td = document.createElement("td");
        td.textContent = texto;
        fila.append(td);
      }
      const tdCodigo = document.createElement("td");
      tdCodigo.className = "codigo";
      tdCodigo.textContent = persona.codigo;
      const tdQR = document.createElement("td");
      const img = document.createElement("img");
      img.src = lienzo.toDataURL("image/png");
      img.alt = `QR del código ${persona.codigo}`;
      img.className = "miniatura";
      tdQR.append(img);
      const tdAccion = document.createElement("td");
      const enlace = document.createElement("a");
      enlace.href = img.src;
      enlace.download = `${persona.codigo}.png`;
      enlace.className = "boton boton--chico";
      enlace.textContent = "PNG";
      tdAccion.append(enlace);
      fila.append(tdCodigo, tdQR, tdAccion);
      cuerpo.append(fila);
    });

    const partes = [`<strong>${generados.length}</strong> códigos generados`];
    if (omitidas) partes.push(`${omitidas} filas omitidas por estar vacías o repetidas`);
    $("#resumen").innerHTML = partes.join(" · ");
    $("#resultado").hidden = false;
  }

  $("#descargar-csv").addEventListener("click", () => {
    const escapar = (valor) => (/[";\n]/.test(valor) ? `"${valor.replace(/"/g, '""')}"` : valor);
    const lineas = ["nombre;correo;codigo", ...generados.map((p) => [p.nombre, p.correo, p.codigo].map(escapar).join(";"))];
    const blob = new Blob(["﻿" + lineas.join("\r\n")], { type: "text/csv;charset=utf-8" });
    const enlace = document.createElement("a");
    enlace.href = URL.createObjectURL(blob);
    enlace.download = "codigos.csv";
    enlace.click();
    URL.revokeObjectURL(enlace.href);
  });

  // ---------- Validar ----------
  function pintarVeredicto(texto) {
    const resultado = CodigoUnico.validar(texto);
    const caja = $("#veredicto");
    caja.className = `veredicto ${resultado.valido ? "veredicto--ok" : "veredicto--error"}`;
    caja.replaceChildren();
    const titulo = document.createElement("p");
    titulo.className = "veredicto__titulo";
    titulo.textContent = resultado.valido ? "Código válido" : "Código no válido";
    const detalle = document.createElement("p");
    detalle.textContent = resultado.codigo && resultado.valido ? resultado.codigo : resultado.motivo;
    if (resultado.codigo && resultado.valido) detalle.className = "codigo";
    caja.append(titulo, detalle);
    caja.hidden = false;
  }

  $("#form-validar").addEventListener("submit", (evento) => {
    evento.preventDefault();
    pintarVeredicto($("#codigo").value);
  });

  const desdeQR = new URLSearchParams(window.location.search).get("codigo");
  if (desdeQR) {
    mostrarPestana("validar");
    $("#codigo").value = desdeQR;
    pintarVeredicto(desdeQR);
  }
})();
