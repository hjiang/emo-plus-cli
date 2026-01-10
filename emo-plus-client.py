#!/usr/bin/env python3
"""
EMO Plus (PM2.5TESTER) BLE Client

Usage:
    python emo-plus-client.py          # Read once and exit
    python emo-plus-client.py -c       # Continuous monitoring
    python emo-plus-client.py -r       # Raw hex output
"""

import asyncio
import argparse
from dataclasses import dataclass
from datetime import datetime

from bleak import BleakScanner, BleakClient

DEVICE_NAME = "PM2.5TESTER"

# Vendor-specific service and characteristic UUIDs
SERVICE_UUID = "0000fff0-0000-1000-8000-00805f9b34fb"
DATA_CHAR_UUID = "0000fff2-0000-1000-8000-00805f9b34fb"


@dataclass
class AirQuality:
    """Parsed air quality readings from the sensor."""
    pm2_5: float        # PM2.5 density in µg/m³
    particle_count: float  # 0.3µm particle count per 0.1L

    def __str__(self):
        return f"PM2.5: {self.pm2_5:.1f} µg/m³ | Particles (≥0.3µm): {self.particle_count:.0f}/0.1L"


async def find_device(timeout=10.0):
    """Scan and find the PM2.5TESTER device."""
    print(f"Scanning for {DEVICE_NAME}...")
    devices = await BleakScanner.discover(timeout=timeout)

    for device in devices:
        if device.name and DEVICE_NAME in device.name:
            print(f"Found: {device.name} [{device.address}]")
            return device.address

    print(f"Device '{DEVICE_NAME}' not found.")
    return None


def parse_air_quality(data: bytes) -> AirQuality | None:
    """
    Parse air quality data from the sensor.

    Based on the reference implementation from AirburgEmoPlus:
    - Bytes 10-11: PM2.5 raw value (big-endian), multiply by 1.265
    - Bytes 12-13: Particle count raw value (little-endian), multiply by 2.56
    """
    if len(data) < 14:
        return None

    # PM2.5 density: bytes 10-11 as big-endian, with correction factor
    raw_density = int.from_bytes(data[10:12], 'big')
    pm2_5 = raw_density * 1.265

    # Particle count (≥0.3µm per 0.1L): bytes 12-13 as little-endian
    raw_count = int.from_bytes(data[12:14], 'little')
    particle_count = max(0, raw_count * 2.56)

    return AirQuality(pm2_5=pm2_5, particle_count=particle_count)


async def read_once(raw=False):
    """Read air quality values once and exit."""
    address = await find_device()
    if not address:
        return

    async with BleakClient(address) as client:
        data = await client.read_gatt_char(DATA_CHAR_UUID)

        if raw:
            print(f"Raw data: {data.hex()}")
            return

        aq = parse_air_quality(data)
        if aq:
            print(aq)
        else:
            print(f"Failed to parse data: {data.hex()}")


async def monitor(raw=False, interval=2.0):
    """Continuously monitor air quality values."""
    address = await find_device()
    if not address:
        return

    print("Monitoring... (Ctrl+C to stop)\n")

    async with BleakClient(address) as client:
        while True:
            data = await client.read_gatt_char(DATA_CHAR_UUID)
            ts = datetime.now().strftime("%H:%M:%S")

            if raw:
                print(f"[{ts}] {data.hex()}")
            else:
                aq = parse_air_quality(data)
                if aq:
                    print(f"[{ts}] {aq}")
                else:
                    print(f"[{ts}] Parse error: {data.hex()}")

            await asyncio.sleep(interval)


async def main():
    parser = argparse.ArgumentParser(description="EMO Plus (PM2.5TESTER) BLE Client")
    parser.add_argument("-c", "--continuous", action="store_true", help="Continuous monitoring")
    parser.add_argument("-r", "--raw", action="store_true", help="Show raw hex data")
    args = parser.parse_args()

    try:
        if args.continuous:
            await monitor(raw=args.raw)
        else:
            await read_once(raw=args.raw)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    asyncio.run(main())
