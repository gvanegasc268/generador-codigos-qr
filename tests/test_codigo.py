import json
from pathlib import Path

import pytest

from codigos_qr import codigo as cod

VECTORES = json.loads((Path(__file__).parent / "vectores.json").read_text(encoding="utf-8"))


def luhn_mod32_valido(cuerpo_con_control: str) -> bool:
    """Forma de verificación de Luhn mod N, independiente de la de generación."""
    factor, suma = 1, 0
    for caracter in reversed(cuerpo_con_control):
        valor = cod.ALFABETO.index(caracter) * factor
        suma += valor // cod.BASE + valor % cod.BASE
        factor = 2 if factor == 1 else 1
    return suma % cod.BASE == 0


def test_generar_cumple_formato_y_control():
    for _ in range(500):
        nuevo = cod.generar("EVT")
        prefijo, b1, b2 = nuevo.split("-")
        assert prefijo == "EVT" and len(b1) == 5 and len(b2) == 5
        assert luhn_mod32_valido(b1 + b2)
        assert cod.validar(nuevo).valido


def test_generar_no_repite_codigos_emitidos():
    emitidos: set[str] = set()
    codigos = [cod.generar("EVT", emitidos) for _ in range(20_000)]
    assert len(set(codigos)) == len(codigos) == len(emitidos)


@pytest.mark.parametrize("posicion", range(10))
def test_detecta_cualquier_error_de_un_caracter(posicion):
    base = cod.generar("EVT").replace("EVT-", "").replace("-", "")
    for reemplazo in cod.ALFABETO:
        if reemplazo == base[posicion]:
            continue
        alterado = base[:posicion] + reemplazo + base[posicion + 1 :]
        assert not cod.validar(f"EVT-{alterado}").valido


def test_corrige_lecturas_equivocadas_y_minusculas():
    cuerpo = "000001111"
    codigo = f"EVT-{cuerpo[:5]}-{cuerpo[5:]}{cod.digito_control(cuerpo)}"
    escrito = " " + codigo.lower().replace("0", "o").replace("1", "l") + " "
    resultado = cod.validar(escrito)
    assert resultado.valido
    assert resultado.codigo == codigo


@pytest.mark.parametrize("texto", ["", "EVT", "EVT-12345", "E-12345-12345", "EVT-1234U-12345", "EVENTOS7-12345-12345"])
def test_rechaza_formatos_invalidos(texto):
    assert not cod.validar(texto).valido


@pytest.mark.parametrize("prefijo", ["E", "EVENTOS", "EV T", "ÑAN"])
def test_rechaza_prefijos_invalidos(prefijo):
    with pytest.raises(cod.ErrorCodigo):
        cod.generar(prefijo)


@pytest.mark.parametrize("caso", VECTORES, ids=lambda c: c["codigo"])
def test_vectores_compartidos_con_la_web(caso):
    assert cod.validar(caso["codigo"]).valido is caso["valido"]
