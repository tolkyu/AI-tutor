from sqlalchemy import func, select

from app.database.models.test_result import TestResult
from app.database.repositories.base import BaseRepository


class TestRepository(BaseRepository[TestResult]):
    model = TestResult

    async def get_user_results(self, user_id: int, limit: int = 10) -> list[TestResult]:
        result = await self.session.execute(
            select(TestResult)
            .where(TestResult.user_id == user_id)
            .order_by(TestResult.created_at.desc())
            .limit(limit)
        )
        return list(result.scalars().all())

    async def get_average_score(self, user_id: int) -> float:
        result = await self.session.execute(
            select(func.avg(TestResult.score)).where(TestResult.user_id == user_id)
        )
        return round(result.scalar_one() or 0.0, 1)

    async def get_tests_count(self, user_id: int) -> int:
        result = await self.session.execute(
            select(func.count(TestResult.id)).where(TestResult.user_id == user_id)
        )
        return result.scalar_one()
