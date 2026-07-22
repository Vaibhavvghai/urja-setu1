"""add_shipment_vessel_and_dark_fleet_supply

Revision ID: dc45715f7b53
Revises: be988eba35ab
Create Date: 2026-07-16 20:38:32.532609

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = 'dc45715f7b53'
down_revision: Union[str, Sequence[str], None] = 'be988eba35ab'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table('dark_fleet_supply',
    sa.Column('id', sa.Integer(), nullable=False),
    sa.Column('corridor_id', sa.Integer(), nullable=False),
    sa.Column('commodity', sa.String(), nullable=False),
    sa.Column('estimated_volume', sa.Float(), nullable=False),
    sa.Column('confidence_score_id', sa.Integer(), nullable=True),
    sa.Column('computed_at', sa.DateTime(), nullable=False),
    sa.Column('data_source', sa.String(), nullable=False),
    sa.ForeignKeyConstraint(['confidence_score_id'], ['confidence_scores.id'], ),
    sa.ForeignKeyConstraint(['corridor_id'], ['corridors.id'], ),
    sa.PrimaryKeyConstraint('id')
    )
    op.create_index(op.f('ix_dark_fleet_supply_id'), 'dark_fleet_supply', ['id'], unique=False)
    op.add_column('shipments', sa.Column('vessel_id', sa.Integer(), nullable=True))
    # op.create_foreign_key(None, 'shipments', 'vessels', ['vessel_id'], ['id'])

def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index(op.f('ix_dark_fleet_supply_id'), table_name='dark_fleet_supply')
    op.drop_table('dark_fleet_supply')
    
    with op.batch_alter_table('shipments', schema=None) as batch_op:
        batch_op.drop_column('vessel_id')
