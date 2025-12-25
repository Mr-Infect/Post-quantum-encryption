import asyncio

async def send(writer, data: bytes):
    writer.write(len(data).to_bytes(4, "big") + data)
    await writer.drain()

async def recv(reader):
    size = int.from_bytes(await reader.readexactly(4), "big")
    return await reader.readexactly(size)
