"""Teste de fumaça da interface: abre todas as páginas com dados em memória."""
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parent.parent / "app.py")
PAGINAS = ["perfil", "painel", "tendencias", "horarios", "plano", "fontes"]


@pytest.fixture
def app():
    return AppTest.from_file(APP, default_timeout=60).run()


@pytest.mark.parametrize("pagina", PAGINAS)
def test_pagina_abre_sem_erro(app, pagina):
    app.switch_page(f"interface/paginas/{pagina}.py").run()
    assert not app.exception


def test_escolher_perfil_muda_contexto(app):
    from dados import memoria
    primeiro = memoria.listar_usuarios().iloc[0]  # primeiro cartão exibido
    app.button[0].click().run()
    assert not app.exception
    assert app.session_state["usuario_id"] == primeiro["id"]
    assert app.session_state["id_local"] == primeiro["id_local"]
    assert app.session_state["id_segmento"] == primeiro["id_segmento"]


def test_pesos_mudam_recomendacao(app):
    app.switch_page("interface/paginas/painel.py").run()
    antes = app.success[0].value
    app.slider[0].set_value(0.0).run()   # adesão
    app.slider[1].set_value(0.0).run()   # interesse -> só engajamento conta
    assert not app.exception
    assert app.success[0].value != antes
