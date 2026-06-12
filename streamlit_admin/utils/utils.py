import datetime
from enum import Enum
import streamlit as st
import requests

# HOST = "http://10.28.136.251:8002"
# HOST = "http://47.93.6.45"
HOST = "http://localhost:8002"

def post(my_json: dict, path: str, token=None) -> dict:
    # print(token)
    try:
        if token is not None:
            headers = {
                "Authorization": token
            }
            response = requests.post(url=HOST + path, json=my_json, headers=headers)
            if response.status_code == 200:
                return response.json()
            else:
                st.error(response.text)
                return {'code': 0, 'message': f'请求失败: {response.text}'}
        else:
            response = requests.post(url=HOST + path, json=my_json)
            if response.status_code == 200:
                return response.json()
            else:
                st.error(response.text)
                return {'code': 0, 'message': f'请求失败: {response.text}'}
    except Exception as e:
        st.error(f"连接错误: {str(e)}")
        return {'code': 0, 'message': f'连接错误: {str(e)}'}
