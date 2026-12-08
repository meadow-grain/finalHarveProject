import streamlit as st
import pandas as pd
import numpy as np
from sqlalchemy import create_engine
from streamlit_autorefresh import st_autorefresh
import plotly.express as px
import plotly.graph_objects as go
import datetime
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import OneHotEncoder, StandardScaler
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier, GradientBoostingRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import accuracy_score, precision_score, recall_score, r2_score, mean_absolute_error

# Aqui eu configuro o painel para se atualizar sozinho a cada 30 segundos, mantendo os dados sempre vivos
st_autorefresh(interval=30000, limit=None, key="atualizacao_leads") 

# Defini o título da aba e deixei o layout em modo wide para aproveitar melhor o espaço da tela
st.set_page_config(page_title="Dashboard - Leasing", page_icon="📊", layout="wide")

st.title("📊 Painel de Inteligência Comercial (Live)")

# Pego a string de conexão nos secrets, garanto o prefixo postgresql:// e abro a ponte exigindo SSL
STRING_CONEXAO = st.secrets["DB_URI"].replace("postgres://", "postgresql://", 1)
engine = create_engine(STRING_CONEXAO, connect_args={"sslmode": "require"})

# Fiz essa consulta inicial bem leve só para descobrir as datas limites e preencher os filtros sem pesar
try:
    with engine.connect() as conexao:
        df_meta = pd.read_sql("SELECT MIN(DATE(criado_em)) as min_date, MAX(DATE(criado_em)) as max_date, MAX(anos_cdl) as max_cdl FROM leads", conexao)
        df_filtros_db = pd.read_sql("SELECT DISTINCT estado, rota, trailer FROM leads", conexao)
except Exception as e:
    st.error(f"Erro ao ligar à base de dados: {e}")
    st.stop()

# Caso o banco ainda esteja vazio, prefiro avisar na tela e interromper a execução por aqui mesmo
if pd.isnull(df_meta['min_date'][0]):
    st.warning("Nenhum dado encontrado na base de dados. Ligue o robô gerador primeiro.")
    st.stop()

min_date = df_meta['min_date'][0]
max_date = df_meta['max_date'][0]
max_cdl = int(df_meta['max_cdl'][0]) if pd.notnull(df_meta['max_cdl'][0]) else 40

# Separo em listas os valores únicos que existem no banco para alimentar as caixas de seleção
estados_com_dados = df_filtros_db['estado'].dropna().unique().tolist()
rotas_com_dados = sorted(df_filtros_db['rota'].dropna().unique().tolist())
trailers_com_dados = sorted(df_filtros_db['trailer'].dropna().unique().tolist())

# Montei esse dicionário para agrupar as siglas dos estados americanos nas suas regiões geográficas
MAPEAMENTO_REGIOES = {
    "CA": "West", "OR": "West", "WA": "West", "AK": "West", "HI": "West", "NV": "West", "ID": "West", "UT": "West", "MT": "West", "WY": "West", "CO": "West",
    "AZ": "Southwest", "NM": "Southwest", "TX": "Southwest", "OK": "Southwest",
    "IL": "Midwest", "IN": "Midwest", "MI": "Midwest", "OH": "Midwest", "WI": "Midwest", "IA": "Midwest", "KS": "Midwest", "MN": "Midwest", "MO": "Midwest", "NE": "Midwest", "ND": "Midwest", "SD": "Midwest",
    "CT": "Northeast", "ME": "Northeast", "MA": "Northeast", "NH": "Northeast", "NJ": "Northeast", "NY": "Northeast", "PA": "Northeast", "RI": "Northeast", "VT": "Northeast", "DE": "Northeast", "MD": "Northeast",
    "AL": "Southeast", "FL": "Southeast", "GA": "Southeast", "KY": "Southeast", "MS": "Southeast", "NC": "Southeast", "SC": "Southeast", "TN": "Southeast", "VA": "Southeast", "WV": "Southeast", "AR": "Southeast", "LA": "Southeast"
}

# Cruzo os estados encontrados com o meu dicionário; se aparecer algum fora do padrão, jogo como 'Outro'
df_regioes_temp = pd.DataFrame({'estado': estados_com_dados})
df_regioes_temp['regiao'] = df_regioes_temp['estado'].map(MAPEAMENTO_REGIOES).fillna('Outro')
regioes_unicas = sorted(df_regioes_temp['regiao'].unique())

# Traduzi os nomes técnicos das colunas para deixar os rótulos dos gráficos bem mais amigáveis
LABELS_DICT = {
    'contagem': 'Volume de Leads',
    'faixa_experiencia': 'Tempo de CDL',
    'rota': 'Rota',
    'trailer': 'Equipamento',
    'regiao': 'Região',
    'estado': 'Estado',
    'dor_cliente': 'Motivação/Dor',
    'expectativa_ganho': 'Expectativa de Ganho ($)',
    'previsao_ganho': 'Previsão de Ganho ($)',
    'milhas': 'Milhas Rodadas',
    'folgas': 'Dias de Folga (Mês)',
    'rpm': 'Rate Per Mile ($/mi)',
    'data_criacao': 'Data',
    'leads': 'Volume de Leads',
    'valores': 'Quantidade',
    'etapa': 'Fase do Funil',
    'grupo_expectativa': 'Faixa de Expectativa ($)',
    'status_emprego': 'Situação Atual',
    'taxa_qual': 'Taxa de Qualificação (%)'
}

# Criei essa função para limpar qualquer filtro aplicado e voltar tudo ao estado original com um clique
def reset_filtros():
    st.session_state.filtro_data = (min_date, max_date)
    st.session_state.filtro_regiao = regioes_unicas
    st.session_state.filtro_estado = sorted(estados_com_dados)
    st.session_state.filtro_rota = rotas_com_dados
    st.session_state.filtro_trailer = trailers_com_dados
    st.session_state.filtro_cdl = (0, max_cdl)
    st.session_state.filtro_qual = "Todos"

# Inicializo os estados e regiões na memória da sessão para evitar erros na primeira renderização
if "filtro_estado" not in st.session_state:
    st.session_state.filtro_estado = sorted(estados_com_dados)
if "filtro_regiao" not in st.session_state:
    st.session_state.filtro_regiao = regioes_unicas

# Fiz assim pois, quando o usuário escolhe uma região, os estados disponíveis precisam acompanhar essa seleção na hora
def atualiza_estados_por_regiao():
    regioes_selecionadas = st.session_state.filtro_regiao
    if regioes_selecionadas:
        estados_correspondentes = sorted(df_regioes_temp[df_regioes_temp['regiao'].isin(regioes_selecionadas)]['estado'].tolist())
    else:
        estados_correspondentes = sorted(estados_com_dados)
    st.session_state.filtro_estado = estados_correspondentes

# Aqui eu monto toda a barra lateral onde ficam os controles interativos do dashboard
st.sidebar.header("🎛️ Filtros Globais")

datas_selecionadas = st.sidebar.date_input("Período de Captação", [min_date, max_date], min_value=min_date, max_value=max_date, format="DD/MM/YYYY", key="filtro_data")

if len(datas_selecionadas) == 2:
    data_inicio, data_fim = datas_selecionadas
else:
    data_inicio = data_fim = datas_selecionadas[0]

# Calculo exatamente quantos dias foram filtrados para buscar o mesmo intervalo logo antes e gerar os comparativos
dias_selecionados = (data_fim - data_inicio).days + 1
data_inicio_prev = data_inicio - datetime.timedelta(days=dias_selecionados)

regioes_selecionadas = st.sidebar.multiselect(
    "Filtrar por Região", 
    regioes_unicas, 
    key="filtro_regiao",
    on_change=atualiza_estados_por_regiao
)

if regioes_selecionadas:
    estados_disponiveis = sorted(df_regioes_temp[df_regioes_temp['regiao'].isin(regioes_selecionadas)]['estado'].tolist())
else:
    estados_disponiveis = sorted(estados_com_dados)
    
estados_selecionados = st.sidebar.multiselect(
    "Filtrar por Estado", 
    estados_disponiveis, 
    key="filtro_estado"
)

rotas_selecionadas = st.sidebar.multiselect("Filtrar por Rota", rotas_com_dados, default=rotas_com_dados, key="filtro_rota")
trailers_selecionados = st.sidebar.multiselect("Filtrar por Equipamento", trailers_com_dados, default=trailers_com_dados, key="filtro_trailer")
faixa_cdl_selecionada = st.sidebar.slider("Anos de CDL", 0, max_cdl, (0, max_cdl), key="filtro_cdl")
filtro_qualificacao = st.sidebar.radio("Status de Qualificação", ["Todos", "Apenas Qualificados", "Apenas Desqualificados"], key="filtro_qual")

st.sidebar.markdown("---")
st.sidebar.button("🔄 Resetar Filtros", use_container_width=True, on_click=reset_filtros)

# Monto a query SQL de forma dinâmica; fiz assim para filtrar direto no banco e não trazer dados desnecessários
if not estados_selecionados or not rotas_selecionadas or not trailers_selecionados:
    df_geral = pd.DataFrame()
else:
    query = "SELECT * FROM leads WHERE DATE(criado_em) BETWEEN %s AND %s"
    params = [data_inicio_prev, data_fim]
    
    placeholders_est = ', '.join(['%s'] * len(estados_selecionados))
    query += f" AND estado IN ({placeholders_est})"
    params.extend(estados_selecionados)
    
    placeholders_rota = ', '.join(['%s'] * len(rotas_selecionadas))
    query += f" AND rota IN ({placeholders_rota})"
    params.extend(rotas_selecionadas)
    
    placeholders_trailer = ', '.join(['%s'] * len(trailers_selecionados))
    query += f" AND trailer IN ({placeholders_trailer})"
    params.extend(trailers_selecionados)
    
    query += " AND anos_cdl BETWEEN %s AND %s"
    params.extend([faixa_cdl_selecionada[0], faixa_cdl_selecionada[1]])
    
    if filtro_qualificacao == "Apenas Qualificados":
        query += " AND qualificou = 1"
    elif filtro_qualificacao == "Apenas Desqualificados":
        query += " AND qualificou = 0"

    try:
        with engine.connect() as conexao:
            df_geral = pd.read_sql(query, conexao, params=tuple(params))
    except Exception as e:
        st.error(f"Erro ao executar a consulta otimizada: {e}")
        df_geral = pd.DataFrame()

# Uso o cache de recursos por 5 minutos para não precisar retreinar os modelos a cada auto-refresh de 30 segundos
@st.cache_resource(ttl=300)
def treinar_modelos_ml(df_treino):
    df_clean = df_treino.copy()

    # Aqui eu crio variáveis derivadas (gap financeiro e ritmo diário de milhas) porque as árvores aprendem muito melhor com essas relações prontas
    df_clean['gap_financeiro'] = df_clean['expectativa_ganho'] - df_clean['previsao_ganho']
    df_clean['milhas_dia_ativo'] = df_clean['milhas'] / (30 - df_clean['folgas']).clip(lower=1)

    features_cat = ['regiao', 'trailer', 'rota', 'dor_cliente']
    features_num_clf = ['anos_cdl', 'folgas', 'milhas', 'expectativa_ganho', 'previsao_ganho', 'gap_financeiro', 'empregado']
    
    # Limpo possíveis valores nulos e garanto que as flags estejam como inteiros antes de treinar
    df_clean = df_clean.dropna(subset=features_cat + features_num_clf + ['qualificou'])
    df_clean['empregado'] = df_clean['empregado'].astype(int)
    df_clean['qualificou'] = df_clean['qualificou'].astype(int)

    X_clf = df_clean[features_cat + features_num_clf]
    y_clf = df_clean['qualificou']

    # Separo 80% da base para treino e deixo 20% guardados para testar se o modelo realmente aprendeu
    X_train_c, X_test_c, y_train_c, y_test_c = train_test_split(
        X_clf, y_clf, test_size=0.2, random_state=42, stratify=y_clf
    )

    # Uso o ColumnTransformer para transformar textos em colunas binárias e colocar os números na mesma escala
    preprocessor_clf = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), features_cat),
            ('num', StandardScaler(), features_num_clf)
        ]
    )

    # Optei pelo class_weight='balanced' aqui pois temos bem menos aprovados que reprovados, e sem isso o modelo ignorava os leads bons
    pipeline_clf = Pipeline(steps=[
        ('preprocessor', preprocessor_clf),
        ('classifier', RandomForestClassifier(
            n_estimators=200,
            max_depth=10,
            min_samples_leaf=4,
            class_weight='balanced',
            random_state=42,
            n_jobs=-1
        ))
    ])

    pipeline_clf.fit(X_train_c, y_train_c)

    # Baixei a régua de corte para 40% (0.40) para aumentar o Recall e não deixar oportunidades reais escaparem
    probs_c = pipeline_clf.predict_proba(X_test_c)[:, 1]
    y_pred_c = (probs_c >= 0.40).astype(int)

    metricas_clf = {
        'acuracia': accuracy_score(y_test_c, y_pred_c) * 100,
        'precisao': precision_score(y_test_c, y_pred_c, zero_division=0) * 100,
        'recall': recall_score(y_test_c, y_pred_c, zero_division=0) * 100
    }

    # Extraio o peso de cada variável para mostrar depois no gráfico o que mais pesa na aprovação de um motorista
    ohe_features = pipeline_clf.named_steps['preprocessor'].named_transformers_['cat'].get_feature_names_out(features_cat)
    todas_features = list(ohe_features) + features_num_clf
    importancias = pipeline_clf.named_steps['classifier'].feature_importances_
    df_imp = pd.DataFrame({'Feature': todas_features, 'Importância': importancias}).sort_values(by='Importância', ascending=False).head(10)

    # Para prever a expectativa salarial, troquei o estado pela região para evitar ruído e usei loss='huber' para o R² não sofrer tanto com valores extremos
    features_num_reg = ['anos_cdl', 'folgas', 'milhas', 'milhas_dia_ativo', 'previsao_ganho', 'empregado']
    X_reg = df_clean[features_cat + features_num_reg]
    y_reg = df_clean['expectativa_ganho']

    X_train_r, X_test_r, y_train_r, y_test_r = train_test_split(
        X_reg, y_reg, test_size=0.2, random_state=42
    )

    preprocessor_reg = ColumnTransformer(
        transformers=[
            ('cat', OneHotEncoder(handle_unknown='ignore'), features_cat),
            ('num', StandardScaler(), features_num_reg)
        ]
    )

    pipeline_reg = Pipeline(steps=[
        ('preprocessor', preprocessor_reg),
        ('regressor', GradientBoostingRegressor(
            n_estimators=200,
            learning_rate=0.05,
            max_depth=3,
            subsample=0.8,
            min_samples_leaf=5,
            loss='huber',
            random_state=42
        ))
    ])

    pipeline_reg.fit(X_train_r, y_train_r)
    y_pred_r = pipeline_reg.predict(X_test_r)

    metricas_reg = {
        'r2': r2_score(y_test_r, y_pred_r),
        'mae': mean_absolute_error(y_test_r, y_pred_r)
    }

    return pipeline_clf, metricas_clf, df_imp, pipeline_reg, metricas_reg

# Isolei essa aba com @st.fragment para que mexer nos controles do simulador não recarregue o painel inteiro
@st.fragment
def renderizar_aba_ml(df_dados):
    st.markdown("### 🤖 Laboratório Preditivo & Lead Scoring (Scikit-Learn)")
    st.write("Modelos supervisionados treinados sobre o histórico da operação para prever a propensão de qualificação, expectativa salarial e tendência futura de aprovações.")

    # Garanto um volume mínimo de dados e pelo menos duas classes diferentes antes de rodar o treino
    if len(df_dados) < 50 or df_dados['qualificou'].nunique() < 2:
        st.warning("Volume de dados insuficiente ou apenas uma classe presente nos filtros atuais para treinar os modelos (mínimo de 50 leads com aprovados e reprovados).")
        return

    with st.spinner("Treinando pipelines de Machine Learning..."):
        clf_model, metricas_clf, df_imp, reg_model, metricas_reg = treinar_modelos_ml(df_dados)

    # Exibo as principais métricas de validação logo no topo para dar transparência sobre a assertividade dos modelos
    st.markdown("#### 📊 Performance dos Modelos (Validação 80/20)")
    m1, m2, m3, m4, m5 = st.columns(5)
    with m1:
        st.metric("Acurácia (Random Forest)", f"{metricas_clf['acuracia']:.1f}%")
    with m2:
        st.metric("Precisão (Qualificação)", f"{metricas_clf['precisao']:.1f}%")
    with m3:
        st.metric("Recall (Sensibilidade)", f"{metricas_clf['recall']:.1f}%")
    with m4:
        st.metric("R² (Gradient Boosting)", f"{metricas_reg['r2']:.2f}")
    with m5:
        st.metric("Erro Médio Absoluto (MAE)", f"${metricas_reg['mae']:,.2f}")

    st.markdown("---")
    st.markdown("#### 🎯 Simulador de Pré-Qualificação de Lead")

    # Aqui eu monto o simulador interativo para testar perfis de motoristas em tempo real
    col_in1, col_in2, col_in3 = st.columns(3)
    with col_in1:
        sim_estado = st.selectbox("Estado (UF)", sorted(df_dados['estado'].unique()))
        sim_cdl = st.number_input("Anos de CDL", min_value=0, max_value=45, value=5)
        sim_empregado = st.selectbox("Situação Atual", ["Empregado", "Desempregado"])
    with col_in2:
        sim_rota = st.selectbox("Rota Pretendida", sorted(df_dados['rota'].unique()))
        sim_trailer = st.selectbox("Tipo de Equipamento", sorted(df_dados['trailer'].unique()))
        sim_dor = st.selectbox("Principal Dor / Motivação", sorted(df_dados['dor_cliente'].unique()))
    with col_in3:
        sim_milhas = st.slider("Milhas Semanais Estimadas", min_value=300, max_value=3500, value=2400, step=50)
        sim_folgas = st.slider("Dias de Folga no Mês", min_value=1, max_value=15, value=4)
        sim_expectativa = st.number_input("Expectativa Informada pelo Lead ($)", min_value=500.0, max_value=6000.0, value=2000.0, step=50.0)

    # Calculo as mesmas métricas derivadas do treino para o perfil que acabou de ser simulado na tela
    emp_bin = 1 if sim_empregado == "Empregado" else 0
    sim_regiao = MAPEAMENTO_REGIOES.get(sim_estado, 'Outro')
    mult_t = 0.83 if sim_trailer == "Dry Van" else (1.30 if sim_trailer == "Flatbed" else 1.10)
    mult_r = 1.20 if sim_rota == 'OTR' else (0.90 if sim_rota == 'Regional' else 0.65)
    sim_previsao = (sim_milhas * mult_t * mult_r) * (1 - (sim_folgas * 0.05))
    sim_gap = sim_expectativa - sim_previsao
    sim_milhas_dia = sim_milhas / max(1, (30 - sim_folgas))

    entrada_clf = pd.DataFrame([{
        'regiao': sim_regiao,
        'trailer': sim_trailer,
        'rota': sim_rota,
        'dor_cliente': sim_dor,
        'anos_cdl': sim_cdl,
        'folgas': sim_folgas,
        'milhas': sim_milhas,
        'expectativa_ganho': sim_expectativa,
        'previsao_ganho': sim_previsao,
        'gap_financeiro': sim_gap,
        'empregado': emp_bin
    }])

    entrada_reg = pd.DataFrame([{
        'regiao': sim_regiao,
        'trailer': sim_trailer,
        'rota': sim_rota,
        'dor_cliente': sim_dor,
        'anos_cdl': sim_cdl,
        'folgas': sim_folgas,
        'milhas': sim_milhas,
        'milhas_dia_ativo': sim_milhas_dia,
        'previsao_ganho': sim_previsao,
        'empregado': emp_bin
    }])

    prob_qualificacao = clf_model.predict_proba(entrada_clf)[0][1] * 100
    expectativa_estimada = reg_model.predict(entrada_reg)[0]
    diferenca_exp = sim_expectativa - expectativa_estimada

    st.markdown("---")
    res1, res2 = st.columns(2)

    with res1:
        st.markdown("##### Score de Qualificação (Random Forest)")
        if prob_qualificacao >= 65:
            st.success(f"🔥 **Alta Propensão de Fechamento:** {prob_qualificacao:.1f}%")
        elif prob_qualificacao >= 40:
            st.warning(f"⚠️ **Qualificado (Propensão Moderada - Atenção às Objeções):** {prob_qualificacao:.1f}%")
        else:
            st.error(f"❄️ **Baixa Propensão de Qualificação:** {prob_qualificacao:.1f}%")
        st.progress(int(prob_qualificacao))

    with res2:
        st.markdown("##### Benchmark Salarial do Perfil (Gradient Boosting)")
        st.info(f"💰 **Expectativa Típica para este Perfil:** ${expectativa_estimada:,.2f}")
        if diferenca_exp > 200:
            st.caption(f"O motorista está pedindo **${diferenca_exp:,.2f} acima** da média histórica de perfis semelhantes.")
        elif diferenca_exp < -200:
            st.caption(f"O motorista está pedindo **${abs(diferenca_exp):,.2f} abaixo** da média histórica (alta margem de negociação).")
        else:
            st.caption("A expectativa do motorista está alinhada com o padrão de mercado para este perfil.")

    st.markdown("---")
    st.markdown("#### 📈 Projeção de Leads Qualificados (Regressão Linear)")
    
    meses_futuros = st.slider("Horizonte de Projeção (Meses Futuros)", min_value=2, max_value=12, value=4)
    
    # Agrupo os leads qualificados por mês para construir a série histórica da regressão linear
    df_mensal = df_dados.copy()
    df_mensal['mes_ano'] = df_mensal['criado_em'].dt.to_period('M')
    df_serie = df_mensal.groupby('mes_ano')['qualificou'].sum().reset_index()
    df_serie = df_serie.sort_values('mes_ano').reset_index(drop=True)

    # Com pelo menos dois meses de histórico, ajusto a reta de tendência e projeto os próximos meses
    if len(df_serie) >= 2:
        df_serie['indice_tempo'] = np.arange(len(df_serie))
        X_lin = df_serie[['indice_tempo']].values
        y_lin = df_serie['qualificou'].values

        lr_model = LinearRegression()
        lr_model.fit(X_lin, y_lin)

        df_serie['tendencia_historica'] = lr_model.predict(X_lin)
        df_serie['mes_str'] = df_serie['mes_ano'].astype(str)

        ultimo_indice = df_serie['indice_tempo'].iloc[-1]
        ultimo_periodo = df_serie['mes_ano'].iloc[-1]

        indices_futuros = np.arange(ultimo_indice + 1, ultimo_indice + 1 + meses_futuros).reshape(-1, 1)
        previsoes_futuras = np.maximum(0, lr_model.predict(indices_futuros))
        periodos_futuros = [(ultimo_periodo + i).strftime('%Y-%m') for i in range(1, meses_futuros + 1)]

        fig_lr = go.Figure()

        fig_lr.add_trace(go.Scatter(
            x=df_serie['mes_str'],
            y=df_serie['qualificou'],
            mode='lines+markers',
            name='Qualificados Reais (Histórico)',
            line=dict(color='#2ca02c', width=3),
            marker=dict(size=8)
        ))

        fig_lr.add_trace(go.Scatter(
            x=df_serie['mes_str'],
            y=df_serie['tendencia_historica'],
            mode='lines',
            name='Reta de Regressão (Tendência)',
            line=dict(color='#1f77b4', width=2, dash='dot')
        ))

        eixo_x_proj = [df_serie['mes_str'].iloc[-1]] + periodos_futuros
        eixo_y_proj = [df_serie['tendencia_historica'].iloc[-1]] + list(previsoes_futuras)

        fig_lr.add_trace(go.Scatter(
            x=eixo_x_proj,
            y=eixo_y_proj,
            mode='lines+markers',
            name='Projeção Futura (Forecast)',
            line=dict(color='#ff7f0e', width=3, dash='dash'),
            marker=dict(size=9, symbol='diamond')
        ))

        taxa_crescimento_mensal = lr_model.coef_[0]
        r2_lin = r2_score(y_lin, df_serie['tendencia_historica'])

        fig_lr.update_layout(
            title=f"Tendência e Previsão de Qualificações Mensais (Inclinação: {taxa_crescimento_mensal:+.1f} leads/mês | R²: {r2_lin:.2f})",
            xaxis_title="Mês / Ano",
            yaxis_title="Volume de Leads Qualificados",
            hovermode="x unified"
        )
        st.plotly_chart(fig_lr, use_container_width=True)
    else:
        st.info("Selecione um período maior nos filtros (pelo menos 2 meses distintos) para calcular a linha de regressão linear.")

    st.markdown("---")
    fig_imp = px.bar(
        df_imp.sort_values(by='Importância', ascending=True),
        x='Importância',
        y='Feature',
        orientation='h',
        title="Top 10 Variáveis Mais Relevantes na Decisão do Modelo (Feature Importance)",
        color='Importância',
        color_continuous_scale='Blues'
    )
    fig_imp.update_layout(xaxis_title="Peso Relativo (Gini Importance)", yaxis_title="Variável")
    st.plotly_chart(fig_imp, use_container_width=True)

if not df_geral.empty:
    df_geral['criado_em'] = pd.to_datetime(df_geral['criado_em'])
    df_geral['data_criacao'] = df_geral['criado_em'].dt.date
    
    # Caso a coluna de previsão de ganho não venha calculada do banco, aplico a regra de negócio aqui mesmo
    if 'previsao_ganho' not in df_geral.columns:
        def calc_previsao(row):
            mult_trailer = 0.83 if row['trailer'] == "Dry Van" else (1.30 if row['trailer'] == "Flatbed" else 1.10)
            mult_rota = 1.20 if row['rota'] == 'OTR' else (0.90 if row['rota'] == 'Regional' else 0.65)
            return (row['milhas'] * mult_trailer * mult_rota) * (1 - (row['folgas'] * 0.05))
        df_geral['previsao_ganho'] = df_geral.apply(calc_previsao, axis=1)

    # Faço esse corte em faixas de experiência para os gráficos de perfil não ficarem poluídos com dezenas de barras
    faixas_cdl = [-1, 5, 10, 15, 20, 25, 100]
    labels_cdl = ['0-5 anos', '6-10 anos', '11-15 anos', '16-20 anos', '21-25 anos', '26+ anos']
    df_geral['faixa_experiencia'] = pd.cut(df_geral['anos_cdl'], bins=faixas_cdl, labels=labels_cdl)
    
    df_geral['status_emprego'] = df_geral['empregado'].map({1: 'Empregado', 0: 'Desempregado', True: 'Empregado', False: 'Desempregado'})
    df_geral['regiao'] = df_geral['estado'].map(MAPEAMENTO_REGIOES).fillna('Outro')

    # Faço o corte temporal entre o período atual e o anterior para alimentar os indicadores de variação
    df_prev = df_geral[(df_geral['data_criacao'] >= data_inicio_prev) & (df_geral['data_criacao'] < data_inicio)]
    df_filtrado = df_geral[(df_geral['data_criacao'] >= data_inicio) & (df_geral['data_criacao'] <= data_fim)]

    if df_filtrado.empty:
        st.warning("Nenhum dado corresponde aos filtros no período atual selecionado.")
    else:
        # Estruturo as 6 abas principais para dividir a análise entre visão executiva, geografia, perfil, finanças, operação e ML
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "Visão Executiva", 
            "Inteligência Geográfica", 
            "Raio-X do ICP", 
            "Gap Financeiro", 
            "Desempenho Operacional",
            "🤖 Previsões (ML)"
        ])
        
        with tab1:
            total_leads = len(df_filtrado)
            leads_qualificados = len(df_filtrado[df_filtrado['qualificou'] == 1])
            taxa_qualificacao = (leads_qualificados / total_leads) * 100 if total_leads > 0 else 0
            media_expectativa = df_filtrado['expectativa_ganho'].mean()

            total_leads_prev = len(df_prev)
            leads_qual_prev = len(df_prev[df_prev['qualificou'] == 1])
            taxa_qual_prev = (leads_qual_prev / total_leads_prev) * 100 if total_leads_prev > 0 else 0
            media_exp_prev = df_prev['expectativa_ganho'].mean() if total_leads_prev > 0 else 0

            delta_total = total_leads - total_leads_prev
            delta_qual = leads_qualificados - leads_qual_prev
            delta_taxa = taxa_qualificacao - taxa_qual_prev
            delta_exp = media_expectativa - media_exp_prev
            
            col1, col2, col3, col4 = st.columns(4)
            with col1:
                st.metric(label="Total de Leads", value=total_leads, delta=int(delta_total))
            with col2:
                st.metric(label="Leads Qualificados", value=leads_qualificados, delta=int(delta_qual))
            with col3:
                st.metric(label="Taxa de Qualificação", value=f"{taxa_qualificacao:.1f}%", delta=f"{delta_taxa:.1f}%")
            with col4:
                st.metric(label="Expectativa Média", value=f"${media_expectativa:,.2f}", delta=f"${delta_exp:,.2f}")
            
            st.markdown("---")
            
            col_graf1, col_graf2 = st.columns(2)
            
            with col_graf1:
                df_evolucao = df_filtrado.groupby('data_criacao').size().reset_index(name='leads')
                fig_evolucao = px.area(df_evolucao, x='data_criacao', y='leads', title="Evolução da Captação", markers=True, labels=LABELS_DICT)
                fig_evolucao.update_layout(xaxis_title="Data de Captação", yaxis_title="Volume de Leads")
                st.plotly_chart(fig_evolucao, use_container_width=True)
                
            with col_graf2:
                perfil_valido = len(df_filtrado[(df_filtrado['anos_cdl'] >= 1) & (df_filtrado['anos_cdl'] <= 30)])
                dados_funil = dict(
                    etapa=['Total Captado', 'Perfil Válido (1 a 30 Anos CDL)', 'Qualificados'],
                    valores=[total_leads, perfil_valido, leads_qualificados]
                )
                fig_funil = px.funnel(dados_funil, x='valores', y='etapa', title="Funil de Qualificação", color_discrete_sequence=['#1f77b4', '#ff7f0e', '#2ca02c'], labels=LABELS_DICT)
                fig_funil.update_layout(yaxis_title="")
                st.plotly_chart(fig_funil, use_container_width=True)

            st.markdown("---")
            st.markdown("### Últimos Leads Captados")
            colunas_tabela = ['nome', 'regiao', 'estado', 'anos_cdl', 'trailer', 'rota', 'status_emprego', 'expectativa_ganho', 'previsao_ganho', 'qualificou']
            df_tabela = df_filtrado.sort_values(by='criado_em', ascending=False)[colunas_tabela].head(10).copy()
            df_tabela['qualificou'] = df_tabela['qualificou'].apply(lambda x: 'Sim' if x == 1 else 'Não')
            
            df_tabela = df_tabela.rename(columns={
                'nome': 'Nome', 'regiao': 'Região', 'estado': 'Estado',
                'anos_cdl': 'Anos de CDL', 'trailer': 'Equipamento', 'rota': 'Rota',
                'status_emprego': 'Situação Atual', 'expectativa_ganho': 'Expectativa ($)',
                'previsao_ganho': 'Previsão ($)', 'qualificou': 'Qualificou?'
            })
            st.dataframe(df_tabela, use_container_width=True)

        with tab2:
            col_geo1, col_geo2 = st.columns([6, 4])
            
            with col_geo1:
                df_mapa = df_filtrado.groupby('estado').agg(
                    total=('nome', 'count'),
                    qualificados=('qualificou', 'sum')
                ).reset_index()
                df_mapa['taxa_qual'] = (df_mapa['qualificados'] / df_mapa['total']) * 100
                
                fig_mapa = px.choropleth(
                    df_mapa, locations='estado', locationmode="USA-states", color='taxa_qual', scope="usa",
                    hover_data=['total', 'qualificados'],
                    title="Eficiência Geográfica: Taxa de Qualificação por Estado (%)", 
                    color_continuous_scale="Greens", labels=LABELS_DICT
                )
                fig_mapa.update_layout(margin=dict(l=0, r=0, t=40, b=0))
                st.plotly_chart(fig_mapa, use_container_width=True)

            with col_geo2:
                df_qual_reg = df_filtrado.groupby(['regiao', 'qualificou']).size().reset_index(name='contagem')
                df_qual_reg['Status'] = df_qual_reg['qualificou'].apply(lambda x: 'Qualificado' if x else 'Reprovado')
                fig_qual_reg = px.bar(
                    df_qual_reg, x='regiao', y='contagem', color='Status', barmode='group',
                    title="Status por Região",
                    color_discrete_map={'Qualificado': '#2ca02c', 'Reprovado': '#d62728'}, labels=LABELS_DICT
                )
                fig_qual_reg.update_layout(xaxis_title="Região", yaxis_title="Volume de Leads")
                st.plotly_chart(fig_qual_reg, use_container_width=True)

            st.markdown("---")
            
            col_geo3, col_geo4 = st.columns(2)
            
            with col_geo3:
                df_rota_regiao = df_filtrado.groupby(['regiao', 'rota']).size().reset_index(name='contagem')
                fig_rota_regiao = px.bar(
                    df_rota_regiao, x='contagem', y='regiao', color='rota', orientation='h',
                    title="Preferência de Rota por Região",
                    color_discrete_sequence=['#1f77b4', '#ff7f0e', '#2ca02c'], labels=LABELS_DICT
                )
                fig_rota_regiao.update_layout(barmode='stack', yaxis={'categoryorder':'total ascending'}, xaxis_title="Volume de Leads", yaxis_title="Região")
                st.plotly_chart(fig_rota_regiao, use_container_width=True)
                
            with col_geo4:
                df_trailer_geo = df_filtrado.groupby(['regiao', 'estado', 'trailer']).size().reset_index(name='contagem')
                fig_treemap = px.treemap(
                    df_trailer_geo, path=['regiao', 'estado', 'trailer'], values='contagem',
                    title="Proporção de Equipamentos por Região e Estado", color='trailer', labels=LABELS_DICT
                )
                fig_treemap.update_layout(margin=dict(l=0, r=0, t=40, b=0))
                st.plotly_chart(fig_treemap, use_container_width=True)

        with tab3:
            col_icp1, col_icp2 = st.columns(2)
            
            with col_icp1:
                df_icp = df_filtrado.groupby(['faixa_experiencia', 'rota'], observed=False).size().reset_index(name='contagem')
                fig_icp = px.bar(
                    df_icp, x='faixa_experiencia', y='contagem', color='rota',
                    title="Migração de Perfil: Rota por Tempo de CDL",
                    color_discrete_sequence=['#1f77b4', '#ff7f0e', '#2ca02c'], labels=LABELS_DICT
                )
                fig_icp.update_layout(
                    barmode='stack', barnorm='percent', xaxis_title="Anos de CDL", yaxis_title="Proporção (%)",
                    xaxis={'categoryorder':'array', 'categoryarray':labels_cdl}
                )
                st.plotly_chart(fig_icp, use_container_width=True)
                
            with col_icp2:
                df_trailer_cdl = df_filtrado.groupby(['faixa_experiencia', 'trailer'], observed=False).size().reset_index(name='contagem')
                fig_trailer_cdl = px.bar(
                    df_trailer_cdl, x='faixa_experiencia', y='contagem', color='trailer', barmode='group',
                    title="Preferência de Equipamento por Maturidade (CDL)", labels=LABELS_DICT
                )
                fig_trailer_cdl.update_layout(
                    xaxis_title="Anos de CDL", yaxis_title="Volume de Leads",
                    xaxis={'categoryorder':'array', 'categoryarray':labels_cdl}
                )
                st.plotly_chart(fig_trailer_cdl, use_container_width=True)
                
            st.markdown("---")
            
            col_icp3, col_icp4 = st.columns(2)
            
            with col_icp3:
                df_dores = df_filtrado['dor_cliente'].value_counts().reset_index()
                df_dores.columns = ['dor_cliente', 'contagem']
                fig_dores = px.pie(
                    df_dores, names='dor_cliente', values='contagem', hole=0.4,
                    title="Matriz de Dores e Motivações Principais", labels=LABELS_DICT
                )
                st.plotly_chart(fig_dores, use_container_width=True)
                
            with col_icp4:
                df_dores_rota = df_filtrado.groupby(['dor_cliente', 'rota']).size().reset_index(name='contagem')
                fig_dores_rota = px.bar(
                    df_dores_rota, x='contagem', y='dor_cliente', color='rota', orientation='h',
                    title="Origem das Objeções: Motivações vs. Rotas",
                    color_discrete_sequence=['#1f77b4', '#ff7f0e', '#2ca02c'], labels=LABELS_DICT
                )
                fig_dores_rota.update_layout(barmode='stack', xaxis_title="Volume de Leads", yaxis_title="Motivação/Dor", yaxis={'categoryorder':'total ascending'})
                st.plotly_chart(fig_dores_rota, use_container_width=True)
                
            st.markdown("---")
            
            col_icp5, col_icp6 = st.columns(2)
            
            with col_icp5:
                df_qual_trailer = df_filtrado.groupby(['trailer', 'qualificou']).size().reset_index(name='contagem')
                df_qual_trailer['Status'] = df_qual_trailer['qualificou'].apply(lambda x: 'Qualificado' if x else 'Reprovado')
                fig_qual_trailer = px.bar(
                    df_qual_trailer, x='trailer', y='contagem', color='Status', barmode='group',
                    title="Taxa de Qualificação por Equipamento",
                    color_discrete_map={'Qualificado': '#2ca02c', 'Reprovado': '#d62728'}, labels=LABELS_DICT
                )
                fig_qual_trailer.update_layout(xaxis_title="Equipamento", yaxis_title="Volume de Leads")
                st.plotly_chart(fig_qual_trailer, use_container_width=True)
                
            with col_icp6:
                df_qual_emp = df_filtrado.groupby(['status_emprego', 'qualificou']).size().reset_index(name='contagem')
                df_qual_emp['Status'] = df_qual_emp['qualificou'].apply(lambda x: 'Qualificado' if x else 'Reprovado')
                fig_qual_emp = px.bar(
                    df_qual_emp, x='status_emprego', y='contagem', color='Status', barmode='group',
                    title="Taxa de Qualificação por Situação Atual",
                    color_discrete_map={'Qualificado': '#2ca02c', 'Reprovado': '#d62728'}, labels=LABELS_DICT
                )
                fig_qual_emp.update_layout(xaxis_title="Situação Atual", yaxis_title="Volume de Leads")
                st.plotly_chart(fig_qual_emp, use_container_width=True)

        with tab4:
            col_fin1, col_fin2 = st.columns(2)
            
            with col_fin1:
                faixas_exp = [0, 1000, 1500, 2000, 2500, 3000, 3500, 4000, 10000]
                labels_exp = ['< $1000', '$1000-$1500', '$1500-$2000', '$2000-$2500', '$2500-$3000', '$3000-$3500', '$3500-$4000', '> $4000']
                df_filtrado['grupo_expectativa'] = pd.cut(df_filtrado['expectativa_ganho'], bins=faixas_exp, labels=labels_exp)
                df_exp = df_filtrado.groupby('grupo_expectativa', observed=False).size().reset_index(name='contagem')
                fig_exp = px.bar(df_exp, x='grupo_expectativa', y='contagem', title="Distribuição de Expectativa de Ganhos", color_discrete_sequence=['#9467bd'], labels=LABELS_DICT)
                fig_exp.update_layout(xaxis_title="Faixa de Expectativa ($)", yaxis_title="Volume de Leads")
                st.plotly_chart(fig_exp, use_container_width=True)
                
            with col_fin2:
                df_regiao_exp = df_filtrado.groupby('regiao')['expectativa_ganho'].mean().reset_index().sort_values('expectativa_ganho', ascending=False)
                fig_regiao_exp = px.bar(
                    df_regiao_exp, x='regiao', y='expectativa_ganho',
                    title="Média de Expectativa por Região",
                    color='expectativa_ganho', color_continuous_scale='Viridis', labels=LABELS_DICT
                )
                fig_regiao_exp.update_layout(xaxis_title="Região", yaxis_title="Expectativa Média ($)")
                st.plotly_chart(fig_regiao_exp, use_container_width=True)
                
            st.markdown("---")
            
            df_filtrado['Status'] = df_filtrado['qualificou'].apply(lambda x: 'Qualificado' if x else 'Reprovado')
            fig_scatter = px.scatter(
                df_filtrado, x='expectativa_ganho', y='previsao_ganho', color='Status', opacity=0.7,
                title="Corte de Realidade: Previsão vs Expectativa",
                color_discrete_map={'Qualificado': '#2ca02c', 'Reprovado': '#d62728'},
                hover_data=['nome', 'regiao', 'estado'], labels=LABELS_DICT
            )
            max_val = max(df_filtrado['expectativa_ganho'].max(), df_filtrado['previsao_ganho'].max())
            fig_scatter.add_shape(type='line', x0=0, y0=0, x1=max_val, y1=max_val, line=dict(color='white', dash='dash'))
            fig_scatter.update_layout(xaxis_title="Expectativa de Ganho ($)", yaxis_title="Previsão do Sistema ($)")
            st.plotly_chart(fig_scatter, use_container_width=True)
            
            st.markdown("---")
            
            col_fin4, col_fin5 = st.columns(2)
            
            with col_fin4:
                fig_box = px.box(
                    df_filtrado, x='faixa_experiencia', y='expectativa_ganho', color='faixa_experiencia',
                    title="Dispersão de Expectativa de Ganhos por CDL", labels=LABELS_DICT
                )
                fig_box.update_layout(
                    showlegend=False, xaxis_title="Anos de CDL", yaxis_title="Expectativa ($)",
                    xaxis={'categoryorder':'array', 'categoryarray':labels_cdl}
                )
                st.plotly_chart(fig_box, use_container_width=True)
                
            with col_fin5:
                fig_exp_emp = px.box(
                    df_filtrado, x='status_emprego', y='expectativa_ganho', color='status_emprego',
                    title="Expectativa de Ganhos: Empregados vs Desempregados",
                    color_discrete_sequence=['#17becf', '#bcbd22'], labels=LABELS_DICT
                )
                fig_exp_emp.update_layout(showlegend=False, xaxis_title="Situação Atual", yaxis_title="Expectativa ($)")
                st.plotly_chart(fig_exp_emp, use_container_width=True)

        with tab5:
            col_op1, col_op2 = st.columns(2)
            
            with col_op1:
                df_esforco = df_filtrado.groupby(['folgas', 'rota'], as_index=False)['previsao_ganho'].mean()
                fig_esforco = px.bar(
                    df_esforco, x='folgas', y='previsao_ganho', color='rota', barmode='group',
                    title="Média de Ganhos vs. Dias de Folga",
                    color_discrete_sequence=['#1f77b4', '#ff7f0e', '#2ca02c'], labels=LABELS_DICT
                )
                fig_esforco.update_layout(
                    xaxis_title="Dias de Folga (Mês)", 
                    yaxis_title="Previsão Média de Ganhos ($)",
                    xaxis=dict(dtick=1)
                )
                st.plotly_chart(fig_esforco, use_container_width=True)
                
            with col_op2:
                df_filtrado['rpm'] = df_filtrado['previsao_ganho'] / df_filtrado['milhas']
                fig_rpm = px.box(
                    df_filtrado, x='trailer', y='rpm', color='trailer',
                    title="Eficiência Financeira: Rate Per Mile (RPM) por Equipamento", labels=LABELS_DICT
                )
                fig_rpm.update_layout(showlegend=False, xaxis_title="Equipamento", yaxis_title="Rate Per Mile ($/mi)")
                st.plotly_chart(fig_rpm, use_container_width=True)

            st.markdown("---")

            col_op3, col_op4 = st.columns(2)

            with col_op3:
                df_milhas_cdl = df_filtrado.groupby('faixa_experiencia', observed=False)['milhas'].mean().reset_index()
                df_milhas_cdl['faixa_experiencia'] = df_milhas_cdl['faixa_experiencia'].astype(str)
                
                fig_line_cdl = px.line(
                    df_milhas_cdl, x='faixa_experiencia', y='milhas', markers=True,
                    title="Milhagem Média por Experiência (CDL)", labels=LABELS_DICT
                )
                fig_line_cdl.update_layout(
                    xaxis_title="Anos de CDL", yaxis_title="Média de Milhas",
                    xaxis={'categoryorder':'array', 'categoryarray':labels_cdl}
                )
                fig_line_cdl.update_traces(line_color='#e377c2', marker=dict(size=10))
                st.plotly_chart(fig_line_cdl, use_container_width=True)
                
            with col_op4:
                fig_folgas_rota = px.box(
                    df_filtrado, x='rota', y='folgas', color='rota',
                    title="Distribuição de Dias de Folga por Rota",
                    color_discrete_sequence=['#1f77b4', '#ff7f0e', '#2ca02c'], labels=LABELS_DICT
                )
                fig_folgas_rota.update_layout(showlegend=False, xaxis_title="Rota", yaxis_title="Dias de Folga (Mês)")
                st.plotly_chart(fig_folgas_rota, use_container_width=True)

        # Passo df_geral inteiro para os modelos treinarem com toda a janela filtrada (incluindo o período comparativo)
        with tab6:
            renderizar_aba_ml(df_geral)
else:
    st.warning("Nenhum dado encontrado na base de dados para construir o painel.")