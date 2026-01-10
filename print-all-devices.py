import asyncio
from bleak import BleakScanner, BleakClient

async def main():
    devices = await BleakScanner.discover()
    for d in devices:
        print(f"Found: {d.name} - {d.address}")

if __name__ == "__main__":
    asyncio.run(main())
