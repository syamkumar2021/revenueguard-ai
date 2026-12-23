"""
Create demo users if they do not exist.
"""

import logging
from sqlalchemy import select
from app.core.security import hash_password
from app.db.models.user import User, UserRole
from app.db.session import AsyncSessionLocal

logger = logging.getLogger(__name__)

DEMO_USERS = [
    ("admin@revenueguard.ai", "Admin User", "admin123", UserRole.ADMIN),
    ("manager@revenueguard.ai", "Finance Manager", "manager123", UserRole.FINANCE_MANAGER),
    ("analyst@revenueguard.ai", "Finance Analyst", "analyst123", UserRole.FINANCE_ANALYST),
    ("ops@revenueguard.ai", "Operations Analyst", "ops123", UserRole.OPERATIONS_ANALYST),
    ("auditor@revenueguard.ai", "Auditor", "auditor123", UserRole.AUDITOR),
]


async def seed_demo_users() -> None:
    async with AsyncSessionLocal() as session:
        for email, full_name, password, role in DEMO_USERS:
            result = await session.execute(select(User).where(User.email == email))
            if result.scalar_one_or_none():
                continue
            session.add(
                User(
                    email=email,
                    full_name=full_name,
                    hashed_password=hash_password(password),
                    role=role,
                    is_active=True,
                )
            )
            logger.info("Created demo user %s (%s)", email, role.value)
        await session.commit()