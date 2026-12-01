import pytest

from chalicelib.document_validator import extract_document_fields


@pytest.fixture
def documento_valido():
    """Documento sintético de referência."""
    return """SOLICITACAO DE AQUISICAO N. 001/2026
Unidade solicitante: Coordenadoria de Tecnologia
Data: 23/11/2026
Objeto: Aquisicao de notebooks
Quantidade: 5 unidades
Valor unitario: R$ 4.500,00
Valor total: R$ 22.500,00
Prazo de entrega: 30 dias
Justificativa:
Renovacao dos equipamentos utilizados pela equipe."""


def test_documento_valido(documento_valido):
    """Cenário 01: documento completo e valores corretos."""

    resultado = extract_document_fields(documento_valido)

    documento = resultado["documento"]
    validacao = resultado["validacao"]

    assert documento["numero"] == "001/2026"
    assert documento["quantidade"] == 5
    assert documento["valor_unitario"] == "4500.00"
    assert documento["valor_total"] == "22500.00"
    assert documento["prazo_entrega_dias"] == 30

    assert validacao["campos_ausentes"] == []
    assert validacao["valor_total_calculado"] == "22500.00"
    assert validacao["valor_total_consistente"] is True
    assert validacao["status"] == "valid"


def test_valor_total_inconsistente(documento_valido):
    """Cenário 02: valor total informado diferente do calculado."""

    documento_incorreto = documento_valido.replace(
        "Valor total: R$ 22.500,00",
        "Valor total: R$ 23.000,00"
    )

    resultado = extract_document_fields(documento_incorreto)

    documento = resultado["documento"]
    validacao = resultado["validacao"]

    assert documento["quantidade"] == 5
    assert documento["valor_unitario"] == "4500.00"
    assert documento["valor_total"] == "23000.00"

    assert validacao["valor_total_calculado"] == "22500.00"
    assert validacao["valor_total_consistente"] is False
    assert validacao["status"] == "review_required"


def test_campo_obrigatorio_ausente(documento_valido):
    """Cenário 03: campo Quantidade não informado."""

    documento_incompleto = documento_valido.replace(
        "Quantidade: 5 unidades\n",
        ""
    )

    resultado = extract_document_fields(documento_incompleto)

    documento = resultado["documento"]
    validacao = resultado["validacao"]

    assert documento["quantidade"] is None
    assert "quantidade" in validacao["campos_ausentes"]

    assert validacao["valor_total_calculado"] is None
    assert validacao["valor_total_consistente"] is None
    assert validacao["status"] == "review_required"
