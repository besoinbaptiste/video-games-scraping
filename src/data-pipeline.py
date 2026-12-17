from httpcore import __name
from typing import Any
from httpx import Response
import httpx
import json
import pymongo
from pymongo.collection import Collection
from constants import UNUSED_DATA

# 1. Extract data from Steam API
# 1.5 Save raw data to JSON file
# 2. Data cleaning
# 3. Data transformation
# 4. Data storage in JSON file
# 5. Connection to MongoDB database
# 6. Loading JSON into MongoDB collection

STEAM_APP_DETAILS_URL = "https://store.steampowered.com/api/appdetails?appids="
DATA_DIR = "./data"
RAW_DATA_DIR = f"{DATA_DIR}/raw"
PROCESSED_DATA_DIR = f"{DATA_DIR}/processed"

# STEP 1
def get_raw_data(app_id: int) -> dict[Any, Any] :
    with httpx.Client() as client : 
        r: Response = client.get(STEAM_APP_DETAILS_URL + str(app_id))
        raw_data: dict[Any, Any] = dict(r.json())
        return raw_data

# STEP 1.5
def saving_raw_data_to_file(data: dict[Any, Any], app_id: int) -> None :
    filename = f"{RAW_DATA_DIR}/{app_id}_game_info.json"
    with open(filename, "w") as f :
        json.dump(data, f)

# STEP 3
def transform_data_from_file(app_id: int) -> dict[Any, Any] :
    def filter_languages(languages: str) -> list[str] : 
        remove_html_tag: str = languages.replace("<strong>*</strong>", "")
        remove_trailing_text: str = remove_html_tag.replace("<br>languages with full audio support", "")
        languages_list: list[str] = remove_trailing_text.split(", ")
        return languages_list
    
    def convert_object_list_to_list(object_list: list[dict], key: str) -> list[str] :
        item_list: list[str] = []
        for item in object_list :
            item_list.append(item[key])
        return list(set(item_list)) # Removes the duplicates
        

    filename = f"{RAW_DATA_DIR}/{app_id}_game_info.json"
    with open(filename, "r") as f :
        data = json.load(f)

    game_data : dict[Any, Any] = data[str(app_id)]["data"]

    filtered_data: dict[Any, Any] = { k : v for k, v in game_data.items() if k not in UNUSED_DATA}
    languages = filtered_data["supported_languages"]
    categories = filtered_data["categories"]
    genres = filtered_data["genres"]
    filtered_data["supported_languages"] = filter_languages(languages)
    filtered_data["categories"] = convert_object_list_to_list(categories, key="description")
    filtered_data["genres"] = convert_object_list_to_list(genres, key="description")
    return filtered_data

def save_data_to_json(data: dict[Any, Any], app_id: int) -> None :
    filename = f"{PROCESSED_DATA_DIR}/{app_id}_data.json"
    with open(filename, 'w') as file :
        json.dump(data, file)

def get_mongodb_database() :
    client = pymongo.MongoClient("localhost", 27017)
    database = client.get_database("indie-games")
    return database if database is not None else False

def insert_data(collection: Collection, data: dict[Any, Any]) -> None :
    collection.insert_many([data])


def test_transform_data(app_id) :
    with open(f"{RAW_DATA_DIR}/{app_id}_game_info.json", "r") as f :
        data = json.load(f)
        transformed_data = transform_data_from_file(app_id)
        save_data_to_json(transformed_data, app_id=app_id)

def test_insert_data_mongodb(app_id) :
    database = get_mongodb_database()
    collection = database.get_collection("games")
    with open(f"{PROCESSED_DATA_DIR}/{app_id}_data.json", "r") as file :
        data = json.load(file)
        insert_data(collection, [data])

def test_pipeline(app_id: int) :
    raw_data = get_raw_data(app_id)
    saving_raw_data_to_file(raw_data, app_id)
    data = transform_data_from_file(app_id)
    save_data_to_json(data, app_id)
    database = get_mongodb_database()
    collection = database.get_collection("games")
    with open(f"{PROCESSED_DATA_DIR}/{app_id}_data.json", "r") as file :
        data = json.load(file)
        insert_data(collection, [data])
        

def main() :
    app_id = 594650
    test_pipeline(app_id)

if __name__ == "__main__" :
    main()