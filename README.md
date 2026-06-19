# Mushroom Forecast

A geospatial ML application that predicts edible mushroom occurrences using weather data and historical observations.

## Features

- **Species Database**: Comprehensive database of edible mushroom species with habitat and identification information
- **Historical Observations**: Integration with iNaturalist and GBIF for mushroom occurrence data
- **Weather Integration**: Fetches historical and forecast weather data from Open-Meteo API
- **ML Predictions**: PyTorch-based models for predicting mushroom occurrence probabilities
- **Heatmap Visualization**: Generate probability heatmaps for mushroom occurrences
- **Cost-Optimized**: Designed for AWS deployment with aggressive caching and efficient queries

## Technology Stack

- **Backend**: Python 3.11, FastAPI
- **Database**: PostgreSQL 15 with PostGIS extension
- **Cache**: Redis
- **ML**: PyTorch
- **Deployment**: Docker, AWS ECS Fargate Spot (or EC2)
- **CI/CD**: GitHub Actions

## Quick Start

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- PostgreSQL with PostGIS (for local development without Docker)

### Local Development with Docker

1. Clone the repository:
```bash
git clone https://github.com/yourusername/mushroom-forecast.git
cd mushroom-forecast
```

2. Copy environment variables:
```bash
cp .env.example .env
```

3. Start services:
```bash
docker-compose up -d
```

4. Run database migrations:
```bash
docker-compose exec api alembic upgrade head
```

5. Seed the database with common species:
```bash
docker-compose exec api python scripts/seed_species.py
```

6. Access the API:
- API: http://localhost:8000
- Docs: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

### Local Development without Docker

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install dependencies:
```bash
pip install -r requirements.txt
pip install -r requirements-dev.txt
```

3. Set up PostgreSQL with PostGIS:
```bash
# Install PostgreSQL and PostGIS
# Create database
createdb mushroom_forecast
psql mushroom_forecast -c "CREATE EXTENSION postgis;"
```

4. Configure environment:
```bash
cp .env.example .env
# Edit .env with your database credentials
```

5. Run migrations:
```bash
alembic upgrade head
```

6. Seed species data:
```bash
python scripts/seed_species.py
```

7. Start the server:
```bash
uvicorn app.main:app --reload
```

## API Endpoints

### Species
- `GET /api/v1/species/` - List all species
- `GET /api/v1/species/{id}` - Get species by ID
- `POST /api/v1/species/` - Create new species
- `PATCH /api/v1/species/{id}` - Update species
- `DELETE /api/v1/species/{id}` - Delete species

### Observations
- `GET /api/v1/observations/` - List observations with filtering
- `GET /api/v1/observations/{id}` - Get observation by ID
- `POST /api/v1/observations/fetch` - Trigger background fetch from external APIs

### Weather
- `GET /api/v1/weather/` - Get weather data for location and date range
- `POST /api/v1/weather/fetch` - Fetch weather data from Open-Meteo

### Predictions
- `POST /api/v1/predictions/generate` - Generate prediction heatmap
- `GET /api/v1/predictions/{id}` - Get prediction by ID
- `GET /api/v1/predictions/{id}/heatmap` - Get heatmap visualization data
- `GET /api/v1/predictions/species/{species_id}` - List predictions for species

### Health
- `GET /health` - Health check endpoint

## Testing

Run tests with pytest:
```bash
pytest tests/ -v
```

With coverage:
```bash
pytest tests/ --cov=app --cov-report=html
```

## Deployment

### AWS ECS Fargate

1. Build and push Docker image to ECR:
```bash
aws ecr get-login-password --region us-east-1 | docker login --username AWS --password-stdin YOUR_ECR_URL
docker build -t mushroom-forecast .
docker tag mushroom-forecast:latest YOUR_ECR_URL/mushroom-forecast:latest
docker push YOUR_ECR_URL/mushroom-forecast:latest
```

2. Configure GitHub Secrets:
- `AWS_ACCESS_KEY_ID`
- `AWS_SECRET_ACCESS_KEY`

3. Push to `main` or `develop` branch to trigger deployment

### Cost Optimization Tips

1. **Use Spot Instances**: Configure ECS tasks to use Fargate Spot for 70% cost savings
2. **Enable Caching**: Ensure Redis is configured and `CACHE_ENABLED=true`
3. **Data Retention**: Set `OBSERVATION_RETENTION_YEARS` appropriately
4. **Query Limits**: Use pagination on all list endpoints
5. **Pre-compute**: Generate predictions during off-peak hours

## Database Schema

- **species**: Mushroom species information
- **observations**: Historical mushroom sightings
- **weather_data**: Historical weather measurements
- **predictions**: Cached ML predictions with probability grids

All tables with geospatial data use PostGIS `geography` type with SRID 4326 (WGS 84).

## Architecture

```
┌─────────────┐     ┌──────────────┐     ┌─────────────┐
│   Client    │────▶│   FastAPI    │────▶│ PostgreSQL  │
│             │     │   (uvicorn)  │     │  + PostGIS  │
└─────────────┘     └──────────────┘     └─────────────┘
                           │                      ▲
                           │                      │
                           ▼                      │
                    ┌──────────────┐              │
                    │    Redis     │              │
                    │   (Cache)    │              │
                    └──────────────┘              │
                           │                      │
                           ▼                      │
                    ┌──────────────┐              │
                    │  External    │              │
                    │    APIs      │──────────────┘
                    │ (iNaturalist,│
                    │ GBIF,        │
                    │ Open-Meteo)  │
                    └──────────────┘
```

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Run tests and linting
5. Submit a pull request

## License

See LICENSE file for details.

## Support

For issues and questions, please open a GitHub issue.
