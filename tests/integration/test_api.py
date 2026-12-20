ENTRY_DATE = "2026-12-20"


def first_product_id(client) -> int:
    return client.get("/api/products").json()[0]["id"]


def test_list_products_returns_seeded_products(client):
    # Act
    response = client.get("/api/products")

    # Assert
    assert response.status_code == 200
    assert len(response.json()) >= 10


def test_search_products_filters_by_name(client):
    # Act
    response = client.get("/api/products", params={"search": "banana"})

    # Assert
    assert response.status_code == 200
    assert [product["name"] for product in response.json()] == ["Banana"]


def test_create_product_returns_201_and_persists_product(client):
    # Arrange
    payload = {
        "name": "Cottage cheese",
        "kcal_per_100g": 98,
        "protein_per_100g": 11,
        "carbs_per_100g": 3.4,
        "fat_per_100g": 4.3,
    }

    # Act
    response = client.post("/api/products", json=payload)

    # Assert
    assert response.status_code == 201
    search = client.get("/api/products", params={"search": "Cottage"}).json()
    assert search[0]["name"] == "Cottage cheese"


def test_create_product_with_duplicate_name_returns_400(client):
    # Arrange
    payload = {
        "name": "Banana",
        "kcal_per_100g": 89,
        "protein_per_100g": 1.1,
        "carbs_per_100g": 22.8,
        "fat_per_100g": 0.3,
    }

    # Act
    response = client.post("/api/products", json=payload)

    # Assert
    assert response.status_code == 400


def test_create_product_with_negative_kcal_returns_422(client):
    # Arrange
    payload = {
        "name": "Invalid",
        "kcal_per_100g": -1,
        "protein_per_100g": 0,
        "carbs_per_100g": 0,
        "fat_per_100g": 0,
    }

    # Act
    response = client.post("/api/products", json=payload)

    # Assert
    assert response.status_code == 422


def test_delete_nonexistent_product_returns_404(client):
    # Act
    response = client.delete("/api/products/99999")

    # Assert
    assert response.status_code == 404


def test_get_profile_before_saving_returns_404(client):
    # Act
    response = client.get("/api/profile")

    # Assert
    assert response.status_code == 404


def test_save_profile_and_get_targets(client, valid_profile_payload):
    # Arrange
    client.put("/api/profile", json=valid_profile_payload)

    # Act
    response = client.get("/api/profile/targets")

    # Assert
    assert response.status_code == 200
    body = response.json()
    assert body["bmr_kcal"] == 1780.0
    assert body["target_kcal"] == 2207.0


def test_save_profile_with_negative_weight_returns_422(client, valid_profile_payload):
    # Arrange
    payload = {**valid_profile_payload, "weight_kg": -70}

    # Act
    response = client.put("/api/profile", json=payload)

    # Assert
    assert response.status_code == 422


def test_create_meal_entry_calculates_nutrients_for_portion(client):
    # Arrange
    payload = {
        "entry_date": ENTRY_DATE,
        "category": "breakfast",
        "product_id": first_product_id(client),
        "grams": 200,
    }
    product = client.get("/api/products").json()[0]

    # Act
    response = client.post("/api/meal-entries", json=payload)

    # Assert
    assert response.status_code == 201
    assert response.json()["kcal"] == round(product["kcal_per_100g"] * 2, 1)


def test_create_meal_entry_with_zero_grams_returns_422(client):
    # Arrange
    payload = {
        "entry_date": ENTRY_DATE,
        "category": "lunch",
        "product_id": first_product_id(client),
        "grams": 0,
    }

    # Act
    response = client.post("/api/meal-entries", json=payload)

    # Assert
    assert response.status_code == 422


def test_create_meal_entry_with_unknown_product_returns_404(client):
    # Arrange
    payload = {
        "entry_date": ENTRY_DATE,
        "category": "dinner",
        "product_id": 99999,
        "grams": 100,
    }

    # Act
    response = client.post("/api/meal-entries", json=payload)

    # Assert
    assert response.status_code == 404


def test_update_meal_entry_changes_grams(client):
    # Arrange
    created = client.post(
        "/api/meal-entries",
        json={
            "entry_date": ENTRY_DATE,
            "category": "snack",
            "product_id": first_product_id(client),
            "grams": 100,
        },
    ).json()

    # Act
    response = client.patch(f"/api/meal-entries/{created['id']}", json={"grams": 50})

    # Assert
    assert response.status_code == 200
    assert response.json()["grams"] == 50
    assert response.json()["kcal"] == round(created["kcal"] / 2, 1)


def test_delete_meal_entry_removes_it_from_daily_summary(client):
    # Arrange
    created = client.post(
        "/api/meal-entries",
        json={
            "entry_date": ENTRY_DATE,
            "category": "snack",
            "product_id": first_product_id(client),
            "grams": 100,
        },
    ).json()

    # Act
    response = client.delete(f"/api/meal-entries/{created['id']}")

    # Assert
    assert response.status_code == 204
    summary = client.get("/api/meal-entries", params={"entry_date": ENTRY_DATE}).json()
    assert summary["entries"] == []


def test_daily_summary_reports_remaining_kcal_and_over_limit(client, valid_profile_payload):
    # Arrange
    client.put("/api/profile", json=valid_profile_payload)
    olive_oil_id = client.get("/api/products", params={"search": "Olive"}).json()[0]["id"]
    client.post(
        "/api/meal-entries",
        json={
            "entry_date": ENTRY_DATE,
            "category": "dinner",
            "product_id": olive_oil_id,
            "grams": 300,
        },
    )

    # Act
    response = client.get("/api/meal-entries", params={"entry_date": ENTRY_DATE})

    # Assert
    body = response.json()
    assert body["totals"]["kcal"] == 2652.0
    assert body["remaining_kcal"] == -445.0
    assert body["over_limit"] is True
