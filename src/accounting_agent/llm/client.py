"""Primeira chamada a um LLM dentro do projeto (Aula 1, atividade entre as aulas).

Equivalente ao exemplo da Aula 1 (Slide 35), so que usando a Groq em vez da
OpenAI, porque nao ha chave da OpenAI disponivel (ver o Manual, na pasta
'Ciclo 1 - Fundamentos de Agentes').
"""

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from accounting_agent.config import GROQ_API_KEY, GROQ_MODEL


def get_llm(temperature: float = 0) -> ChatGroq:
    """Devolve o modelo configurado, pronto para ser usado em qualquer parte do projeto."""
    return ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=temperature)


if __name__ == "__main__":
    # Rodando este arquivo direto (python3 -m accounting_agent.llm.client) faz
    # a primeira chamada de verdade ao modelo, dentro da estrutura do projeto.
    llm = get_llm()
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", "Voce e um contador."),
            ("human", "Classifique: {descricao}"),
        ]
    )
    chain = prompt | llm
    resposta = chain.invoke({"descricao": "papel e toner, R$ 480"})
    print(resposta.content)
