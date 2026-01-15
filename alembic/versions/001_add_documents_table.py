"""Add documents table

Revision ID: 001_add_documents
Revises: 
Create Date: 2026-01-08 15:08:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision = '001_add_documents'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create documents table
    op.create_table(
        'documents',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('userId', sa.Integer(), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('originalName', sa.String(length=255), nullable=False),
        sa.Column('filePath', sa.String(length=500), nullable=False),
        sa.Column('fileSize', sa.Integer(), nullable=False),
        sa.Column('mimeType', sa.String(length=100), nullable=False),
        sa.Column('status', sa.Enum('pending', 'processing', 'completed', 'failed', name='processingstatus'), nullable=False),
        sa.Column('lineCount', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('processedLines', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('extractedText', sa.Text(), nullable=True),
        sa.Column('errorMessage', sa.Text(), nullable=True),
        sa.Column('createdAt', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('updatedAt', sa.DateTime(), nullable=False, server_default=sa.text('NOW()')),
        sa.Column('processedAt', sa.DateTime(), nullable=True),
        sa.PrimaryKeyConstraint('id'),
        sa.ForeignKeyConstraint(['userId'], ['users.id'], ),
    )
    op.create_index(op.f('ix_documents_id'), 'documents', ['id'], unique=False)
    op.create_index(op.f('ix_documents_userId'), 'documents', ['userId'], unique=False)
    op.create_index(op.f('ix_documents_status'), 'documents', ['status'], unique=False)


def downgrade() -> None:
    op.drop_index(op.f('ix_documents_status'), table_name='documents')
    op.drop_index(op.f('ix_documents_userId'), table_name='documents')
    op.drop_index(op.f('ix_documents_id'), table_name='documents')
    op.drop_table('documents')
    op.execute('DROP TYPE processingstatus')
