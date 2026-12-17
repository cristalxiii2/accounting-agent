# AccountingAgent

Projeto do curso **Engenharia de Agentes em Produção** (I2A2 Brasil, turma
piloto). Um agente contábil que evolui a cada ciclo do curso — começa
(Ciclo 1) com uma simples chamada a um LLM e termina (Ciclo 6) rodando em
produção, com API, containerização e aprovação humana.

> **Nota sobre o modelo usado:** o curso usa a OpenAI (`gpt-6-luna`), mas
> este projeto usa a **Groq** (`openai/gpt-oss-120b`), porque não há chave
> da OpenAI disponível. A adaptação está documentada na vault do curso
> (`Ciclo 1 - Fundamentos de Agentes/Manual - Rodando o AccountingAgent com
> Groq (sem Colab).md`).

## Estrutura do projeto

```
accounting-agent/
├── pyproject.toml
├── README.md               ← este arquivo
├── .env.example             modelo das variáveis de ambiente (sem segredo)
├── src/accounting_agent/
│   ├── config.py            lê o .env uma vez, expõe GROQ_API_KEY/GROQ_MODEL
│   ├── llm/                 criação do cliente LLM (ChatGroq)
│   ├── agents/               lógica do agente (agent loop)
│   ├── tools/                 ferramentas que o agente pode chamar
│   └── skills/                capacidades reutilizáveis (ciclo 2+)
├── tests/                    testes automatizados
└── docs/
    └── experimentos.md       os 3 experimentos da Aula 1 (Slide 36)
```

## Como rodar

1. Crie o ambiente virtual e instale as dependências:
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   pip install -e .
   ```
2. Copie `.env.example` para `.env` e preencha sua chave da Groq
   (console.groq.com/keys):
   ```bash
   cp .env.example .env
   ```
3. Rode a primeira chamada ao LLM, dentro da estrutura do projeto:
   ```bash
   python3 -m accounting_agent.llm.client
   ```

## Licença

Código do curso sob licença MIT (todo o material do I2A2 Brasil é domínio
público, conforme a Aula 1).
