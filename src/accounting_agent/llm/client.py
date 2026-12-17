"""Cliente do LLM usado pelo AccountingAgent.

O curso usa a OpenAI (gpt-6-luna), mas aqui usamos a Groq, por nao haver
chave da OpenAI disponivel -- ver o Manual na vault do curso.
"""

import os

from dotenv import load_dotenv
from langchain_groq import ChatGroq

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

if not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY nao encontrada. Copie .env.example para .env e preencha "
        "sua chave (console.groq.com/keys)."
    )


def get_llm(temperature: float = 0) -> ChatGroq:
    """Devolve o modelo configurado, pronto para ser usado em qualquer parte do projeto."""
    return ChatGroq(model=GROQ_MODEL, api_key=GROQ_API_KEY, temperature=temperature)
