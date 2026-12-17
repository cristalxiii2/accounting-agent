# AccountingAgent 0.4

Primeiro workflow agentic completo do Desafio do Ciclo 1 — curso **Engenharia
de Agentes em Produção** (I2A2 Brasil, Série IA para Experts).

Um agente que recebe uma operação contábil em texto livre, monta um plano,
executa esse plano com ferramentas (function calling) e entrega um
lançamento contábil correto, em partidas dobradas, validado por código
determinístico — rodando com um LLM (Large Language Model) real.

> **Nota sobre o modelo usado:** o curso usa a OpenAI (`gpt-6-luna`), mas
> este projeto usa a **Groq** (`openai/gpt-oss-120b`), por não haver chave
> da OpenAI disponível.

## Estrutura do projeto

```
accounting-agent/
├── pyproject.toml
├── README.md                 ← este arquivo
├── EVIDENCIAS.md              evidências de execução (Operações A, B e C)
├── .env.example               modelo das variáveis de ambiente (sem segredo)
├── src/accounting_agent/
│   ├── llm/
│   │   └── client.py          conexão com o modelo (ChatGroq)
│   ├── agents/
│   │   ├── planejamento.py    gera o plano (lista ordenada de etapas), antes de agir
│   │   └── execucao.py        o agent loop: executa o plano com as ferramentas
│   ├── tools/
│   │   ├── plano_contas.py    consulta o plano de contas do desafio
│   │   └── lancamentos.py     registra o lançamento, com validação determinística
│   └── skills/                 vazia por enquanto (ciclos futuros do curso)
└── tests/
```

## Como instalar

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

## Como configurar

Copie o modelo de variáveis de ambiente e preencha sua chave da Groq
(console.groq.com/keys):

```bash
cp .env.example .env
```

## Como executar

Rodar o agente completo, com a operação obrigatória do desafio (pagamento
de aluguel, R$ 2.500,00):

```bash
python3 -m accounting_agent.agents.execucao
```

Rodar só o planejamento, isoladamente:

```bash
python3 -m accounting_agent.agents.planejamento
```

Testar as ferramentas, isoladamente:

```bash
python3 -c "from accounting_agent.tools.plano_contas import consultar_plano_de_contas; print(consultar_plano_de_contas('aluguel'))"
```

## O que o agente faz

1. **Recebe** a operação contábil em texto livre.
2. **Planeja** antes de agir: pede ao LLM uma lista ordenada de etapas, registrada no log.
3. **Executa** o plano chamando ferramentas de verdade, por function calling.
4. **Roda em loop**, com critério de encerramento (sucesso, erros repetidos, ou limite de iterações).
5. **Trata falhas** sem travar: erro de ferramenta vira observação para o modelo corrigir.
6. **Entrega o lançamento** em partidas dobradas, com débito, crédito, valor, histórico e justificativa.
7. **Valida com código determinístico**: contas existem no plano, débito = crédito.

Evidências de execução das três operações do desafio (A, obrigatória, e
B/C, opcionais) em [EVIDENCIAS.md](EVIDENCIAS.md). Relatório completo do
desafio, com o roteiro de 7 seções pedido pelo curso, na vault
(`Relatório - Desafio do Ciclo 1 (AccountingAgent 0.4).md`).

## Licença

MIT — ver [LICENSE](LICENSE). Todo o código do curso é de domínio público.
