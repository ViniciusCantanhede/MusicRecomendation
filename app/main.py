from fastapi import FastAPI, HTTPException, Query
from pydantic import BaseModel
from typing import Optional, Dict, List
import pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.preprocessing import MinMaxScaler
import numpy as np
import os
import json


app = FastAPI(title="API de recomendação de músicas",
              description="APIs de recomendação musical: conteúdo, gênero/artista, colaborativo (feat), híbrido e popularidade.")


# ===== Carregar dados =====
DATA_PATH = os.path.join(os.path.dirname(os.path.dirname(__file__)), "top50MusicFrom2010-2019.csv")

if not os.path.exists(DATA_PATH):
    raise RuntimeError(f"Dataset não encontrado em {DATA_PATH}")

raw_df = pd.read_csv(DATA_PATH)

# Normalizar nomes de colunas esperadas e tratar aliases
column_aliases = {
    "Track.Name": "Title",
    "Artist.Name": "Artist",
    "Genre": "Genre",
    # Dataset atual com cabeçalhos descritivos
    "title": "Titulo",
    "artist": "Artista",
    "the genre of the track": "Genero",
    "year": "Ano",
    "Beats.Per.Minute -The tempo of the song": "Beats.Per.Minute (BPM)",
    "Energy- The energy of a song - the higher the value, the more energtic": "Energia",
    "Danceability - The higher the value, the easier it is to dance to this song": "Dancabilidade",
    "Loudness/dB - The higher the value, the louder the song": "Volume (dB)",
    "Liveness - The higher the value, the more likely the song is a live recording": "Liveness",
    "Valence - The higher the value, the more positive mood for the song": "Valence",
    "Length - The duration of the song": "Duração",
    "Acousticness - The higher the value the more acoustic the song is": "Acústico",
    "Speechiness - The higher the value the more spoken word the song contains": "Speechiness",
    "Popularity- The higher the value the more popular the song is": "Popularidade",
    "Beats.Per.Minute": "Beats.Per.Minute (BPM)",
    "BPM": "Beats.Per.Minute",
    "Energy": "Energy",
    "Danceability": "Danceability",
    "Loudness..dB..": "Loudness/dB",
    "Loudness/dB": "Loudness/dB",
    "Liveness": "Liveness",
    "Valence.": "Valence",
    "Valence": "Valence",
    "Length.": "Duração",
    "Length": "Duração",
    "Acousticness": "Acústico",
    "Speechiness.": "Speechiness",
    "Speechiness": "Speechiness",
    "Popularity": "Popularidade",
    "Year": "Year",
}

df = raw_df.rename(columns=column_aliases).copy()

# Garantir colunas essenciais
required_columns = [
    "Titulo",
    "Artista",
    "Genero",
    "Ano",
    "Beats.Per.Minute (BPM)",
    "Energia",
    "Dancabilidade",
    "Volume (dB)",
    "Liveness",
    "Valence",
    "Duração",
    "Acústico",
    "Speechiness",
    "Popularidade",
]

missing = [c for c in required_columns if c not in df.columns]
if missing:
    raise RuntimeError(f"Colunas ausentes no dataset: {missing}")

# Remover linhas com dados faltantes nas features numéricas
feature_columns = [
    "Beats.Per.Minute (BPM)",
    "Energia",
    "Dancabilidade",
    "Volume (dB)",
    "Liveness",
    "Valence",
    "Duração",
    "Acústico",
    "Speechiness",
    "Popularidade",
]

df = df.dropna(subset=feature_columns)

# Escalonamento MinMax para as features numéricas
scaler = MinMaxScaler()
df_scaled = df.copy()
df_scaled[feature_columns] = scaler.fit_transform(df_scaled[feature_columns])

# Aplicando a similaridade por cosseno
similarity_matrix = cosine_similarity(df_scaled[feature_columns])


class GenreArtistRequest(BaseModel):
    """ Requisição para a recomendação de gênero/artista """
    genre: Optional[str] = None
    artist: Optional[str] = None
    limit: int = 5


class HybridRequest(BaseModel):
    """ Requisição para a recomendação híbrida """
    song_title: str
    user_id: str
    content_weight: float = 0.7
    collab_weight: float = 0.3
    limit: int = 5


# ===== Utilidades =====
def _validate_limit(limit: int) -> int:
    """ Retorna o limite máximo de 5 """
    return max(1, int(limit))


def _get_song_index_by_title(song_title: str) -> int:
    """ Retorna o índice da música correspondente ao título fornecido """
    matches = df.index[df["Titulo"].str.lower() == song_title.lower()].tolist()
    if not matches:
        raise HTTPException(status_code=404, detail="Música não encontrada")
    return matches[0]


def _weighted_similarity_scores(base_index: int, weights: Optional[Dict[str, float]]) -> np.ndarray:
    """ Retorna as pontuações de similaridade ponderadas para todas as músicas em relação à música base """
    if not weights:
        # Usar a matriz de similaridade global já computada
        return similarity_matrix[base_index]

    # Construir vetor de características ponderado e computar similaridade manualmente
    weight_vector = np.array([weights.get(col, 1.0) for col in feature_columns], dtype=float)
    # Normalizar pesos para evitar escalas extremas
    if weight_vector.sum() <= 0:
        """ Se a soma dos pesos for zero ou negativa, define todos os pesos como 1 """
        weight_vector = np.ones_like(weight_vector)

    X = df_scaled[feature_columns].to_numpy()
    # Multiplica a matriz de características ponderadas pelo vetor de pesos
    x_base = X[base_index] * weight_vector
    Xw = X * weight_vector
    # similaridade cosseno entre x_base e todas as linhas em Xw
    denom = (np.linalg.norm(x_base) * np.linalg.norm(Xw, axis=1) + 1e-12)
    sim = Xw @ x_base / denom
    return sim


# ===== Endpoints =====
@app.get("/recommendations/content-based/{song_title}")
async def content_based_recommendations(
    song_title: str,
    limit: int = 5,
    weights: Optional[str] = Query(default=None, description="JSON com pesos por feature, ex: {\"Energia\":2.0}")
):
    """
    Retorna músicas semelhantes a "song_title" considerando características musicais.

    - Param "limit": número de recomendações (padrão 5)
    - Param "weights": dicionário de pesos para cada feature numérica (ex: {"Energy": 2.0})
    """
    limit = _validate_limit(limit)
    base_idx = _get_song_index_by_title(song_title)

    parsed_weights: Optional[Dict[str, float]] = None
    if weights:
        try:
            parsed = json.loads(weights)
            if isinstance(parsed, dict):
                parsed_weights = {str(k): float(v) for k, v in parsed.items()}
        except Exception:
            parsed_weights = None

    sims = _weighted_similarity_scores(base_idx, parsed_weights)
    # Excluir a própria música
    indices = np.argsort(-sims)
    indices = [i for i in indices if i != base_idx][:limit]

    results = df.iloc[indices][["Titulo", "Artista", "Genero", "Ano", "Popularidade"]].copy()
    results["similarity"] = [float(sims[i]) for i in indices]
    return {"base": df.iloc[base_idx]["Titulo"], "recommendations": results.to_dict(orient="records")}


@app.post("/recommendations/genre-artist")
async def genre_artist_recommendations(request: GenreArtistRequest):
    """
    Retorna músicas do mesmo gênero e/ou artista, ordenadas por popularidade.
    Se ambos forem fornecidos, usa OR (gênero OU artista).
    """
    q = df
    filters = []
    if request.genre:
        filters.append(q["Genero"].str.lower() == request.genre.lower())
    if request.artist:
        filters.append(q["Artista"].str.lower() == request.artist.lower())

    if filters:
        mask = filters[0]
        for f in filters[1:]:
            mask = mask | f
        q = q[mask]

    if q.empty:
        raise HTTPException(status_code=404, detail="Nenhuma música encontrada para o filtro")

    out = q.sort_values(by=["Popularidade"], ascending=False).head(_validate_limit(request.limit))
    return out[["Titulo", "Artista", "Genero", "Ano", "Popularidade"]].to_dict(orient="records")


# Simular interações usuário-música para filtro colaborativo
# Mapa user_id -> conjunto de títulos curtidos
user_likes: Dict[str, set] = {
    "u1": set(df.sort_values("Popularidade", ascending=False).head(5)["Titulo"].tolist()),
    "u2": set(df[df["Genero"].str.contains("pop", case=False, na=False)].head(5)["Titulo"].tolist()),
    "u3": set(df[df["Artista"].isin(df["Artista"].value_counts().head(3).index)].head(5)["Titulo"].tolist()),
}


def _cooccurrence_scores(target_user: str) -> Dict[str, float]:
    """ Retorna as pontuações de co-ocorrência para todas as músicas em relação ao usuário alvo """
    liked = user_likes.get(target_user, set())
    if not liked:
        return {}

    # Contagem de co-ocorrência: para cada outro usuário, músicas que eles gostam junto com as do alvo
    scores: Dict[str, float] = {}
    for other_user, other_liked in user_likes.items():
        if other_user == target_user:
            continue
        overlap = liked & other_liked
        if not overlap:
            continue
        # Incrementa score das músicas do outro usuário que o alvo ainda não curtiu
        candidates = other_liked - liked
        for title in candidates:
            scores[title] = scores.get(title, 0.0) + 1.0 * len(overlap)
    return scores


@app.get("/recommendations/collaborative/{user_id}")
async def collaborative_recommendations(user_id: str, limit: int = 5):
    """
    Recomendação por filtro colaborativo simples via co-ocorrência de curtidas.
    """
    limit = _validate_limit(limit)
    scores = _cooccurrence_scores(user_id)
    if not scores:
        # fallback: recomendar por popularidade geral
        fallback = df.sort_values("Popularidade", ascending=False).head(limit)
        return {
            "user_id": user_id,
            "recommendations": fallback[["Titulo", "Artista", "Genero", "Ano", "Popularidade"]].to_dict(orient="records"),
            "note": "Sem histórico/co-ocorrências suficientes; usando popularidade geral."
        }

    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)[:limit]
    titles = [t for t, _ in ranked]
    sub = df[df["Titulo"].isin(titles)].copy()
    # manter ordem
    order = {t: i for i, t in enumerate(titles)}
    sub["_order"] = sub["Titulo"].map(order)
    sub = sub.sort_values("_order")
    sub["collab_score"] = sub["Titulo"].map(dict(ranked))
    return {
        "user_id": user_id,
        "recommendations": sub[["Titulo", "Artista", "Genero", "Ano", "Popularidade", "collab_score"]].to_dict(orient="records"),
    }


@app.post("/recommendations/hybrid")
async def hybrid_recommendations(request: HybridRequest):
    """
    Combina conteúdo e colaborativo com pesos. Se colaborativo não tiver dados, usa apenas conteúdo.
    """
    limit = _validate_limit(request.limit)
    base_idx = _get_song_index_by_title(request.song_title)

    # Conteúdo
    content_scores = _weighted_similarity_scores(base_idx, None)
    content_rank = {int(i): float(s) for i, s in enumerate(content_scores)}

    # Colaborativo
    collab_scores = _cooccurrence_scores(request.user_id)
    collab_rank_title = {t: float(s) for t, s in collab_scores.items()}
    collab_rank_idx = {int(i): collab_rank_title.get(df.iloc[i]["Title"], 0.0) for i in range(len(df))}

    # Combinação linear
    alpha = float(request.content_weight)
    beta = float(request.collab_weight)
    denom = alpha + beta if (alpha + beta) > 0 else 1.0
    alpha /= denom
    beta /= denom

    combined = {
        i: alpha * content_rank[i] + beta * collab_rank_idx[i]
        for i in range(len(df))
    }

    # Ordenar, excluir a própria música
    ranked_indices = sorted(combined.keys(), key=lambda i: combined[i], reverse=True)
    ranked_indices = [i for i in ranked_indices if i != base_idx][:limit]

    results = df.iloc[ranked_indices][["Titulo", "Artista", "Genero", "Ano", "Popularidade"]].copy()
    results["hybrid_score"] = [float(combined[i]) for i in ranked_indices]
    return {
        "base": df.iloc[base_idx]["Titulo"],
        "user_id": request.user_id,
        "recommendations": results.to_dict(orient="records"),
        "weights": {"content": alpha, "collaborative": beta},
    }


@app.get("/recommendations/popular")
async def popular_recommendations(year: Optional[int] = None, genre: Optional[str] = None, limit: int = 5):
    """
    Retorna músicas populares filtradas por ano e/ou gênero.
    """
    limit = _validate_limit(limit)
    q = df
    if year is not None:
        q = q[q["Ano"] == int(year)]
    if genre is not None:
        q = q[q["Genero"].str.lower() == genre.lower()]

    if q.empty:
        raise HTTPException(status_code=404, detail="Nenhuma música encontrada para o filtro")

    out = q.sort_values("Popularidade", ascending=False).head(limit)
    return out[["Titulo", "Artista", "Genero", "Ano", "Popularidade"]].to_dict(orient="records")


@app.get("/")
async def root():
    return {"message": "API de recomendação de músicas - OK"}