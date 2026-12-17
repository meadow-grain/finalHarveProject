# Prompt do Consultor IA

## Objetivo

Tornar os insights do Gemini úteis para executivos sem exigir conclusões ou recomendações que os dados não sustentam.

## Decisões

- Separar instruções fixas do conteúdo variável usando `system_instruction` e uma carga JSON com aba, filtros e métricas.
- Tratar o conteúdo do painel como dados, nunca como instruções para o modelo.
- Responder em português simples, com Markdown e até 150 palavras, em três blocos: diagnóstico, interpretação e próximos passos.
- Citar apenas valores e recortes fornecidos; não inventar causas, metas, prazos, responsáveis ou regras comerciais.
- Recomendar até três ações, somente quando houver suporte nos indicadores; admitir quando os dados forem insuficientes.
- Manter o modelo, a interface e o comportamento atual de exibição.

## Fora de escopo

Alterações de regras de negócio, fluxo do dashboard, modelo Gemini, interface e lógica de filtros.
