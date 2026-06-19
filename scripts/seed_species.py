"""Script to seed database with common edible mushroom species."""

import asyncio
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import AsyncSessionLocal
from app.models.database.species import Species
# Import all models so SQLAlchemy can resolve cross-table relationships
# (Species references Observation/Prediction via string-name relationships).
from app.models.database import observation as _observation  # noqa: F401
from app.models.database import prediction as _prediction  # noqa: F401
from app.core.logging import configure_logging, get_logger

configure_logging()
logger = get_logger(__name__)


COMMON_EDIBLE_SPECIES = [
    {
        "scientific_name": "Cantharellus cibarius",
        "common_name": "Golden Chanterelle",
        "edibility_rating": 5,
        "habitat_preferences": "Coniferous and mixed forests, mycorrhizal with trees",
        "fruiting_season": "Summer-Fall",
        "cap_color": "Golden yellow to orange",
        "spore_print_color": "Pale yellow",
        "description": "Highly prized edible mushroom with a fruity aroma",
        "warnings": "Can be confused with false chanterelles (Hygrophoropsis aurantiaca)"
    },
    {
        "scientific_name": "Boletus edulis",
        "common_name": "King Bolete (Porcini)",
        "edibility_rating": 5,
        "habitat_preferences": "Coniferous and deciduous forests, mycorrhizal",
        "fruiting_season": "Summer-Fall",
        "cap_color": "Brown to reddish-brown",
        "spore_print_color": "Olive-brown",
        "description": "One of the most prized edible mushrooms worldwide",
        "warnings": "Avoid bitter boletes and those that stain blue when cut"
    },
    {
        "scientific_name": "Morchella esculenta",
        "common_name": "Yellow Morel",
        "edibility_rating": 5,
        "habitat_preferences": "Disturbed soil, orchards, burned areas",
        "fruiting_season": "Spring",
        "cap_color": "Yellow to tan",
        "spore_print_color": "Cream to pale yellow",
        "description": "Highly sought-after spring mushroom with honeycomb appearance",
        "warnings": "Must be cooked before eating; some people may have allergic reactions"
    },
    {
        "scientific_name": "Pleurotus ostreatus",
        "common_name": "Oyster Mushroom",
        "edibility_rating": 4,
        "habitat_preferences": "Dead or dying hardwood trees",
        "fruiting_season": "Fall-Spring",
        "cap_color": "White to gray or tan",
        "spore_print_color": "White to lilac-gray",
        "description": "Common cultivated and wild edible mushroom",
        "warnings": "Generally safe, but confirm proper identification"
    },
    {
        "scientific_name": "Laetiporus sulphureus",
        "common_name": "Chicken of the Woods",
        "edibility_rating": 4,
        "habitat_preferences": "Dead or dying hardwood and conifer trees",
        "fruiting_season": "Summer-Fall",
        "cap_color": "Bright orange to yellow",
        "spore_print_color": "White",
        "description": "Large, bright mushroom with chicken-like texture when cooked",
        "warnings": "Some people experience digestive upset; eat only young specimens"
    },
    {
        "scientific_name": "Agaricus campestris",
        "common_name": "Field Mushroom",
        "edibility_rating": 4,
        "habitat_preferences": "Grassy fields, lawns, pastures",
        "fruiting_season": "Summer-Fall",
        "cap_color": "White to light brown",
        "spore_print_color": "Dark brown to chocolate",
        "description": "Common wild relative of the cultivated button mushroom",
        "warnings": "Can be confused with toxic Agaricus species; check for yellow staining"
    },
    {
        "scientific_name": "Coprinus comatus",
        "common_name": "Shaggy Mane",
        "edibility_rating": 4,
        "habitat_preferences": "Disturbed soil, lawns, roadsides",
        "fruiting_season": "Spring-Fall",
        "cap_color": "White with shaggy scales",
        "spore_print_color": "Black",
        "description": "Distinctive mushroom that deliquesces (turns to ink) quickly",
        "warnings": "Must be eaten very fresh; do not consume with alcohol"
    },
    {
        "scientific_name": "Hericium erinaceus",
        "common_name": "Lion's Mane",
        "edibility_rating": 4,
        "habitat_preferences": "Dead or dying hardwood trees, especially oak",
        "fruiting_season": "Late Summer-Fall",
        "cap_color": "White to cream",
        "spore_print_color": "White",
        "description": "Unique-looking mushroom with cascading spines; medicinal properties",
        "warnings": "Generally safe; may cause mild digestive upset in some people"
    },
]


async def seed_species(session: AsyncSession):
    """Seed species data into database."""

    for species_data in COMMON_EDIBLE_SPECIES:
        # Check if species already exists
        from sqlalchemy import select
        query = select(Species).where(Species.scientific_name == species_data["scientific_name"])
        result = await session.execute(query)
        existing = result.scalar_one_or_none()

        if existing:
            logger.info(f"Species already exists: {species_data['scientific_name']}")
            continue

        # Create new species
        species = Species(**species_data)
        session.add(species)
        logger.info(f"Added species: {species_data['scientific_name']}")

    await session.commit()
    logger.info("Species seeding completed")


async def main():
    """Main function."""
    logger.info("Starting species seed script")

    async with AsyncSessionLocal() as session:
        await seed_species(session)

    logger.info("Seed script completed successfully")


if __name__ == "__main__":
    asyncio.run(main())
