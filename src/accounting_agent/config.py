"""Configuracao central do projeto: le as variaveis do .env, uma vez so.

Qualquer outro modulo do projeto (llm, agents, tools...) importa as
constantes daqui, em vez de cada um chamar load_dotenv() por conta propria.
"""

import os

from dotenv import load_dotenv

# Procura o .env a partir da raiz do projeto (onde este pacote esta instalado),
# nao a partir de onde o script que chama foi executado.
load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

if not GROQ_API_KEY:
    raise RuntimeError(
        "GROQ_API_KEY nao encontrada. Copie .env.example para .env e preencha "
        "sua chave (console.groq.com/keys)."
    )
