"""Create the initial Nexus schema."""

from alembic import op

from backend import models  # noqa: F401
from backend.database import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # The first migration intentionally derives from the typed SQLAlchemy
    # metadata so local and production schemas cannot drift at project start.
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
