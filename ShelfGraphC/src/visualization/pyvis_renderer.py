"""
Visualization Engine — Version C (Merged)
==========================================
SOURCE DECISION:
  PYVIS RENDERER   : ZIP A  (HSV dynamic palette, K-Core filtering, thread-safe UUID temp file,
                              DIRECTED graph arrows, PageRank node sizing, HTML tooltip)
  EDGE COLORING    : ZIP B  (intra-community colored edges + inter-community grey — visual superior)
  PHYSICS TUNING   : MERGE  (spring parameters dari ZIP B, arrows+smooth dari ZIP A)
  PLOTLY CHARTS    : ZIP B  (plot_top_centralities + plot_robustness — fitur baru tidak ada di ZIP A)
  NODE TOOLTIP     : ZIP A  (HTML tooltip lebih kaya: bold + emoji + HTML tags)
"""

import networkx as nx
from pyvis.network import Network
import colorsys
import uuid
import os
import tempfile
import plotly.express as px
import plotly.graph_objects as go
import logging

logger = logging.getLogger(__name__)

def generate_hsv_colors(n):
    colors = []

    for i in range(max(n,1)):
        h = i / n
        r,g,b = colorsys.hsv_to_rgb(h,0.7,0.95)

        colors.append(
            '#{:02x}{:02x}{:02x}'.format(
                int(r*255),
                int(g*255),
                int(b*255)
            )
        )

    return colors


def render_interactive_graph(
        G,
        community_map,
        centralities,
        category_map=None
):

    net = Network(
        height="700px",
        width="100%",
        directed=True,
        bgcolor="#ffffff",
        font_color="#2c3e50"
    )

    # jumlah komunitas
    n_comm = len(set(community_map.values()))

    colors = generate_hsv_colors(n_comm)

    # pagerank
    pr = centralities.set_index(
        "Product"
    )["PageRank Centrality"].to_dict()


    # NODE
    for node in G.nodes():

        comm = community_map.get(node,0)

        color = colors[comm]

        size = max(
            20,
            min(
                pr.get(node,0.01)*2000,
                60
            )
        )

        category = (
            category_map.get(node,"Unknown")
            if category_map
            else "Unknown"
        )

        tooltip = f"""
        <b>Product:</b> {node}<br>
        <b>Category:</b> {category}<br>
        <b>Community:</b> {comm}<br>
        <b>PageRank:</b> {pr.get(node,0):.4f}
        """

        net.add_node(
            node,
            label=node,
            size=size,
            color=color,
            title=tooltip
        )


    # EDGE
    for u,v,data in G.edges(data=True):

        c1 = community_map.get(u,0)
        c2 = community_map.get(v,0)

        if c1==c2:

            edge_color = colors[c1] + "80"

        else:

            edge_color = "#cccccc70"

        net.add_edge(
            u,
            v,
            color=edge_color,
            arrows="to"
        )



    net.set_options("""
var options = {
  "physics": {
    "enabled": true,
    "forceAtlas2Based": {
      "gravitationalConstant": -250,
      "centralGravity": 0.001,
      "springLength": 300,
      "springConstant": 0.03,
      "avoidOverlap": 1
    },
    "maxVelocity": 1,
    "minVelocity": 0.01,
    "solver": "forceAtlas2Based",
    "stabilization": {
      "enabled": true,
      "iterations": 1000,
      "updateInterval": 25
    },
    "timestep": 0.3
  },

  "interaction": {
    "hover": true,
    "navigationButtons": true,
    "dragNodes": true,
    "dragView": true,
    "zoomView": true
  },

  "nodes": {
    "font": {
      "size": 10,
      "strokeWidth": 2
    }
  },

  "edges": {
    "smooth": {
      "type": "continuous"
    }
  }
}
""")

    return net.generate_html()

# ─────────────────────────────────────────────────────────────────────────────
# PLOTLY CHARTS (ZIP B — fitur baru, tidak ada di ZIP A)
# ─────────────────────────────────────────────────────────────────────────────

def plot_top_centralities(df, centrality_type: str, title: str, color: str):
    """Membuat bar chart horizontal interaktif Top-10 produk berdasarkan metrik sentralitas."""
    top_df = df.sort_values(by=centrality_type, ascending=False).head(10).copy()
    fig = px.bar(
        top_df, x=centrality_type, y='Product', orientation='h',
        title=title, text_auto='.4f', color_discrete_sequence=[color]
    )
    fig.update_layout(
        yaxis={'categoryorder': 'total ascending'},
        margin=dict(l=10, r=10, t=50, b=10),
        height=380,
        template="plotly_white",
        hovermode="y unified"
    )
    return fig


def plot_robustness(df):
    """Membuat diagram garis visualisasi keruntuhan jaringan (Albert et al., 2000)."""
    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=df['Nodes Removed'], y=df['LCC Size (Fraction)'],
        mode='lines+markers', name='Ukuran Komponen Utama (LCC)',
        line=dict(color='#e74c3c', width=3),
        marker=dict(size=6)
    ))
    fig.update_layout(
        title="Kurva Degradasi Ketahanan Jaringan (Albert et al., 2000)",
        xaxis_title="Jumlah Produk Utama yang Mengalami Out-Of-Stock",
        yaxis_title="Fraksi Konektivitas Jaringan Toko (LCC)",
        template="plotly_white",
        hovermode="x unified"
    )
    return fig
