import pandas as pd
import numpy as np
import os
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA

ruta = r'C:\Users\arnol\OneDrive\Escritorio\Mineria 2\dota_analysis\dota_analysis'
def p(nombre): return os.path.join(ruta, nombre)

# ── Cargar los _final.csv ────────────────────────────────────────
matches    = pd.read_csv(p('matches_final.csv'))
picks_bans = pd.read_csv(p('picks_bans_final.csv'))
players    = pd.read_csv(p('players_final.csv'))
hero_stats = pd.read_csv(p('hero_stats_final.csv'))

print("Columnas hero_stats:", list(hero_stats.columns))

# ── Construir el vector por partida ──────────────────────────────
matches['radiant_win'] = matches['radiant_win'].astype('int')
vector = matches[['match_id', 'duration', 'radiant_win']].copy()

players['team'] = players['player_slot'].apply(lambda x: 'radiant' if x < 128 else 'dire')
players['kda']  = (players['kills'] + players['assists']) / players['deaths'].replace(0, 1)

metricas = ['kills', 'deaths', 'assists', 'gold_per_min',
            'xp_per_min', 'hero_damage', 'tower_damage',
            'last_hits', 'net_worth', 'kda']

team_stats = players.groupby(['match_id', 'team'])[metricas].mean().reset_index()

radiant = team_stats[team_stats['team'] == 'radiant'].drop(columns='team')
dire    = team_stats[team_stats['team'] == 'dire'].drop(columns='team')
radiant.columns = ['match_id'] + [f'rad_{m}' for m in metricas]
dire.columns    = ['match_id'] + [f'dire_{m}' for m in metricas]

vector = vector.merge(radiant, on='match_id', how='left')
vector = vector.merge(dire,    on='match_id', how='left')

for m in metricas:
    vector[f'diff_{m}'] = vector[f'rad_{m}'] - vector[f'dire_{m}']

# ── Draft: usar columnas que ya existen en hero_stats_final ──────
picks = picks_bans[picks_bans['is_pick'] == True].copy()

# tomar solo columnas numéricas de hero_stats (ya tiene one-hot aplicado)
hero_cols = [c for c in hero_stats.columns if c not in ['hero_name']]
picks = picks.merge(hero_stats[hero_cols], on='hero_id', how='left')
picks['team_name'] = picks['team'].map({0: 'radiant', 1: 'dire'})

attr_cols = [c for c in hero_stats.columns if c not in ['hero_id', 'hero_name']]

draft_stats = picks.groupby(['match_id', 'team_name'])[attr_cols].mean().reset_index()
rad_draft  = draft_stats[draft_stats['team_name'] == 'radiant'].drop(columns='team_name')
dire_draft = draft_stats[draft_stats['team_name'] == 'dire'].drop(columns='team_name')
rad_draft.columns  = ['match_id'] + [f'rad_draft_{c}' for c in attr_cols]
dire_draft.columns = ['match_id'] + [f'dire_draft_{c}' for c in attr_cols]

vector = vector.merge(rad_draft,  on='match_id', how='left')
vector = vector.merge(dire_draft, on='match_id', how='left')

# ── Separar ids y target ─────────────────────────────────────────
ids    = vector[['match_id']]
target = vector[['radiant_win']]
X = vector.drop(columns=['match_id', 'radiant_win'])

print(f"Features antes del PCA: {X.shape[1]} columnas")

# ── PCA ──────────────────────────────────────────────────────────
scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

pca_full = PCA()
pca_full.fit(X_scaled)
varianza_acumulada = np.cumsum(pca_full.explained_variance_ratio_)
n_componentes = int(np.argmax(varianza_acumulada >= 0.90)) + 1

print(f"Componentes para 90% de varianza: {n_componentes}")
for i, v in enumerate(varianza_acumulada[:n_componentes]):
    print(f"  PC{i+1}: {v:.1%}")

pca = PCA(n_components=n_componentes)
X_pca = pca.fit_transform(X_scaled)

pca_cols = [f'PC{i+1}' for i in range(n_componentes)]
df_pca = pd.DataFrame(X_pca, columns=pca_cols)

resultado = pd.concat([ids.reset_index(drop=True), df_pca, target.reset_index(drop=True)], axis=1)
resultado.to_csv(p('vector_final.csv'), index=False)

print(f"\n✓ vector_final.csv guardado")
print(f"  Filas: {resultado.shape[0]}")
print(f"  Columnas: {resultado.shape[1]}")
print(resultado.head(3).to_string())