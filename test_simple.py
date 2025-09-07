print("START")
import asyncio

async def simple_main():
    print("IN ASYNC MAIN")
    await asyncio.sleep(0.1)
    print("ASYNC MAIN DONE")

if __name__ == "__main__":
    print("MAIN BLOCK")
    asyncio.run(simple_main())
    print("FINISHED")
