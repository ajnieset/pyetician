import asyncio
from dataclasses import dataclass
import sqlite3
import json

from dotenv import load_dotenv
from pydantic import BaseModel, Field
from pydantic_ai import Agent, RunContext

load_dotenv()


class DatabaseConn:
    def __init__(self, conn: sqlite3.Connection):
        self.conn = conn
        self.user = None

    def _get_user(self, client_id: int):
        if not self.user:
            self.user = self.conn.execute("SELECT * FROM users WHERE id = ?", client_id).fetchone()
        return self.user

    def get_client_name(self, client_id: int):
        user = self._get_user(client_id)
        return user[1]

    def get_measurements(self, client_id: int):
        user = self._get_user(client_id)
        return json.loads(user[2])
    
    def get_workout(self, client_id: int):
        user = self._get_user(client_id)
        return user[3]


@dataclass
class PersonDeps:
    client_id: int
    db: DatabaseConn


class DietaryOutput(BaseModel):
    advice: str = Field("The recommended dietary advice for the time of day")
    calories: int = Field("The amount of calories in the meal")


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
def add_client_name(ctx: RunContext[PersonDeps]):
    name = ctx.deps.db.get_client_name(client_id=ctx.deps.client_id)
    return f"The client's name is {name}"


@dietician.system_prompt
def add_client_measurments(ctx: RunContext[PersonDeps]):
    measurements = ctx.deps.db.get_measurements(client_id=ctx.deps.client_id)
    return f"The client is a {measurements['gender']} who's measurements are height: {measurements['height']}ft and weight: {measurements['weight']}lbs"

@dietician.tool
def get_client_workout(ctx: RunContext[PersonDeps]):
    return ctx.deps.db.get_workout(client_id=ctx.deps.client_id)


if __name__ == "__main__":
    from pprint import pprint
    conn = sqlite3.connect("users.db")
    deps = PersonDeps(1, db=DatabaseConn(conn))

    question = input("Your dietician is here to help you today.\n")

    result = asyncio.run(dietician.run(question, deps=deps))
    pprint(result.output)
    conn.close()
