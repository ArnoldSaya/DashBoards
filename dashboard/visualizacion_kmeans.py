import pandas as pd
import numpy as np
import plotly.graph_objects as go
import streamlit as st
from sklearn.cluster import KMeans
import os


# ─────────────────────────────────────────────
# RUTA CORRECTA PARA NUBE
# ─────────────────────────────────────────────

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

ruta_data = os.path.join(BASE_DIR, "data")


df = pd.read_csv(
    os.path.join(ruta_data, "vector_final.csv")
)


pc_cols = [c for c in df.columns if c.startswith('PC')]


# ─────────────────────────────────────────────
# CONFIG STREAMLIT
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="Dota 2 PCA KMeans",
    layout="wide"
)


st.title("Dota 2 — Espacio latente PCA + KMeans")


# ─────────────────────────────────────────────
# KMEANS
# ─────────────────────────────────────────────

kmeans = KMeans(
    n_clusters=2,
    random_state=42,
    n_init=10
)


df['cluster'] = kmeans.fit_predict(
    df[['PC1','PC2']]
)


cluster_colors = {
    0:'#378ADD',
    1:'#BA7517'
}



# ─────────────────────────────────────────────
# FUNCIONES
# ─────────────────────────────────────────────

def hex_to_rgba(hex_color, alpha):

    r = int(hex_color[1:3],16)
    g = int(hex_color[3:5],16)
    b = int(hex_color[5:7],16)

    return f'rgba({r},{g},{b},{alpha})'



def elipse_cluster(df_cluster,color,nombre):

    x = df_cluster['PC1'].values
    y = df_cluster['PC2'].values


    cx = x.mean()
    cy = y.mean()


    rx = x.std()*2
    ry = y.std()*2


    theta = np.linspace(
        0,
        2*np.pi,
        100
    )


    ex = cx + rx*np.cos(theta)
    ey = cy + ry*np.sin(theta)


    return go.Scatter(

        x=ex,
        y=ey,

        mode='lines',

        name=nombre,

        line=dict(
            color=color,
            width=2,
            dash='dash'
        ),

        fill='toself',

        fillcolor=hex_to_rgba(
            color,
            0.08
        ),

        hoverinfo='skip'

    )



# ─────────────────────────────────────────────
# CREAR GRAFICO PCA
# ─────────────────────────────────────────────

def build_scatter():


    traces=[]


    # Elipses

    for k in [0,1]:

        sub = df[df['cluster']==k]

        traces.append(
            elipse_cluster(
                sub,
                cluster_colors[k],
                f'Cluster {k+1}'
            )
        )



    # Puntos

    for win_val,label,color in [

        (1,'Radiant gana','#1D9E75'),

        (0,'Radiant pierde','#E24B4A')

    ]:


        sub = df[
            df['radiant_win']==win_val
        ]


        traces.append(

            go.Scatter(

                x=sub['PC1'],

                y=sub['PC2'],


                mode='markers',


                name=label,


                marker=dict(

                    color=color,

                    size=7,

                    opacity=0.75

                ),


                customdata=sub['match_id'],

                hovertemplate=

                'Match %{customdata}<br>'+

                'PC1:%{x:.2f}<br>'+

                'PC2:%{y:.2f}'

            )

        )



    # Centroides

    cx = kmeans.cluster_centers_[:,0]

    cy = kmeans.cluster_centers_[:,1]



    traces.append(

        go.Scatter(

            x=cx,

            y=cy,


            mode='markers+text',


            name='Centroide',


            marker=dict(

                symbol='x',

                size=14,

                color='black'

            ),


            text=['C1','C2']

        )

    )



    fig = go.Figure(data=traces)



    fig.update_layout(

        title=
        'Espacio latente PCA con clusters KMeans (k=2)',


        xaxis_title='PC1',

        yaxis_title='PC2',


        template='plotly_white',


        height=560


    )


    return fig





# ─────────────────────────────────────────────
# MOSTRAR SCATTER
# ─────────────────────────────────────────────


fig = build_scatter()


st.plotly_chart(
    fig,
    use_container_width=True
)



# ─────────────────────────────────────────────
# SELECTOR DE PARTIDA
# ─────────────────────────────────────────────


st.subheader(
    "Detalle de partida"
)


match_id = st.selectbox(

    "Selecciona Match ID",

    df['match_id'].tolist()

)



row = df[
    df['match_id']==match_id
].iloc[0]



resultado = (

    "✓ Radiant gana"

    if row['radiant_win']==1

    else

    "✗ Radiant pierde"

)



cluster_id = int(row['cluster'])+1



st.write(
    f"""

**Match ID:** {match_id}


**Resultado:** {resultado}


**Cluster:** {cluster_id}


**PC1:** {round(row['PC1'],2)}


**PC2:** {round(row['PC2'],2)}

"""
)



# ─────────────────────────────────────────────
# GRAFICO BARRAS PCA
# ─────────────────────────────────────────────


vals = [

    round(row[c],2)

    for c in pc_cols

]



bar = go.Figure(

    go.Bar(

        x=pc_cols,

        y=vals,

        marker_color=[

            '#1D9E75' if v>=0

            else

            '#E24B4A'

            for v in vals

        ]

    )

)



bar.update_layout(

    title=f'Match {match_id} componentes PCA',

    template='plotly_white'

)



st.plotly_chart(

    bar,

    use_container_width=True

)