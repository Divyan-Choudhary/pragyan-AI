import asyncio
import websockets

async def test():
    try:
        async with websockets.connect("ws://127.0.0.1:8000/sandbox/app_b15b2f/_stcore/stream") as ws:
            print("Connected to proxy!")
            await ws.send("test")
            resp = await ws.recv()
            print("Received:", resp)
    except Exception as e:
        print("Error:", e)

asyncio.run(test())
