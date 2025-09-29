# 🎵 Music Recommendation API

Sistema de recomendação musical com múltiplas abordagens: conteúdo, colaborativo, híbrido e baseado em popularidade.

## 🚀 Funcionalidades

- **Recomendação por Conteúdo**: Baseada em características musicais (energia, dançabilidade, etc.)
- **Recomendação Colaborativa**: Baseada em padrões de usuários similares
- **Recomendação Híbrida**: Combina abordagens de conteúdo e colaborativa
- **Recomendação por Popularidade**: Músicas populares por ano/gênero
- **Recomendação por Gênero/Artista**: Filtros por categoria musical
- **Análise Exploratória**: Notebook Jupyter com visualizações e estatísticas

## 📊 Dataset

Utiliza o dataset "Top 50 Music from 2010-2019" com características musicais detalhadas:
- Energia, Dançabilidade, Valência
- Beats per Minute (BPM)
- Acousticness, Speechiness, Liveness
- Popularidade e informações temporais

## 🛠️ Tecnologias

- **FastAPI**: Framework web moderno e rápido
- **Pandas**: Manipulação de dados
- **Scikit-learn**: Algoritmos de machine learning
- **NumPy**: Computação numérica
- **Matplotlib/Seaborn**: Visualizações
- **Jupyter**: Análise interativa
- **Docker**: Containerização

## 🚀 Como Executar

### Com Docker (Recomendado)

```bash
# Usando Makefile (mais fácil)
make build
make up

# Acessar API: http://localhost:8000
# Acessar Jupyter: http://localhost:8888
```

### Localmente

```bash
# Criar ambiente virtual
python -m venv venv_local
source venv_local/bin/activate  # Linux/Mac
# ou
venv_local\Scripts\activate     # Windows

# Instalar dependências
pip install -r requirements.txt

# Executar API
uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload

# Executar Jupyter
jupyter notebook --ip=0.0.0.0 --port=8889 --no-browser
```

## 📚 Endpoints da API

### 1. Recomendação por Conteúdo
```
GET /recommendations/content-based/{song_title}?limit=5&weights={"Energy":2.0}
```

### 2. Recomendação por Gênero/Artista
```
POST /recommendations/genre-artist
{
  "genre": "pop",
  "artist": "Bruno Mars",
  "limit": 5
}
```

### 3. Recomendação Colaborativa
```
GET /recommendations/collaborative/{user_id}?limit=5
```

### 4. Recomendação Híbrida
```
POST /recommendations/hybrid
{
  "song_title": "Bad Romance",
  "user_id": "u1",
  "content_weight": 0.7,
  "collab_weight": 0.3,
  "limit": 5
}
```

### 5. Recomendação por Popularidade
```
GET /recommendations/popular?year=2010&genre=dance%20pop&limit=5
```

## 🔧 Exemplos de Uso

### cURL
```bash
# Recomendação por conteúdo
curl "http://localhost:8000/recommendations/content-based/Bad%20Romance?limit=5"

# Recomendação por gênero
curl -X POST "http://localhost:8000/recommendations/genre-artist" \
  -H "Content-Type: application/json" \
  -d '{"genre":"dance pop","limit":5}'
```

### Python
```python
import requests

# Recomendação por conteúdo
response = requests.get("http://localhost:8000/recommendations/content-based/Bad%20Romance")
print(response.json())
```

## 📈 Documentação Interativa

- **API Docs**: `http://localhost:8000/docs` (Swagger UI)
- **Jupyter Notebook**: `http://localhost:8888` (análise de dados)

## 🎯 Algoritmos Implementados

1. **Similaridade por Cosseno**: Para recomendações baseadas em conteúdo
2. **Co-ocorrência**: Para filtro colaborativo
3. **Combinação Linear**: Para abordagem híbrida
4. **Ranking por Popularidade**: Para recomendações baseadas em tendências

## 📊 Análise de Dados

O projeto inclui análise exploratória completa (`analisys.ipynb`) com:
- Estatísticas descritivas
- Visualizações de distribuição
- Matriz de correlação
- Análise de outliers
- Insights sobre o dataset

## 🐳 Comandos Docker

```bash
# Comandos úteis via Makefile
make help          # Lista todos os comandos
make build         # Build da imagem
make up            # Subir containers
make down          # Parar containers
make logs          # Ver logs
make shell         # Entrar no container
make jupyter       # Iniciar Jupyter
make restart       # Reiniciar serviço
make clean         # Limpar tudo
```

## 📁 Estrutura do Projeto

```
├── app/
│   └── main.py              # API FastAPI
├── analisys.ipynb           # Análise exploratória
├── top50MusicFrom2010-2019.csv  # Dataset
├── requirements.txt         # Dependências Python
├── Dockerfile              # Configuração Docker
├── docker-compose.yml      # Orquestração
├── Makefile               # Comandos úteis
└── README.md              # Este arquivo
```