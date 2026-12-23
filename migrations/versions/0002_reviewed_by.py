from alembic import op
import sqlalchemy as sa

revision = "0002_reviewed_by"
down_revision = "0001_cases"
branch_labels = None
depends_on = None

def upgrade(): op.add_column("cases", sa.Column("reviewed_by", sa.String(120), nullable=True))
def downgrade(): op.drop_column("cases", "reviewed_by")
