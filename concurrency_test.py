import requests
from concurrent.futures import ThreadPoolExecutor

URL = "http://localhost:8000/submit"

payload = {
    "submission_id": "TEST-123",
    "payload": {"value": 500}
}


def call_api(i: int):
    try:
        r = requests.post(URL, json=payload, timeout=5)
        print(i, r.json())
    except Exception as e:
        print(i, "error:", e)


if __name__ == "__main__":
    with ThreadPoolExecutor(max_workers=10) as ex:
        for i in range(10):
            ex.submit(call_api, i)