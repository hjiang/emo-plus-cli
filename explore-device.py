#!/usr/bin/env python3
"""
Explore BLE device services and characteristics.
This helps identify the correct UUIDs and required write commands.
"""

import asyncio
from bleak import BleakScanner, BleakClient

DEVICE_NAME = "PM2.5TESTER"


async def main():
    print(f"Scanning for {DEVICE_NAME}...")
    devices = await BleakScanner.discover(timeout=10.0)

    address = None
    for device in devices:
        if device.name and DEVICE_NAME in device.name:
            print(f"Found: {device.name} [{device.address}]")
            address = device.address
            break

    if not address:
        print(f"Device '{DEVICE_NAME}' not found.")
        return

    print("\nConnecting...")
    async with BleakClient(address) as client:
        print(f"Connected: {client.is_connected}\n")

        print("=" * 60)
        print("SERVICES AND CHARACTERISTICS")
        print("=" * 60)

        for service in client.services:
            print(f"\nService: {service.uuid}")
            print(f"  Description: {service.description}")

            for char in service.characteristics:
                props = ", ".join(char.properties)
                print(f"\n  Characteristic: {char.uuid}")
                print(f"    Properties: {props}")
                print(f"    Handle: {char.handle}")

                # Try to read if readable
                if "read" in char.properties:
                    try:
                        value = await client.read_gatt_char(char.uuid)
                        print(f"    Value: {value.hex()} ({value})")
                    except Exception as e:
                        print(f"    Read error: {e}")

                # List descriptors
                for desc in char.descriptors:
                    print(f"    Descriptor: {desc.uuid}")
                    try:
                        desc_value = await client.read_gatt_descriptor(desc.handle)
                        print(f"      Value: {desc_value}")
                    except Exception as e:
                        print(f"      Read error: {e}")


if __name__ == "__main__":
    asyncio.run(main())
