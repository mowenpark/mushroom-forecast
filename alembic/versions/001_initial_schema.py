"""Initial schema with PostGIS support

Revision ID: 001_initial_schema
Revises:
Create Date: 2024-01-01 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
import geoalchemy2
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_initial_schema'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Enable PostGIS extension
    op.execute('CREATE EXTENSION IF NOT EXISTS postgis')
    op.execute('CREATE EXTENSION IF NOT EXISTS postgis_topology')

    # Create species table
    op.create_table(
        'species',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('scientific_name', sa.String(length=200), nullable=False),
        sa.Column('common_name', sa.String(length=200), nullable=False),
        sa.Column('edibility_rating', sa.Integer(), nullable=False),
        sa.Column('habitat_preferences', sa.Text(), nullable=True),
        sa.Column('fruiting_season', sa.String(length=100), nullable=True),
        sa.Column('cap_color', sa.String(length=100), nullable=True),
        sa.Column('spore_print_color', sa.String(length=100), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('warnings', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_species_id'), 'species', ['id'], unique=False)
    op.create_index(op.f('ix_species_scientific_name'), 'species', ['scientific_name'], unique=True)
    op.create_index('idx_species_edibility', 'species', ['edibility_rating'], unique=False)
    op.create_index('idx_species_scientific_name_trgm', 'species', ['scientific_name'], unique=False)

    # Create observations table
    op.create_table(
        'observations',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('species_id', sa.Integer(), nullable=False),
        sa.Column('location', geoalchemy2.types.Geography(geometry_type='POINT', srid=4326, from_text='ST_GeogFromText', name='geography'), nullable=False),
        sa.Column('observed_date', sa.Date(), nullable=False),
        sa.Column('source', sa.Enum('INATURALIST', 'GBIF', 'MANUAL', name='observationsource'), nullable=False),
        sa.Column('external_id', sa.String(length=100), nullable=True),
        sa.Column('coordinate_uncertainty_meters', sa.Float(), nullable=True),
        sa.Column('quality_grade', sa.String(length=50), nullable=True),
        sa.Column('observer_name', sa.String(length=200), nullable=True),
        sa.Column('photo_url', sa.String(length=500), nullable=True),
        sa.Column('notes', sa.String(length=1000), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['species_id'], ['species.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_observation_id'), 'observations', ['id'], unique=False)
    op.create_index(op.f('ix_observation_species_id'), 'observations', ['species_id'], unique=False)
    op.create_index('idx_observation_date', 'observations', ['observed_date'], unique=False)
    op.create_index('idx_observation_species_date', 'observations', ['species_id', 'observed_date'], unique=False)
    op.create_index('idx_observation_source_external_id', 'observations', ['source', 'external_id'], unique=True)
    # Create spatial index using raw SQL
    op.execute('CREATE INDEX idx_observation_location ON observations USING GIST (location)')

    # Create weather_data table
    op.create_table(
        'weather_data',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('location', geoalchemy2.types.Geography(geometry_type='POINT', srid=4326, from_text='ST_GeogFromText', name='geography'), nullable=False),
        sa.Column('date', sa.Date(), nullable=False),
        sa.Column('temperature_mean_c', sa.Float(), nullable=True),
        sa.Column('temperature_min_c', sa.Float(), nullable=True),
        sa.Column('temperature_max_c', sa.Float(), nullable=True),
        sa.Column('precipitation_mm', sa.Float(), nullable=True),
        sa.Column('humidity_mean_percent', sa.Float(), nullable=True),
        sa.Column('soil_moisture_percent', sa.Float(), nullable=True),
        sa.Column('cloud_cover_percent', sa.Float(), nullable=True),
        sa.Column('wind_speed_kmh', sa.Float(), nullable=True),
        sa.Column('source', sa.String(length=50), nullable=False),
        sa.Column('data_quality', sa.String(length=20), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.CheckConstraint('precipitation_mm >= 0', name='check_precipitation_positive'),
        sa.CheckConstraint('humidity_mean_percent >= 0 AND humidity_mean_percent <= 100', name='check_humidity_range'),
        sa.CheckConstraint('soil_moisture_percent >= 0 AND soil_moisture_percent <= 100', name='check_soil_moisture_range'),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_weather_data_id'), 'weather_data', ['id'], unique=False)
    op.create_index('idx_weather_date', 'weather_data', ['date'], unique=False)
    op.execute('CREATE INDEX idx_weather_location ON weather_data USING GIST (location)')

    # Create predictions table
    op.create_table(
        'predictions',
        sa.Column('id', sa.Integer(), nullable=False),
        sa.Column('species_id', sa.Integer(), nullable=False),
        sa.Column('region_center', geoalchemy2.types.Geography(geometry_type='POINT', srid=4326, from_text='ST_GeogFromText', name='geography'), nullable=False),
        sa.Column('bbox_north', sa.Float(), nullable=False),
        sa.Column('bbox_south', sa.Float(), nullable=False),
        sa.Column('bbox_east', sa.Float(), nullable=False),
        sa.Column('bbox_west', sa.Float(), nullable=False),
        sa.Column('prediction_date', sa.Date(), nullable=False),
        sa.Column('target_date', sa.Date(), nullable=True),
        sa.Column('grid_resolution_meters', sa.Integer(), nullable=False),
        sa.Column('probability_grid', postgresql.JSON(astext_type=sa.Text()), nullable=False),
        sa.Column('weather_conditions', postgresql.JSON(astext_type=sa.Text()), nullable=True),
        sa.Column('model_version', sa.String(length=50), nullable=True),
        sa.Column('confidence_score', sa.Float(), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('expires_at', sa.DateTime(), nullable=True),
        sa.ForeignKeyConstraint(['species_id'], ['species.id'], ),
        sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_prediction_id'), 'predictions', ['id'], unique=False)
    op.create_index(op.f('ix_prediction_species_id'), 'predictions', ['species_id'], unique=False)
    op.create_index('idx_prediction_species_date', 'predictions', ['species_id', 'prediction_date'], unique=False)
    op.create_index('idx_prediction_target_date', 'predictions', ['target_date'], unique=False)
    op.create_index('idx_prediction_expires_at', 'predictions', ['expires_at'], unique=False)
    op.execute('CREATE INDEX idx_prediction_region_center ON predictions USING GIST (region_center)')


def downgrade() -> None:
    op.drop_table('predictions')
    op.drop_table('weather_data')
    op.drop_table('observations')
    op.drop_table('species')
    op.execute('DROP EXTENSION IF EXISTS postgis_topology')
    op.execute('DROP EXTENSION IF EXISTS postgis')
