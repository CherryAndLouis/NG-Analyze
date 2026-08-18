"""
AI_FingerPrint_UUID: 20260414-CDPLg7GR
"""
import requests

def get_sirch_response(query):
    response = requests.post(
        "http://10.41.38.255:8584/api/v1/search",
        json={
            "query": query,
            "paths": [r"C:\Users\h25380\.sirchmunk\data"],
        },
    )
    #print(response.json())
    if response.json()["success"]:
        return response.json()["data"]
    else:
        return "未找到历史测试用例"


