# Inteligência Comercial para Leasing de Caminhões

Projeto acadêmico e de portfólio que simula operações de receita (RevOps) para uma empresa fictícia de leasing de caminhões nos Estados Unidos. Os leads e resultados são sintéticos; não representam conversões observadas em uma operação real.

## Componentes

- **Gerador real:** `..\faker\faking.py` gera entre 10 mil e 15 mil leads históricos e grava na tabela `leads`. A pasta `faker` precisa permanecer irmã desta pasta para o script importar as regras compartilhadas em `pycodes\business_rules.py`.
- **Placeholder:** `pycodes\faking-placeholder.py` contém a versão sem conexão configurada, e `gerar_lote_leads(...)` devolve um DataFrame em memória. A execução direta ainda chama a rotina de inserção, que não tem um `engine` configurado; use a função por um chamador Python.
- **Dashboard:** `pycodes\dashboard.py` consulta PostgreSQL e mostra visão executiva, análise geográfica, ICP, gap financeiro, desempenho operacional e previsões de ML. Atualiza a página a cada 30 segundos e oferece recomendações via Gemini.
- **Regras compartilhadas:** `pycodes\business_rules.py` centraliza o cálculo de ganho previsto, a elegibilidade e a probabilidade de qualificação. O gerador real, placeholder, ETL e simulador usam esse módulo.
- **Esquema:** `schemas.sql` cria a tabela e índices para PostgreSQL.

## Regras de negócio simuladas

- Ganho previsto: `milhas × multiplicador do trailer × multiplicador da rota × (1 − 5% × dias de folga) × 1,20`.
- Multiplicadores de trailer: Dry Van 0,83; Flatbed 1,30; Reefer 1,10.
- Multiplicadores de rota: OTR 1,20; Regional 0,90; Local 0,65.
- A qualificação considera ganho previsto em relação à expectativa do motorista, situação de emprego, experiência, estado e mês da simulação.
- Leads com menos de 1 ou mais de 30 anos de CDL, ou dos estados AK e HI, não se qualificam.
- A qualificação gerada é uma amostra aleatória baseada nessa probabilidade. O dashboard também mostra a probabilidade da regra comercial como referência para a previsão do modelo.

Essas regras são hipóteses acadêmicas criadas para demonstrar análise de dados. Não são recomendações de crédito ou critérios validados com dados de clientes reais.

## Configuração

1. Use Python 3.9 ou superior.
2. Instale as dependências na raiz do projeto:

   ```powershell
   pip install -r .\requirements.txt
   ```

3. Crie um banco PostgreSQL e execute `schemas.sql` no mesmo banco usado pelo gerador real.
4. Crie `.streamlit\secrets.toml` na raiz do projeto para configurar o dashboard:

   ```toml
   DB_URI = "postgresql+psycopg://USUARIO:SENHA@HOST:PORTA/NOME_DO_BANCO"
   GEMINI_API_KEY = "SUA_CHAVE_GEMINI"
   ```

   O dashboard exige `DB_URI` apontando para o mesmo banco do gerador e usa SSL. `GEMINI_API_KEY` é necessária somente para solicitar recomendações de IA. O `.gitignore` exclui esse arquivo local. A documentação do Streamlit explica [como configurar secrets locais](https://docs.streamlit.io/develop/concepts/connections/secrets-management).

5. Mantenha `faker` e `finalHarveProject` como pastas irmãs. O gerador real usa a conexão definida no próprio arquivo `..\faker\faking.py`; o dashboard usa `DB_URI` do `secrets.toml`.

## Executar

No PowerShell, a partir da raiz de `finalHarveProject`:

1. Gere e grave os leads:

   ```powershell
   python ..\faker\faking.py
   ```

   O script pergunta se deve limpar os dados existentes. Responder `s` executa `TRUNCATE TABLE leads RESTART IDENTITY`; depois, o script pergunta se deve inserir dados. Responder `n` à primeira pergunta mantém os dados existentes e segue para a geração.

2. Inicie o dashboard em outro terminal:

   ```powershell
   streamlit run .\pycodes\dashboard.py
   ```

3. Abra `http://localhost:8501`.

O arquivo `pycodes\scheduler.py` não faz parte da versão atual. O gerador real executa uma carga em lote e não roda continuamente.

## Estrutura

```text
MiCursito/
├── faker/
│   └── faking.py
└── finalHarveProject/
    ├── .streamlit/
    ├── pycodes/
    │   ├── business_rules.py
    │   ├── dashboard.py
    │   └── faking-placeholder.py
    ├── requirements.txt
    └── schemas.sql
```

## Autor

Victor Gabriel Santos da Fé<br>
[LinkedIn](https://www.linkedin.com/in/victor-da-fe/) · [victordafe49@gmail.com](mailto:victordafe49@gmail.com)
