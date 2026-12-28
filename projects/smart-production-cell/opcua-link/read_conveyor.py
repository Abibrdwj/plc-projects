"""Read four conveyor variables from the CODESYS soft PLC over OPC UA (simulation, no hardware)."""
import asyncio

from asyncua import Client

URL = "opc.tcp://localhost:4840"
PATH = ["DeviceSet", "CODESYS Control Win V3 x64", "Resources", "Application",
        "Programs", "PLC_PRG", "Conveyor1"]
VARIABLES = ["Motor_Run", "FaultActive", "ItemCount", "SystemReady"]


async def find_child(parent, name):
    for child in await parent.get_children():
        if (await child.read_browse_name()).Name == name:
            return child
    raise LookupError(f"{name} not found on the server")


async def main():
    async with Client(url=URL) as client:
        node = client.nodes.objects
        for name in PATH:
            node = await find_child(node, name)
        for name in VARIABLES:
            variable = await find_child(node, name)
            print(f"{name} = {await variable.read_value()}")


if __name__ == "__main__":
    asyncio.run(main())
