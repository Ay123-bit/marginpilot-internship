from alembic import op

revision = "0003_restaurant_locations"
down_revision = "0002_reviewed_by"
branch_labels = None
depends_on = None


def upgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("""
            CREATE TABLE restaurant_locations (
                restaurant_id varchar(100) PRIMARY KEY,
                name varchar(200) NOT NULL,
                location geography(POINT, 4326) NOT NULL
            )
        """)
        op.execute("CREATE INDEX ix_restaurant_locations_geog ON restaurant_locations USING GIST (location)")


def downgrade():
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP TABLE restaurant_locations")
