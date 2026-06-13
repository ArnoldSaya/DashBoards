import pandas as pd
import numpy as np
import ast
import os

# ── Ruta donde están los CSVs originales ────────────────────────
ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'

def p(nombre):
    return os.path.join(ruta, nombre)


# ── Cargar originales ────────────────────────────────────────────
matches    = pd.read_csv(p('data/matches.csv'))
picks_bans = pd.read_csv(p('data/picks_bans.csv'))
players    = pd.read_csv(p('data/players.csv'))
hero_stats = pd.read_csv(p('data/hero_stats.csv'))


# ════════════════════════════════════════════════════════════════
# MATCHES  →  limpieza + transformación
# ════════════════════════════════════════════════════════════════
matches = matches[matches['game_mode'] == 2].copy().reset_index(drop=True)
matches['start_time']  = pd.to_datetime(matches['start_time'], unit='s')
matches['radiant_win'] = matches['radiant_win'].astype('int')


# ════════════════════════════════════════════════════════════════
# PICKS_BANS  →  transformación (no tiene nulos)
# ════════════════════════════════════════════════════════════════
picks_bans['is_pick'] = picks_bans['is_pick'].astype('int')


# ════════════════════════════════════════════════════════════════
# PLAYERS  →  limpieza + transformación
# ════════════════════════════════════════════════════════════════
players = players.copy()

# ── 1. ANÁLISIS DE MECANISMO DE AUSENCIA ────────────────────────
# Identificamos el patrón de nulos antes de imputar.
# Esto sigue la clasificación MCAR / MAR / MNAR del documento.
print("=" * 60)
print("ANÁLISIS DE VALORES FALTANTES")
print("=" * 60)

cols_con_nulos = players.columns[players.isnull().any()].tolist()
total = len(players)

for col in cols_con_nulos:
    n_nulos = players[col].isnull().sum()
    pct = n_nulos / total * 100
    print(f"  {col}: {n_nulos} nulos ({pct:.1f}%)")

# Diagnóstico de mecanismo:
# - hero_damage / tower_damage / hero_healing: nulos en héroes que nunca
#   realizaron esa acción durante la partida → MCAR (la ausencia no depende
#   del valor faltante ni de otras variables). Estrategia: imputar con mediana
#   (robusta a distribuciones asimétricas, como indica el documento sec. 3.2.2b).
# - lane / lane_role / is_roaming: pueden ser nulos en partidas con datos
#   incompletos de posición → MCAR. Estrategia: moda para categóricas (sec. 3.2.2c).
print("\nDiagnóstico:")
print("  hero_damage / tower_damage / hero_healing → MCAR → imputar mediana")
print("  lane / lane_role / is_roaming             → MCAR → imputar moda / False")

# ── 2. IMPUTACIÓN ───────────────────────────────────────────────
for col in ['hero_damage', 'tower_damage', 'hero_healing']:
    mediana = players[col].median()
    players[col] = players[col].fillna(mediana)
    print(f"  Imputado {col} con mediana = {mediana:.1f}")

for col in ['lane', 'lane_role']:
    moda = players[col].mode()[0]
    players[col] = players[col].fillna(moda).astype('int')
    print(f"  Imputado {col} con moda = {moda}")

players['is_roaming'] = players['is_roaming'].fillna(False).astype('int')

# ── 3. NUEVA VARIABLE: KDA ──────────────────────────────────────
players['kda'] = (players['kills'] + players['assists']) / players['deaths'].replace(0, 1)

# ── 4. DETECCIÓN Y TRATAMIENTO DE OUTLIERS ──────────────────────
# Las variables de rendimiento en Dota 2 tienen distribuciones asimétricas
# (partidas anómalas, smurfs, etc.). Aplicamos Winsorización al percentil 1-99
# para reducir la influencia de extremos sin eliminar observaciones.
# (Documento sec. 9 — estrategia Winsorización)

print("\n" + "=" * 60)
print("DETECCIÓN DE OUTLIERS (IQR) — VARIABLES NUMÉRICAS PLAYERS")
print("=" * 60)

cols_outliers = ['kills', 'deaths', 'assists', 'gold_per_min',
                 'xp_per_min', 'hero_damage', 'tower_damage',
                 'last_hits', 'net_worth', 'kda']

outlier_reporte = {}

for col in cols_outliers:
    Q1  = players[col].quantile(0.25)
    Q3  = players[col].quantile(0.75)
    IQR = Q3 - Q1
    lim_inf = Q1 - 1.5 * IQR
    lim_sup = Q3 + 1.5 * IQR
    n_out = ((players[col] < lim_inf) | (players[col] > lim_sup)).sum()
    pct   = n_out / total * 100
    outlier_reporte[col] = {'Q1': Q1, 'Q3': Q3, 'IQR': IQR,
                             'lim_inf': lim_inf, 'lim_sup': lim_sup,
                             'n_outliers': n_out, 'pct': pct}
    print(f"  {col}: {n_out} outliers ({pct:.1f}%) | rango IQR [{lim_inf:.1f}, {lim_sup:.1f}]")

# Decisión: variables de rendimiento en juego pueden tener valores extremos
# reales (jugador extraordinario) pero también errores de registro.
# Aplicamos Winsorización p1-p99 para reducir influencia sin eliminar
# observaciones reales. (Documento: "La winsorización reemplaza los valores
# extremos por límites previamente definidos", sec. 9c)

print("\nAplicando Winsorización p1–p99 en variables de rendimiento...")
for col in cols_outliers:
    p1  = players[col].quantile(0.01)
    p99 = players[col].quantile(0.99)
    antes = players[col].copy()
    players[col] = players[col].clip(lower=p1, upper=p99)
    n_mod = (players[col] != antes).sum()
    if n_mod > 0:
        print(f"  {col}: {n_mod} valores winzorizados → [{p1:.2f}, {p99:.2f}]")

print(f"\nNulos restantes en players: {players.isnull().sum().sum()}")


# ════════════════════════════════════════════════════════════════
# HERO_STATS  →  transformación (no tiene nulos)
# ════════════════════════════════════════════════════════════════
hero_stats = hero_stats.copy()

attr_dummies = pd.get_dummies(hero_stats['primary_attr'], prefix='attr').astype('int')
atk_dummies  = pd.get_dummies(hero_stats['attack_type'],  prefix='atk').astype('int')

hero_stats['roles'] = hero_stats['roles'].apply(ast.literal_eval)
roles_dummies = hero_stats['roles'].str.join('|').str.get_dummies()

hero_stats = pd.concat(
    [hero_stats[['hero_id', 'hero_name', 'move_speed']],
     attr_dummies, atk_dummies, roles_dummies],
    axis=1
)

# ── 5. ESCALAMIENTO DE move_speed ───────────────────────────────
# move_speed (~280-380) estará junto a variables binarias (0/1) en el
# vector final. Sin escalar, dominaría los cálculos de distancia
# (Documento sec. 4: "la variable de mayor escala dominará el cálculo").
# Aplicamos Min-Max porque los valores están acotados y sin outliers extremos.
from sklearn.preprocessing import MinMaxScaler

scaler_ms = MinMaxScaler()
hero_stats['move_speed'] = scaler_ms.fit_transform(
    hero_stats[['move_speed']]
)
print("\nmove_speed escalado con Min-Max → rango [0, 1]")


# ── Guardar los 4 CSVs finales ───────────────────────────────────
matches.to_csv(p('matches_final.csv'),       index=False)
picks_bans.to_csv(p('picks_bans_final.csv'), index=False)
players.to_csv(p('players_final.csv'),       index=False)
hero_stats.to_csv(p('hero_stats_final.csv'), index=False)

print("\n" + "=" * 60)
print("✓ matches_final:   ", matches.shape)
print("✓ picks_bans_final:", picks_bans.shape)
print("✓ players_final:   ", players.shape)
print("✓ hero_stats_final:", hero_stats.shape)
print("Nulos en players:  ", players.isnull().sum().sum())
print("=" * 60)
