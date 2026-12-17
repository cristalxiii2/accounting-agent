"""Planejamento: o agente gera uma lista de passos ANTES de agir.

Requisito 2 do desafio: "Planejar antes de agir. Gerar explicitamente um
plano, em forma de lista ordenada de etapas, e registra-lo no log."

Este arquivo so faz UMA coisa: pede ao LLM para descobrir QUAIS ferramentas
serao necessarias e EM QUE ORDEM, antes de qualquer ferramenta ser chamada
de verdade. A execucao de cada etapa fica para o agent loop (proximo arquivo).
"""

from typing import Literal

from langchain_core.prompts import ChatPromptTemplate
from pydantic import BaseModel, Field

from accounting_agent.llm.client import get_llm

PROMPT_PLANEJAMENTO = """### PAPEL
Voce e o AccountingAgent, assistente contabil.
### OBJETIVO
Antes de executar qualquer acao, planeje as etapas necessarias para resolver
a operacao contabil recebida em texto livre.
### FERRAMENTAS DISPONIVEIS
- consultar_plano_de_contas: busca o codigo de uma conta contabil pelo nome.
- registrar_lancamento: registra um lancamento em partidas dobradas (debito e credito).
### REGRAS
1. Toda operacao tem pelo menos uma conta de debito e uma de credito -- planeje
   consultar o plano de contas para CADA uma delas antes de registrar.
2. A etapa de registrar o lancamento deve ser sempre a ultima.
3. Numere as etapas em ordem, comecando em 1."""


class EtapaDoPlano(BaseModel):
    """Uma etapa dentro do plano: qual ferramenta usar, e por que."""

    ordem: int = Field(ge=1, description="posicao da etapa dentro do plano, comecando em 1")
    ferramenta: Literal["consultar_plano_de_contas", "registrar_lancamento"] = Field(
        description="qual ferramenta essa etapa usa"
    )
    motivo: str = Field(description="por que essa etapa e necessaria, em uma frase curta")


class Plano(BaseModel):
    """O plano inteiro: o objetivo e a lista ordenada de etapas."""

    objetivo: str = Field(description="o que o agente precisa resolver, resumido em uma frase")
    etapas: list[EtapaDoPlano] = Field(description="lista ordenada de etapas a executar")


def _logar_plano(plano: Plano) -> None:
    """Registra o plano no log, como o requisito 2 exige."""
    print(f"PLANO para: {plano.objetivo}")
    for etapa in plano.etapas:
        print(f"  {etapa.ordem}. [{etapa.ferramenta}] {etapa.motivo}")


def gerar_plano(objetivo: str) -> Plano:
    """Pede ao LLM um plano estruturado, loga, e devolve o plano pronto."""
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", PROMPT_PLANEJAMENTO),
            ("human", "{objetivo}"),
        ]
    )
    gerador_de_plano = prompt | llm.with_structured_output(Plano, method="json_schema")
    plano = gerador_de_plano.invoke({"objetivo": objetivo})
    _logar_plano(plano)
    return plano


if __name__ == "__main__":
    # Rodando este arquivo direto (python3 -m accounting_agent.agents.planejamento)
    # testa o planejamento sozinho, com a Operacao A do desafio.
    gerar_plano(
        "Pagamento do aluguel do escritorio referente a novembro de 2026, "
        "no valor de R$ 2.500,00, por transferencia bancaria."
    )
