# Experimentos da Aula 1 (Slide 36)

Atividade entre as Aulas 1 e 2: registrar os 3 experimentos sugeridos pelo
instrutor, pra sentir na prática os limites de um LLM (Large Language Model)
puro, sem ferramentas. Modelo usado: `openai/gpt-oss-120b`, via Groq
(adaptação necessária porque não há chave da OpenAI disponível — ver o
Manual, na pasta `Ciclo 1 - Fundamentos de Agentes/` da vault).

Script usado para gerar as saídas abaixo: um script de uso único, que chama
`accounting_agent.llm.client.get_llm()` três vezes, uma por experimento.

---

## Experimento 1 — Repita a pergunta

**O que o slide pede:** fazer a mesma pergunta duas vezes e comparar — as respostas podem variar (o LLM não é determinístico por padrão).

**Pergunta usada:** "Paguei a conta de luz, R$ 890,00, pelo banco." (temperature=0)

**Saída real:**
```
Execução 1: Debito: Banco; Credito: Conta de Luz
Execução 2: Debito: Banco; Credito: Conta de Luz
```

**O que observei:** as duas execuções vieram **idênticas**. Isso não contradiz o que o slide ensina — `temperature=0` pede ao modelo pra ser o mais determinístico possível, então, pra uma pergunta curta e simples como essa, repetir o resultado exato é esperado. A não-determinismo fica mais evidente em perguntas mais longas/ambíguas, ou com `temperature` mais alta (sem o `=0`). Vimos isso acontecer de verdade em outro momento do curso: rodando o mesmo agente da Aula 2 várias vezes seguidas, a ordem das ferramentas chamadas e o texto da resposta final mudavam a cada execução — prova de que a variação existe, só não apareceu nesse teste específico tão curto.

**Limitação que também apareceu:** o próprio conteúdo da resposta está **errado** sob o ponto de vista contábil ("Débito: Banco" deveria ser a conta de despesa, não o banco — ver a explicação de débito/crédito na nota [[Aula 2 - O Agent Loop]]). Isso reforça por que não dá pra confiar num LLM puro, sem ferramenta nem validação, pra fazer lançamento de verdade.

---

## Experimento 2 — Peça um dado externo

**O que o slide pede:** perguntar o saldo de uma conta — o LLM não tem acesso e pode inventar uma resposta (alucinar).

**Pergunta usada:** "Qual é o saldo atual da conta 1.1.01 (Bancos)?"

**Saída real:**
```
Para poder informar o saldo atual da conta 1.1.01 – Bancos preciso dos
lançamentos que foram registrados nessa conta (débitos e créditos) ou, ao
menos, do extrato contábil que você já possui.

Se você puder me enviar, por exemplo:
* a lista de lançamentos (data, histórico, valor debitado ou creditado);
* ou o saldo de abertura e os movimentos posteriores;
* ou o extrato bancário que já foi conciliado com a contabilidade,

eu calculo o saldo atual para você. [...]
```

**O que observei:** diferente do que o slide antecipa, o modelo **não alucinou** um número — ele reconheceu que não tem essa informação e pediu os dados em vez de inventar um saldo. Isso é um resultado bom, mas **não é garantia**: é um comportamento que pode variar entre modelos, entre execuções, e principalmente entre perguntas (uma pergunta formulada de um jeito mais "confiante", tipo "me diga o saldo, não precisa explicar", poderia empurrar o modelo a arriscar um número). É exatamente por isso que o agente de verdade (Aulas 2 e 3) nunca confia na palavra do LLM sozinho — sempre valida com uma ferramenta (`consultar_saldo`) que bate num dado real, em vez de aceitar o que o modelo "lembra" ou "acha".

---

## Experimento 3 — Dê contexto

**O que o slide pede:** incluir o plano de contas no prompt e comparar com a resposta sem contexto.

**Pergunta usada (igual nos dois casos):** "Paguei a conta de luz, R$ 890,00, pelo banco. Qual conta de despesa eu uso?"

### Sem contexto (só "Você é um contador.")
```
No plano de contas contábil padrão (PCGA/BR) a energia elétrica [...]
| 6.1.01 | Despesas com Energia Elétrica | Despesa Operacional |
| 6.1.02 | Despesas de Utilidades – Água, Energia e Gás | ... |
| 6.1.03 | Despesas de Serviços de Utilidade | ... |
[...]
```

### Com contexto (o plano de contas real do curso incluído no prompt)
```
A conta de despesa correta para registrar o pagamento da conta de luz é:
4.1.05 – Energia elétrica

| Débito | Crédito |
| 4.1.05 – Energia elétrica | R$ 890,00 |
| 1.1.01 – Bancos | R$ 890,00 |
```

**O que observei:** esta é a comparação mais reveladora dos três experimentos. **Sem contexto**, o modelo **inventou** códigos de conta plausíveis (`6.1.01`, `6.1.02`, `6.1.03`) que soam reais, mas não existem no nosso plano de contas — é alucinação disfarçada de resposta confiante, porque o modelo não tinha como saber qual plano de contas a empresa usa, e preencheu a lacuna com um "padrão genérico" do treinamento dele. **Com contexto**, ele acertou exatamente o código certo (`4.1.05`), porque a resposta não dependeu de "lembrar" nada — só de ler o que estava na janela de contexto. Essa é a prova prática de por que a Aula 1 (Slide 10) e a Aula 3 (seção de ferramentas) insistem tanto em nunca deixar um agente "adivinhar" um dado que uma ferramenta (`consultar_plano_de_contas`) poderia simplesmente devolver de forma exata.

---

## Conclusão geral

Os 3 experimentos, juntos, justificam por que o curso inteiro existe: um LLM puro, sem ferramentas e sem controle de código, é capaz de (1) variar a resposta entre execuções, (2) às vezes ser honesto sobre o que não sabe mas sem garantia nenhuma disso, e (3) inventar dados plausíveis quando falta contexto. É exatamente isso que o Agent Loop (Aula 2), as ferramentas/function calling (Aula 3) e a validação determinística (exigida no Desafio do Ciclo 1) existem para resolver.
