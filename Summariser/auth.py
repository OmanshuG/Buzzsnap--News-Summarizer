from pymongo import MongoClient
import bcrypt
import os
import base64
from dotenv import load_dotenv

load_dotenv()
MONGO_URI = os.getenv("MONGO_URI")
client = MongoClient(MONGO_URI)
db = client["buzzsnap_db"]
users_collection = db["users"]

def register_user(username, full_name, email, password):
    if users_collection.find_one({"username": username}):
        return False, "Username already exists."

    hashed_pw = bcrypt.hashpw(password.encode(), bcrypt.gensalt())

    user = {
        "username": username,
        "name": full_name,
        "email": email,
        "password": hashed_pw,
        "bookmarks": [],
        "profile_pic": None  # Store as base64 string
    }

    users_collection.insert_one(user)
    return True, "User registered successfully!"

def login_user(username, password):
    user = users_collection.find_one({"username": username})
    if user and bcrypt.checkpw(password.encode(), user['password']):
        return True, user["name"], str(user["_id"])
    else:
        return False, None, None

def get_user_profile(username):
    user = users_collection.find_one({"username": username})
    if user:
        return {
            "username": user["username"],
            "name": user.get("name", ""),
            "email": user.get("email", ""),
            "profile_pic": user.get("profile_pic", None)
        }
    return None

def update_user_profile(username, full_name, email):
    result = users_collection.update_one(
        {"username": username},
        {"$set": {"name": full_name, "email": email}}
    )
    return (result.modified_count > 0), "Profile updated!"

def update_profile_picture(username, image_bytes):
    encoded_string = base64.b64encode(image_bytes).decode('utf-8')
    users_collection.update_one(
        {"username": username},
        {"$set": {"profile_pic": encoded_string}}
    )
    return True, "Profile picture updated!"

def add_bookmark(username, bookmark_data):
    users_collection.update_one(
        {"username": username},
        {"$push": {"bookmarks": bookmark_data}}
    )
    return True, "Bookmark added!"

def get_bookmarks(username):
    user = users_collection.find_one({"username": username})
    return user.get("bookmarks", []) if user else []

def remove_bookmark(username, bookmark_link):
    result = users_collection.update_one(
        {"username": username},
        {"$pull": {"bookmarks": {"link": bookmark_link}}}
    )
    return result.modified_count > 0, "Bookmark removed!" if result.modified_count > 0 else "Bookmark not found."


def subscribe_user(email):
    db['users'].update_one({"email": email}, {"$set": {"subscribed": True}})

def unsubscribe_user(email):
    db['users'].update_one({"email": email}, {"$set": {"subscribed": False}})

def is_subscribed(email):
    user = db['users'].find_one({"email": email})
    return user.get("subscribed", False) if user else False
