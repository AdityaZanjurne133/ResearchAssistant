import traceback
from uuid import uuid4
import os

from src.graphs.research import research_graph
from src.utils import logs_file_path, ValidationError

def launch_research_graph(topic: str, on_stage=None):
    max_analysts = 2

    research_config = {
        "configurable": {
            "thread_id": str(uuid4())
        }
    }

    # Create logs directory if it does not exist 
    os.makedirs(os.path.dirname(logs_file_path), exist_ok=True)
    
    # Overwrite existing logs file
    open(logs_file_path, "w").close()

    try:
        for event in research_graph.stream(
            {
                "topic": topic,
                "max_analysts": max_analysts
            },
            config=research_config,
            stream_mode="tasks",
            version="v2"
        ):
            if event["type"] != "tasks":
                continue

            task = event["data"]
            node_name = task["name"]
            error_message = None

            if task.get("error") is not None:
                phase = "failed"
                error_message = task["error"]
            elif "result" in task:
                phase = "completed"
            else:
                phase = "started"

            if on_stage:
                on_stage(node_name, phase, error_message)

        final_state = research_graph.get_state(research_config)
        report = final_state.values.get("final_report")

        if report:
            with open("input.md", "w", encoding="utf-8") as f:
                f.write(report)

        return report

    except Exception:
        traceback.print_exc()
        raise