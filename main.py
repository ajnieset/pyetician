from dotenv import load_dotenv
from pydantic_ai import Agent, RunContext
from pydantic import BaseModel, Field
from dataclasses import dataclass

load_dotenv()


class DatabaseConn:
    @classmethod
    def client_name(cls, *, client_id: int):
        if client_id == 1:
            return "The Dude"

    @classmethod
    def measurements(cls, *, client_id: int):
        if client_id == 1:
            return {"height": 6, "weight": 200, "gender": "male"}


@dataclass
class PersonDeps:
    client_id: int
    db: DatabaseConn


class DietaryOutput(BaseModel):
    advice: str = Field("The recommended meal for the time of day")
    calories: int = Field("The amount of calories in the meal")


dietician = Agent(
    "google-gla:gemini-2.5-flash",
    deps_type=PersonDeps,
    output_type=DietaryOutput,
    system_prompt=(
        "You're a dietician, and you should give support"
        "to people who are looking to improve their health"
        "and eat food that will help them build healthy habits"
    ),
)


@dietician.system_prompt
def add_client_name(ctx: RunContext[PersonDeps]):
    name = ctx.deps.db.client_name(client_id=ctx.deps.client_id)
    return f"The client's name is {name}"


@dietician.system_prompt
def add_client_measurments(ctx: RunContext[PersonDeps]):
    measurements = ctx.deps.db.measurements(client_id=ctx.deps.client_id)
    return f"The client is a {measurements['gender']} who's measurements are height: {measurements['height']} and weight: {measurements['weight']}"


if __name__ == "__main__":
    deps = PersonDeps(1, db=DatabaseConn())

    question = input("Your dietician is here to help you today.\n")
    result = dietician.run_sync(question, deps=deps)
    print(result.output)
