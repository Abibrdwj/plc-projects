"""Press Start on the simulated conveyor over OPC UA and read back Motor_Run (no hardware)."""
import asyncio

from asyncua import Client

from read_conveyor import PATH, URL, find_child


async def main():
    async with Client(url=URL) as client:
        node = client.nodes.objects
        for name in PATH[:-1]:
            node = await find_child(node, name)
        start = await find_child(node, "StartButton_Sim")
        conveyor = await find_child(node, "Conveyor1")
        motor = await find_child(conveyor, "Motor_Run")

        print(f"Motor_Run before = {await motor.read_value()}")
        await start.write_value(True)
        await asyncio.sleep(0.5)
        await start.write_value(False)
        print(f"Motor_Run after = {await motor.read_value()}")


if __name__ == "__main__":
    asyncio.run(main())
