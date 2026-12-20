from datetime import date
from unittest.mock import MagicMock

import pytest
from fastapi import HTTPException

from app.models.meal_entry import MealCategory, MealEntry
from app.models.product import Product
from app.models.user_profile import ActivityLevel, DietGoal, Gender, UserProfile
from app.schemas.meal_entry import MealEntryCreate
from app.schemas.product import ProductCreate
from app.services.meal_entry_service import MealEntryService
from app.services.product_service import ProductService
from app.services.user_profile_service import UserProfileService


def build_product(product_id: int = 1) -> Product:
    return Product(
        id=product_id,
        name="Oatmeal",
        kcal_per_100g=400.0,
        protein_per_100g=10.0,
        carbs_per_100g=60.0,
        fat_per_100g=5.0,
    )


def build_profile() -> UserProfile:
    return UserProfile(
        id=1,
        gender=Gender.MALE,
        age=30,
        weight_kg=80.0,
        height_cm=180.0,
        activity_level=ActivityLevel.MODERATE,
        goal=DietGoal.MAINTENANCE,
    )


def test_product_service_get_product_raises_404_when_missing():
    # Arrange
    repository = MagicMock()
    repository.get_by_id.return_value = None
    service = ProductService(repository)

    # Act
    with pytest.raises(HTTPException) as error:
        service.get_product(999)

    # Assert
    assert error.value.status_code == 404


def test_product_service_create_product_rejects_duplicate_name():
    # Arrange
    repository = MagicMock()
    repository.get_by_name.return_value = build_product()
    service = ProductService(repository)
    payload = ProductCreate(
        name="Oatmeal",
        kcal_per_100g=400,
        protein_per_100g=10,
        carbs_per_100g=60,
        fat_per_100g=5,
    )

    # Act
    with pytest.raises(HTTPException) as error:
        service.create_product(payload)

    # Assert
    assert error.value.status_code == 400
    repository.add.assert_not_called()


def test_user_profile_service_compute_targets_combines_bmr_tdee_and_strategy():
    # Arrange
    service = UserProfileService(MagicMock())

    # Act
    targets = service.compute_targets(build_profile())

    # Assert
    assert targets.bmr_kcal == 1780.0
    assert targets.tdee_kcal == 2759.0
    assert targets.target_kcal == 2759.0


def test_meal_entry_service_create_raises_404_for_unknown_product():
    # Arrange
    product_repository = MagicMock()
    product_repository.get_by_id.return_value = None
    service = MealEntryService(MagicMock(), product_repository, MagicMock())
    payload = MealEntryCreate(
        entry_date=date(2026, 12, 20),
        category=MealCategory.BREAKFAST,
        product_id=42,
        grams=100,
    )

    # Act
    with pytest.raises(HTTPException) as error:
        service.create(payload)

    # Assert
    assert error.value.status_code == 404


def test_meal_entry_service_daily_summary_flags_over_limit():
    # Arrange
    entry = MealEntry(
        id=1,
        entry_date=date(2026, 12, 20),
        category=MealCategory.LUNCH,
        product_id=1,
        grams=1000.0,
        product=build_product(),
    )
    meal_repository = MagicMock()
    meal_repository.list_for_date.return_value = [entry]
    profile_service = UserProfileService(MagicMock())
    profile_service.get_current = MagicMock(return_value=build_profile())
    service = MealEntryService(meal_repository, MagicMock(), profile_service)

    # Act
    summary = service.daily_summary(date(2026, 12, 20))

    # Assert
    assert summary.totals.kcal == 4000.0
    assert summary.over_limit is True
    assert summary.remaining_kcal == pytest.approx(-1241.0)
