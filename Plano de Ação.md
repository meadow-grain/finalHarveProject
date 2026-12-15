# Plano de Ação — Projeto de Inteligência Comercial para Leasing

## Objetivo

Evoluir o projeto para uma apresentação acadêmica clara e reproduzível. O plano prioriza coerência entre documentação, gerador e dashboard; regras de negócio explicáveis; avaliação honesta dos modelos; e uma demonstração que possa ser executada sem depender de um banco remoto.

## Estado atual observado

- `pycodes/dashboard.py` contém seis áreas: visão executiva, inteligência geográfica, perfil de cliente ideal, gap financeiro, desempenho operacional e previsões com aprendizado de máquina.
- O dashboard lê a tabela `leads` inteira do PostgreSQL, atualiza a página a cada 30 segundos, limpa os dados em memória e oferece recomendações via Gemini.
- `schemas.sql` define a tabela e índices PostgreSQL. `requirements.txt` também lista `psycopg[binary]`.
- `pycodes/faking-placeholder.py` gera dados sintéticos sem conexão configurada com banco. O gerador real está na pasta irmã `faker` e usa regras e distribuições próprias.
- O README ainda descreve MySQL, `PyMySQL` e um `scheduler.py`, que não existe na árvore atual. Assim, as instruções de execução não correspondem ao projeto presente.
- O gerador real e o placeholder divergem em volume, período simulado, proporções de anomalias e fórmulas. A previsão do placeholder não aplica o mesmo fator de 1,20 usado pelo dashboard e pelo gerador real.
- A qualificação é sintética e segue regras programadas. O modelo aprende padrões desses dados; seus resultados não demonstram desempenho em leads reais.

## Prioridades

### Fase 1 — Tornar o projeto coerente e fácil de demonstrar

1. **Definir uma fonte canônica do gerador.** Explicar no README qual versão é usada na demonstração e manter o placeholder seguro para compartilhamento. Registrar diferenças intencionais entre as versões, ou consolidar a lógica em um único módulo sem credenciais embutidas.
2. **Atualizar o README.** Corrigir banco, driver, comandos, porta, variáveis de configuração e descrição das funcionalidades. Remover o passo do scheduler ou recriar um agendador explícito. Explicar que os leads são fictícios e como iniciar uma demonstração local.
3. **Unificar as regras financeiras.** Colocar cálculo de ganho e critérios de qualificação em funções compartilhadas. A mesma entrada deve produzir o mesmo resultado no gerador, no ETL e no simulador do dashboard.
4. **Reproduzir cenários.** Adicionar semente aleatória configurável, tamanho da carga, janela temporal e controle de anomalias. Registrar parâmetros do cenário para repetir gráficos e resultados durante a apresentação.
5. **Preparar modo de demonstração.** Permitir carregar uma amostra local gerada, sem exigir conexão externa. Mostrar claramente se a aplicação usa dados de demonstração ou banco.

**Critério de conclusão:** uma pessoa consegue instalar dependências, iniciar o gerador de demonstração e abrir o dashboard seguindo somente o README; uma mesma semente reproduz a mesma base.

### Fase 2 — Descartada

Esta fase foi retirada do escopo por decisão do usuário. O projeto permanece focado em qualificação binária; não serão acrescentadas etapas de funil, fatores externos ou novas regras de negócio.

### Fase 3 — Melhorar análise e validade dos modelos

1. **Foco do modelo.** A classificação estima qualificação. A previsão de ganho permanece secundária, e não há previsão de etapas posteriores do pipeline.
2. **Separar treino, validação e teste no tempo.** O dashboard usa os 70% mais antigos para treino, os 15% seguintes para escolher o limiar e os 15% mais recentes para a avaliação final.
3. **Equilibrar precisão e recall.** O limiar é escolhido pela maior F1 na validação; em caso de empate, a precisão decide. O teste final mostra precisão, recall, F1, average precision, curva precisão-recall e matriz de confusão.
4. **Comparar com a regra comercial atual.** A regra serve como baseline, usando seu próprio limiar escolhido na validação. As regras de negócio permanecem inalteradas.
5. **Implementar o Desafio 6.** Exibir matriz de correlação entre as principais features e um gráfico com os períodos de treino, validação e teste. A correlação é calculada somente no treino.
6. **Explicar limites e próximos passos.** Os dados e rótulos são sintéticos; o resultado mede recuperação dos padrões simulados, não conversão real. A auditoria de variáveis que participam das regras e a validação com dados reais continuam como trabalho futuro.

**Critério de conclusão:** a apresentação informa o recorte temporal, o limiar, o baseline, as métricas e os limites do experimento. A classificação de qualificação é o resultado principal.

### Fase 4 — Desempenho, qualidade e acabamento

1. **Reduzir leituras desnecessárias — aplicado.** A consulta lista apenas as colunas usadas. O filtro por período no SQL ficou como evolução: a interface oferece qualquer período histórico e compara com a janela anterior, então a leitura completa preserva esses controles sem adicionar complexidade.
2. **Aplicar cache com frescor explícito — aplicado.** A consulta e o ETL são cacheados juntos por 25 segundos; o painel informa o horário da carga, atualiza automaticamente a cada 30 segundos e oferece atualização manual.
3. **Separar responsabilidades — aplicado em partes.** Regras comerciais e validação dos modelos já estão em módulos próprios. A interface e o ETL permanecem juntos para evitar uma refatoração ampla nesta entrega.
4. **Validar o esquema — mantido como evolução.** O schema já possui chave primária e índices de data, estado e qualificação. Novas restrições ou índices ficam para quando forem medidos contra dados e consultas maiores; nenhuma regra de negócio foi alterada.
5. **Adicionar qualidade automatizada — aplicado em partes.** A suíte existente cobre regras comerciais e validação dos modelos. Testes isolados do ETL ficam para uma futura extração do pipeline, evitando acoplar testes ao carregamento do dashboard e do banco.
6. **Tratar falhas com clareza — aplicado.** O painel orienta a configuração de `DB_URI`, falhas de leitura e uso de `GEMINI_API_KEY` sem exibir detalhes internos da conexão.
7. **Melhorar apresentação — aplicado em partes.** O painel informa a atualização dos dados e já define os KPIs nos textos de ajuda. O Desafio 7 foi marcado acima do mapa geográfico existente, sem alterar o gráfico.

**Critério atendido nesta entrega:** interações reutilizam dados carregados recentemente, há recarga manual e mensagens práticas para falhas comuns. Consultas agregadas e mudanças no schema permanecem para quando o volume justificar.

## Ordem recomendada

| Ordem | Entrega | Valor para a apresentação | Esforço relativo |
|---|---|---:|---:|
| 1 | Corrigir README e definir gerador canônico | Alto | Baixo |
| 2 | Unificar fórmula e critérios de qualificação | Alto | Médio |
| 3 | Tornar a geração reproduzível e preparar modo local | Alto | Médio |
| 4 | Ampliar validação temporal e documentar limites do ML | Muito alto | Médio |
| 5 | Otimizar leituras, modularizar e ampliar validação | Médio | Médio/alto |

## Roteiro de apresentação sugerido

1. **Problema:** como priorizar leads de owner-operators para leasing.
2. **Dados:** gerador sintético, parâmetros controlados e anomalias intencionais.
3. **Regra comercial:** apresentar os critérios atuais de qualificação, sem alterá-los.
4. **Painel:** perfil, regiões, gap financeiro e desempenho operacional como contexto; priorizar qualificação.
5. **Experimento analítico:** comparação com a regra-base, métricas de classificação, matriz de correlação e separação temporal dos dados.
6. **Limitações e próximos passos:** dados sintéticos, padrões programados e necessidade de validação futura com dados reais.

## Referências técnicas

- [Streamlit — `st.cache_data`](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.cache_data): cache para consultas, transformações e dados, com expiração configurável.
- [scikit-learn — avaliação de modelos](https://scikit-learn.org/stable/model_selection.html): seleção, validação e avaliação de modelos.
- [scikit-learn — métricas de classificação](https://scikit-learn.org/stable/modules/model_evaluation.html): métricas para avaliar classificadores.

As referências orientam as recomendações técnicas. As regras comerciais propostas são hipóteses de projeto acadêmico e precisam ser identificadas como tais.
