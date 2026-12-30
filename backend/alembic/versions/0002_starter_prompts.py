"""starter prompts"""
import sqlalchemy as sa

from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None

PROMPTS = [
    ("beginner", "daily life", "Describe what you usually do in the morning."),
    ("beginner", "food", "What is your favourite meal, and why do you like it?"),
    ("beginner", "family", "Tell me about someone who is important to you."),
    ("beginner", "free time", "What do you enjoy doing at the weekend?"),
    ("beginner", "places", "Describe the town or city where you live."),
    ("intermediate", "work", "Introduce yourself as if you were in a job interview."),
    ("intermediate", "travel", "Describe a journey you remember well. What happened?"),
    ("intermediate", "technology", "How has your phone changed the way you live?"),
    ("intermediate", "learning", "Talk about a skill you learned and how you learned it."),
    ("intermediate", "problems", "Describe a problem you solved recently."),
    ("advanced", "work", "Should people be able to work from anywhere? Explain your view."),
    ("advanced", "society", "Is social media bringing people closer together or further apart?"),
    ("advanced", "success", "What does success mean to you, and has that changed over time?"),
    ("advanced", "environment", "Who should do more about climate change: people or governments?"),
    ("advanced", "persuasion", "Persuade a friend to try something they are afraid of."),
]

prompts = sa.table("prompts", sa.column("level"), sa.column("topic"), sa.column("text"))


def upgrade() -> None:
    op.bulk_insert(prompts, [dict(zip(("level", "topic", "text"), p, strict=True)) for p in PROMPTS])


def downgrade() -> None:
    op.execute(prompts.delete().where(prompts.c.text.in_([p[2] for p in PROMPTS])))
