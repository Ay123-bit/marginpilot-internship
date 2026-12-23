from alembic import op
import sqlalchemy as sa
from geoalchemy2 import Geometry

revision = "0001_cases"
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    is_postgres = op.get_bind().dialect.name == "postgresql"
    if is_postgres:
        op.execute("CREATE EXTENSION IF NOT EXISTS postgis")
    op.create_table("cases", sa.Column("id", sa.String(40), primary_key=True), sa.Column("restaurant_id", sa.String(100), nullable=False), sa.Column("channel", sa.String(20), nullable=False), sa.Column("message", sa.Text(), nullable=False), sa.Column("intent", sa.String(40), nullable=False), sa.Column("status", sa.String(30), nullable=False), sa.Column("confidence", sa.Float(), nullable=False), sa.Column("requires_human", sa.Boolean(), nullable=False), sa.Column("trace", sa.JSON(), nullable=False), sa.Column("created_at", sa.DateTime(timezone=True), nullable=False))
    if is_postgres:
        op.add_column("cases", sa.Column("restaurant_location", Geometry(geometry_type="POINT", srid=4326, spatial_index=True), nullable=True))
    op.create_index("ix_cases_restaurant_id", "cases", ["restaurant_id"])
    op.create_index("ix_cases_status", "cases", ["status"])
def downgrade():
    op.drop_table("cases")
    if op.get_bind().dialect.name == "postgresql":
        op.execute("DROP EXTENSION IF EXISTS postgis")
