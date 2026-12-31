# COMO ESTÁ FUNCIONANDO O PROJETO

O projeto inclui aprendizado em engenharia de dados passando por todas as ferramentas utilizadas no mercado como Git, GitHub, Pyspark, Python, SQL e Databricks, além de passar por arquitetura de dados.

## A ARQUITETURA

1 - Sensor: Utilizado Python para enviar eventos à landing (volume do catálogo) simulando equipamento de telemetria instalado em um veículo. Todos os dados são fictícios e aleatórios.

2 - Os dados são enviados ao databricks seguindo no catálogo > workspace.bronze > volume (landing) > autoloader > tabela delta da bronze. A escolha do databricks se deu pela facilidade de armazenamento entre Data Lake e Warehouse. E arquivos salvos em Volumes, dentro do Schema bronze, baseado em arquitetura medalhão.

3 - No Workspace é utilizado frota-telemetria para a escrita de códigos python e manipulação dos dados em SQL, bem como criação das tabelas. O Git e GitHub fará o versionamento e README do projeto.

4 - Com os dados recebidos, são tratados, na workspace.silver, como limpeza, enriquecimento, duplicados, tipagem, padronização e aplicação de merge (simulando uma empresa de fornecimento de dados IoT telemetria).

5 - Os dados são disponibilizados no schema da gold, workspace.gold, nosso database confiável disponibilizado para consumo entre os analistas e cientistas de dados da empresa. Aqui estarão as etapas de KPIs e regras de negócio.

6 - Os dashboards serão criados baseados na camada gold, com os dados já tratados e estruturados para Analytics e projetos de Datascience, respondendo aos principais requisitos de negócio do setor de frotas e segurança operacional.

## BRONZE, SILVER E GOLD

Conceito de arquitetura medalhão.
Basicamente estruturado em três níveis de database para disponibilização onde:

> > Bronze - Camada que recebe dados brutos. Database com estrutura da tabela delta que é composta em autolader do Volume (Seja em formato Parquet, Json, CSVs e afins). Ele também armazena o dado original para auditoria.

> > Silver - Camada/Schema em que os dados são tratados, processo de ETL ocorre e regras são definidas para estes tratamentos

> > Gold - Camada onde datasets são disponibilizados para consumo por diferentes times, com tabelas estruturadas, dados limpos e confiáveis com alta qualidade.

## WORKSPACE x CATALOG

No Databricks, WORKSPACE é o espaço de trabalho onde setamos as configurações dos databases. Escrevemos os códigos como Python ou SQL para criação de tabelas e tratamento de dados.
Já o CATALOG, é onde estão os dados. Apesar de conter um nome chamado workspace, é um espaço de trabalho dentro do catálogo, mas onde estão nossos database, tabelas e volumes.
