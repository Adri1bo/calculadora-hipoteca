import streamlit as st
import pandas as pd
import numpy as np
import plotly.graph_objects as go

# Configuració de la pàgina
st.set_page_config(page_title="Simulador d'Hipoteca Avançat", layout="wide")
st.title("📊 Simulador d'Hipoteca amb Avançaments de Capital")
st.write("Simula la teva hipoteca i descobreix quant estalvies fent pagaments extraordinaris el mes 12 dels primers 10 anys.")

# ---------------------------------------------------------
# BARRA LATERAL - ENTRADA DE DADES
# ---------------------------------------------------------
st.sidebar.header("🔧 Paràmetres de la Hipoteca")

capital_inicial = st.sidebar.number_input("Import de la hipoteca (€)", min_value=1000, value=200000, step=5000)
interes_anual = st.sidebar.number_input("Interès anual (%)", min_value=0.0, value=3.0, step=0.1) / 100
total_mesos = st.sidebar.number_input("Nombre de mesos a pagar", min_value=12, value=360, step=12)

st.sidebar.header("💰 Avançaments de Capital")
avancament_anual = st.sidebar.number_input("Import de l'avançament anual (€)", min_value=0, value=5000, step=500)
st.sidebar.info("Aquest import s'aplicarà el mes 12 de cada any durant els primers 10 anys (o fins a amortitzar el deute) per reduir el termini.")

# ---------------------------------------------------------
# LÒGICA DE CÀLCUL
# ---------------------------------------------------------
interes_mensual = interes_anual / 12

# 1. Escenari Inicial (Sense Avançaments)
# Quota mensual constant (Fórmula de l'amortització francesa)
if interes_mensual > 0:
    quota_mensual_inicial = capital_inicial * (interes_mensual * (1 + interes_mensual)**total_mesos) / ((1 + interes_mensual)**total_mesos - 1)
else:
    quota_mensual_inicial = capital_inicial / total_mesos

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
        quota_real = capital_mes + interes_mes
    else:
        quota_real = quota_mensual_inicial
        
    saldo_sense -= capital_mes
    total_interessos_sense += interes_mes
    
    dades_sense.append({
        "Mes": mes,
        "Saldo Pendent (Sense)": max(0, saldo_sense),
        "Interès Pagat (Sense)": interes_mes,
        "Capital Pagat (Sense)": capital_mes
    })

df_sense = pd.DataFrame(dades_sense)
total_pagat_sense = capital_inicial + total_interessos_sense

# 2. Escenari Amb Avançaments (Mantenint la quota, reduint el termini)
saldo_amb = capital_inicial
dades_amb = []
total_interessos_amb = 0
mesos_reals_amb = 0

for mes in range(1, total_mesos + 1):
    if saldo_amb <= 0:
        break
        
    mesos_reals_amb += 1
    interes_mes = saldo_amb * interes_mensual
    capital_mes = quota_mensual_inicial - interes_mes
    
    # Comprovar si el deute és menor que la quota ordinària
    if saldo_amb < capital_mes:
        capital_mes = saldo_amb
        saldo_amb = 0
        total_interessos_amb += interes_mes
        dades_amb.append({
            "Mes": mes,
            "Saldo Pendent (Amb)": 0,
            "Interès Pagat (Amb)": interes_mes,
            "Capital Pagat (Amb)": capital_mes,
            "Avançament": 0
        })
        break
        
    saldo_amb -= capital_mes
    total_interessos_amb += interes_mes
    extra_aplicat = 0
    
    # Aplicar avançament el mes 12 de cada any durant els primers 10 anys
    anys_actuals = (mes - 1) // 12 + 1
    if mes % 12 == 0 and anys_actuals <= 10 and saldo_amb > 0:
        if saldo_amb < avancament_anual:
            extra_aplicat = saldo_amb
            saldo_amb = 0
        else:
            extra_aplicat = avancament_anual
            saldo_amb -= extra_aplicat
            
    dades_amb.append({
        "Mes": mes,
        "Saldo Pendent (Amb)": max(0, saldo_amb),
        "Interès Pagat (Amb)": interes_mes,
        "Capital Pagat (Amb)": capital_mes,
        "Avançament": extra_aplicat
    })

df_amb = pd.DataFrame(dades_amb)
# El total pagat inclou el capital inicial, els interessos i els avançaments fets
total_avancaments_fets = df_amb["Avançament"].sum() if not df_amb.empty else 0
total_pagat_amb = capital_inicial + total_interessos_amb

# ---------------------------------------------------------
# VISUALITZACIÓ DE RESULTATS (KPIs)
# ---------------------------------------------------------
col1, col2, col3 = st.columns(3)

with col1:
    st.metric(label="Quota Mensual Ordinària", value=f"{quota_mensual_inicial:,.2f} €")
    st.metric(label="Termini Inicial", value=f"{total_mesos} mesos ({total_mesos/12:.1f} anys)")

with col2:
    st.metric(label="Total sense Avançaments", value=f"{total_pagat_sense:,.2f} €")
    st.metric(label="Total interessos inicials", value=f"{total_interessos_sense:,.2f} €")

with col3:
    st.metric(label="Total AMB Avançaments", value=f"{total_pagat_amb:,.2f} €", delta=f"-{(total_pagat_sense - total_pagat_amb):,.2f} €", delta_color="inverse")
    anys_estalviats = (total_mesos - mesos_reals_amb) / 12
    st.metric(label="Nou Termini (Amb Avançaments)", value=f"{mesos_reals_amb} mesos", delta=f"-{anys_estalviats:.1f} anys", delta_color="inverse")

st.markdown("---")
st.subheader("📈 Comparativa de l'Evolució del Deute Pendent")

# Merge de dades per al gràfic
df_grafic = pd.merge(df_sense[['Mes', 'Saldo Pendent (Sense)']], df_amb[['Mes', 'Saldo Pendent (Amb)']], on='Mes', how='outer').fillna(0)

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

# Taula detallada opcional
if st.checkbox("Mostra la taula de dades detallada"):
    st.dataframe(df_amb)
