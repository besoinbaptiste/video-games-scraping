import requests

MAIN_DATA_URL = "https://store.steampowered.com/api/appdetails?appids="
REVIEW_DATA_URL = "https://store.steampowered.com/appreviews/" #?json=1 must be appended to get the json format

class GameDataBuilder:
    def __init__(self, app_id : int) :
        if app_id < 0 :
            raise ValueError("app_id must be a positive integer.")
        self.app_id = app_id
        self.data = dict()

    def with_main_data(self) :
        url = MAIN_DATA_URL + str(self.app_id)
        result = requests.get(url)
        result.raise_for_status()
        json_content = result.json()
        main_data = json_content[str(self.app_id)]["data"]
        
        keys_to_delete = ("header_image", "capsule_image", "capsule_imagev5", "background", "background_raw", "screenshots", "movies", "achievements", "support_info")
        cleaned_data = {k: v for k, v in main_data.items() if k not in keys_to_delete}
        self.data["main"] = cleaned_data

        return self

    def with_review_data(self) :
        url = REVIEW_DATA_URL + str(self.app_id) + "?json=1"
        result = requests.get(url)
        result.raise_for_status()
        json_content = result.json()
        reviews_data = json_content["query_summary"]

        keys_to_keep = ("review_score", "total_positive", "total_negative", "total_reviews")
        cleaned_data = {k : v for k, v in reviews_data.items() if k in keys_to_keep}
        self.data["reviews"] = cleaned_data

        return self

    def get_data(self) :
        return self.data