import streamlit as st
import pandas as pd
import plotly.graph_objects as go

# Configuració de la pàgina
st.set_page_config(page_title="Simulador d'Hipoteca Avançat", layout="wide")
st.title("📊 Simulador d'Hipoteca amb Avançaments de Capital")
st.write("Simula la teva hipoteca i descobreix quant estalvies fent pagaments extraordinaris per reduir termini o quota.")

# ---------------------------------------------------------
# BARRA LATERAL - ENTRADA DE DADES
# ---------------------------------------------------------
st.sidebar.header("🔧 Paràmetres de la Hipoteca")

capital_inicial = st.sidebar.number_input("Import de la hipoteca (€)", min_value=1000, value=200000, step=5000)
interes_anual = st.sidebar.number_input("Interès anual (%)", min_value=0.0, value=3.0, step=0.1) / 100
total_mesos = st.sidebar.number_input("Nombre de mesos a pagar", min_value=12, value=360, step=12)

st.sidebar.header("💰 Avançaments de Capital")

tipus_amortitzacio = st.sidebar.radio(
    "Objectiu de l'avançament:",
    ["Reduir termini (mantenir quota)", "Reduir quota (mantenir termini)"]
)

# Opció d'aportació incremental només visible quan es redueix quota
aportacio_incremental = False
if tipus_amortitzacio == "Reduir quota (mantenir termini)":
    aportacio_incremental = st.sidebar.checkbox(
        "🔄 Reinvertir l'estalvi de la quota (Efecte bola de neu)",
        value=True,
        help="Suma el que baixa la teva quota mensual a la següent aportació extra per mantenir el mateix esforç total cada mes."
    )

frequencia = st.sidebar.radio(
    "Freqüència de l'aportació:",
    ["Mensual (cada mes)", "Anual (mes 12)"]
)

# Valors per defecte: 200€ mensuals / 2400€ anuals
valor_defecte = 200 if frequencia == "Mensual (cada mes)" else 2400
import_avancament = st.sidebar.number_input(
    "Import base de cada avançament (€)", 
    min_value=0, 
    value=valor_defecte, 
    step=50
)

max_anys = max(1, total_mesos // 12)
anys_limit = st.sidebar.slider(
    "Durant quants anys faràs avançaments?",
    min_value=1,
    max_value=max_anys,
    value=min(10, max_anys)
)

# ---------------------------------------------------------
# LÒGICA DE CÀLCUL
# ---------------------------------------------------------
interes_mensual = interes_anual / 12

def calcular_quota(capital, interes_m, mesos):
    if mesos <= 0:
        return 0
    if interes_m > 0:
        return capital * (interes_m * (1 + interes_m)**mesos) / ((1 + interes_m)**mesos - 1)
    return capital / mesos

quota_mensual_inicial = calcular_quota(capital_inicial, interes_mensual, total_mesos)

# 1. Escenari Inicial (Sense Avançaments)
saldo_sense = capital_inicial
dades_sense = []
total_interessos_sense = 0

for mes in range(1, total_mesos + 1):
    if saldo_sense <= 0:
        break
    interes_mes = saldo_sense * interes_mensual
    capital_mes = quota_mensual_inicial - interes_mes
    
    if saldo_sense < capital_mes:
        capital_mes = saldo_sense
        
    saldo_sense -= capital_mes
    total_interessos_sense += interes_mes
    
    dades_sense.append({
        "Mes": mes,
        "Saldo Pendent (Sense)": max(0.0, saldo_sense),
        "Interès Pagat (Sense)": interes_mes,
        "Capital Pagat (Sense)": capital_mes
    })

df_sense = pd.DataFrame(dades_sense)
total_pagat_sense = capital_inicial + total_interessos_sense

# 2. Escenari Amb Avançaments
saldo_amb = capital_inicial
quota_actual = quota_mensual_inicial
dades_amb = []
total_interessos_amb = 0
mesos_reals_amb = 0
estalvi_acumulat_anual = 0.0 # Per acumular l'estalvi de quota si la freqüència és anual

for mes in range(1, total_mesos + 1):
    if saldo_amb <= 0.01:
        break
        
    mesos_reals_amb += 1
    interes_mes = saldo_amb * interes_mensual
    capital_mes = quota_actual - interes_mes
    
    # Comprovar si el deute és menor que la quota ordinària
    if saldo_amb <= capital_mes:
        capital_mes = saldo_amb
        saldo_amb = 0
        total_interessos_amb += interes_mes
        dades_amb.append({
            "Mes": mes,
            "Quota Mensual": capital_mes + interes_mes,
            "Saldo Pendent (Amb)": 0.0,
            "Interès Pagat (Amb)": interes_mes,
            "Capital Pagat (Amb)": capital_mes,
            "Avançament": 0.0
        })
        break
        
    saldo_amb -= capital_mes
    total_interessos_amb += interes_mes
    extra_aplicat = 0.0
    
    # Calculem quant ens hem estalviat aquest mes respecte a la quota original
    estalvi_quota_mes = max(0.0, quota_mensual_inicial - quota_actual)
    estalvi_acumulat_anual += estalvi_quota_mes
    
    # Comprovar si toca aplicar avançament segons els anys i la freqüència
    any_actual = (mes - 1) // 12 + 1
    toca_avancament = (frequencia == "Mensual (cada mes)") or (frequencia == "Anual (mes 12)" and mes % 12 == 0)
    
    if any_actual <= anys_limit and toca_avancament and saldo_amb > 0 and import_avancament > 0:
        # Calculem l'aportació total (base + estalvi reinvertit si aplica)
        aportacio_total = float(import_avancament)
        
        if tipus_amortitzacio == "Reduir quota (mantenir termini)" and aportacio_incremental:
            if frequencia == "Mensual (cada mes)":
                aportacio_total += estalvi_quota_mes
            else:
                aportacio_total += estalvi_acumulat_anual
                
        # Reiniciem l'acumulador anual després d'aplicar-lo
        if frequencia == "Anual (mes 12)":
            estalvi_acumulat_anual = 0.0
            
        if saldo_amb <= aportacio_total:
            extra_aplicat = saldo_amb
            saldo_amb = 0
        else:
            extra_aplicat = aportacio_total
            saldo_amb -= extra_aplicat
            
        # Si l'objectiu és reduir quota, recalculem la quota pels mesos restants
        if tipus_amortitzacio == "Reduir quota (mantenir termini)" and saldo_amb > 0:
            mesos_restants = total_mesos - mes
            quota_actual = calcular_quota(saldo_amb, interes_mensual, mesos_restants)
            
    dades_amb.append({
        "Mes": mes,
        "Quota Mensual": quota_actual,
        "Saldo Pendent (Amb)": max(0.0, saldo_amb),
        "Interès Pagat (Amb)": interes_mes,
        "Capital Pagat (Amb)": capital_mes,
        "Avançament": extra_aplicat
    })

df_amb = pd.DataFrame(dades_amb)
total_avancaments_fets = df_amb["Avançament"].sum() if not df_amb.empty else 0.0
total_pagat_amb = capital_inicial + total_interessos_amb

# ---------------------------------------------------------
# VISUALITZACIÓ DE RESULTATS (KPIs)
# ---------------------------------------------------------
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(label="Quota Mensual Inicial", value=f"{quota_mensual_inicial:,.2f} €")
    st.metric(label="Termini Inicial", value=f"{total_mesos} mesos ({total_mesos/12:.1f} anys)")

with col2:
    st.metric(label="Total sense Avançaments", value=f"{total_pagat_sense:,.2f} €")
    st.metric(label="Total interessos inicials", value=f"{total_interessos_sense:,.2f} €")

with col3:
    st.metric(
        label="Total AMB Avançaments", 
        value=f"{total_pagat_amb:,.2f} €", 
        delta=f"-{(total_pagat_sense - total_pagat_amb):,.2f} € estalviats", 
        delta_color="inverse"
    )
    
    if tipus_amortitzacio == "Reduir termini (mantenir quota)":
        anys_estalviats = (total_mesos - mesos_reals_amb) / 12
        st.metric(
            label="Nou Termini", 
            value=f"{mesos_reals_amb} mesos", 
            delta=f"-{anys_estalviats:.1f} anys", 
            delta_color="inverse"
        )
    else:
        quota_final = df_amb["Quota Mensual"].iloc[-2] if len(df_amb) > 1 else quota_actual
        reduccio_quota = quota_mensual_inicial - quota_final
        st.metric(
            label="Quota Mensual Final", 
            value=f"{quota_final:,.2f} €", 
            delta=f"-{reduccio_quota:,.2f} €/mes", 
            delta_color="inverse"
        )

st.caption(f"💡 Has aportat un total de **{total_avancaments_fets:,.2f} €** en avançaments extraordinaris (incloent-hi l'estalvi reinvertit si està activat).")
st.markdown("---")
st.subheader("📈 Comparativa de l'Evolució del Deute Pendent")

# Merge de dades per al gràfic
df_grafic = pd.merge(
    df_sense[['Mes', 'Saldo Pendent (Sense)']], 
    df_amb[['Mes', 'Saldo Pendent (Amb)']], 
    on='Mes', 
    how='outer'
).fillna(0)

# Crear gràfic interactiu amb Plotly
fig = go.Figure()
fig.add_trace(go.Scatter(x=df_grafic['Mes'], y=df_grafic['Saldo Pendent (Sense)'], name='Sense Avançaments', line=dict(color='red', width=3)))
fig.add_trace(go.Scatter(x=df_grafic['Mes'], y=df_grafic['Saldo Pendent (Amb)'], name='Amb Avançaments', line=dict(color='green', width=3)))

fig.update_layout(
    xaxis_title="Mesos",
    yaxis_title="Capital pendent (€)",
    hovermode="x unified",
    legend=dict(yanchor="top", y=0.99, xanchor="left", x=0.01)
)

st.plotly_chart(fig, use_container_width=True)

# Taula detallada opcional amb format net
if st.checkbox("Mostra la taula de dades detallada"):
    st.dataframe(
        df_amb.style.format({
            "Quota Mensual": "{:,.2f} €",
            "Saldo Pendent (Amb)": "{:,.2f} €",
            "Interès Pagat (Amb)": "{:,.2f} €",
            "Capital Pagat (Amb)": "{:,.2f} €",
            "Avançament": "{:,.2f} €"
        }),
        use_container_width=True
    )
