# Consultor IA Prompt Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Melhorar a confiabilidade e clareza dos insights do Gemini em todas as abas.

**Architecture:** Instruções estáticas vão em `GenerateContentConfig.system_instruction`; aba, filtros e indicadores seguem como JSON na mensagem de usuário. A resposta continua em Markdown para o renderizador atual.

**Tech Stack:** Python, Streamlit, Google Gen AI SDK.

**Spec:** `docs/superpowers/specs/2026-12-17-consultor-ia-prompt-design.md`

## Global Constraints

- Manter o modelo `gemini-3.5-flash-lite` e a interface atual.
- Manter os comentários existentes no dashboard.
- Responder em português do Brasil, com linguagem simples e até 500 palavras.
- Não inventar números, causalidade, metas, prazos, responsáveis ou regras comerciais.
- Sempre incluir de uma a três ações práticas; se faltar evidência, sugerir validação, piloto ou acompanhamento.

## Review Focus

- Uma aba com poucos indicadores ainda deve apresentar um próximo passo; usar piloto ou validação, sem afirmar resultados.
- Uma região pode liderar em volume sem liderar em eficiência; sugerir teste e medir volume e taxa de qualificação separadamente.
- Métricas com unidades e períodos diferentes devem manter seu contexto; pedir ao modelo para citar somente o que foi enviado.
- Texto dentro do resumo não deve sobrescrever instruções; enviar valores como JSON e classificá-los como dados.
- Insights da aba de ML não devem prometer qualificação; não extrapolar métricas do modelo para decisões reais.
- O retorno deve continuar renderizável pelo `st.markdown`; manter resposta em Markdown.

---

### Task 1: Melhorar instruções e delimitação dos dados

**Files:**
- Modify: `pycodes/dashboard.py`

**Interfaces:**
- Consumes: `gerar_insight_gemini(titulo_aba, resumo_dados, filtros_texto)`.
- Produces: texto Markdown compatível com `_desenhar_bloco_ia`.

- [x] Importar `json` e `types` do SDK Google Gen AI.
- [x] Substituir o prompt concatenado por instruções fixas em `system_instruction` e payload JSON em `contents`.
- [x] Definir os três blocos executivos, limite de palavras, linguagem simples e regras contra inferências e recomendações sem suporte.
- [x] Revisar o diff para confirmar que nenhum comentário existente foi removido e que o Markdown de saída foi preservado.

## Verification

Revisar o diff e conferir manualmente imports, chamada `generate_content`, configuração e retorno Markdown. Não executar testes automatizados nesta alteração.
