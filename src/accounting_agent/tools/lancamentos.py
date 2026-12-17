"""Ferramenta: registrar um lancamento contabil em partidas dobradas.

Requisito 7 do desafio: validar com codigo deterministico. O agente nunca
decide sozinho se um lancamento e valido -- essa funcao confere, em codigo
puro, antes de aceitar.
"""

from dataclasses import dataclass
from typing import Optional

from accounting_agent.tools.plano_contas import conta_existe


class ErroLancamento(Exception):
    """Falha previsivel ao registrar um lancamento (o agente pode corrigir)."""


def _formatar_real(valor: float) -> str:
    """Formata no padrao brasileiro (R$ 2.500,00), sem depender do locale do sistema."""
    texto = f"{valor:,.2f}"
    texto = texto.replace(",", "X").replace(".", ",").replace("X", ".")
    return f"R$ {texto}"


@dataclass
class Lancamento:
    debito: str
    credito: str
    valor: float
    historico: str
    justificativa: str


LANCAMENTOS: list[Lancamento] = []


def registrar_lancamento(
    debito: str, credito: str, valor: float, historico: str, justificativa: str
) -> str:
    """Registra um lancamento em partidas dobradas, com validacao deterministica.

    Args:
        debito: codigo da conta debitada (precisa existir no plano de contas).
        credito: codigo da conta creditada (precisa existir no plano de contas).
        valor: valor em reais, maior que zero.
        historico: texto curto descrevendo a operacao.
        justificativa: por que essas contas foram escolhidas.
    """
    if not conta_existe(debito):
        raise ErroLancamento(f"conta de debito '{debito}' nao existe no plano de contas.")
    if not conta_existe(credito):
        raise ErroLancamento(f"conta de credito '{credito}' nao existe no plano de contas.")
    if debito == credito:
        raise ErroLancamento("a conta de debito nao pode ser igual a de credito.")
    if valor is None or valor <= 0:
        raise ErroLancamento("o valor deve ser maior que zero.")

    # Partidas dobradas: o total debitado tem que ser igual ao total creditado.
    # Com um debito e um credito so, isso e sempre verdade -- mas a checagem
    # fica aqui, explicita, porque e exatamente o que o desafio pede para validar.
    total_debito = valor
    total_credito = valor
    if round(total_debito, 2) != round(total_credito, 2):
        raise ErroLancamento(
            f"total de debitos ({_formatar_real(total_debito)}) diferente do total "
            f"de creditos ({_formatar_real(total_credito)})."
        )

    lancamento = Lancamento(
        debito=debito, credito=credito, valor=valor, historico=historico, justificativa=justificativa
    )
    LANCAMENTOS.append(lancamento)
    return f"lancamento registrado: D {debito} / C {credito} / {_formatar_real(valor)} -- {historico}"
