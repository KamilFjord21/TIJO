import pytest

from app.models.user_profile import ActivityLevel, Gender
from app.services.nutrition_calculator import (
    calculate_bmr,
    calculate_tdee,
    scale_per_grams,
    split_macros,
)


def test_calculate_bmr_for_male_uses_mifflin_st_jeor_formula():
    # Arrange
    weight_kg, height_cm, age = 80.0, 180.0, 30

    # Act
    bmr = calculate_bmr(Gender.MALE, weight_kg, height_cm, age)

    # Assert
    assert bmr == pytest.approx(1780.0)


def test_calculate_bmr_for_female_uses_mifflin_st_jeor_formula():
    # Arrange
    weight_kg, height_cm, age = 60.0, 165.0, 25

    # Act
    bmr = calculate_bmr(Gender.FEMALE, weight_kg, height_cm, age)

    # Assert
    assert bmr == pytest.approx(1345.25)


def test_calculate_bmr_raises_error_for_non_positive_weight():
    # Arrange
    invalid_weight_kg = -5.0

    # Act / Assert
    with pytest.raises(ValueError):
        calculate_bmr(Gender.MALE, invalid_weight_kg, 180.0, 30)


@pytest.mark.parametrize(
    ("activity_level", "expected_tdee"),
    [
        (ActivityLevel.SEDENTARY, 1200.0),
        (ActivityLevel.MODERATE, 1550.0),
        (ActivityLevel.VERY_ACTIVE, 1900.0),
    ],
)
def test_calculate_tdee_multiplies_bmr_by_activity_factor(activity_level, expected_tdee):
    # Arrange
    bmr_kcal = 1000.0

    # Act
    tdee = calculate_tdee(bmr_kcal, activity_level)

    # Assert
    assert tdee == pytest.approx(expected_tdee)


def test_split_macros_converts_kcal_ratios_to_grams():
    # Arrange
    target_kcal = 2000.0

    # Act
    macros = split_macros(target_kcal, protein_ratio=0.30, carbs_ratio=0.40, fat_ratio=0.30)

    # Assert
    assert macros.protein_g == pytest.approx(150.0)
    assert macros.carbs_g == pytest.approx(200.0)
    assert macros.fat_g == pytest.approx(66.7)


def test_split_macros_raises_error_when_ratios_do_not_sum_to_one():
    # Arrange
    target_kcal = 2000.0

    # Act / Assert
    with pytest.raises(ValueError):
        split_macros(target_kcal, protein_ratio=0.5, carbs_ratio=0.5, fat_ratio=0.5)


def test_scale_per_grams_returns_value_for_given_portion():
    # Arrange
    kcal_per_100g, grams = 379.0, 80.0

    # Act
    kcal = scale_per_grams(kcal_per_100g, grams)

    # Assert
    assert kcal == pytest.approx(303.2)


def test_scale_per_grams_raises_error_for_zero_grams():
    # Arrange
    zero_grams = 0.0

    # Act / Assert
    with pytest.raises(ValueError):
        scale_per_grams(100.0, zero_grams)
