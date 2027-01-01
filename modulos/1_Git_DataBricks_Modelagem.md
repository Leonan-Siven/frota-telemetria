# Módulo 1 — Git no Databricks e Modelagem: revisão completa

> Projeto **Frota Telemetria** · Engenharia de Dados na prática
> Aulas 1 a 3 · Git folder, modelagem relacional, PK/FK e JOIN

Neste módulo o projeto ganhou estrutura. Você ligou o GitHub ao Databricks para versionar os notebooks direto do navegador, aprendeu a modelar os dados em entidades ligadas por chaves primárias e estrangeiras, e criou as três tabelas de cadastro da frota (motoristas, veículos e viagens) na camada Silver. No caminho, descobriu que no Databricks as chaves só documentam e não bloqueiam, aprendeu a verificar duplicados e registros órfãos com SQL, e usou o time travel para desfazer um erro real.

---

## Sumário

1. [Git folder: GitHub e Databricks juntos](#1-git-folder-github-e-databricks-juntos)
2. [Modelagem de dados: entidades, PK e FK](#2-modelagem-de-dados-entidades-pk-e-fk)
3. [Tipos de dados e criação de tabelas](#3-tipos-de-dados-e-criação-de-tabelas)
4. [Organização de notebooks](#4-organização-de-notebooks)
5. [A tabela viagens: TIMESTAMP e NULL](#5-a-tabela-viagens-timestamp-e-null)
6. [JOIN e LEFT JOIN](#6-join-e-left-join)
7. [Cola de comandos SQL](#7-cola-de-comandos-sql)
8. [Erros que você enfrentou (e como resolveu)](#8-erros-que-você-enfrentou-e-como-resolveu)
9. [Pendências de qualidade de dados](#9-pendências-de-qualidade-de-dados)
10. [Glossário](#10-glossário)
11. [Autoavaliação](#11-autoavaliação)
12. [O que vem no Módulo 2](#12-o-que-vem-no-módulo-2)

---

## 1. Git folder: GitHub e Databricks juntos

### Conceito

- **Pasta comum** no Workspace: existe só no Databricks, sem histórico.
- **Git folder**: pasta do Databricks **vinculada a um repositório do GitHub**. Tem uma pasta `.git` própria e mostra a branch ao lado do nome (ex.: `main`). Permite commit, push e pull direto do Databricks.

### Autorização com menor privilégio

Na conexão, escolhemos **Only select repositories** → o **Databricks** recebe acesso **só ao repositório `frota-telemetria`** no GitHub.
**Menor privilégio** = conceder só o acesso necessário. Se a credencial vazar, só esse repositório fica exposto.

### Dois ambientes, um repositório

Agora você edita em dois lugares: **Databricks** (notebooks) e **VS Code** (docs, README). Regra de ouro:

> **Antes de trabalhar em qualquer ambiente → PULL. Terminou → COMMIT + PUSH no lugar onde editou.**

Sem isso, acontece o que aconteceu no Módulo 0: `push rejected` e conflito.

### Equivalência terminal × Databricks

(Clique no selo **main** para abrir a janela do Git.)

| Terminal (VS Code)    | Databricks                                   |
| --------------------- | -------------------------------------------- |
| `git status`          | Lista de arquivos alterados na janela        |
| `git add`             | Marcar a caixinha do arquivo                 |
| `git commit -m "..."` | Campo de mensagem                            |
| `git push`            | Botão **Commit & Push** (faz os dois juntos) |
| `git pull`            | Botão **Pull**                               |

**Memorize:** `status = olhar` · `pull = baixar` · `push = enviar`.

- Arquivo **não marcado** no commit continua alterado só localmente, pendente na janela.
- **Apagar** um arquivo também é uma mudança que precisa de commit.
- **Create branch ≠ add.** Branch é uma linha de trabalho paralela. Por enquanto usamos só `main`.

### Dicas do VS Code

- `git log --oneline` abre uma tela com rolagem; o `:` no fim indica isso → aperte **q** para sair.
- Notebook `.ipynb` no VS Code é só para leitura/versionamento. **Não** use "Select Kernel"; ele roda no Databricks.

---

## 2. Modelagem de dados: entidades, PK e FK

**Modelo final:**

```
motoristas (1) ──────< viagens >────── (1) veiculos
 id_motorista  PK       id_viagem     PK     id_veiculo  PK
 nome                   id_motorista  FK     placa
 cnh                    id_veiculo    FK     modelo
 categoria_cnh          origem               ano
 data_admissao          destino              capacidade_kg
 ativo                  data_inicio
                        data_fim
                        distancia_km
                        peso_total_kg
```

O `<` marca o lado "muitos": **1 motorista faz N viagens**, **1 veículo faz N viagens**.

| Conceito                   | O que é                                                                                                                     | No projeto                                         |
| -------------------------- | --------------------------------------------------------------------------------------------------------------------------- | -------------------------------------------------- |
| **Entidade**               | "Coisa" do mundo real que registramos → vira tabela                                                                         | motorista, veículo, viagem                         |
| **Atributo**               | Característica da entidade → vira coluna                                                                                    | nome, placa, data_inicio                           |
| **Chave primária (PK)**    | Coluna que **identifica** cada linha de forma única **na própria tabela**. Única e nunca vazia. Não precisa ser sequencial. | `id_motorista` em `motoristas`                     |
| **Chave estrangeira (FK)** | Coluna de uma tabela que **aponta para a PK de outra**                                                                      | `viagens.id_motorista` → `motoristas.id_motorista` |
| **Cardinalidade**          | Quantos de um lado se ligam a quantos do outro                                                                              | 1:N (um para muitos)                               |

> **A PK identifica, a FK aponta.**

### Normalização

Guardar o `id_motorista` na viagem, e não o nome:

- o nome **repete** (dois "João Silva") e **muda** (correção de grafia);
- o id é único e estável;
- sem repetição, uma correção é feita em **1 lugar**, não em 500 linhas.

### Fato × Dimensão (prévia da Gold)

- **Fato:** registra acontecimentos → `viagens` (e, mais tarde, os eventos do sensor).
- **Dimensão:** descreve quem/o quê → `motoristas`, `veiculos`.

### Por que os cadastros estão na Silver?

Nós mesmos escrevemos esses dados já limpos. Numa empresa real, viriam de um sistema (ERP), passariam pela Bronze e seriam limpos até a Silver. A Bronze do projeto fica reservada ao dado bruto do sensor.

### ⚠️ Constraints no Databricks são informativas

| Regra         | Bloqueia?                                        |
| ------------- | ------------------------------------------------ |
| `PRIMARY KEY` | **Não** — só documenta (aparece o 🔑 no Catalog) |
| `FOREIGN KEY` | **Não** — só documenta                           |
| `NOT NULL`    | **Sim**                                          |

Provado na prática: um id duplicado entrou e uma viagem com o motorista 99 (inexistente) entrou.
**Consequência:** a unicidade e a integridade são garantidas **por nós, no pipeline**, com consultas de verificação (e, mais tarde, `MERGE`).

---

## 3. Tipos de dados e criação de tabelas

### Tipos de dados usados

| Tipo        | Guarda                                     | Exemplo                                |
| ----------- | ------------------------------------------ | -------------------------------------- |
| `INT`       | Número inteiro                             | `id_motorista`, `ano`, `capacidade_kg` |
| `FLOAT`     | Número com decimais (aproximado)           | `distancia_km`                         |
| `DECIMAL`   | Número com decimais (exato) → **dinheiro** | (futuro: custo da viagem)              |
| `STRING`    | Texto                                      | `nome`, `placa`, `cnh`                 |
| `DATE`      | Data sem hora                              | `data_admissao`                        |
| `TIMESTAMP` | Data **e** hora                            | `data_inicio`                          |
| `BOOLEAN`   | Verdadeiro/falso                           | `ativo`                                |

**Regra prática:** _se não faz conta, é texto._ CNH e placa são `STRING` (CNH pode começar com zero; placa tem letras).

### Criação da tabela — anatomia

```sql
CREATE TABLE IF NOT EXISTS workspace.silver.motoristas (
    id_motorista  INT     NOT NULL,
    nome          STRING  NOT NULL,
    cnh           STRING  NOT NULL,
    categoria_cnh STRING,
    data_admissao DATE,
    ativo         BOOLEAN,
    CONSTRAINT pk_motoristas PRIMARY KEY (id_motorista)
)
```

| Trecho                                | Função                                            |
| ------------------------------------- | ------------------------------------------------- |
| `CREATE TABLE IF NOT EXISTS`          | Cria só se não existir; rodar de novo não dá erro |
| `workspace.silver.motoristas`         | Endereço completo: catálogo.schema.tabela         |
| `nome_coluna TIPO`                    | Define cada coluna                                |
| `NOT NULL`                            | Proíbe valor vazio (toda PK precisa)              |
| `CONSTRAINT pk_... PRIMARY KEY (...)` | Dá nome à regra e declara a PK                    |

**Padrão de nomes:** `pk_<tabela>` e `fk_<tabela>_<destino>`. Escolha um padrão e use sempre.

### Inserção

```sql
INSERT INTO workspace.silver.veiculos
(id_veiculo, placa, modelo, ano, capacidade_kg)
VALUES
(1, 'ABC1234', 'Volvo', 2024, 3000),
(2, 'DEF5678', 'Scania', 2023, 3500);
```

- Cada `( ... )` é uma linha.
- **Listar as colunas** depois do nome da tabela é boa prática: se a ordem das colunas mudar, o INSERT continua correto.
- `DATE'2020-03-10'` converte texto em data (formato ano-mês-dia).
- Texto sempre entre **aspas simples** `'...'`. Aspas duplas, em vários bancos, significam nome de coluna.

### Verificação de duplicados

```sql
SELECT id_motorista, COUNT(*) AS qtd
FROM workspace.silver.motoristas
GROUP BY id_motorista
HAVING COUNT(*) > 1
```

Resultado vazio = nenhum id repetido ✅.

### WHERE × HAVING

|                           | WHERE                   | HAVING                   |
| ------------------------- | ----------------------- | ------------------------ |
| Filtra                    | **linhas**              | **grupos**               |
| Quando                    | **antes** do `GROUP BY` | **depois** do `GROUP BY` |
| Pode usar `COUNT`, `SUM`? | Não                     | Sim                      |

Ordem em que o SQL "pensa": `FROM → WHERE → GROUP BY → HAVING → SELECT → ORDER BY`.

```sql
SELECT modelo, COUNT(*) AS qtd
FROM workspace.silver.veiculos
WHERE ano >= 2018     -- 1º descarta linhas antigas
GROUP BY modelo       -- 2º agrupa
HAVING COUNT(*) > 1   -- 3º filtra grupos
```

---

## 4. Organização de notebooks

**Regra:** um notebook por **etapa do pipeline**, não por tabela. O número indica a ordem de execução.

```
notebooks/
  00_setup        → schemas e volume (1 vez)
  01_cadastros    → motoristas, veiculos, viagens
  02_bronze       → ingestão do sensor (futuro)
  03_silver       → limpeza
  04_gold         → KPIs de fadiga
```

**Estrutura interna:** título → seção → **cria → insere → verifica**. Células de teste são apagadas depois de usadas, para não voltarem num "Run all".

**Células Markdown:** `%md` transforma a célula em texto formatado. `#` = título, `##` = subtítulo.

**Prefixos de commit usados:**
| Prefixo | Quando |
|---|---|
| `feat:` | Algo novo (tabela, notebook) |
| `fix:` | Correção |
| `docs:` | Documentação |
| `refactor:` | Reorganização sem mudar o resultado |

### Atalhos do notebook

| Tecla               | Efeito                            |
| ------------------- | --------------------------------- |
| **Enter**           | Nova linha (para escrever)        |
| **Tab / Shift+Tab** | Indenta / desindenta              |
| **Ctrl+Enter**      | **Executa** e fica na célula      |
| **Shift+Enter**     | **Executa** e pula para a próxima |

---

## 5. A tabela viagens: TIMESTAMP e NULL

```sql
CREATE TABLE IF NOT EXISTS workspace.silver.viagens (
    id_viagem     INT       NOT NULL,
    id_motorista  INT       NOT NULL,
    id_veiculo    INT       NOT NULL,
    origem        STRING,
    destino       STRING,
    data_inicio   TIMESTAMP NOT NULL,
    data_fim      TIMESTAMP,
    distancia_km  FLOAT,
    peso_total_kg INT,
    CONSTRAINT pk_viagens PRIMARY KEY (id_viagem),
    CONSTRAINT fk_viagens_motorista FOREIGN KEY (id_motorista)
        REFERENCES workspace.silver.motoristas (id_motorista),
    CONSTRAINT fk_viagens_veiculo FOREIGN KEY (id_veiculo)
        REFERENCES workspace.silver.veiculos (id_veiculo)
)
```

| Trecho                       | Função                                                                |
| ---------------------------- | --------------------------------------------------------------------- |
| `FOREIGN KEY (id_motorista)` | Declara a coluna como FK                                              |
| `REFERENCES tabela (coluna)` | Diz para onde ela aponta                                              |
| `TIMESTAMP`                  | Data + hora → essencial para fadiga (turno noturno, horas ao volante) |
| `data_fim` sem `NOT NULL`    | NULL = viagem **em andamento**; vazio aqui é informação, não erro     |

`TIMESTAMP'2026-12-01 06:00:00'` converte texto em data e hora. Internamente é `aaaa-mm-dd hh:mm:ss`; `dd/mm/aaaa` é só exibição.

---

## 6. JOIN e LEFT JOIN

### INNER JOIN — só quem tem par

```sql
SELECT vi.id_viagem, mo.nome AS motorista, ve.placa, ve.modelo,
       vi.origem, vi.destino, vi.data_inicio
FROM workspace.silver.viagens    AS vi
JOIN workspace.silver.motoristas AS mo ON vi.id_motorista = mo.id_motorista
JOIN workspace.silver.veiculos   AS ve ON vi.id_veiculo   = ve.id_veiculo
ORDER BY vi.id_viagem
```

- `AS vi` = **apelido** da tabela. `vi.origem` = coluna `origem` da tabela `viagens`.
- `ON` = **regra de ligação: FK = PK**.
- Sempre prefixe colunas com o apelido (`vi.data_fim`) para evitar erro de **ambiguidade**.

### LEFT JOIN — todos da esquerda, mesmo sem par

Sem par, as colunas da outra tabela vêm `NULL`. Uso clássico: **caçar órfãos** (verificação de FK).

```sql
SELECT vi.id_viagem, vi.id_motorista
FROM workspace.silver.viagens AS vi
LEFT JOIN workspace.silver.motoristas AS mo ON vi.id_motorista = mo.id_motorista
WHERE mo.id_motorista IS NULL
```

- Testar vazio: **`IS NULL`**, nunca `= NULL`.
- Resultado vazio = toda viagem tem motorista válido ✅.

|                | INNER JOIN  | LEFT JOIN                |
| -------------- | ----------- | ------------------------ |
| Linhas sem par | Descartadas | Mantidas, com NULL       |
| Uso típico     | Relatórios  | Auditoria / achar órfãos |

### Agregação com JOIN

```sql
SELECT vi.id_motorista, mo.nome,
       COUNT(*)              AS qtd_viagens,
       SUM(vi.peso_total_kg) AS carga_total_kg
FROM workspace.silver.viagens AS vi
JOIN workspace.silver.motoristas AS mo ON vi.id_motorista = mo.id_motorista
GROUP BY vi.id_motorista, mo.nome
ORDER BY qtd_viagens DESC
```

**Regra:** toda coluna do SELECT que **não** é agregação (`COUNT`, `SUM`, `AVG`...) precisa estar no `GROUP BY`.

---

## 7. Cola de comandos SQL

| Comando                                | Faz                                  |
| -------------------------------------- | ------------------------------------ |
| `CREATE TABLE IF NOT EXISTS`           | Cria tabela (se não existir)         |
| `INSERT INTO ... (colunas) VALUES`     | Insere linhas                        |
| `SELECT ... FROM`                      | Consulta                             |
| `WHERE`                                | Filtra linhas                        |
| `GROUP BY`                             | Agrupa                               |
| `COUNT(*)`, `SUM(col)`                 | Conta / soma por grupo               |
| `HAVING`                               | Filtra grupos                        |
| `ORDER BY col DESC`                    | Ordena (DESC = maior → menor)        |
| `AS`                                   | Apelido de coluna ou tabela          |
| `JOIN ... ON`                          | Junta tabelas por uma regra          |
| `LEFT JOIN`                            | Junta mantendo todos da esquerda     |
| `IS NULL` / `IS NOT NULL`              | Testa vazio                          |
| `DELETE FROM ... WHERE`                | Apaga linhas (**sempre** com WHERE!) |
| `DESCRIBE HISTORY`                     | Versões da tabela Delta              |
| `RESTORE TABLE ... TO VERSION AS OF n` | Volta a tabela a uma versão          |

---

## 8. Erros que você enfrentou (e como resolveu)

| Situação                                      | Causa                                                   | Solução                                                                         |
| --------------------------------------------- | ------------------------------------------------------- | ------------------------------------------------------------------------------- |
| IDs 1–4 triplicados em `motoristas`           | Shift+Enter executou o INSERT várias vezes              | `DESCRIBE HISTORY` → `RESTORE TABLE ... TO VERSION AS OF 0` → INSERT uma vez só |
| Duplicado entrou mesmo com PK                 | PK é informativa no Databricks                          | Verificação com `GROUP BY ... HAVING COUNT(*) > 1`                              |
| Viagem com motorista 99 entrou                | FK é informativa                                        | Verificação com `LEFT JOIN ... IS NULL`                                         |
| Notebook `02_veiculos` separado               | Um notebook por tabela                                  | Unido ao `01_cadastros` (`refactor:`)                                           |
| `NULL'2026-12-09 18:20:00'`                   | Sintaxe misturada                                       | Usar só `NULL` ou `TIMESTAMP'...'`                                              |
| `data_fim` sem apelido numa consulta com JOIN | Risco de ambiguidade se outra tabela tiver coluna igual | Prefixar: `vi.data_fim`                                                         |
| `:` travando o terminal                       | `git log` em modo rolagem                               | Tecla **q**                                                                     |

**Lição:** rodar o mesmo INSERT duas vezes duplica dados. Comandos que podem rodar várias vezes sem efeito colateral são chamados de **idempotentes** — vamos usar `MERGE` para isso.

---

## 9. Pendências de qualidade de dados

Casos reais encontrados nos dados do projeto. **Não corrigir** — serão testes das regras de qualidade:

| #   | Tabela     | Registro          | Regra violada                                     |
| --- | ---------- | ----------------- | ------------------------------------------------- |
| 1   | motoristas | id 7 — Maria Rosa | CNH com 10 dígitos (deve ter 11)                  |
| 2   | viagens    | id 4              | Carga 5.000 kg > capacidade 4.500 kg do veículo 4 |
| 3   | viagens    | id 9              | Carga 5.000 kg > capacidade 2.000 kg do veículo 9 |
| 4   | viagens    | id 10             | Motorista 11 está inativo (`ativo = false`)       |

Consulta base para o item 2/3:

```sql
SELECT vi.id_viagem, ve.placa, vi.peso_total_kg, ve.capacidade_kg
FROM workspace.silver.viagens AS vi
JOIN workspace.silver.veiculos AS ve ON vi.id_veiculo = ve.id_veiculo
WHERE vi.peso_total_kg > ve.capacidade_kg
```

---

## 10. Glossário

| Termo                      | Significado                                              |
| -------------------------- | -------------------------------------------------------- |
| **Git folder**             | Pasta do Databricks ligada a um repositório Git          |
| **Branch**                 | Linha de trabalho paralela no Git (`main` é a principal) |
| **Menor privilégio**       | Dar só o acesso necessário                               |
| **Entidade / Atributo**    | Coisa registrada (tabela) / característica (coluna)      |
| **PK**                     | Identifica cada linha de forma única                     |
| **FK**                     | Aponta para a PK de outra tabela                         |
| **Cardinalidade 1:N**      | Um registro de um lado liga-se a vários do outro         |
| **Normalização**           | Separar dados para evitar repetição                      |
| **Fato / Dimensão**        | Acontecimentos / descrições de quem e o quê              |
| **Constraint informativa** | Regra que documenta mas não bloqueia                     |
| **NULL**                   | Ausência de valor                                        |
| **JOIN / LEFT JOIN**       | Junta tabelas só com pares / mantendo todos da esquerda  |
| **Registro órfão**         | Linha cuja FK aponta para algo que não existe            |
| **Agregação**              | Cálculo sobre um grupo (COUNT, SUM, AVG)                 |
| **Idempotente**            | Pode rodar várias vezes com o mesmo resultado            |
| **Refactor**               | Reorganizar código sem mudar o resultado                 |

---

## 11. Autoavaliação

Tente responder antes de ler a resposta.

**1. Qual a diferença entre a pasta comum e a Git folder?**

> A Git folder está ligada a um repositório do GitHub, tem `.git` e branch, e permite commit/push/pull. A pasta comum não tem histórico.

**2. O que fazer antes de começar a editar no Databricks ou no VS Code?**

> Pull, para trazer o que foi enviado pelo outro ambiente e evitar conflito.

**3. Você editou um notebook no Databricks e deu Commit & Push. Como vê a mudança no computador?**

> `git pull` no VS Code. (`git status` só olha o local.)

**4. Uma PK precisa ser sequencial?**

> Não. Precisa ser única e não vazia.

**5. Por que a PK não impediu um id duplicado?**

> No Databricks, PK e FK são informativas. Só `NOT NULL` bloqueia. A unicidade é verificada no pipeline.

**6. Por que `cnh` é STRING e não INT?**

> Pode começar com zero e não se faz conta com ela.

**7. Por que não dá para escrever `WHERE COUNT(*) > 1`?**

> O WHERE roda antes do agrupamento; a contagem ainda não existe. Use HAVING.

**8. No `ON vi.id_motorista = mo.id_motorista`, quem é FK e quem é PK?**

> `vi.id_motorista` é a FK; `mo.id_motorista` é a PK.

**9. Como encontrar viagens com motorista inexistente?**

> `LEFT JOIN motoristas ... WHERE mo.id_motorista IS NULL`.

**10. Por que uma consulta com `SELECT mo.nome, COUNT(*)` sem `GROUP BY mo.nome` dá erro?**

> Toda coluna não agregada do SELECT precisa estar no GROUP BY.

**11. Rodei um INSERT duas vezes. Como desfazer?**

> `DESCRIBE HISTORY` para achar a versão anterior e `RESTORE TABLE ... TO VERSION AS OF n`. (Ou `DELETE` com WHERE preciso.)

**12. Por que organizar notebooks por etapa e não por tabela?**

> O número indica a ordem do pipeline; por tabela, o projeto vira dezenas de notebooks sem sequência lógica.

---

## 12. O que vem no Módulo 2

**Simulador do sensor** — gerar a telemetria que alimenta a Bronze.

- [ ] Escrever em Python um simulador de sensor embarcado (velocidade, frenagem, horas ao volante, sinais de fadiga)
- [ ] Ligar cada evento a uma viagem real da tabela `silver.viagens` (FK `id_viagem`)
- [ ] Gerar eventos em JSON com **erros propositais** (campos vazios, valores impossíveis, duplicados)
- [ ] Enviar os arquivos para o Volume `workspace.bronze.landing`
- [ ] Revisão: explicar por que o dado bruto chega como arquivo, e não direto numa tabela

---

_Material de estudo · Projeto Frota Telemetria · Janeiro de 2027_
