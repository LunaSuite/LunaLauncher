import requests

def search_steam(query):
    response = requests.get(
        "https://store.steampowered.com/api/storesearch/",
        params={"term": query, "l": "english", "cc": "FR"},
        timeout=10
    )
    response.raise_for_status()
    return response.json().get("items", [])


def get_game(app_id):
    response = requests.get(
        "https://store.steampowered.com/api/appdetails",
        params={"appids": app_id, "cc": "FR", "l": "english"},
        timeout=10
    )
    response.raise_for_status()

    result = response.json().get(str(app_id), {})
    return result.get("data") if result.get("success") else None