# Análise de Partida de Futebol com LLM

Este projeto foi desenvolvido para analisar uma partida de futebol utilizando dados reais e inteligência artificial. A ideia foi trabalhar com os dados de um único jogo e usar um LLM para transformar as estatísticas em informações mais fáceis de entender, como resumos, análises de jogadores e narrações.

O projeto foi desenvolvido de duas formas diferentes, mas ambas possuem funcionalidades semelhantes:

1. **FastAPI + LLM:** uma API que permite consultar o resumo da partida, as estatísticas dos jogadores e gerar narrações em diferentes estilos.
2. **Streamlit + LangChain:** uma aplicação interativa com gráficos, filtros, comparação entre jogadores e um agente de IA que responde perguntas sobre o jogo.

Para desenvolver o projeto, utilizei os dados do **StatsBomb Open Data**, acessados pela biblioteca `statsbombpy`, e o **Gemini** para gerar os textos com inteligência artificial.

A partida escolhida foi a final da Copa do Mundo de 2018, entre França e Croácia, que terminou em 4 a 2 para a França (match ID: `8658`).

## Funcionalidades

O projeto reúne algumas formas de consultar e analisar os dados da partida:

- **Resumo da partida:** apresenta o placar, os gols, as assistências e os cartões. Essas informações são organizadas em um texto gerado pelo LLM.
- **Perfil dos jogadores:** mostra estatísticas individuais, como minutos jogados, passes, finalizações, desarmes e outras informações. Também é possível gerar uma análise do desempenho com IA.
- **Narração personalizada:** gera uma narração da partida em três estilos: `formal`, `humoristico` e `tecnico`.
- **Agente ReAct:** desenvolvido com LangChain, permite fazer perguntas sobre a partida. O agente utiliza ferramentas para consultar eventos, criar rankings e comparar jogadores.
- **Interface Streamlit:** permite explorar os dados por meio de filtros, tabelas e gráficos feitos com Plotly, além de comparar dois jogadores diretamente.

## Estrutura do projeto

A organização dos arquivos ficou da seguinte forma:

```text
futebol-ai/
├── app/
│   ├── config.py          # Configurações e leitura do .env
│   ├── core/
│   │   ├── data.py        # Busca os dados da partida
│   │   ├── events.py      # Trabalha com gols, cartões e placar
│   │   ├── players.py     # Calcula as estatísticas dos jogadores
│   │   ├── llm.py         # Integração com Gemini e criação dos prompts
│   │   └── agent.py       # Agente ReAct e suas ferramentas
│   └── api/
│       ├── main.py        # Endpoints da API
│       └── schemas.py     # Validação dos dados com Pydantic
├── docs/prints/           # Capturas de tela do projeto
├── streamlit_app.py       # Aplicação Streamlit
├── requirements.txt
└── .env.example
```

## Como configurar o ambiente

Para executar o projeto, é necessário ter o Python instalado e uma chave de API do Google AI Studio para utilizar o Gemini.

O desenvolvimento foi testado com Python 3.14.

Primeiro, clone o repositório e entre na pasta do projeto:

```bash
git clone https://github.com/gio2299/AT_Data_Driven.git
cd AT_Data_Driven
```

Depois, crie um ambiente virtual:

```bash
python -m venv .venv
```

Ative o ambiente virtual de acordo com o seu sistema:

```bash
# Windows (PowerShell)
.venv\Scripts\Activate.ps1

# Linux/macOS
source .venv/bin/activate
```

Com o ambiente ativado, instale as dependências:

```bash
pip install -r requirements.txt
```

Agora, crie seu arquivo `.env` a partir do modelo disponibilizado:

```bash
# Linux/macOS
cp .env.example .env

# Windows (PowerShell)
Copy-Item .env.example .env
```

Dentro desse arquivo, preencha as variáveis necessárias:

| Variável          | Para que serve                                  | Valor padrão |
| ----------------- | ----------------------------------------------- | ------------ |
| `GOOGLE_API_KEY`  | Chave de acesso à API do Gemini                 | Obrigatória  |
| `LLM_MODEL`       | Modelo Gemini utilizado                         | Obrigatória  |
| `LLM_TIMEOUT`     | Tempo máximo de espera por chamada, em segundos | 120          |
| `LLM_MAX_RETRIES` | Quantidade de tentativas em caso de falha       | 3            |

## Como executar o projeto

O projeto possui duas aplicações que podem ser executadas separadamente: a API e a interface Streamlit.

**1. Executando a API com FastAPI**

No terminal, execute:

```bash
uvicorn app.api.main:app --reload
```

Depois que a aplicação iniciar, a documentação interativa da API estará disponível em:

[http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)

Nessa página é possível visualizar os endpoints, testar as requisições e conferir as respostas.

**2. Executando a interface com Streamlit**

Para abrir a interface, utilize:

```bash
streamlit run streamlit_app.py
```

A aplicação ficará disponível em:

[http://localhost:8501](http://localhost:8501)

## Exemplos de utilização da API

A API possui três endpoints principais, cada um responsável por uma consulta diferente.

### 1. Resumo da partida — `POST /match_summary`

Esse endpoint busca as principais informações do jogo, como placar, gols, assistências e cartões. Depois, o LLM utiliza esses dados para criar um resumo em texto.

**Exemplo de entrada:**

```json
{
  "match_id": 8658
}
```

**Exemplo de resposta:**

O resultado abaixo mostra uma versão resumida da resposta. O campo `resumo` é gerado pelo LLM e pode mudar a cada chamada.

```json
{
  "match_id": 8658,
  "times": ["France", "Croatia"],
  "placar": {
    "France": 4,
    "Croatia": 2
  },
  "gols": [
    {
      "minuto": 17,
      "periodo": 1,
      "time": "France",
      "jogador": "Mario Mandžukić",
      "assistencia": null,
      "tipo": "gol_contra"
    },
    {
      "minuto": 27,
      "periodo": 1,
      "time": "Croatia",
      "jogador": "Ivan Perišić",
      "assistencia": "Domagoj Vida",
      "tipo": "normal"
    },
    {
      "minuto": 37,
      "periodo": 1,
      "time": "France",
      "jogador": "Antoine Griezmann",
      "assistencia": null,
      "tipo": "penalti"
    }
  ],
  "cartoes": [
    {
      "minuto": 26,
      "periodo": 1,
      "time": "France",
      "jogador": "N''Golo Kanté",
      "cartao": "Yellow Card"
    }
  ],
  "resumo": "A França venceu a Croácia pelo placar de 4 a 2 em um jogo cheio de emoções. A equipe francesa garantiu o triunfo com um gol contra de Mario Mandžukić aos 17 minutos, um pênalti convertido por Antoine Griezmann aos 37, além dos gols de Paul Pogba aos 58 e Kylian Mbappé Lottin aos 64, que teve assistência de Lucas Hernández Pi. Do lado croata, os destaques foram Ivan Perišić, que marcou aos 27 minutos com passe de Domagoj Vida, e Mario Mandžukić, que anotou a favor de sua seleção aos 68 minutos. A partida também registrou dois cartões amarelos: um para N'Golo Kanté aos 26 minutos do primeiro tempo e outro para Šime Vrsaljko aos 91 minutos da etapa final."
}
```

Exemplo real no Swagger:

![Resposta do endpoint /match_summary](docs/prints/match_summary.png)

### 2. Perfil do jogador — `POST /player_profile`

Esse endpoint permite consultar as estatísticas de um jogador específico durante a partida.

É possível informar o nome do jogador e escolher se deseja receber também uma análise feita pelo LLM.

**Exemplo de entrada:**

```json
{
  "match_id": 8658,
  "player_name": "Griezmann",
  "include_analysis": true
}
```

**Exemplo de resposta:**

```json
{
  "match_id": 8658,
  "estatisticas": {
    "jogador": "Antoine Griezmann",
    "time": "France",
    "minutos": 95,
    "passes": 27,
    "passes_certos": 18,
    "precisao_passes_pct": 66.7,
    "finalizacoes": 2,
    "finalizacoes_no_alvo": 2,
    "gols": 1,
    "assistencias": 0,
    "desarmes": 2,
    "interceptacoes": 0
  },
  "analise":
}
```

Exemplo real no Swagger:

![Resposta do endpoint /player_profile](docs/prints/player_profile.png)

### 3. Narração personalizada — `POST /narration`

Esse endpoint gera uma narração da partida utilizando um estilo escolhido pelo usuário.

Atualmente, existem três opções:

- `formal`: uma narração mais tradicional.
- `humoristico`: uma versão mais descontraída e divertida.
- `tecnico`: uma abordagem mais voltada para os aspectos táticos e técnicos do jogo.

**Exemplo de entrada:**

```json
{
  "match_id": 8658,
  "style": "humoristico"
}
```

**Exemplo de resposta:**

```json
{
  "match_id": 8658,
  "style": "humoristico",
  "narracao":
}
```

Exemplo real no Swagger:

![Resposta do endpoint /narration](docs/prints/narration.png)

## Validação e tratamento de erros

Também implementei validações para evitar que a API receba informações fora do formato esperado.

Essa parte utiliza o **Pydantic**, que verifica os dados enviados nas requisições. Por exemplo, o ID da partida precisa ser maior que zero, o nome do jogador deve ter entre 2 e 100 caracteres e o estilo da narração precisa corresponder a uma das três opções disponíveis.

Além disso, a API retorna códigos de erro específicos para cada situação:

| Código | Quando acontece                                                                              |
| ------ | -------------------------------------------------------------------------------------------- |
| 422    | Alguma informação enviada não passou pela validação.                                         |
| 404    | O jogador informado não foi encontrado na partida.                                           |
| 502    | Ocorreu algum problema ao buscar os dados ou chamar o LLM.                                   |
| 503    | O Gemini não está configurado corretamente, seja pela falta da chave ou do modelo no `.env`. |

Um exemplo é quando tentamos consultar um jogador que não participou da partida:

![Erro ao consultar um jogador que não está na partida](docs/prints/player_profile_erro.png)

## Como foram criados os prompts

Os prompts utilizados pelo Gemini ficam no arquivo `app/core/llm.py`.

Para gerar respostas mais coerentes com cada funcionalidade, defini instruções diferentes de acordo com o que o modelo precisa fazer. Por exemplo, para o resumo da partida, o modelo assume o papel de um jornalista esportivo. Já no perfil dos jogadores, ele atua como um analista de desempenho.

Também incluí algumas regras para orientar as respostas, principalmente a instrução para utilizar somente as informações presentes no JSON enviado.

Isso é importante porque evita que o modelo invente gols, estatísticas ou acontecimentos que não estão registrados nos dados da partida.

O prompt do resumo traz um exemplo do formato esperado, e o da narração possui instruções específicas para cada estilo.

## Agente ReAct com LangChain

Uma das partes do projeto foi a criação de um agente utilizando o modelo ReAct, por meio do LangChain.

A ideia é permitir que o usuário faça perguntas sobre a partida sem precisar saber exatamente onde cada informação está armazenada.

Em vez de receber uma pergunta e simplesmente gerar uma resposta, o agente identifica o que precisa consultar e escolhe uma ferramenta para buscar os dados antes de responder.

Foram desenvolvidas três ferramentas:

| Ferramenta           | O que faz                                                                                                        |
| -------------------- | ---------------------------------------------------------------------------------------------------------------- |
| `consultar_eventos`  | Busca gols e cartões, permitindo filtrar por tipo de evento e time.                                              |
| `ranking_jogadores`  | Cria rankings de jogadores de acordo com uma estatística, considerando a partida inteira ou um tempo específico. |
| `comparar_jogadores` | Busca e compara as estatísticas de dois jogadores.                                                               |

Alguns exemplos de perguntas que podem ser feitas na aba **Agente**, dentro do Streamlit:

- "Quem deu mais passes na partida?" — Marcelo Brozović, com 99 passes.
- "Qual jogador teve mais finalizações no primeiro tempo?" — Ivan Perišić e Domagoj Vida, com 2 finalizações cada.
- "Compare Griezmann e Modric." — O agente consulta os dados e apresenta uma tabela comparando os dois jogadores.

![Aba Agente no Streamlit](docs/prints/agente.png)

## Interface Streamlit

Além da API, desenvolvi uma interface utilizando Streamlit para facilitar a visualização e a exploração dos dados.

A aplicação foi dividida em cinco abas, cada uma com uma finalidade:

| Aba                | Funcionalidade                                                                                                                   |
| ------------------ | -------------------------------------------------------------------------------------------------------------------------------- |
| Resumo e narração  | Mostra o resumo da partida, permite gerar narrações em diferentes estilos e consultar estatísticas dos times.                    |
| Eventos            | Apresenta os gols e cartões em uma tabela, com filtros por tipo de evento e time.                                                |
| Jogador            | Exibe as estatísticas individuais, gráficos e uma análise gerada por IA.                                                         |
| Comparar jogadores | Permite selecionar dois jogadores e visualizar suas estatísticas lado a lado.                                                    |
| Agente             | Disponibiliza um chat para fazer perguntas sobre a partida e receber respostas com base nos dados consultados pelo agente ReAct. |

Os gráficos foram desenvolvidos com Plotly, permitindo visualizar melhor as informações e comparar o desempenho dos jogadores.

![Aba Resumo e narração](docs/prints/streamlit.png)

![Aba Eventos, com filtros](docs/prints/streamlit_aba2.png)

![Aba Jogador, com gráfico](docs/prints/streamlit_aba3.png)

![Aba Comparar jogadores](docs/prints/streamlit_aba4.png)

## Algumas observações

Durante o desenvolvimento, considerei alguns detalhes importantes sobre os dados utilizados:

- As assistências seguem os registros do StatsBomb. Por isso, nem todos os gols possuem uma assistência identificada na base.
- A API e o Streamlit funcionam de forma independente. Apesar de utilizarem o mesmo núcleo de processamento, localizado em `app/core`, uma aplicação não depende da outra.

O projeto foi uma oportunidade de trabalhar com dados reais de futebol, desenvolver uma API, criar uma interface interativa e explorar o uso de LLMs e agentes de IA em uma aplicação prática.
