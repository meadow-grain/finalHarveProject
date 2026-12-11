-- Criação da tabela principal de leads de motoristas
CREATE TABLE IF NOT EXISTS leads (
    id SERIAL PRIMARY KEY,
    nome VARCHAR(150) NOT NULL,
    estado VARCHAR(10) NOT NULL,
    anos_cdl INTEGER NOT NULL,
    trailer VARCHAR(50) NOT NULL,
    rota VARCHAR(50) NOT NULL,
    dor_cliente VARCHAR(100),
    milhas INTEGER NOT NULL,
    folgas INTEGER NOT NULL,
    empregado INTEGER NOT NULL DEFAULT 0, -- 0 = Desempregado | 1 = Empregado
    expectativa_ganho NUMERIC(10, 2) NOT NULL,
    previsao_ganho NUMERIC(10, 2) NOT NULL,
    qualificou INTEGER NOT NULL DEFAULT 0, -- 0 = Reprovado | 1 = Qualificado
    criado_em TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- Índices para acelerar os filtros por período e agrupamentos geográficos do painel
CREATE INDEX IF NOT EXISTS idx_leads_criado_em ON leads (criado_em);
CREATE INDEX IF NOT EXISTS idx_leads_estado ON leads (estado);
CREATE INDEX IF NOT EXISTS idx_leads_qualificou ON leads (qualificou);