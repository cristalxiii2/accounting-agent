"""Ferramenta: consulta ao plano de contas do Desafio do Ciclo 1.

O plano de contas vive SOMENTE aqui, como dado -- o agente nunca o recebe
copiado dentro do prompt (e um dos requisitos do desafio proibe isso).
O agente so enxerga o resultado desta funcao quando a chama como ferramenta.
"""

import unicodedata

PLANO_DE_CONTAS = {
    "1.1.1": {"conta": "Caixa", "grupo": "Ativo"},
    "1.1.2": {"conta": "Bancos conta movimento", "grupo": "Ativo"},
    "1.1.3": {"conta": "Clientes (duplicatas a receber)", "grupo": "Ativo"},
    "2.1.1": {"conta": "Fornecedores", "grupo": "Passivo"},
    "3.1.1": {"conta": "Receita de servicos", "grupo": "Receita"},
    "4.1.1": {"conta": "Despesa com material de escritorio", "grupo": "Despesa"},
    "4.1.2": {"conta": "Despesa com aluguel", "grupo": "Despesa"},
}


def _normalizar(texto: str) -> str:
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    return sem_acento.lower().strip()


def consultar_plano_de_contas(termo: str) -> str:
    """Busca contas do plano pelo nome (ou parte dele) e devolve codigo, nome e grupo.

    Args:
        termo: parte do nome da conta, por exemplo "aluguel" ou "banco".
    """
    termo_n = _normalizar(termo)
    achados = [
        f"{codigo} - {dados['conta']} ({dados['grupo']})"
        for codigo, dados in PLANO_DE_CONTAS.items()
        if termo_n and termo_n in _normalizar(dados["conta"])
    ]
    if not achados:
        return f"ERRO: nenhuma conta encontrada para '{termo}'. Contas disponiveis: {', '.join(PLANO_DE_CONTAS)}."
    return "; ".join(achados)


def conta_existe(codigo: str) -> bool:
    """Checagem determinística (nao depende do LLM): o codigo esta no plano?"""
    return codigo in PLANO_DE_CONTAS
