import sys
from camel.agents import ChatAgent
from camel.tasks import Task
from camel.toolkits import SearchToolkit
from camel.societies.workforce import Workforce
from dotenv import load_dotenv
from common import get_model

load_dotenv()

if len(sys.argv) < 2:
    sys.exit('usage: uv run python workforce_brief.py "Company Name"')
company = sys.argv[1]

search_agent = ChatAgent(
    system_message="You are a web researcher. Find facts: products, pricing, customers, news. Always say where each fact came from. Include the source URL for every fact. If a figure is an estimate, say so and name who estimated it.",
    model=get_model(),
    tools=[SearchToolkit().search_tavily],
)
analyst_agent = ChatAgent(
    system_message="You are a competitive analyst. Turn raw facts into strengths, weaknesses and what it means for iLeaf. Do not invent facts.",
    model=get_model(),
)
writer_agent = ChatAgent(
    system_message="You are a business writer. Turn analysis into a clear one-page brief (about 300 words) with short headings. Never leave placeholders. Separate verified facts from claims the company makes about itself. End with a Sources section listing the URLs from the research.",
    model=get_model(),
)

workforce = Workforce(
    "Competitor brief team",
    coordinator_agent=ChatAgent(model=get_model()),
    task_agent=ChatAgent(model=get_model()),
    new_worker_agent=ChatAgent(model=get_model()),
)
workforce.add_single_agent_worker("Searches the web for facts about a company", worker=search_agent)
workforce.add_single_agent_worker("Analyses facts into strengths, weaknesses and implications", worker=analyst_agent)
workforce.add_single_agent_worker("Writes the final one-page brief", worker=writer_agent)

task = Task(
    content=f"Produce a one-page competitor brief on {company}, a competitor of iLeaf Solutions, written for iLeaf's leadership. {company} is the subject of the brief, not iLeaf.",
    id="0",
)
done = workforce.process_task(task)

print("\n===== BRIEF =====\n", done.result)
print("\n===== DECOMPOSITION =====")
names = {c.node_id: c.description for c in getattr(workforce, "_children", [])}
for sub in done.subtasks:
    print("id:", names.get(sub.assigned_worker_id, sub.assigned_worker_id))
    print("content:", sub.content)
    print("depends_on:", getattr(sub, "dependencies", None))
    print("assigned_to:", getattr(sub, "assigned_worker_id", None))
    print("---")

with open("brief.md", "w", encoding="utf-8") as f:
    f.write(done.result or "")