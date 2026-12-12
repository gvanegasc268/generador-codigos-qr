import csv
from pathlib import Path

from PIL import Image

from codigos_qr import cli
from codigos_qr import codigo as cod

DATOS = Path(__file__).parents[1] / "datos" / "asistentes_ejemplo.csv"


def leer(ruta: Path) -> list[dict[str, str]]:
    with ruta.open(encoding="utf-8-sig", newline="") as archivo:
        return list(csv.DictReader(archivo))


def test_genera_un_codigo_y_un_qr_por_persona(tmp_path):
    resumen = cli.generar(DATOS, tmp_path, "EVT", "correo", None)

    assert resumen.filas == 8
    assert resumen.nuevos == 6
    assert resumen.repetidos == [8]   # mismo correo en mayúsculas
    assert resumen.sin_clave == [9]   # fila sin correo
    filas = leer(tmp_path / "codigos.csv")
    assert len(filas) == 6
    assert len({f["codigo"] for f in filas}) == 6
    for fila in filas:
        assert cod.validar(fila["codigo"]).valido
        imagen = Image.open(tmp_path / fila["archivo_qr"])
        assert imagen.format == "PNG" and imagen.width >= 250


def test_volver_a_correr_no_cambia_los_codigos(tmp_path):
    cli.generar(DATOS, tmp_path, "EVT", "correo", None)
    antes = {f["correo"]: f["codigo"] for f in leer(tmp_path / "codigos.csv")}

    resumen = cli.generar(DATOS, tmp_path, "EVT", "correo", None)

    despues = {f["correo"]: f["codigo"] for f in leer(tmp_path / "codigos.csv")}
    assert resumen.nuevos == 0 and resumen.reutilizados == 6
    assert antes == despues


def test_lee_excel(tmp_path):
    from openpyxl import Workbook

    libro = Workbook()
    hoja = libro.active
    hoja.append(["Nombre", "Correo"])
    hoja.append(["Ana", "ana@example.com"])
    hoja.append(["Luis", "luis@example.com"])
    libro.save(tmp_path / "lista.xlsx")

    resumen = cli.generar(tmp_path / "lista.xlsx", tmp_path / "salida", "PROMO", "correo", None)

    assert resumen.nuevos == 2


def test_url_base_en_el_contenido_del_qr():
    assert cli.contenido_qr("EVT-ABCDE-12345", "https://ejemplo.org/validar/") == (
        "https://ejemplo.org/validar/?codigo=EVT-ABCDE-12345"
    )


def test_validar_contra_registro(tmp_path, capsys):
    cli.generar(DATOS, tmp_path, "EVT", "correo", None)
    emitido = leer(tmp_path / "codigos.csv")[0]["codigo"]
    otro = cod.generar("EVT", {emitido})

    assert cli.validar(emitido, tmp_path / "registro_codigos.csv") == 0
    assert cli.validar(otro, tmp_path / "registro_codigos.csv") == 2
    assert "NO EMITIDO" in capsys.readouterr().out
