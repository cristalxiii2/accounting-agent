"""Agent loop: executa o plano chamando ferramentas de verdade (function calling).

Requisito 1: recebe a operacao em texto livre.
Requisito 3: ferramentas por function calling, no minimo duas (bind_tools).
Requisito 4: agent loop, com criterio de encerramento e limite de iteracoes.
Requisito 5: tratar falhas (erro de ferramenta, JSON quebrado) sem travar.
Requisito 8: rodar com LLM real via LangChain.
"""

from langchain_core.messages import HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from pydantic import ValidationError

from accounting_agent.agents.planejamento import Plano, gerar_plano
from accounting_agent.llm.client import get_llm
from accounting_agent.tools.lancamentos import ErroLancamento
from accounting_agent.tools.lancamentos import registrar_lancamento as _registrar_lancamento
from accounting_agent.tools.plano_contas import consultar_plano_de_contas as _consultar_plano_de_contas

# As ferramentas do agente, no formato que o LangChain entende (@tool).
# Os nomes PRECISAM bater com o Literal usado em planejamento.py -- por
# isso as funcoes de verdade (importadas com "as _...") sao so chamadas
# por dentro, nunca aparecem com esse nome pro modelo.


@tool
def consultar_plano_de_contas(termo: str) -> str:
    """Busca contas contabeis pelo nome (ou parte dele) e devolve codigo, nome e grupo.
    Use antes de registrar um lancamento, para descobrir os codigos corretos.

    Args:
        termo: parte do nome da conta, por exemplo 'aluguel' ou 'banco'.
    """
    return _consultar_plano_de_contas(termo)


@tool
def registrar_lancamento(debito: str, credito: str, valor: float, historico: str, justificativa: str) -> str:
    """Registra um lancamento em partidas dobradas. So use depois de consultar
    o plano de contas, com os codigos corretos de debito e credito.

    Args:
        debito: codigo da conta debitada, como '4.1.2'.
        credito: codigo da conta creditada, como '1.1.2'.
        valor: valor em reais, maior que zero.
        historico: texto curto descrevendo a operacao.
        justificativa: por que essas contas foram escolhidas.
    """
    return _registrar_lancamento(debito, credito, valor, historico, justificativa)


FERRAMENTAS = {
    "consultar_plano_de_contas": consultar_plano_de_contas,
    "registrar_lancamento": registrar_lancamento,
}

PROMPT_EXECUCAO = """### PAPEL
Voce e o AccountingAgent, assistente contabil.
### PLANO JA DECIDIDO
{plano}
### REGRAS
1. Siga o plano acima, na ordem: uma acao por vez.
2. Se uma ferramenta devolver ERRO, corrija o que foi apontado e tente de novo.
3. So finalize (responder sem chamar ferramentas) depois que o lancamento tiver sido registrado."""


def _formatar_plano(plano: Plano) -> str:
    """Transforma o Plano (da Parte 09) em texto, para entrar no prompt de execucao."""
    return "\n".join(f"{e.ordem}. [{e.ferramenta}] {e.motivo}" for e in plano.etapas)


def _erro_como_observacao(call, texto: str) -> ToolMessage:
    """Empacota uma falha como ToolMessage, nunca como excecao que sobe e trava o loop."""
    return ToolMessage(content=f"ERRO: {texto}", tool_call_id=call["id"], name=call.get("name", ""), status="error")


def _executar_chamada(call) -> ToolMessage:
    """Executa UMA chamada e SEMPRE devolve uma ToolMessage -- requisito 5."""
    ferramenta = FERRAMENTAS.get(call["name"])
    if ferramenta is None:
        return _erro_como_observacao(call, f"ferramenta '{call['name']}' nao existe.")
    try:
        return ferramenta.invoke(call)
    except ValidationError as e:
        return _erro_como_observacao(call, f"argumentos invalidos: {e}")
    except ErroLancamento as e:
        return _erro_como_observacao(call, str(e))


def executar_agente(objetivo: str, max_iteracoes: int = 6, max_erros: int = 2, verbose: bool = True) -> dict:
    """O agent loop completo: planeja (requisito 2), depois executa, observa e repete
    ate parar (requisitos 1, 3, 4, 5, 8)."""
    plano = gerar_plano(objetivo)

    llm_com_ferramentas = get_llm().bind_tools(list(FERRAMENTAS.values()))
    mensagens = [
        SystemMessage(PROMPT_EXECUCAO.format(plano=_formatar_plano(plano))),
        HumanMessage(objetivo),
    ]

    erros_seguidos = 0
    for i in range(1, max_iteracoes + 1):
        resposta = llm_com_ferramentas.invoke(mensagens)
        mensagens.append(resposta)

        # Sem tool_calls nem invalid_tool_calls: o modelo respondeu em texto -> fim com sucesso.
        if not resposta.tool_calls and not resposta.invalid_tool_calls:
            if verbose:
                print(f"\nStatus: concluido | motivo: resposta_final | voltas: {i}")
            return {"status": "concluido", "motivo": "resposta_final", "voltas": i, "resposta": resposta.content}

        houve_erro = False

        # JSON quebrado: o modelo tentou chamar uma ferramenta, mas os argumentos
        # nao sao um JSON valido. Ainda assim precisa de uma resposta, com o mesmo id.
        for invalida in resposta.invalid_tool_calls:
            mensagens.append(_erro_como_observacao(invalida, "os argumentos nao sao um JSON valido."))
            houve_erro = True

        for call in resposta.tool_calls:
            resultado = _executar_chamada(call)
            mensagens.append(resultado)
            if verbose:
                print(f"  volta {i}: {call['name']}({call['args']}) -> {resultado.status}: {str(resultado.content)[:90]}")
            houve_erro = houve_erro or resultado.status == "error"

        erros_seguidos = erros_seguidos + 1 if houve_erro else 0
        if erros_seguidos >= max_erros:
            if verbose:
                print(f"\nStatus: interrompido | motivo: erros_repetidos | voltas: {i}")
            return {"status": "interrompido", "motivo": "erros_repetidos", "voltas": i}

    if verbose:
        print(f"\nStatus: interrompido | motivo: limite_de_iteracoes | voltas: {max_iteracoes}")
    return {"status": "interrompido", "motivo": "limite_de_iteracoes", "voltas": max_iteracoes}


if __name__ == "__main__":
    # Rodando este arquivo direto (python3 -m accounting_agent.agents.execucao)
    # roda o agente inteiro, de ponta a ponta, com a Operacao A do desafio.
    resultado = executar_agente(
        "Pagamento do aluguel do escritorio referente a novembro de 2026, "
        "no valor de R$ 2.500,00, por transferencia bancaria."
    )
    print(resultado)
