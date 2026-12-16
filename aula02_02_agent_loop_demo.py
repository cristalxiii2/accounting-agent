"""
# Aula 2 - O Agent Loop: demonstração
(texto original da célula 0 do notebook, markdown)

Um agente contábil mínimo (AccountingAgent 0.2) com estado, ferramentas
simples em Python e critérios de encerramento. Chamada de função formal
(function calling) é o tema da Aula 3; aqui o modelo devolve um objeto
`Decisao` e o código executa.

Aviso (do notebook original): "Este notebook foi preparado para a Aula 2
do curso Engenharia de Agentes em Produção (I2A2 Brasil). A lógica do loop
foi testada offline, com um modelo simulado. As células que chamam o
gpt-6-luna não foram executadas contra a API real durante a preparação:
rode-as uma vez antes da aula."

--------------------------------------------------------------------------
ADAPTAÇÃO PARA GROQ (o que eu mudei em relação ao notebook original)
--------------------------------------------------------------------------
O notebook original roda só no Google Colab, usando `google.colab.userdata`
para ler a chave `OPENAI_API_KEY` e `langchain_openai.ChatOpenAI` com o
modelo `gpt-6-luna` (da OpenAI). Como você não tem chave da OpenAI, só da
Groq, a ÚNICA parte que mudou de verdade é a seção "1. Preparação" logo
abaixo: em vez de ChatOpenAI + userdata.get(...), usamos ChatGroq lendo a
chave de um arquivo `.env` local (explicado linha a linha mais abaixo).
Todo o resto do arquivo (Decisao, Estado, ferramentas, prompt, loop,
critérios de parada, cenários roteirizados) é o MESMO código do notebook,
só colado em ordem, célula por célula, dentro deste arquivo .py — porque
um notebook, por baixo, é só uma sequência de blocos de código executados
de cima para baixo. Rodando este .py com `python3 arquivo.py`, o resultado
é o mesmo de rodar o notebook inteiro, célula após célula.
"""

# Bibliotecas da linguagem Python (vêm prontas, não precisa instalar nada extra):
import os              # ler variáveis de ambiente (ex: a chave de API guardada no .env)
import unicodedata     # tratar acentos em texto (usado em _normalizar, mais abaixo)
from dataclasses import dataclass, field   # @dataclass: forma rápida de criar uma "classe de dados"
from typing import Literal, Optional       # Literal/Optional: anotações de tipo (ver explicação na classe Decisao)

# Bibliotecas que foram instaladas via pip (python-dotenv, pydantic):
from dotenv import load_dotenv   # lê um arquivo .env e "carrega" as variáveis dele no programa
from pydantic import BaseModel   # BaseModel: base para criar classes que se auto-validam (ver classe Decisao)


# ==========================================================================
# ## 1. Preparação
# (texto original da célula 1 do notebook, markdown)
#
# "1. No Colab, abra o ícone da chave (Segredos), crie o segredo
#  OPENAI_API_KEY e ative o acesso para este notebook.
#  2. Execute a célula abaixo. Se o segredo não existir, userdata.get gera
#  um erro."
#
# ---- Versão adaptada para rodar localmente, com Groq, em vez do Colab ----
# Célula 2 original (OpenAI/Colab), só para referência/comparação:
#
#   !pip install -q langchain langchain-openai
#   from google.colab import userdata
#   from langchain_openai import ChatOpenAI
#   api_key = userdata.get("OPENAI_API_KEY")
#   llm = ChatOpenAI(model="gpt-6-luna", api_key=api_key, reasoning_effort="none")
#
# Versão que realmente roda no seu Kali, com Groq:
# ==========================================================================

# load_dotenv() procura um arquivo chamado ".env" na pasta onde o script está
# rodando, abre esse arquivo e copia cada linha "CHAVE=valor" dele para dentro
# das variáveis de ambiente do processo Python atual (como se você tivesse
# digitado `export CHAVE=valor` no terminal antes de rodar o script).
# É o substituto local do `userdata.get(...)` do Colab.
load_dotenv()

# os.getenv("GROQ_API_KEY") lê a variável de ambiente GROQ_API_KEY (que acabou
# de ser carregada do .env) e devolve o valor dela como texto — ou None, se
# essa variável não existir.
api_key = os.getenv("GROQ_API_KEY")

# Se a chave não existir (api_key é None, que em Python é "falsy", ou seja,
# conta como falso num `if not ...`), paramos o programa imediatamente com
# uma mensagem de erro clara, em vez de deixar o erro acontecer mais na
# frente (quando o LangChain tentasse usar uma chave vazia) de um jeito
# confuso. `raise RuntimeError(...)` lança uma exceção, que interrompe a
# execução do script e imprime a mensagem no terminal.
if not api_key:
    raise RuntimeError(
        "GROQ_API_KEY não encontrada. Copie .env.example para .env e preencha "
        "sua chave (console.groq.com/keys)."
    )

# os.getenv("GROQ_MODEL", "openai/gpt-oss-120b") lê a variável GROQ_MODEL do
# .env; se ela não existir, usa "openai/gpt-oss-120b" como valor padrão
# (esse é o segundo argumento de getenv: o "valor se não encontrar nada").
modelo = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")

# ChatGroq é a classe do pacote langchain-groq equivalente ao ChatOpenAI do
# notebook original — ela sabe "conversar" com a API da Groq em vez da OpenAI.
# Importamos ela só aqui (no meio do arquivo, não lá no topo com as outras
# bibliotecas) para que, se faltar instalar o pacote, o erro apareça só
# depois da checagem da chave acima — assim você sempre vê primeiro o erro
# mais claro ("sua chave não está configurada"), em vez de um erro técnico
# de "módulo não encontrado".
from langchain_groq import ChatGroq  # noqa: E402  (comentário que avisa ferramentas de lint para não reclamar do import "fora do lugar")

# Aqui criamos o objeto "llm" (Large Language Model) que representa o
# modelo de IA (Inteligência Artificial) que vamos conversar durante todo o
# resto do script. `temperature=0` pede ao modelo para ser o mais
# "determinístico" possível (menos variação criativa entre execuções iguais)
# — no notebook original, o equivalente era `reasoning_effort="none"`,
# um parâmetro específico do gpt-6-luna que a Groq não usa.
llm = ChatGroq(model=modelo, api_key=api_key, temperature=0)


# ==========================================================================
# ## 2. Decisão, plano de contas e ferramentas
# (texto original da célula 4 do notebook, markdown)
#
# "O modelo propõe uma Decisao; o código executa. O plano de contas é
#  fictício e serve só para esta aula."
# ==========================================================================

# PLANO_DE_CONTAS é um dicionário Python comum: a chave é o código da conta
# contábil (texto) e o valor é o nome da conta (texto). É "fictício" porque
# foi inventado só para a aula, não é um plano de contas contábil real.
#
# O que são esses números (ex: "4.1.05")? É um código hierárquico, tipo
# pasta/subpasta: primeiro dígito = GRUPO contábil (1 = Ativo, o que a
# empresa POSSUI, como dinheiro em banco/caixa; 2 = Passivo, o que ela
# DEVE; 3 = Receita, o que ela GANHA; 4 = Despesa, o que ela GASTA — aqui
# só usamos os grupos 1 e 4, pra simplificar). Segundo dígito = subgrupo
# (uma subcategoria dentro do grupo). Terceiro número = só um identificador
# sequencial daquela conta específica, sem significado especial.
#
# Por que cada lançamento usa DUAS contas (debito e credito)? É o princípio
# das "partidas dobradas": toda movimentação financeira mexe em duas contas
# ao mesmo tempo. Ex: "paguei a conta de luz pelo banco" -> débito em
# 4.1.05 (Energia elétrica: a despesa aumenta) e crédito em 1.1.01 (Bancos:
# o saldo diminui). Regra simples: débito é pra onde o valor "vai"/aumenta,
# crédito é de onde o valor "sai"/diminui — por isso o requisito do desafio
# 1 pede para validar que o total de débitos sempre bate com o de créditos.
PLANO_DE_CONTAS = {
    "1.1.01": "Bancos",
    "1.1.02": "Caixa",
    "4.1.01": "Material de escritório",
    "4.1.05": "Energia elétrica",
    "4.1.07": "Telefone e internet",
    "4.1.09": "Aluguel",
}

# Só um número guardado numa variável com nome maiúsculo (convenção Python
# para "isto é uma constante, não deveria mudar durante a execução"). É o
# valor-limite: lançamentos acima disso pausam o agente para aprovação humana.
LIMITE_APROVACAO = 10_000.0  # acima disso, o loop pausa e pede aprovação humana (o _ é só separador visual de milhar, "10_000.0" == 10000.0)


# Uma "classe de exceção" nova, criada herdando de Exception (a classe-base
# de todo erro em Python). Criar sua própria classe de erro permite, mais
# na frente, usar `except ErroFerramenta` para capturar SÓ os erros
# "esperados" das suas ferramentas, sem acidentalmente engolir outros tipos
# de erro de programação (bugs de verdade) que você quer que apareçam.
class ErroFerramenta(Exception):
    """Falha previsível de uma ferramenta."""


def _normalizar(texto):
    # unicodedata.normalize("NFKD", texto) separa letras acentuadas em
    # "letra base" + "acento" como dois caracteres distintos (ex: "é" vira
    # "e" + acento agudo separado). .encode("ascii", "ignore") converte
    # para bytes ASCII, DESCARTANDO qualquer caractere que não seja ASCII
    # puro — ou seja, os acentos somem, sobrando só "e". .decode() volta
    # de bytes para texto normal.
    sem_acento = unicodedata.normalize("NFKD", texto).encode("ascii", "ignore").decode()
    # .lower() põe tudo em minúsculas; .strip() remove espaços em branco
    # do início/fim. Isso faz "Energia Elétrica " e "energia eletrica"
    # virarem exatamente a mesma string, para comparação.
    return sem_acento.lower().strip()


# BaseModel (do pydantic) é parecido com uma classe comum do Python, mas
# com um superpoder: ela VALIDA automaticamente os tipos dos campos sempre
# que um objeto é criado ou recebido de fora (como a resposta de um LLM).
# Decisao é o "formato" (schema) que o modelo de linguagem é instruído a
# preencher a cada volta do loop — é basicamente o JSON (JavaScript Object
# Notation) estruturado que pedimos para o LLM devolver.
class Decisao(BaseModel):
    """O que o modelo propõe a cada volta."""

    # pensamento: str -> um campo de texto OBRIGATÓRIO (sem valor padrão).
    # É aqui que o modelo "pensa em voz alta" antes de agir (o "Thought"
    # do padrão ReAct, visto na Aula 2).
    pensamento: str

    # acao: Literal[...] -> este campo só pode valer, EXATAMENTE, uma das
    # 3 strings listadas. Se o modelo tentar devolver qualquer outra coisa
    # aqui, o pydantic recusa (dá erro de validação) — é uma trava de
    # segurança contra o LLM "inventar" uma ação que não existe.
    acao: Literal["consultar_plano_de_contas", "registrar_lancamento", "finalizar"]

    # Optional[str] = None -> campo de texto OPCIONAL: se o modelo não
    # mandar esse campo, ele simplesmente fica valendo None (vazio), em vez
    # de dar erro. Cada ação usa um subconjunto diferente destes campos
    # (ex: "consultar_plano_de_contas" só precisa de `termo`; já
    # "registrar_lancamento" precisa de debito/credito/valor/historico).
    termo: Optional[str] = None
    debito: Optional[str] = None
    credito: Optional[str] = None
    valor: Optional[float] = None       # Optional[float]: número com casas decimais, opcional
    historico: Optional[str] = None
    resposta_final: Optional[str] = None


# ==========================================================================
# ## 3. Estado
# (texto original da célula 6 do notebook, markdown)
#
# "O estado guarda o que o código precisa lembrar: objetivo, passos,
#  iteração, status e motivo da parada. O modelo não guarda nada entre as
#  chamadas."
# ==========================================================================

# @dataclass é um "decorador" (uma linha que modifica a classe logo abaixo
# dela): ele gera automaticamente, de graça, um construtor (__init__) que
# recebe um valor para cada campo listado — sem o @dataclass, teríamos que
# escrever esse __init__ manualmente, campo por campo.
@dataclass
class Estado:
    objetivo: str  # campo obrigatório, sem valor padrão: precisa ser informado ao criar o Estado

    # field(default_factory=list) é a forma CORRETA, em dataclasses, de dar
    # um valor inicial "mutável" (como uma lista) a um campo. Se você
    # escrevesse simplesmente `passos: list = []`, TODAS as instâncias de
    # Estado acabariam compartilhando a MESMA lista por baixo dos panos —
    # um bug clássico do Python. default_factory=list diz "toda vez que
    # criar um Estado novo, rode a função list() de novo, criando uma lista
    # vazia NOVA e separada para cada um".
    passos: list = field(default_factory=list)  # lista de tuplas (decisao, resultado), uma por volta do loop

    iteracao: int = 0                    # contador de quantas voltas já se passaram, começa em 0
    status: str = "em_andamento"         # estado atual: em_andamento, concluido, interrompido ou pausado
    motivo_parada: Optional[str] = None  # por que o loop parou (preenchido só quando o status muda)
    erros_seguidos: int = 0              # contador de quantos erros seguidos (sem sucesso no meio) já aconteceram
    lancamento: Optional[dict] = None    # o lançamento contábil final, uma vez registrado (fica None até lá)

    def registrar(self, decisao, resultado, erro=False):
        # Sempre que uma volta termina, aumentamos o contador de iteração em 1...
        self.iteracao += 1
        # ...guardamos o par (o que o modelo decidiu, o que de fato aconteceu)
        # no final da lista de passos, como uma tupla...
        self.passos.append((decisao, resultado))
        # ...e atualizamos o contador de erros seguidos: se este passo foi um
        # erro, soma 1 ao contador anterior; se não foi (erro=False, o valor
        # padrão), o contador VOLTA A ZERO — ou seja, só contam erros
        # CONSECUTIVOS, um sucesso no meio "reseta" a contagem.
        self.erros_seguidos = self.erros_seguidos + 1 if erro else 0

    def repetiu_acao(self):
        """True se as duas últimas decisões foram iguais (sem contar o pensamento)."""
        # Se ainda não tivermos pelo menos 2 passos registrados, não dá
        # nem para comparar "a última com a penúltima" — devolve False.
        if len(self.passos) < 2:
            return False
        # self.passos[-1] pega o ÚLTIMO item da lista; self.passos[-2] pega
        # o PENÚLTIMO. Cada item é uma tupla (decisao, resultado); [0] pega
        # só a parte "decisao" de cada tupla, ignorando o resultado.
        a, b = self.passos[-1][0], self.passos[-2][0]
        # Se alguma das duas decisões for None (aconteceu quando o modelo
        # devolveu uma saída inválida, sem decisão nenhuma), não tem como
        # comparar — devolve False, para não confundir "saída inválida"
        # com "repetiu a mesma ação de propósito".
        if a is None or b is None:
            return False
        # .model_dump(...) (método do pydantic) transforma o objeto Decisao
        # num dicionário Python comum, para podermos comparar campo a campo.
        # exclude={"pensamento"} tira o campo "pensamento" dessa comparação
        # de propósito: o MODELO pode escrever um pensamento um pouco
        # diferente a cada vez (é texto livre), mesmo repetindo a MESMA
        # ação/parâmetros — então comparamos só o que realmente importa:
        # a ação e os parâmetros dela foram idênticos nas duas últimas voltas?
        return a.model_dump(exclude={"pensamento"}) == b.model_dump(exclude={"pensamento"})

    def encerrar(self, status, motivo):
        # Muda o status do Estado (ex: para "concluido" ou "interrompido")
        # e grava o motivo — depois disso, o `while` do loop principal
        # (mais abaixo) vai parar de rodar, porque ele só continua
        # enquanto status == "em_andamento".
        self.status = status
        self.motivo_parada = motivo


# ---- As duas ferramentas de verdade do agente (sem markdown cell própria
#      no notebook — seguem direto depois da classe Estado) -------------

def consultar_plano_de_contas(termo):
    # Normaliza o termo de busca (tira acento, deixa minúsculo) para a
    # busca não falhar por causa de maiúscula/acento diferente.
    termo_n = _normalizar(termo)
    # Isto é uma "list comprehension": uma forma compacta de escrever um
    # `for` que constrói uma lista nova. Lida assim, da direita pra
    # esquerda: "para cada (código c, nome n) no PLANO_DE_CONTAS, SE o
    # termo normalizado não for vazio E estiver contido dentro do nome da
    # conta normalizado, monte o texto f'{c} - {n}' e guarde na lista".
    # c e n vêm de PLANO_DE_CONTAS.items(), que devolve pares (chave, valor)
    # do dicionário.
    achados = [
        f"{c} - {n}" for c, n in PLANO_DE_CONTAS.items() if termo_n and termo_n in _normalizar(n)
    ]
    # Se a lista "achados" ficou vazia (nenhuma conta bateu com o termo),
    # é um erro PREVISÍVEL da ferramenta — lançamos ErroFerramenta, que o
    # loop principal sabe tratar sem travar o programa.
    if not achados:
        raise ErroFerramenta(f"nenhuma conta encontrada para '{termo}'")
    # "; ".join(achados) junta todos os itens da lista numa única string de
    # texto, separados por "; " — ex: ["4.1.05 - Energia", "1.1.01 - Bancos"]
    # vira "4.1.05 - Energia; 1.1.01 - Bancos".
    return "; ".join(achados)


def registrar_lancamento(estado, d):
    # d é o objeto Decisao que o modelo propôs. Este `for` percorre as duas
    # contas informadas (débito e crédito) e, para cada uma, checa se o
    # código existe de verdade dentro do PLANO_DE_CONTAS — `in` num
    # dicionário checa se aquele valor é uma das CHAVES dele.
    for conta in (d.debito, d.credito):
        if conta not in PLANO_DE_CONTAS:
            raise ErroFerramenta(f"conta inexistente: {conta}")
    # `not d.valor` é True tanto se d.valor for None quanto se for 0 (os
    # dois contam como "falsy" em Python) — então esta linha recusa tanto
    # "sem valor" quanto "valor zero ou negativo" de uma vez só.
    if not d.valor or d.valor <= 0:
        raise ErroFerramenta("o valor deve ser maior que zero")
    # Só chegamos aqui se passou nas duas validações acima. Agora SIM
    # gravamos o lançamento dentro do estado, como um dicionário comum —
    # é esse campo (`estado.lancamento`) que o requisito "só finalize
    # depois de registrar" (visto no PROMPT_BASE) vai checar mais na frente.
    estado.lancamento = {
        "debito": d.debito,
        "credito": d.credito,
        "valor": d.valor,
        "historico": d.historico,
    }
    return "lançamento registrado"


def executar(decisao, estado):
    """Agir: o código executa o que o modelo propôs."""
    # Esta função é o "roteador": olha qual ação o modelo escolheu e chama
    # a função Python correspondente. Repare que o MODELO nunca executa
    # nada sozinho — ele só devolve o NOME da ação (texto), e é este `if`
    # aqui, em código comum, quem decide o que realmente vai rodar.
    if decisao.acao == "consultar_plano_de_contas":
        # `decisao.termo or ""`: se termo for None (o modelo esqueceu de
        # informar), usa uma string vazia "" no lugar, para não quebrar a
        # função consultar_plano_de_contas (que espera sempre um texto).
        return consultar_plano_de_contas(decisao.termo or "")
    if decisao.acao == "registrar_lancamento":
        return registrar_lancamento(estado, decisao)
    if decisao.acao == "finalizar":
        # Esta é a trava de segurança mais importante do agente inteiro:
        # o modelo PODE dizer "finalizar" a qualquer momento, mas só
        # aceitamos de verdade se já existir um lançamento gravado no
        # estado. `not estado.lancamento` é True se lancamento ainda for
        # None (nenhum lançamento feito ainda).
        if not estado.lancamento:
            raise ErroFerramenta("finalizar recusado: nenhum lançamento foi registrado")
        # Só chega aqui se JÁ existe lançamento — aí sim aceitamos o fim,
        # mudando o status do estado para "concluido".
        estado.encerrar("concluido", "concluido")
        # `decisao.resposta_final or "concluído"`: usa o texto que o modelo
        # mandou em resposta_final, ou a palavra "concluído" como padrão,
        # se por algum motivo ele não tiver mandado nada ali.
        return decisao.resposta_final or "concluído"
    # Se a ação não bater com nenhum dos 3 "if" acima (o que, na prática,
    # o Literal da classe Decisao já deveria ter impedido), lançamos um
    # erro — é uma rede de segurança extra, para nunca "passar batido".
    raise ErroFerramenta(f"ação desconhecida: {decisao.acao}")


# ==========================================================================
# ## 4. Prompt base e contexto
# (texto original da célula 9 do notebook, markdown)
#
# "montar_mensagens projeta o estado nas mensagens que o modelo enxerga a
#  cada volta."
# ==========================================================================

# Uma string de texto comum do Python, só que com """ (aspas triplas), que
# permite escrever várias linhas sem precisar de \n — é o PROMPT de sistema,
# reenviado em TODAS as chamadas ao modelo, do início ao fim do loop. É ele
# que define quem o agente "é" e o que ele pode/deve fazer.
PROMPT_BASE = """### PAPEL
Você é o AccountingAgent, assistente contábil.
### OBJETIVO
Lançar uma operação por vez, em partidas dobradas (um débito e um crédito).
### AÇÕES
- consultar_plano_de_contas: informe 'termo' para buscar contas pelo nome.
- registrar_lancamento: informe 'debito' e 'credito' (códigos das contas), 'valor' e 'historico'.
- finalizar: informe 'resposta_final'.
### REGRAS
1. Consulte o plano de contas antes de lançar e use os códigos que ele devolver.
2. Dê uma ação por vez e explique o raciocínio em 'pensamento'.
3. Só finalize depois de registrar o lançamento.
4. Responda só no formato pedido."""


def montar_mensagens(estado):
    """O contexto é uma projeção do estado: o código decide o que o modelo vê."""
    # `msgs` começa como uma lista com 2 mensagens: a instrução de sistema
    # (PROMPT_BASE, que não muda nunca) e uma mensagem "humana" dizendo
    # qual é o objetivo desta tarefa específica. Cada mensagem é uma tupla
    # (quem está "falando", o texto) — esse é o formato que o LangChain
    # espera para montar uma conversa.
    msgs = [("system", PROMPT_BASE), ("human", f"Objetivo: {estado.objetivo}")]
    # Este `for` percorre TODO o histórico de passos já dados (cada item é
    # a tupla (decisao, resultado) que o método Estado.registrar foi
    # guardando) e reconstrói a "conversa" inteira, volta por volta, para
    # o modelo poder "lembrar" o que já aconteceu antes (lembre-se: o LLM
    # não guarda nada sozinho — é isto aqui que faz o papel de memória).
    for decisao, resultado in estado.passos:
        if decisao is not None:
            # Se nesta volta o modelo tinha proposto uma decisão válida,
            # devolvemos essa decisão como se fosse uma mensagem "do
            # assistente" (papel "ai"). model_dump_json(exclude_none=True)
            # transforma o objeto Decisao de volta em texto JSON, omitindo
            # os campos que ficaram None (para não poluir o contexto com
            # "termo": null, "debito": null etc. desnecessariamente).
            msgs.append(("ai", decisao.model_dump_json(exclude_none=True)))
        # Independente de ter havido decisão válida ou não, sempre
        # adicionamos uma mensagem "humana" com a Observação daquela volta
        # (o resultado real da ferramenta, ou o texto de erro) — é essa
        # observação que fecha o ciclo Pensamento → Ação → Observação do
        # padrão ReAct, visto na Aula 2.
        msgs.append(("human", f"Observação: {resultado}"))
    return msgs


# ==========================================================================
# ## 5. Critérios de encerramento e o loop
# (texto original da célula 11 do notebook, markdown)
#
# "Quem decide parar é o código: limite de iterações, repetição da mesma
#  ação, erros seguidos, aprovação humana e a regra de que finalizar só
#  vale com um lançamento registrado."
# ==========================================================================

def verificar_parada(estado, max_iteracoes=6, max_erros=2):
    """Critérios de encerramento. Devolve o motivo da parada ou None para continuar."""
    # A ORDEM destes "if" importa: o primeiro que for verdadeiro "vence" e
    # devolve o motivo correspondente, sem checar os de baixo.
    if estado.iteracao >= max_iteracoes:
        return "limite_de_iteracoes"      # já rodou voltas demais: trava contra loop infinito
    if estado.repetiu_acao():
        return "sem_progresso"            # repetiu a mesma ação/parâmetros duas vezes seguidas: está "preso"
    if estado.erros_seguidos >= max_erros:
        return "erros_repetidos"          # errou demais vezes seguidas: algo está sistematicamente errado
    # Se nenhuma das 3 condições acima for verdadeira, devolvemos None —
    # e None, para o código que chama esta função, significa "pode
    # continuar rodando, ainda não há motivo pra parar".
    return None


def executar_agente(objetivo, decisor, max_iteracoes=6, max_erros=2, verbose=True):
    # Cria um Estado novo para esta tarefa, começando do zero (iteracao=0,
    # status="em_andamento", etc. — os valores padrão definidos na classe).
    estado = Estado(objetivo)
    voltas = 0  # trava de segurança, independente do estado
    # O `while` só continua enquanto o status do estado for "em_andamento"
    # — assim que algum `estado.encerrar(...)` mudar o status (seja para
    # "concluido", "interrompido" ou "pausado"), este laço para sozinho.
    while estado.status == "em_andamento":
        voltas += 1
        # Esta é uma SEGUNDA trava de segurança, além de max_iteracoes: um
        # contador de voltas comum (variável Python, fora do Estado) que
        # nunca deveria passar de 50 se tudo estiver funcionando direito.
        # Se passar, é sinal de BUG no código (não no modelo) — por isso
        # lança um erro de verdade (RuntimeError), em vez de só registrar
        # mais um "motivo de parada".
        if voltas > 50:
            raise RuntimeError("Mais de 50 voltas: o estado não está avançando.")

        # --- 1. Raciocinar: o modelo (ou o decisor roteirizado) propõe uma ação ---
        try:
            # `decisor` é um parâmetro da função: pode ser `decidir_com_llm`
            # (chama o modelo de verdade) ou um `roteiro(...)` (decisor
            # falso, usado nos testes lá embaixo). Chamamos ele passando o
            # estado atual, e ele devolve um objeto Decisao.
            decisao = decisor(estado)
        except Exception as e:
            # Se a chamada ao decisor falhar de qualquer jeito (ex: o
            # modelo devolveu algo que não bate com o schema da classe
            # Decisao), NÃO deixamos o programa travar: registramos esse
            # problema como um "erro" dentro do estado (erro=True, o que
            # vai contar para erros_seguidos) e seguimos com decisao=None.
            estado.registrar(None, f"ERRO: saída inválida do modelo ({type(e).__name__})", erro=True)
            decisao = None

        if decisao is not None:
            # Antes de executar de verdade, checamos uma regra de negócio
            # extra: se a ação for "registrar_lancamento" e o valor for
            # maior que o LIMITE_APROVACAO, NÃO executamos a ferramenta —
            # em vez disso, pausamos o agente, esperando uma aprovação
            # humana (que, nesta demonstração, nunca chega: o status fica
            # travado em "pausado" mesmo). `decisao.valor or 0`: se por
            # algum motivo valor for None, trata como 0 para a comparação
            # não quebrar.
            if decisao.acao == "registrar_lancamento" and (decisao.valor or 0) > LIMITE_APROVACAO:
                estado.registrar(decisao, "PAUSA: valor acima do limite, aguardando aprovação humana")
                estado.encerrar("pausado", "aguardando_aprovacao")
            else:
                # --- 2. Agir: o código executa. 3. Observar: o resultado (ou erro) volta ao estado ---
                try:
                    # Esta linha faz DUAS coisas na mesma expressão, separadas
                    # por vírgula: chama `executar(decisao, estado)` (que RODA
                    # a ferramenta de verdade) e, se não der erro, guarda o
                    # resultado dela em `resultado` e marca `erro = False`.
                    resultado, erro = executar(decisao, estado), False
                except ErroFerramenta as e:
                    # Se executar(...) lançou um ErroFerramenta (erro
                    # PREVISÍVEL, como "conta inexistente"), capturamos
                    # aqui: o "resultado" vira o texto do erro, e
                    # `erro = True`, para contar certinho em erros_seguidos.
                    resultado, erro = f"ERRO: {e}", True
                # De qualquer forma (deu certo ou deu ErroFerramenta),
                # registramos o que aconteceu nesta volta no estado.
                estado.registrar(decisao, resultado, erro)

        # Se verbose=True (o padrão) e já existe pelo menos um passo
        # registrado, imprimimos uma linha de log amigável no terminal,
        # mostrando a ação tomada e o resultado — isso é a "evidência de
        # execução" que o desafio pede para anexar ao relatório.
        if verbose and estado.passos:
            d, r = estado.passos[-1]   # pega o último passo registrado (decisao, resultado)
            # `d.acao if d else 'saída inválida'`: se d não for None, mostra
            # o nome da ação; se for None (aconteceu um erro de formato),
            # mostra o texto "saída inválida" no lugar.
            print(f"Volta {estado.iteracao}: {d.acao if d else 'saída inválida'} -> {r}")

        # --- 4. Encerrar? ---
        # Só checamos os critérios de parada se o status AINDA for
        # "em_andamento" — se já mudamos para "pausado" lá em cima (valor
        # acima do limite), não precisa checar de novo.
        if estado.status == "em_andamento":
            motivo = verificar_parada(estado, max_iteracoes, max_erros)
            if motivo:
                # Se verificar_parada devolveu qualquer coisa diferente de
                # None, encerramos o loop com status "interrompido" e aquele
                # motivo específico (limite_de_iteracoes, sem_progresso ou
                # erros_repetidos).
                estado.encerrar("interrompido", motivo)

    # Quando o `while` termina (porque o status deixou de ser
    # "em_andamento"), imprimimos um resumo final e devolvemos o objeto
    # Estado inteiro, para quem chamou a função poder inspecionar tudo.
    if verbose:
        print(f"Status: {estado.status} | motivo: {estado.motivo_parada} | lançamento: {estado.lancamento}")
    return estado


# ==========================================================================
# ## 6. Rodando com o modelo real (Groq)
# (no notebook original: "## 6. Rodando com o gpt-6-luna", célula 14,
#  markdown: "A saída do modelo pode variar entre execuções. Leia o rastro
#  volta a volta.")
# ==========================================================================

# `llm.with_structured_output(Decisao, ...)` pega o objeto `llm` (o ChatGroq
# configurado lá em cima) e devolve uma VERSÃO dele que, em vez de devolver
# texto livre, é instruída a devolver um objeto Python já validado no
# formato da classe Decisao. Guardamos essa versão "especializada" na
# variável decisor_llm.
#
# O parâmetro `method="json_schema"` foi uma correção que precisei fazer:
# por padrão (method="function_calling"), o LangChain pede pro modelo
# devolver a resposta como uma "chamada de ferramenta" formal — mas o
# openai/gpt-oss-120b, de vez em quando, decide escrever o JSON certinho
# como texto normal em vez de empacotar numa chamada de função, e aí a
# Groq recusava a resposta com um erro BadRequestError ("Tool choice is
# required, but model did not call a tool"), mesmo o JSON gerado estando
# perfeito. Usando method="json_schema", o formato da resposta é imposto
# de um jeito diferente (restringindo diretamente o texto gerado pelo
# modelo ao formato pedido), sem depender desse mecanismo de "chamada de
# ferramenta" — testei 15 vezes seguidas e não deu erro nenhuma vez.
decisor_llm = llm.with_structured_output(Decisao, method="json_schema")


def decidir_com_llm(estado):
    # Esta função é o "decisor de verdade": monta as mensagens a partir do
    # estado atual (usando montar_mensagens, lá de cima) e manda elas para
    # o decisor_llm, que devolve diretamente um objeto Decisao pronto.
    # `.invoke(...)` é o método do LangChain para "rodar agora e esperar a
    # resposta" (existe também `.stream(...)`, que devolveria a resposta
    # token a token, mas não é usado aqui).
    return decisor_llm.invoke(montar_mensagens(estado))


# ==========================================================================
# ## 7. Provocando cada critério de parada
# (texto original da célula 16 do notebook, markdown)
#
# "O modelo real não erra de propósito. Para ver cada motivo de parada de
#  forma reprodutível, usamos um decisor roteirizado, que não chama a API."
# ==========================================================================

def D(acao, **kw):
    # Função auxiliar, só para economizar digitação nos testes abaixo:
    # `**kw` recebe QUALQUER quantidade de argumentos nomeados extras (ex:
    # termo="energia", ou debito=... credito=... valor=...) e repassa eles
    # direto para o construtor de Decisao, já preenchendo "pensamento" com
    # um texto fixo (já que, nos testes, não importa o que está "pensando",
    # só a ação e os parâmetros escolhidos).
    return Decisao(pensamento="(decisão roteirizada)", acao=acao, **kw)


def roteiro(decisoes):
    """Decisor falso: devolve as decisões em ordem e repete a última. Não chama a API."""
    # list(decisoes) faz uma CÓPIA da lista recebida, para não
    # bagunçar/esvaziar a lista original quando formos removendo itens
    # dela logo abaixo (com fila.pop(0)).
    fila = list(decisoes)

    # Esta é uma FUNÇÃO DENTRO DE OUTRA FUNÇÃO (closure, em termos
    # técnicos): `decisor` "lembra" da variável `fila` do escopo de fora,
    # mesmo depois que `roteiro(...)` já tiver terminado de rodar. É assim
    # que cada chamada a `roteiro([...])` cria um decisor independente, com
    # sua própria fila de decisões.
    def decisor(estado):
        # Enquanto sobrar mais de 1 item na fila, tira (e devolve) o
        # PRIMEIRO item dela (fila.pop(0) remove e devolve o item do
        # índice 0). Quando sobrar só 1 item, para de "consumir" a fila e
        # passa a devolver sempre esse último item, repetidamente — é
        # assim que o cenário "sem_progresso" consegue forçar uma repetição
        # da mesma ação para sempre, até o loop detectar e parar.
        return fila.pop(0) if len(fila) > 1 else fila[0]

    return decisor


# Um dicionário comum, usado como "atalho" para não repetir os mesmos 4
# parâmetros em vários lugares abaixo.
lancar = dict(debito="4.1.05", credito="1.1.01", valor=890.0, historico="Conta de luz")

# CENARIOS é um dicionário onde cada chave é o NOME do cenário de teste, e
# o valor é uma tupla (lista_de_decisoes_roteirizadas, motivo_esperado).
# Cada cenário força, de propósito, um dos critérios de encerramento vistos
# na Aula 2 (Slide 35), de forma 100% repetível, sem depender da sorte de
# chamar a API de verdade.
CENARIOS = {
    "sucesso": (
        [
            D("consultar_plano_de_contas", termo="energia"),
            D("consultar_plano_de_contas", termo="banco"),
            D("registrar_lancamento", **lancar),
            D("finalizar", resposta_final="Lançado."),
        ],
        "concluido",
    ),
    "finalizar_cedo": (
        [
            # Tenta finalizar JÁ na primeira volta — sem lançamento algum
            # registrado ainda. O código deve RECUSAR esse "finalizar" (ver
            # a trava de segurança na função `executar`, lá em cima) e
            # seguir em frente até um lançamento de verdade acontecer.
            D("finalizar", resposta_final="Pronto."),
            D("consultar_plano_de_contas", termo="energia"),
            D("consultar_plano_de_contas", termo="banco"),
            D("registrar_lancamento", **lancar),
            D("finalizar", resposta_final="Lançado."),
        ],
        "concluido",
    ),
    "limite_de_iteracoes": (
        # Esta lista usa outra list comprehension: "para cada palavra `t`
        # na lista de termos, crie uma decisão de consultar_plano_de_contas
        # com aquele termo". Como são 7 consultas (mais que max_iteracoes=6,
        # o padrão), o loop deve bater no limite de iterações antes de
        # processar todas elas.
        [
            D("consultar_plano_de_contas", termo=t)
            for t in ["energia", "banco", "caixa", "aluguel", "telefone", "material", "energia"]
        ],
        "limite_de_iteracoes",
    ),
    "sem_progresso": (
        # Só 1 decisão na lista — como roteiro() repete o último item para
        # sempre quando sobra só 1, isso faz a MESMA ação se repetir
        # indefinidamente, disparando o critério "sem_progresso" bem cedo
        # (na segunda volta, já são duas decisões idênticas seguidas).
        [D("consultar_plano_de_contas", termo="energia")], "sem_progresso"
    ),
    "erros_repetidos": (
        # Duas tentativas de registrar lançamento com contas que NÃO
        # existem no PLANO_DE_CONTAS ("9.9.99" e "8.8.88") — cada uma gera
        # um ErroFerramenta, contando para erros_seguidos até bater o limite.
        [
            D("registrar_lancamento", debito="9.9.99", credito="1.1.01", valor=100.0),
            D("registrar_lancamento", debito="8.8.88", credito="1.1.01", valor=100.0),
        ],
        "erros_repetidos",
    ),
    "aguardando_aprovacao": (
        # Um valor de R$ 25.000,00, bem acima do LIMITE_APROVACAO
        # (R$ 10.000,00) — dispara a pausa para aprovação humana, vista na
        # função executar_agente.
        [
            D("consultar_plano_de_contas", termo="energia"),
            D("registrar_lancamento", debito="4.1.05", credito="1.1.01", valor=25000.0),
        ],
        "aguardando_aprovacao",
    ),
}


def rodar_cenarios_roteirizados():
    # (equivalente à célula 18 do notebook original)
    print("\n=== Cenários roteirizados (sem chamar a API) ===")
    ok = 0  # contador de quantos cenários passaram no teste
    # .items() devolve pares (chave, valor) do dicionário CENARIOS; como o
    # valor é uma tupla (decisoes, esperado), já "desempacotamos" ela
    # direto na linha do for, em `(decisoes, esperado)`.
    for nome, (decisoes, esperado) in CENARIOS.items():
        try:
            # Roda o agente inteiro usando, como decisor, um `roteiro(...)`
            # NOVO para cada cenário (cada um com sua própria fila de
            # decisões, independente dos outros). verbose=False porque,
            # aqui, não queremos ver volta a volta — só o resultado final.
            est = executar_agente(
                "Paguei a conta de luz, R$ 890,00, pelo banco.", roteiro(decisoes), verbose=False
            )
            # `assert condição, mensagem`: se a condição for falsa, Python
            # lança automaticamente um AssertionError com aquela mensagem —
            # é uma forma compacta de escrever um teste simples. Aqui,
            # conferimos se o motivo de parada bateu com o que esperávamos.
            assert est.motivo_parada == esperado, f"esperado {esperado!r}, obtido {est.motivo_parada!r}"
            print(f"✔ {nome}: {est.motivo_parada} em {est.iteracao} volta(s)")
            ok += 1
        except Exception as e:
            # Se o assert falhar (ou qualquer outro erro acontecer), marca
            # com ✘ e mostra qual foi o problema, mas NÃO para o programa —
            # seguimos testando os outros cenários normalmente.
            print(f"✘ {nome}: {type(e).__name__}: {e}")
    print(f"\n{ok}/{len(CENARIOS)} cenários corretos")


# `if __name__ == "__main__":` é uma convenção padrão do Python: o código
# dentro deste bloco só roda quando você executa ESTE arquivo diretamente
# (`python3 aula02_02_agent_loop_demo.py`), e NÃO roda se, no futuro, você
# importar este arquivo de dentro de outro script Python.
if __name__ == "__main__":
    # (equivalente à célula 15 do notebook original: "estado =
    # executar_agente(...)" — aqui, usando o modelo real da Groq)
    print(f"=== Rodando com o modelo real da Groq ({modelo}) ===")
    executar_agente("Paguei a conta de luz, R$ 890,00, pelo banco.", decidir_com_llm)

    # (equivalente à célula 18 do notebook original)
    rodar_cenarios_roteirizados()

    # (equivalente à célula 19 do notebook original: "# Veja o rastro de
    # um cenário à sua escolha" — aqui fixo em "finalizar_cedo", com
    # verbose=True por padrão, para mostrar volta a volta no terminal)
    #
    # Pergunta para discutir, do texto original da célula 20 (markdown):
    # "no cenário finalizar_cedo, o modelo diz que terminou antes de
    # registrar. O que teria acontecido se o código aceitasse a palavra do
    # modelo?" — Resposta: o agente teria encerrado achando que concluiu,
    # mas SEM nenhum lançamento contábil de verdade ter sido feito. É
    # exatamente essa falha que a validação dentro de `executar()` evita.
    print("\n=== Rastro detalhado do cenário 'finalizar_cedo' (roteirizado) ===")
    decisoes, _ = CENARIOS["finalizar_cedo"]
    executar_agente("Paguei a conta de luz, R$ 890,00, pelo banco.", roteiro(decisoes))
