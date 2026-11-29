from supabase import create_client

from config import SUPABASE_SECRET_KEY, SUPABASE_URL
BUCKET = "images"
URL_LIFETIME_SECONDS = 60 * 60

client = create_client(SUPABASE_URL, SUPABASE_SECRET_KEY)

def save_file(path: str, data: bytes, content_type: str) -> None:
    client.storage.from_(BUCKET).upload(path, data, {"content-type": content_type})

def get_file_url(path: str) -> str | None:
    result = client.storage.from_(BUCKET).create_signed_url(path, URL_LIFETIME_SECONDS)
    return result["signedURL"]


def delete_file(path: str) -> None:
    client.storage.from_(BUCKET).remove([path])

def read_file(path: str)-> bytes:
    return client.storage.from_(BUCKET).download(path)

