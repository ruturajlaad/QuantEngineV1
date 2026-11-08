client_id = "89bebee8-a071-4c82-a8d6-b2c42f5184d7"
code="AwGixT"
client_secret ="oid9pqqgfi"

redirect_uri = "http://127.0.0.1:8080/callback"




# auth_url = (
#     "https://api.upstox.com/v2/login/authorization/dialog"
#     f"?response_type=code"
#     f"&client_id={client_id}"
#     f"&redirect_uri={redirect_uri}"
# )

# print(auth_url)


import requests

url = 'https://api.upstox.com/v2/login/authorization/token'
headers = {
    'accept': 'application/json',
    'Content-Type': 'application/x-www-form-urlencoded',
}

data = {
    'code': code,
    'client_id': client_id,
    'client_secret':client_secret,
    'redirect_uri': redirect_uri,
    'grant_type': 'authorization_code',
}

response = requests.post(url, headers=headers, data=data)

print(response.status_code)
print(response.json())