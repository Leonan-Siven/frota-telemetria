# Módulo 0 — Fundamentos: revisão completa

> Projeto **Frota Telemetria** · Engenharia de Dados na prática
> Aulas 1 a 3 · Lakehouse, Delta, Databricks e Git

---

## Sumário

1. [Onde os dados moram](#1-onde-os-dados-moram)
2. [A pilha de tecnologias](#2-a-pilha-de-tecnologias)
3. [Parquet x Delta](#3-parquet-x-delta)
4. [Arquitetura medalhão](#4-arquitetura-medalhão)
5. [Databricks: Workspace x Catalog](#5-databricks-workspace-x-catalog)
6. [Volume x Tabela](#6-volume-x-tabela)
7. [O que você executou no notebook 00_setup](#7-o-que-você-executou-no-notebook-00_setup)
8. [Time travel e RESTORE](#8-time-travel-e-restore)
9. [Git e GitHub](#9-git-e-github)
10. [Erros que você enfrentou (e como resolveu)](#10-erros-que-você-enfrentou-e-como-resolveu)
11. [Glossário](#11-glossário)
12. [Autoavaliação](#12-autoavaliação)
13. [O que vem no Módulo 1](#13-o-que-vem-no-módulo-1)

---

## 1. Onde os dados moram

A pergunta central: **onde guardar o dado e para quê?**

|                            | Banco transacional (OLTP)           | Data Warehouse (OLAP)         | Data Lake                                        | Lakehouse                              |
| -------------------------- | ----------------------------------- | ----------------------------- | ------------------------------------------------ | -------------------------------------- |
| **Serve para**             | Operar o sistema do dia a dia       | Analisar                      | Guardar tudo bruto                               | Guardar **e** analisar                 |
| **Exemplos**               | PostgreSQL, MySQL, SQL Server       | Snowflake, BigQuery, Redshift | Amazon S3, Azure Data Lake, Google Cloud Storage | Databricks                             |
| **Tipo de dado**           | Tabelas                             | Tabelas                       | Qualquer arquivo                                 | Qualquer um                            |
| **Custo de armazenamento** | Médio                               | Alto                          | Baixo                                            | Baixo                                  |
| **Confiabilidade**         | Alta                                | Alta                          | Baixa (vira "data swamp")                        | Alta                                   |
| **Ponto forte**            | Muitas operações pequenas e rápidas | Ler milhões de linhas rápido  | Barato e aceita tudo                             | Junta as vantagens dos dois anteriores |

**Por que não analisar direto no OLTP?** Uma consulta pesada (ex.: média de horas ao volante em 2 anos) disputa recursos com o sistema em produção e deixa tudo lento.

**Por que o nosso projeto não precisa de um warehouse separado?** O Databricks é um lakehouse: o mesmo arquivo Delta serve ao ETL em Python e ao SQL do dashboard. É um sistema só, com uma cópia só do dado.

---

## 2. A pilha de tecnologias

As ferramentas não concorrem entre si: cada uma ocupa uma **camada**.

```
Dashboard / SQL / Python        ← quem faz perguntas
Spark / PySpark (motor)         ← quem processa
Unity Catalog (catálogo)        ← quem organiza e dá nome
Delta Lake (formato de tabela)  ← quem dá regras às tabelas
Parquet (formato de arquivo)    ← como cada arquivo é gravado
Armazenamento na nuvem (lake)   ← onde os bytes ficam
```

**Outros nomes que você vai ouvir:**

| Ferramenta                  | Papel                                            |
| --------------------------- | ------------------------------------------------ |
| Snowflake, BigQuery         | Data warehouses                                  |
| Azure Data Factory, Airbyte | **Ingestão**: movem dados de um lugar para outro |
| Airflow                     | **Orquestração**: decide o que roda e quando     |
| Apache Iceberg              | Formato de tabela "concorrente" do Delta         |

---

## 3. Parquet x Delta

|              | Parquet                                    | Delta                                             |
| ------------ | ------------------------------------------ | ------------------------------------------------- |
| **O que é**  | Um **formato de arquivo**                  | Um **formato de tabela**                          |
| **Como é**   | Grava os dados **por coluna**, comprimidos | Uma pasta com arquivos Parquet **+ `_delta_log`** |
| **Vantagem** | Ler só a coluna necessária (rápido)        | Tudo do Parquet + garantias de banco              |

O **`_delta_log`** é o registro de todas as transações feitas na tabela. É ele que permite:

- **ACID**: ou a gravação acontece inteira, ou não acontece
- **UPDATE, DELETE e MERGE**
- **Time travel**: ler a tabela como ela era antes
- **Schema enforcement**: recusar dado com formato errado

> **Lembre:** no Databricks, `saveAsTable` grava em Delta por padrão. No Spark "puro" (fora do Databricks), o padrão é Parquet. Para deixar explícito: `.format("delta")`.

---

## 4. Arquitetura medalhão

Uma forma de organizar as tabelas por **nível de qualidade**.

| Camada        | Conteúdo                                                                              | No nosso projeto                                                      |
| ------------- | ------------------------------------------------------------------------------------- | --------------------------------------------------------------------- |
| 🥉 **Bronze** | O dado **como chegou**, sem mexer. Serve para auditoria e para reprocessar.           | Volume `landing` (arquivos JSON) + tabela Delta com os eventos brutos |
| 🥈 **Silver** | Dado **limpo**: sem duplicados, com tipos corretos, padronizado, atualizado via MERGE | Motoristas, veículos, viagens e eventos confiáveis                    |
| 🥇 **Gold**   | Dado **pronto para o negócio**: fatos, dimensões, **regras de negócio e KPIs**        | Ex.: horas ao volante e alertas de fadiga por motorista por semana    |

**Princípios importantes:**

- Os dados **não são "migrados"**. A Gold é **construída a partir** da Silver, e as três camadas continuam existindo.
- As **regras de negócio ficam na Gold**. O dashboard só **mostra** os dados. Se cada dashboard calcular do seu jeito, dois relatórios podem dar números diferentes para a mesma pergunta.

### Fluxo do nosso projeto

```
Simulador Python (faz o papel do sensor)
  → arquivos JSON no Volume  workspace.bronze.landing
  → Auto Loader (lê só os arquivos novos)
  → Bronze  (tabela Delta, dado bruto)
  → Silver  (tabela Delta, limpo, MERGE)
  → Gold    (tabela Delta, modelo estrela + KPIs de fadiga)
  → Dashboard no Databricks
```

---

## 5. Databricks: Workspace x Catalog

> **Regra para guardar: código no Workspace, dados no Catalog.**

|                | 🗂️ Mundo do **código**      | 🗄️ Mundo dos **dados**                |
| -------------- | --------------------------- | ------------------------------------- |
| **Menu**       | Workspace                   | Catalog                               |
| **Guarda**     | Pastas e notebooks          | Catálogos, schemas, tabelas e volumes |
| **No projeto** | `frota-telemetria/00_setup` | `workspace.bronze.teste_motorista`    |

O notebook **usa** os dados, mas não **contém** os dados. Se você apagar o notebook, a tabela continua existindo.

### Hierarquia do Unity Catalog (3 níveis)

```
workspace              ← CATÁLOGO (o Free Edition deu esse nome; não é o menu Workspace!)
 ├─ bronze             ← SCHEMA (também chamado de "database")
 │   ├─ Tables  → teste_motorista
 │   └─ Volumes → landing
 ├─ silver
 └─ gold
```

O endereço completo de uma tabela é sempre **`catalogo.schema.tabela`**.

### Menus principais

| Menu             | Para que serve                                | Quando usamos        |
| ---------------- | --------------------------------------------- | -------------------- |
| Workspace        | Pastas e notebooks                            | Sempre               |
| Catalog          | Explorar dados, histórico, linhagem           | Sempre               |
| SQL Editor       | Consultas SQL soltas                          | Módulo 3             |
| Jobs & Pipelines | Automação                                     | Módulo 5             |
| Dashboards       | Visualização                                  | Módulo 6             |
| Compute          | Máquinas (no Free Edition, só **Serverless**) | Escolher no notebook |

---

## 6. Volume x Tabela

Os dois são "irmãos", ambos dentro de um schema, mas guardam coisas diferentes.

|                | Volume                                        | Tabela                                           |
| -------------- | --------------------------------------------- | ------------------------------------------------ |
| **Guarda**     | **Arquivos** soltos (JSON, CSV, imagens, PDF) | Dados **estruturados** (linhas, colunas e tipos) |
| **Parece com** | Uma pasta do Windows                          | Uma planilha com regras                          |
| **Consulta**   | Lendo os arquivos                             | SQL                                              |
| **No projeto** | `landing`, onde caem os JSON do sensor        | `bronze.eventos`, `silver.*`, `gold.*`           |

> As **colunas** da tabela são os "atributos". Não confunda com volume.

---

## 7. O que você executou no notebook 00_setup

### Célula 1 — Criar a estrutura (SQL)

```sql
%sql
CREATE SCHEMA IF NOT EXISTS workspace.bronze;
CREATE SCHEMA IF NOT EXISTS workspace.silver;
CREATE SCHEMA IF NOT EXISTS workspace.gold;
CREATE VOLUME IF NOT EXISTS workspace.bronze.landing;
```

| Trecho          | O que faz                                                                                                 |
| --------------- | --------------------------------------------------------------------------------------------------------- |
| `%sql`          | **Comando mágico**: faz a célula rodar em SQL. Existem também `%python` e `%md` (texto)                   |
| `--`            | Comentário em SQL (em Python, o comentário é `#`)                                                         |
| `CREATE SCHEMA` | Cria um schema (uma "gaveta" de tabelas e volumes)                                                        |
| `IF NOT EXISTS` | Só cria se ainda não existir. Isso torna o código **idempotente**: dá para rodar várias vezes sem quebrar |
| `CREATE VOLUME` | Cria uma pasta de arquivos dentro do schema                                                               |
| `;`             | Marca o fim de cada comando SQL                                                                           |

### Célula 2 — Primeira tabela Delta (Python / PySpark)

```python
dados = [
    (1, "Ana Souza",   "CNH-E"),
    (2, "Bruno Lima",  "CNH-D"),
]
colunas = ["id_motorista", "nome", "categoria_cnh"]

df = spark.createDataFrame(dados, colunas)
display(df)
df.write.mode("overwrite").saveAsTable("workspace.bronze.teste_motorista")
```

| Trecho                       | O que faz                                                                                                                                         |
| ---------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| `dados = [ ... ]`            | Cria uma **variável**. `[ ]` é uma **lista** do Python                                                                                            |
| `(1, "Ana", "CNH-E")`        | Uma **tupla**: um grupo fixo de valores (uma linha). Texto vai entre aspas, número sem aspas                                                      |
| `spark`                      | Objeto pronto do Databricks: a porta de entrada do Spark                                                                                          |
| `spark.createDataFrame(...)` | **Método** que transforma a lista em **DataFrame** (uma tabela na memória). Os tipos são descobertos sozinhos: `long` (inteiro), `string` (texto) |
| `display(df)`                | Mostra o DataFrame como tabela na tela                                                                                                            |
| `df.write`                   | Começa uma gravação (antes disso, o dado só existe na memória)                                                                                    |
| `.mode("overwrite")`         | Substitui o conteúdo. Outros modos: `append`, `error`, `ignore`                                                                                   |
| `.saveAsTable("...")`        | Grava os arquivos (Parquet + `_delta_log`) **e** registra a tabela no catálogo                                                                    |

> **Encadeamento:** em `df.write.mode(...).saveAsTable(...)`, cada `.` aplica mais um passo sobre o anterior. É muito comum no PySpark.

### Células 3 a 5 — Mexer nos dados (SQL)

| Comando                                      | O que faz                                 |
| -------------------------------------------- | ----------------------------------------- |
| `SELECT * FROM tabela`                       | Lê dados. `*` = todas as colunas          |
| `UPDATE tabela SET coluna = valor WHERE ...` | Altera valores                            |
| `DELETE FROM tabela WHERE ...`               | Apaga linhas                              |
| `WHERE id_motorista = 2`                     | **Filtro**: em quais linhas o comando age |
| `DESCRIBE HISTORY tabela`                    | Mostra o `_delta_log` em forma de tabela  |

> ⚠️ **`UPDATE` ou `DELETE` sem `WHERE` afeta a tabela inteira.**

**Detalhes que você descobriu na prática:**

- Uma célula `%sql` com vários comandos **só mostra o resultado do último**.
- `UPDATE` e `DELETE` não devolvem a tabela, só `num_affected_rows`. Para ver os dados, rode um `SELECT` depois.
- Em SQL, prefira **aspas simples** para texto: `'CNH-E'`.

---

## 8. Time travel e RESTORE

Cada operação na tabela vira uma **versão** no `DESCRIBE HISTORY`, inclusive as que o Databricks faz sozinho (como o `OPTIMIZE` automático).

| Coluna do histórico   | Significado                                             |
| --------------------- | ------------------------------------------------------- |
| `version`             | Número da versão (0, 1, 2…)                             |
| `timestamp`           | Quando aconteceu                                        |
| `operation`           | **Tipo** da operação: CREATE, UPDATE, DELETE, OPTIMIZE… |
| `operationParameters` | **Detalhes**, por exemplo o `predicate` (o seu `WHERE`) |

```sql
-- LER uma versão antiga (a tabela atual não muda)
SELECT * FROM workspace.bronze.teste_motorista VERSION AS OF 0;
SELECT * FROM workspace.bronze.teste_motorista TIMESTAMP AS OF '2026-12-31 10:00';

-- VOLTAR a tabela para uma versão (gera uma versão nova, dá para desfazer)
RESTORE TABLE workspace.bronze.teste_motorista TO VERSION AS OF 5;
```

**Se você rodar um DELETE sem WHERE:** use `DESCRIBE HISTORY` para achar a versão anterior ao erro e depois `RESTORE TABLE ... TO VERSION AS OF n`.

---

## 9. Git e GitHub

### Conceitos

| Termo                            | Significado                                                                                                        |
| -------------------------------- | ------------------------------------------------------------------------------------------------------------------ |
| **Git**                          | Programa no seu computador que guarda o **histórico de versões** do código. Funciona sem internet                  |
| **GitHub**                       | Site que hospeda uma **cópia do repositório na nuvem** (backup, portfólio, colaboração). Outros: GitLab, Bitbucket |
| **Repositório**                  | A pasta do projeto acompanhada pelo Git (tem uma pasta escondida `.git`)                                           |
| **Commit**                       | Uma "foto" das mudanças, com uma mensagem                                                                          |
| **Staging (área de preparação)** | Onde você separa, com `git add`, o que vai entrar na próxima foto                                                  |
| **Push / Pull**                  | Enviar para o GitHub / trazer do GitHub                                                                            |
| **origin**                       | Apelido do repositório no GitHub                                                                                   |
| **main**                         | Nome do branch (a linha principal do histórico)                                                                    |
| **Merge**                        | Juntar duas histórias diferentes                                                                                   |
| **Conflito**                     | Quando a mesma linha mudou nos dois lados e o Git não sabe qual manter                                             |

### O ciclo de trabalho

```
Editar e SALVAR (Ctrl+S)
  → git status          "o que mudou?"
  → git add <arquivo>   "isso vai na próxima foto"
  → git commit -m "..." "tira a foto"
  → git push            "manda pro GitHub"
```

### Comandos que você já usou

| Comando                                | O que faz                                            |
| -------------------------------------- | ---------------------------------------------------- |
| `git --version`                        | Confere se o Git está instalado                      |
| `git config --global user.name "..."`  | Define quem assina os commits                        |
| `git config --global user.email "..."` | Use o **mesmo e-mail do GitHub**                     |
| `git clone <url>`                      | Baixa o repositório com todo o histórico             |
| `git status`                           | Mostra o estado atual (**rode sempre**)              |
| `git add <arquivo>` / `git add .`      | Coloca no staging um arquivo / tudo que mudou        |
| `git commit -m "mensagem"`             | Cria o commit                                        |
| `git push`                             | Envia para o GitHub                                  |
| `git pull --no-rebase origin main`     | Traz o que está no GitHub e junta com o seu trabalho |
| `git log --oneline`                    | Histórico de commits, um por linha                   |

### Comandos do terminal (Windows)

| Comando                           | O que faz                     |
| --------------------------------- | ----------------------------- |
| `mkdir C:\projetos`               | Cria uma pasta                |
| `cd C:\projetos\frota-telemetria` | Entra numa pasta              |
| `code .`                          | Abre o VS Code na pasta atual |

### Mensagens de commit (convenção)

| Prefixo | Quando usar         | Exemplo                                        |
| ------- | ------------------- | ---------------------------------------------- |
| `feat:` | Funcionalidade nova | `feat: cria tabela bronze de eventos`          |
| `fix:`  | Correção            | `fix: remove marcadores de conflito do README` |
| `docs:` | Documentação        | `docs: adiciona explicação da arquitetura`     |

### O que significam as mensagens do `git status`

| Mensagem                                       | Significado                                          |
| ---------------------------------------------- | ---------------------------------------------------- |
| `Untracked files`                              | Arquivo novo, que o Git ainda não acompanha          |
| `Changes not staged for commit`                | Arquivo mudou, mas ainda não passou pelo `git add`   |
| `Changes to be committed`                      | Está no staging, pronto para o commit                |
| `nothing to commit, working tree clean`        | Tudo salvo e igual ao último commit                  |
| `Your branch is up to date with 'origin/main'` | Computador e GitHub iguais (na última sincronização) |

### `.gitignore`

- É uma **lista** de arquivos e pastas que o **Git** deve ignorar. **Não** é o lugar onde se guardam chaves.
- Chaves e senhas ficam num arquivo como `.env`, e o **nome** `.env` é escrito no `.gitignore`. Assim, ele nunca entra num commit.
- ⚠️ Se uma chave já entrou num commit, colocar o arquivo no `.gitignore` depois **não apaga** ela do histórico. A chave precisa ser trocada.

### Regra de ouro

**Edite num lugar só** (no seu computador). Se editar pelo site do GitHub, rode `git pull` antes de voltar a trabalhar no computador.

---

## 10. Erros que você enfrentou (e como resolveu)

| Erro                                           | Causa                                                                          | Solução                                                                                                                             |
| ---------------------------------------------- | ------------------------------------------------------------------------------ | ----------------------------------------------------------------------------------------------------------------------------------- |
| `'git' is not recognized...`                   | Terminal aberto antes da instalação, ou Git fora do PATH                       | Abrir um terminal novo; se não resolver, adicionar `C:\Git\cmd` ao PATH                                                             |
| `fatal: not a git repository`                  | Comando rodado fora da pasta do projeto                                        | `cd C:\projetos\frota-telemetria` ou usar o terminal do VS Code                                                                     |
| `>>` no PowerShell                             | Vários comandos colados de uma vez; o terminal ficou esperando                 | Rodar um comando por vez                                                                                                            |
| `[rejected] ... (fetch first)`                 | O GitHub tinha um commit (edição pelo site) que o computador não tinha         | `git pull --no-rebase origin main` e depois `git push`                                                                              |
| `CONFLICT (content): Merge conflict`           | A mesma linha foi alterada nos dois lugares                                    | Escolher **Accept Current / Incoming / Both** no VS Code, remover `<<<<<<<`, `=======` e `>>>>>>>`, salvar, `add`, `commit`, `push` |
| Marcadores de conflito no GitHub               | `add` + `commit` feitos antes de resolver o arquivo. **O Git não impede isso** | Corrigir o arquivo e fazer um commit `fix:`                                                                                         |
| `nothing to commit` com o arquivo ainda errado | O arquivo não tinha sido alterado e salvo                                      | Editar, **Ctrl+S**, conferir com `git status`                                                                                       |

---

## 11. Glossário

| Termo                  | Definição curta                                                       |
| ---------------------- | --------------------------------------------------------------------- |
| **OLTP**               | Banco para operar o sistema (muitas escritas pequenas)                |
| **OLAP**               | Ambiente para análise (muitas leituras grandes)                       |
| **Data Lake**          | Armazenamento barato de arquivos de qualquer tipo                     |
| **Data Swamp**         | Data lake desorganizado, sem regras                                   |
| **Lakehouse**          | Data lake + garantias de warehouse                                    |
| **Parquet**            | Formato de arquivo colunar e comprimido                               |
| **Delta Lake**         | Formato de tabela: Parquet + `_delta_log`                             |
| **ACID**               | Garantia de que uma transação é completa e consistente                |
| **Schema enforcement** | Recusar dados fora do formato da tabela                               |
| **Time travel**        | Consultar versões antigas de uma tabela                               |
| **Spark / PySpark**    | Motor de processamento distribuído / o Spark usado com Python         |
| **DataFrame**          | Tabela em memória no Spark                                            |
| **Unity Catalog**      | Organiza os dados como `catalogo.schema.tabela` e controla os acessos |
| **Schema**             | "Gaveta" de tabelas e volumes (também chamado de database)            |
| **Volume**             | Pasta de arquivos gerenciada pelo catálogo                            |
| **Serverless**         | Computação sem precisar configurar máquinas                           |
| **Idempotente**        | Pode rodar várias vezes com o mesmo resultado                         |
| **Auto Loader**        | Recurso do Databricks que lê só os arquivos novos de uma pasta        |
| **MERGE**              | Inserir ou atualizar linhas numa operação só                          |
| **ETL**                | Extract, Transform, Load (extrair, transformar, carregar)             |

---

## 12. Autoavaliação

Tente responder antes de abrir a resposta.

<details>
<summary>1. Por que não fazer análises pesadas direto no banco do sistema?</summary>

Porque ele é OLTP: a consulta pesada disputa recursos com o sistema em produção e deixa tudo lento. Análises vão para um ambiente OLAP (no nosso caso, o lakehouse).

</details>

<details>
<summary>2. O que uma tabela Delta tem que uma pasta de Parquet não tem?</summary>

O `_delta_log`, que permite ACID, UPDATE/DELETE/MERGE, time travel e schema enforcement.

</details>

<details>
<summary>3. Em <code>workspace.silver.motoristas</code>, o que é cada parte?</summary>

`workspace` = catálogo · `silver` = schema · `motoristas` = tabela.

</details>

<details>
<summary>4. Onde fica no menu o notebook <code>01_bronze</code>? E a tabela <code>workspace.bronze.viagens</code>?</summary>

Notebook: **Workspace** → Users → seu e-mail → frota-telemetria → 01_bronze.
Tabela: **Catalog** → workspace → bronze → Tables → viagens.

</details>

<details>
<summary>5. O arquivo <code>evento_001.json</code> vai primeiro para um volume ou para uma tabela?</summary>

Para o **volume**, porque é um arquivo ainda sem estrutura de tabela. Depois o Auto Loader lê o arquivo e grava as linhas na tabela Bronze.

</details>

<details>
<summary>6. Onde ficam as regras de negócio e os KPIs: Silver, Gold ou dashboard?</summary>

Na **Gold**. A Silver limpa os dados, e o dashboard só mostra.

</details>

<details>
<summary>7. Qual a diferença entre <code>SELECT ... VERSION AS OF</code> e <code>RESTORE TABLE</code>?</summary>

O `SELECT` só lê a versão antiga. O `RESTORE` volta a tabela para aquela versão, criando uma versão nova no histórico.

</details>

<details>
<summary>8. O que acontece num <code>git commit</code> sem <code>git add</code>?</summary>

Nada é salvo. O Git responde `no changes added to commit` (ou `nothing to commit`, se nada mudou).

</details>

<details>
<summary>9. Para que serve o <code>.gitignore</code>?</summary>

É uma lista de arquivos que o Git não deve acompanhar (ex.: `.env` com chaves, `__pycache__/`). As chaves não ficam nele: o `.gitignore` só impede que o arquivo das chaves entre num commit.

</details>

<details>
<summary>10. Por que um <code>git push</code> é recusado com "fetch first"?</summary>

Porque o GitHub tem commits que o seu computador não tem. É preciso fazer `git pull` primeiro e depois `git push`.

</details>

---

## 13. O que vem no Módulo 1

**Modelo e Bronze** — dados transacionais, chaves e ingestão.

- [ ] Ligar o GitHub ao Databricks (Git folder), para os notebooks irem para o repositório
- [ ] Entender **chave primária** e **chave estrangeira**
- [ ] Modelar os cadastros: motoristas, veículos e viagens
- [ ] Gerar dados fictícios **com erros propositais** (duplicados, nulos, formatos errados)
- [ ] Gravar tudo na Bronze
- [ ] Revisão: explicar por que a Bronze guarda os erros em vez de corrigi-los

---

_Material de estudo · Projeto Frota Telemetria · Dezembro de 2026_
