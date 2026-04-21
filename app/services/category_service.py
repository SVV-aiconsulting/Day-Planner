from __future__ import annotations

from app.database.models import Category
from app.database.repositories import CategoryRepository


class CategoryService:
    def __init__(self, category_repo: CategoryRepository) -> None:
        self.category_repo = category_repo

    async def bootstrap(self) -> None:
        await self.category_repo.ensure_default_categories()

    async def list_categories(self, user_id: int) -> list[Category]:
        return await self.category_repo.list_for_user(user_id)

    async def create_custom_category(self, user_id: int, name: str) -> Category:
        return await self.category_repo.create_custom(user_id, name)

    async def rename_custom_category(self, category: Category, new_name: str) -> Category:
        return await self.category_repo.rename_custom(category, new_name)

    async def delete_custom_category(self, category: Category) -> bool:
        return await self.category_repo.delete_custom_if_unused(category)

