import asyncio

import httpx


async def test_login():
    try:
        async with httpx.AsyncClient() as client:
            resp = await client.post(
                "http://localhost:8000/api/v1/auth/login",
                json={"email": "dev@quorum.ai", "password": "password"},
            )
            print("Status:", resp.status_code)
            print("Body:", resp.text)
    except Exception as e:
        print("Error:", e)


asyncio.run(test_login())
