import pandas as pd
import numpy as np
import os
from sklearn.preprocessing import StandardScaler
from sklearn.decomposition import PCA
from sklearn.manifold import TSNE
import umap  # pip install umap-learn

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

# ── Draft ────────────────────────────────────────────────────────
picks = picks_bans[picks_bans['is_pick'] == True].copy()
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
ids           = vector[['match_id']]
target        = vector[['radiant_win']]
X_raw         = vector.drop(columns=['match_id', 'radiant_win'])
feature_names = X_raw.columns.tolist()

print(f"Features antes del PCA: {X_raw.shape[1]} columnas")


# ════════════════════════════════════════════════════════════════
# PASO 1 — DETECCIÓN DE OUTLIERS PRE-PCA
# ════════════════════════════════════════════════════════════════
# Outliers distorsionan las proyecciones PCA (doc. sec. 9 — implicaciones
# para análisis visual). Winsorización p1-p99: conserva todas las partidas
# pero reduce la influencia de valores extremos.

print("\n" + "=" * 60)
print("DETECCIÓN DE OUTLIERS PRE-PCA")
print("=" * 60)

X_clean = X_raw.copy()
total_outliers = 0

for col in X_clean.columns:
    Q1  = X_clean[col].quantile(0.25)
    Q3  = X_clean[col].quantile(0.75)
    IQR = Q3 - Q1
    if IQR == 0:
        continue  # variable binaria o constante
    lim_inf = Q1 - 1.5 * IQR
    lim_sup = Q3 + 1.5 * IQR
    n_out = ((X_clean[col] < lim_inf) | (X_clean[col] > lim_sup)).sum()
    if n_out > 0:
        p1  = X_clean[col].quantile(0.01)
        p99 = X_clean[col].quantile(0.99)
        X_clean[col] = X_clean[col].clip(lower=p1, upper=p99)
        total_outliers += n_out

print(f"  Valores winzorizados en total: {total_outliers}")
print(f"  Filas conservadas: {len(X_clean)} (ninguna eliminada)")


# ════════════════════════════════════════════════════════════════
# PASO 2 — ESTANDARIZACIÓN Z-SCORE
# ════════════════════════════════════════════════════════════════
# PCA es sensible a la escala. Sin Z-Score las variables de mayor magnitud
# dominan el análisis (doc. sec. 4a — Limitaciones de PCA).

scaler   = StandardScaler()
X_scaled = scaler.fit_transform(X_clean)
print(f"\nEstandarización Z-Score aplicada → media≈0, std≈1 por variable")


# ════════════════════════════════════════════════════════════════
# PASO 3 — PCA: SELECCIÓN DE COMPONENTES POR VARIANZA ACUMULADA
# ════════════════════════════════════════════════════════════════
pca_full = PCA()
pca_full.fit(X_scaled)

varianza_individual = pca_full.explained_variance_ratio_
varianza_acumulada  = np.cumsum(varianza_individual)
n_componentes       = int(np.argmax(varianza_acumulada >= 0.90)) + 1

print("\n" + "=" * 60)
print("PCA — VARIANZA EXPLICADA")
print("=" * 60)
print(f"Componentes para 90% de varianza: {n_componentes}")
for i, (ind, acum) in enumerate(zip(varianza_individual[:n_componentes],
                                     varianza_acumulada[:n_componentes])):
    print(f"  PC{i+1}: {ind:.1%} individual | {acum:.1%} acumulada")

pca   = PCA(n_components=n_componentes)
X_pca = pca.fit_transform(X_scaled)


# ════════════════════════════════════════════════════════════════
# PASO 4 — ANÁLISIS DE LOADINGS (interpretación de componentes)
# ════════════════════════════════════════════════════════════════
# "Interpretar un gráfico PCA requiere analizar qué variables contribuyen
# más a cada componente" (doc. sec. 4a — Interpretación de una visualización PCA).

print("\n" + "=" * 60)
print("ANÁLISIS DE LOADINGS — TOP 5 VARIABLES POR COMPONENTE")
print("=" * 60)

loadings = pd.DataFrame(
    pca.components_.T,
    index=feature_names,
    columns=[f'PC{i+1}' for i in range(n_componentes)]
)

for pc in loadings.columns:
    top5 = loadings[pc].abs().nlargest(5)
    print(f"\n  {pc} ({varianza_individual[int(pc[2:])-1]:.1%} varianza):")
    for var, peso in top5.items():
        signo = '+' if loadings.loc[var, pc] > 0 else '-'
        print(f"    {signo}{peso:.4f}  {var}")

loadings.to_csv(p('pca_loadings.csv'))
print("\n✓ pca_loadings.csv guardado")


# ════════════════════════════════════════════════════════════════
# PASO 5 — t-SNE Y UMAP (solo visualización exploratoria)
# ════════════════════════════════════════════════════════════════
# PCA es la elección para el modelo predictivo porque es determinista y
# preserva estructura global (varianza). t-SNE y UMAP se usan solo para
# exploración visual ya que las distancias entre clusters en t-SNE no son
# significativas y ambos son estocásticos (doc. tabla comparativa sec. 4d).

# ── t-SNE ────────────────────────────────────────────────────────
# El documento advierte: "el mayor error con t-SNE es usar solo un valor
# de perplejidad". Se prueban 3 valores (doc. sec. 4c).
print("\n" + "=" * 60)
print("t-SNE — 3 valores de perplejidad (5, 30, 50)")
print("=" * 60)

for perp in [5, 30, 50]:
    tsne = TSNE(n_components=2, perplexity=perp, random_state=42, max_iter=1000)
    emb  = tsne.fit_transform(X_scaled)
    df_tsne = pd.DataFrame(emb, columns=['tsne_1', 'tsne_2'])
    df_tsne['radiant_win'] = target['radiant_win'].values
    df_tsne.to_csv(p(f'tsne_perp{perp}.csv'), index=False)
    print(f"  ✓ perplexity={perp} guardado → tsne_perp{perp}.csv")

# ── UMAP ─────────────────────────────────────────────────────────
# Parámetros según tabla del documento (sec. 4d):
# n_neighbors default=15 (más detalle local), 50 (más estructura global).
# min_dist default=0.1.
print("\nUMAP — 2 configuraciones de n_neighbors")
print("=" * 60)

umap_configs = [
    {'n_neighbors': 15,  'min_dist': 0.1,  'label': 'default'},
    {'n_neighbors': 50,  'min_dist': 0.25, 'label': 'global'},
]

for cfg in umap_configs:
    reducer = umap.UMAP(
        n_components=2,
        n_neighbors=cfg['n_neighbors'],
        min_dist=cfg['min_dist'],
        random_state=42
    )
    emb     = reducer.fit_transform(X_scaled)
    df_umap = pd.DataFrame(emb, columns=['umap_1', 'umap_2'])
    df_umap['radiant_win'] = target['radiant_win'].values
    nombre  = f"umap_{cfg['label']}.csv"
    df_umap.to_csv(p(nombre), index=False)
    print(f"  ✓ n_neighbors={cfg['n_neighbors']} min_dist={cfg['min_dist']} → {nombre}")

print("\n" + "=" * 60)
print("JUSTIFICACIÓN DE ELECCIÓN")
print("=" * 60)
print("""
  PCA   → vector_final.csv  (features del modelo predictivo)
           Lineal, determinista, preserva varianza global.

  t-SNE → tsne_perp*.csv    (solo visualización exploratoria)
           Distancias entre clusters no son significativas.
           Estocástico, no apto como feature de modelo.

  UMAP  → umap_*.csv        (solo visualización exploratoria)
           Mejor que t-SNE en estructura global y velocidad.
           Estocástico, no apto como feature de modelo.
""")


# ════════════════════════════════════════════════════════════════
# GUARDAR VECTOR FINAL (PCA) PARA EL MODELO
# ════════════════════════════════════════════════════════════════
pca_cols  = [f'PC{i+1}' for i in range(n_componentes)]
df_pca    = pd.DataFrame(X_pca, columns=pca_cols)
resultado = pd.concat([ids.reset_index(drop=True),
                       df_pca,
                       target.reset_index(drop=True)], axis=1)
resultado.to_csv(p('vector_final.csv'), index=False)

print(f"✓ vector_final.csv guardado")
print(f"  Filas:    {resultado.shape[0]}")
print(f"  Columnas: {resultado.shape[1]}  ({n_componentes} PCs + match_id + radiant_win)")
print(resultado.head(3).to_string())