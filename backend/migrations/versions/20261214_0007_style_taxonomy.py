"""Extend style values without reclassifying historical records."""
from alembic import op
import sqlalchemy as sa

revision = "20261214_0007"
down_revision = "20261213_0006"
branch_labels = None
depends_on = None


def upgrade():
    op.drop_constraint("ck_tutorial_makeup_styles_key", "tutorial_makeup_styles", type_="check")
    op.create_check_constraint(
        "ck_tutorial_makeup_styles_key", "tutorial_makeup_styles",
        "style_key IN ('natural', 'clean_girl', 'soft_glam', 'cute', 'cool_tone', 'baddie', 'neutral', 'party')",
    )
    op.add_column("tutorials", sa.Column("annotations_json", sa.JSON(), nullable=True))


def downgrade():
    # Refuse a downgrade that would lose annotations or invalidate active styles.
    connection = op.get_bind()
    if connection.execute(sa.text("SELECT count(*) FROM tutorials WHERE annotations_json IS NOT NULL")).scalar():
        raise RuntimeError("Export tutorial annotations before downgrading.")
    if connection.execute(sa.text("SELECT count(*) FROM tutorial_makeup_styles WHERE style_key NOT IN ('natural','neutral','party','cute')")).scalar():
        raise RuntimeError("New style records prevent a lossless downgrade.")
    op.drop_column("tutorials", "annotations_json")
    op.drop_constraint("ck_tutorial_makeup_styles_key", "tutorial_makeup_styles", type_="check")
    op.create_check_constraint("ck_tutorial_makeup_styles_key", "tutorial_makeup_styles", "style_key IN ('natural', 'neutral', 'party', 'cute')")
