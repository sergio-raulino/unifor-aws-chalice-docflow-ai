import re
from decimal import Decimal, InvalidOperation


def find_field(text, field):
    """Extrai o conteúdo após um rótulo do documento."""
    pattern = rf"^{re.escape(field)}\s*:\s*(.+)$"
    match = re.search(pattern, text, re.I | re.M)
    return match.group(1).strip() if match else None


def parse_money(value):
    """Converte R$ 4.500,00 em Decimal('4500.00')."""
    if not value:
        return None

    cleaned = (
        value.replace("R$", "")
        .replace(".", "")
        .replace(",", ".")
        .strip()
    )

    try:
        return Decimal(cleaned).quantize(Decimal("0.01"))
    except InvalidOperation:
        return None


def parse_integer(value):
    if not value:
        return None

    match = re.search(r"\d+", value)
    return int(match.group()) if match else None


def extract_document_fields(text):
    """Extrai campos rotulados de uma solicitação sintética."""

    number_match = re.search(
        r"^SOLICITACAO DE AQUISICAO\s+N\.\s*(\d+/\d{4})",
        text,
        re.I | re.M
    )

    quantity = parse_integer(find_field(text, "Quantidade"))
    unit_price = parse_money(find_field(text, "Valor unitario"))
    total_price = parse_money(find_field(text, "Valor total"))

    document = {
        "tipo_documento": "SOLICITACAO_AQUISICAO"
        if number_match else None,
        "numero": number_match.group(1) if number_match else None,
        "data": find_field(text, "Data"),
        "unidade_solicitante": find_field(
            text, "Unidade solicitante"
        ),
        "objeto": find_field(text, "Objeto"),
        "quantidade": quantity,
        "valor_unitario": str(unit_price)
        if unit_price is not None else None,
        "valor_total": str(total_price)
        if total_price is not None else None,
        "prazo_entrega_dias": parse_integer(
            find_field(text, "Prazo de entrega")
        ),
    }

    required = (
        "numero",
        "data",
        "unidade_solicitante",
        "objeto",
        "quantidade",
        "valor_unitario",
        "valor_total",
        "prazo_entrega_dias",
    )

    missing = [field for field in required if document[field] is None]

    if quantity is not None and unit_price is not None:
        calculated = (
            unit_price * Decimal(quantity)
        ).quantize(Decimal("0.01"))
    else:
        calculated = None

    consistent = (
        calculated == total_price
        if calculated is not None and total_price is not None
        else None
    )

    validation = {
        "campos_ausentes": missing,
        "valor_total_calculado": str(calculated)
        if calculated is not None else None,
        "valor_total_consistente": consistent,
        "status": (
            "valid"
            if not missing and consistent is True
            else "review_required"
        ),
    }

    return {
        "documento": document,
        "validacao": validation,
    }
