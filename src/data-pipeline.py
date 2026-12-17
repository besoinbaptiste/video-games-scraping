from httpcore import __name
from typing import Any
from httpx import Response
import httpx
import json
import pymongo
from pymongo.collection import Collection
from pymongo.database import Database
from constants import UNUSED_DATA

STEAM_APP_DETAILS_URL = "https://store.steampowered.com/api/appdetails?appids="

client = pymongo.MongoClient("localhost", 27017)
database = client.get_database("indie-games")

def get_raw_data(app_id: int) -> dict[Any, Any] :
    raw_data = get_raw_data_from_mongoDB(app_id)
    exists: bool = raw_data is not None
    if exists :
        return raw_data

    with httpx.Client() as client : 
        r: Response = client.get(STEAM_APP_DETAILS_URL + str(app_id))
        raw_data: dict[Any, Any] = dict(r.json())
        raw_data["_id"] = app_id
        save_raw_data_to_mongoDB(raw_data, database)
        return raw_data

def save_data_to_mongoDB(data: dict | list[dict], collection: Collection) -> None :
    if type(data) is dict :
        collection.insert_one(data)
    elif type(data) is list :
        collection.insert_many(data)
    else :
        raise TypeError("data should be of type dict or list[dict]")

def save_raw_data_to_mongoDB(data: dict | list[dict], db: Database) -> None :
    raw_data_collection = db.get_collection("games_raw_data")
    save_data_to_mongoDB(data, raw_data_collection)
    print("raw data inserted in games_raw_data")

def save_tansformed_data_to_mongoDB(data: dict | list[dict], db: Database) -> None :
    transformed_data_collection = db.get_collection("games")
    try :
        save_data_to_mongoDB(data, transformed_data_collection)
    except pymongo.errors.DuplicateKeyError :
        print(f"Game with ID {data["_id"]} has already been saved to the database.")

def get_raw_data_from_mongoDB(app_id: int) -> dict :
    raw_data_collection = database.get_collection("games_raw_data")
    raw_data: dict = raw_data_collection.find_one({ "_id" : app_id})
    return raw_data if raw_data else {}

def transform_data(data: dict) -> dict :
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

    app_id = data["_id"]
    game_data : dict[Any, Any] = data[str(app_id)]["data"]

    filtered_data: dict[Any, Any] = { k : v for k, v in game_data.items() if k not in UNUSED_DATA}
    languages = filtered_data["supported_languages"]
    categories = filtered_data["categories"]
    genres = filtered_data["genres"]
    filtered_data["supported_languages"] = filter_languages(languages)
    filtered_data["categories"] = convert_object_list_to_list(categories, key="description")
    filtered_data["genres"] = convert_object_list_to_list(genres, key="description")

    filtered_data["_id"] = app_id
    del filtered_data["steam_appid"]

    return filtered_data

def test_pipeline(app_id: int) :
    raw_data = get_raw_data(app_id)
    data = transform_data(raw_data)
    save_tansformed_data_to_mongoDB(data, database)
        
def main() :
    app_id = 1172470
    test_pipeline(app_id)

if __name__ == "__main__" :
    main()