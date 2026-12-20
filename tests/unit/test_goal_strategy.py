import pytest

from app.models.user_profile import DietGoal
from app.services.goal_strategy import (
    BulkingStrategy,
    MaintenanceStrategy,
    ReductionStrategy,
    get_strategy,
)


@pytest.mark.parametrize(
    ("goal", "expected_type"),
    [
        (DietGoal.REDUCTION, ReductionStrategy),
        (DietGoal.MAINTENANCE, MaintenanceStrategy),
        (DietGoal.BULKING, BulkingStrategy),
    ],
)
def test_get_strategy_returns_matching_strategy_for_goal(goal, expected_type):
    # Arrange / Act
    strategy = get_strategy(goal)

    # Assert
    assert isinstance(strategy, expected_type)


def test_reduction_strategy_applies_twenty_percent_deficit():
    # Arrange
    strategy = ReductionStrategy()

    # Act
    target_kcal = strategy.target_kcal(2500.0)

    # Assert
    assert target_kcal == 2000.0


def test_maintenance_strategy_keeps_tdee_unchanged():
    # Arrange
    strategy = MaintenanceStrategy()

    # Act
    target_kcal = strategy.target_kcal(2500.0)

    # Assert
    assert target_kcal == 2500.0


def test_bulking_strategy_applies_fifteen_percent_surplus():
    # Arrange
    strategy = BulkingStrategy()

    # Act
    target_kcal = strategy.target_kcal(2000.0)

    # Assert
    assert target_kcal == 2300.0


def test_reduction_strategy_prioritises_protein_over_maintenance():
    # Arrange
    target_kcal = 2000.0

    # Act
    reduction_macros = ReductionStrategy().macros(target_kcal)
    maintenance_macros = MaintenanceStrategy().macros(target_kcal)

    # Assert
    assert reduction_macros.protein_g > maintenance_macros.protein_g
