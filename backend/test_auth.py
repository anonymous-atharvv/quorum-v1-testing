import asyncio

import httpx


async def test_auth():
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "http://localhost:8000/api/v1/auth/login",
                json={"email": "dev@quorum.ai", "password": "password"},
            )
            token = resp.json()["access_token"]

            resp2 = await client.get(
                "http://localhost:8000/api/v1/org", headers={"Authorization": f"Bearer {token}"}
            )
            print("Org Status:", resp2.status_code)
            print("Org Body:", resp2.text)
    except Exception as e:
        print("Error:", e)


asyncio.run(test_auth())
