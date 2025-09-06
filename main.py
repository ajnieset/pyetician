import asyncio
import json
from dataclasses import dataclass

import aiosqlite
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

load_dotenv()


class DatabaseConn:
    def __init__(self, conn: aiosqlite.Connection):
        self.conn = conn
        self.user = None

    async def _get_user(self, client_id: int):
        if not self.user:
            res = await self.conn.execute(
                "SELECT * FROM users WHERE id = ?", (client_id,)
            )
            self.user = await res.fetchone()
        return self.user

    async def get_client_name(self, client_id: int):
        user = await self._get_user(client_id)
        return user[1]

    async def get_measurements(self, client_id: int):
        user = await self._get_user(client_id)
        return json.loads(user[2])

    async def get_workout(self, client_id: int):
        user = await self._get_user(client_id)
        return user[3]


@dataclass
class PersonDeps:
    client_id: int
    db: DatabaseConn


class DietaryOutput(BaseModel):
    advice: str = Field("The recommended dietary advice for the time of day")
    calories: int = Field("The amount of calories in the meal")

    def __str__(self):
        return f"{self.advice} \n{self.calories= }"


dietician = Agent(
    "google-gla:gemini-2.5-flash",
    deps_type=PersonDeps,
    output_type=DietaryOutput,
    system_prompt=(
        "You're a dietician, and you should give support "
        "to people who are looking to improve their health "
        "and eat food that will help them build healthy habits. "
        "People are expected to supplement with active workouts."
    ),
)


@dietician.system_prompt
async def add_client_name(ctx: RunContext[PersonDeps]):
    name = await ctx.deps.db.get_client_name(client_id=ctx.deps.client_id)
    return f"The client's name is {name}"


@dietician.system_prompt
async def add_client_measurments(ctx: RunContext[PersonDeps]):
    measurements = await ctx.deps.db.get_measurements(client_id=ctx.deps.client_id)
    return f"The client is a {measurements['gender']} who's measurements are height: {measurements['height']}ft and weight: {measurements['weight']}lbs"


@dietician.tool
async def get_client_workout(ctx: RunContext[PersonDeps]):
    return await ctx.deps.db.get_workout(client_id=ctx.deps.client_id)


async def main(question: str):
    conn = await aiosqlite.connect("users.db")
    deps = PersonDeps(1, db=DatabaseConn(conn))
    result = await dietician.run(question, deps=deps)
    await conn.close()

    return result


if __name__ == "__main__":
    question = input("Your dietician is here to help you today.\n-> ")

    result = asyncio.run(main(question))
    print(str(result.output))
