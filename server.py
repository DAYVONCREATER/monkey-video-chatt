import asyncio
import websockets
import json
import os
from collections import deque

queue = deque()
connections = {}  # id to ws
matched = {}  # id to partner id

async def handler(ws):
    id = str(id(ws))  # unique id
    connections[id] = ws
    try:
        async for message in ws:
            data = json.loads(message)
            if data['type'] == 'join':
                queue.append(id)
                if len(queue) >= 2:
                    id1 = queue.popleft()
                    id2 = queue.popleft()
                    matched[id1] = id2
                    matched[id2] = id1
                    await connections[id1].send(json.dumps({'type': 'matched', 'partner': id2}))
                    await connections[id2].send(json.dumps({'type': 'matched', 'partner': id1}))
            elif data['type'] == 'signal':
                partner = matched.get(id)
                if partner:
                    await connections[partner].send(json.dumps({'type': 'signal', 'data': data['data']}))
            elif data['type'] == 'leave':
                partner = matched.get(id)
                if partner:
                    await connections[partner].send(json.dumps({'type': 'partnerDisconnected'}))
                    del matched[partner]
                if id in matched:
                    del matched[id]
                if id in queue:
                    queue.remove(id)
                del connections[id]
    except Exception as e:
        print(f"Error: {e}")
        # disconnect
        partner = matched.get(id)
        if partner:
            try:
                await connections[partner].send(json.dumps({'type': 'partnerDisconnected'}))
            except:
                pass
            del matched[partner]
        if id in matched:
            del matched[id]
        if id in queue:
            queue.remove(id)
        if id in connections:
            del connections[id]

async def main():
    port = int(os.environ.get('PORT', 3000))
    async with websockets.serve(handler, "0.0.0.0", port):
        print(f"Server running on ws://0.0.0.0:{port}")
        await asyncio.Future()  # run forever

if __name__ == "__main__":
    asyncio.run(main())