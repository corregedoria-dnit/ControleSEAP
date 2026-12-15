"""Regras de prazo de TAC independentes da camada HTTP e da persistência."""
from __future__ import annotations

import calendar
from datetime import date, timedelta
from decimal import Decimal, ROUND_HALF_UP
from typing import Any

TAC_STATUSES = (
    "Em negociação",
    "TAC proposto e aceito",
    "TAC proposto e recusado",
    "Celebrado",
    "Finalizado",
    "Outros",
)


def _parse_date(value: date | str | None) -> date | None:
    if value is None or value == "":
        return None
    if isinstance(value, date):
        return value
    if not isinstance(value, str):
        raise ValueError("Data inválida. Use AAAA-MM-DD.")
    try:
        parsed = date.fromisoformat(value)
    except ValueError as exc:
        raise ValueError("Data inválida. Use AAAA-MM-DD.") from exc
    if parsed.isoformat() != value:
        raise ValueError("Data inválida. Use AAAA-MM-DD.")
    return parsed


def _month_anchor(start: date, offset: int) -> date:
    month_index = start.month - 1 + offset
    year = start.year + month_index // 12
    month = month_index % 12 + 1
    day = min(start.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def add_months(date_value: date | str, months_value: int | float | Decimal) -> date:
    start = _parse_date(date_value)
    try:
        months = Decimal(str(months_value))
    except Exception as exc:  # noqa: BLE001
        raise ValueError("O prazo deve ser informado em meses.") from exc
    if start is None or not months.is_finite() or months < 0:
        raise ValueError("Informe data de publicação e prazo em meses não negativo.")

    whole_months = int(months // 1)
    fraction = months - whole_months
    base = _month_anchor(start, whole_months)
    if fraction == 0:
        return base

    next_month = _month_anchor(start, whole_months + 1)
    interval_days = (next_month - base).days
    offset_days = int(
        (Decimal(interval_days) * fraction).quantize(Decimal("1"), rounding=ROUND_HALF_UP)
    )
    return base + timedelta(days=offset_days)


def calculate_months(start_value: date | str, end_value: date | str) -> Decimal | None:
    start = _parse_date(start_value)
    end = _parse_date(end_value)
    if start is None or end is None or end < start:
        return None

    whole_months = (end.year - start.year) * 12 + end.month - start.month
    while whole_months > 0 and add_months(start, whole_months) > end:
        whole_months -= 1

    anchor = add_months(start, whole_months)
    next_anchor = add_months(start, whole_months + 1)
    total_days = (next_anchor - anchor).days
    elapsed_days = (end - anchor).days
    fraction = Decimal(elapsed_days) / Decimal(total_days)
    return (Decimal(whole_months) + fraction).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )


def normalize_tac_deadlines(data: dict[str, Any]) -> dict[str, Any]:
    """Aplica prazo calculado ou prevalência de data limite informada manualmente."""
    normalized = dict(data)
    status = normalized.get("status") or "Em negociação"
    if status not in TAC_STATUSES:
        raise ValueError("Status de TAC inválido.")
    normalized["status"] = status

    for field in ("data_publicacao", "data_limite", "data_assinatura", "data_finalizacao"):
        if field in normalized:
            normalized[field] = _parse_date(normalized[field])

    months_value = normalized.get("prazo_meses")
    if months_value in (None, ""):
        months = None
    else:
        try:
            months = Decimal(str(months_value))
        except Exception as exc:  # noqa: BLE001
            raise ValueError("O prazo deve ser informado em meses.") from exc
        if not months.is_finite() or months < 0:
            raise ValueError("O prazo deve ser informado em meses e não pode ser negativo.")

    publication = normalized.get("data_publicacao")
    limit_date = normalized.get("data_limite")
    if (months is not None or limit_date is not None) and publication is None:
        raise ValueError("A data de publicação é obrigatória para calcular o prazo de cumprimento.")

    if publication and months is not None and limit_date is None:
        normalized["data_limite"] = add_months(publication, months)
    elif publication and limit_date:
        calculated = calculate_months(publication, limit_date)
        if calculated is None:
            raise ValueError("A data limite não pode ser anterior à data de publicação.")
        normalized["prazo_meses"] = calculated
    elif "prazo_meses" in normalized:
        normalized["prazo_meses"] = months

    if status == "Celebrado" and normalized.get("data_assinatura") is None:
        raise ValueError("Informe a data de assinatura para um TAC celebrado.")
    if status == "Finalizado" and normalized.get("data_finalizacao") is None:
        raise ValueError("Informe a data de finalização para um TAC finalizado.")

    return normalized
